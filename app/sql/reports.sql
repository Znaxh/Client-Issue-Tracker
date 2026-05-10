-- kpis
WITH filtered AS (
    SELECT t.*
    FROM tickets t
    WHERE t.opened_at >= :date_from
      AND t.opened_at < :date_to
      AND (CAST(:client_id AS uuid) IS NULL OR t.client_id = CAST(:client_id AS uuid))
      AND (CAST(:priority AS text) IS NULL OR t.priority::text = CAST(:priority AS text))
)
SELECT
    COUNT(*) AS total_tickets,
    COUNT(*) FILTER (WHERE status IN ('OPEN','IN_PROGRESS','REOPENED')) AS open_tickets,
    COALESCE(
        COUNT(*) FILTER (WHERE response_breached OR resolution_breached)::float / NULLIF(COUNT(*),0),
        0
    ) AS breach_rate,
    AVG(EXTRACT(EPOCH FROM (first_response_at - opened_at)) / 60.0) AS mtta_minutes,
    AVG(EXTRACT(EPOCH FROM (resolved_at - opened_at)) / 60.0) AS mttr_minutes
FROM filtered;

-- weekly_volume
WITH weekly AS (
    SELECT
        date_trunc('week', t.opened_at)::date AS week_start,
        t.client_id,
        c.name AS client_name,
        t.priority,
        COUNT(*) AS ticket_count
    FROM tickets t
    JOIN clients c ON c.id = t.client_id
    WHERE t.opened_at >= :date_from
      AND t.opened_at < :date_to
      AND (CAST(:client_id AS uuid) IS NULL OR t.client_id = CAST(:client_id AS uuid))
      AND (CAST(:priority AS text) IS NULL OR t.priority::text = CAST(:priority AS text))
    GROUP BY 1,2,3,4
)
SELECT
    week_start,
    client_id,
    client_name,
    priority,
    ticket_count,
    ticket_count - LAG(ticket_count) OVER (PARTITION BY client_id, priority ORDER BY week_start) AS wow_delta
FROM weekly
ORDER BY week_start, client_name, priority;

-- sla_compliance
SELECT
    date_trunc('week', t.opened_at)::date AS week_start,
    COALESCE(COUNT(*) FILTER (WHERE NOT t.response_breached)::float / NULLIF(COUNT(*),0),0) AS response_compliance_rate,
    COALESCE(COUNT(*) FILTER (WHERE NOT t.resolution_breached)::float / NULLIF(COUNT(*),0),0) AS resolution_compliance_rate
FROM tickets t
WHERE t.opened_at >= :date_from
  AND t.opened_at < :date_to
  AND (CAST(:client_id AS uuid) IS NULL OR t.client_id = CAST(:client_id AS uuid))
  AND (CAST(:priority AS text) IS NULL OR t.priority::text = CAST(:priority AS text))
GROUP BY 1
ORDER BY 1;

-- mtta_mttr
WITH base AS (
    SELECT
        EXTRACT(EPOCH FROM (first_response_at - opened_at)) / 60.0 AS mtta_minutes,
        EXTRACT(EPOCH FROM (resolved_at - opened_at)) / 60.0 AS mttr_minutes
    FROM tickets t
    WHERE t.opened_at >= :date_from
      AND t.opened_at < :date_to
      AND (CAST(:client_id AS uuid) IS NULL OR t.client_id = CAST(:client_id AS uuid))
      AND (CAST(:priority AS text) IS NULL OR t.priority::text = CAST(:priority AS text))
)
SELECT
    AVG(mtta_minutes) AS mtta_minutes_avg,
    percentile_cont(0.5) WITHIN GROUP (ORDER BY mtta_minutes) AS mtta_minutes_median,
    AVG(mttr_minutes) AS mttr_minutes_avg,
    percentile_cont(0.5) WITHIN GROUP (ORDER BY mttr_minutes) AS mttr_minutes_median
FROM base;

-- breach_breakdown
SELECT
    c.name AS client_name,
    u.team_name AS team_name,
    t.priority,
    COUNT(*) AS total_tickets,
    COUNT(*) FILTER (WHERE t.response_breached OR t.resolution_breached) AS breached_tickets,
    COALESCE(
        COUNT(*) FILTER (WHERE t.response_breached OR t.resolution_breached)::float / NULLIF(COUNT(*),0),
        0
    ) AS breach_rate
FROM tickets t
JOIN clients c ON c.id = t.client_id
LEFT JOIN users u ON u.id = t.assignee_id
WHERE t.opened_at >= :date_from
  AND t.opened_at < :date_to
  AND (CAST(:client_id AS uuid) IS NULL OR t.client_id = CAST(:client_id AS uuid))
  AND (CAST(:priority AS text) IS NULL OR t.priority::text = CAST(:priority AS text))
GROUP BY ROLLUP (c.name, u.team_name, t.priority)
ORDER BY c.name NULLS LAST, u.team_name NULLS LAST, t.priority NULLS LAST;

-- root_causes
WITH counts AS (
    SELECT
        c.name AS client_name,
        rc.code AS root_cause_code,
        COUNT(*) AS ticket_count
    FROM ticket_root_causes trc
    JOIN tickets t ON t.id = trc.ticket_id
    JOIN clients c ON c.id = t.client_id
    JOIN root_causes rc ON rc.id = trc.root_cause_id
    WHERE t.opened_at >= :date_from
      AND t.opened_at < :date_to
      AND (CAST(:client_id AS uuid) IS NULL OR t.client_id = CAST(:client_id AS uuid))
      AND (CAST(:priority AS text) IS NULL OR t.priority::text = CAST(:priority AS text))
    GROUP BY 1,2
),
ranked AS (
    SELECT
        client_name,
        root_cause_code,
        ticket_count,
        row_number() OVER (PARTITION BY client_name ORDER BY ticket_count DESC, root_cause_code) AS rank_in_client
    FROM counts
)
SELECT client_name, root_cause_code, ticket_count, rank_in_client
FROM ranked
ORDER BY client_name, rank_in_client;

-- aging
WITH open_tickets AS (
    SELECT
        CASE
            WHEN now() - opened_at < interval '1 day' THEN '0-1d'
            WHEN now() - opened_at < interval '3 day' THEN '1-3d'
            WHEN now() - opened_at < interval '7 day' THEN '3-7d'
            ELSE '>7d'
        END AS bucket
    FROM tickets t
    WHERE t.status IN ('OPEN', 'IN_PROGRESS', 'REOPENED')
      AND t.opened_at >= :date_from
      AND t.opened_at < :date_to
      AND (CAST(:client_id AS uuid) IS NULL OR t.client_id = CAST(:client_id AS uuid))
      AND (CAST(:priority AS text) IS NULL OR t.priority::text = CAST(:priority AS text))
)
SELECT bucket, COUNT(*) AS ticket_count
FROM open_tickets
GROUP BY bucket
ORDER BY CASE bucket
    WHEN '0-1d' THEN 1
    WHEN '1-3d' THEN 2
    WHEN '3-7d' THEN 3
    ELSE 4
END;

-- high_risk_open_tickets
WITH base AS (
    SELECT
        t.id AS ticket_id,
        t.ticket_number,
        c.name AS client_name,
        t.priority,
        t.status,
        t.opened_at,
        t.resolution_due_at,
        EXTRACT(EPOCH FROM (t.resolution_due_at - now())) / 60.0 AS minutes_to_breach
    FROM tickets t
    JOIN clients c ON c.id = t.client_id
    WHERE t.status IN ('OPEN', 'IN_PROGRESS', 'REOPENED')
      AND t.opened_at >= :date_from
      AND t.opened_at < :date_to
      AND (CAST(:client_id AS uuid) IS NULL OR t.client_id = CAST(:client_id AS uuid))
      AND (CAST(:priority AS text) IS NULL OR t.priority::text = CAST(:priority AS text))
),
ranked AS (
    SELECT
        *,
        rank() OVER (PARTITION BY priority ORDER BY minutes_to_breach ASC NULLS LAST) AS rnk
    FROM base
)
SELECT ticket_id, ticket_number, client_name, priority, status, opened_at, resolution_due_at, minutes_to_breach
FROM ranked
WHERE minutes_to_breach IS NOT NULL
ORDER BY minutes_to_breach ASC
LIMIT 100;

-- workload_by_assignee
SELECT
    u.id AS assignee_id,
    u.name AS assignee_name,
    u.team_name,
    COUNT(*) FILTER (WHERE t.status IN ('OPEN', 'IN_PROGRESS', 'REOPENED')) AS open_ticket_count,
    AVG(EXTRACT(EPOCH FROM (now() - t.opened_at)) / 3600.0) FILTER (WHERE t.status IN ('OPEN', 'IN_PROGRESS', 'REOPENED')) AS avg_open_age_hours
FROM users u
LEFT JOIN tickets t ON t.assignee_id = u.id
WHERE (CAST(:client_id AS uuid) IS NULL OR t.client_id = CAST(:client_id AS uuid) OR t.client_id IS NULL)
  AND (CAST(:priority AS text) IS NULL OR t.priority::text = CAST(:priority AS text) OR t.priority IS NULL)
GROUP BY u.id, u.name, u.team_name
ORDER BY open_ticket_count DESC, assignee_name;
