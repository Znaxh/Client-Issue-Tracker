from __future__ import annotations

import os
from datetime import date, timedelta

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(page_title="Client Issue Tracker Dashboard", layout="wide")
st.title("Client Issue Tracker & SLA Analytics")

start_default = date.today() - timedelta(days=84)
end_default = date.today()

with st.sidebar:
    st.header("Filters")
    date_from, date_to = st.date_input("Date range", (start_default, end_default))
    client_id = st.text_input("Client ID (optional)")
    priority = st.selectbox("Priority", ["", "P1", "P2", "P3", "P4"])


def fetch(path: str) -> dict | list:
    params = {
        "date_from": f"{date_from}T00:00:00+00:00",
        "date_to": f"{date_to}T23:59:59+00:00",
        "client_id": client_id or None,
        "priority": priority or None,
    }
    with httpx.Client(timeout=20.0) as client:
        response = client.get(f"{API_BASE_URL}{path}", params=params)
        response.raise_for_status()
        return response.json()


kpis = fetch("/analytics/kpis")
weekly = pd.DataFrame(fetch("/analytics/weekly-volume"))
sla = pd.DataFrame(fetch("/analytics/sla-compliance"))
root_causes = pd.DataFrame(fetch("/analytics/root-causes"))
aging = pd.DataFrame(fetch("/analytics/aging"))
high_risk = pd.DataFrame(fetch("/analytics/high-risk-open-tickets"))

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Total Tickets", int(kpis.get("total_tickets", 0)))
col2.metric("Open Tickets", int(kpis.get("open_tickets", 0)))
col3.metric("Breach Rate", f"{100 * float(kpis.get('breach_rate', 0.0)):.1f}%")
col4.metric("MTTA (min)", f"{(kpis.get('mtta_minutes') or 0):.1f}")
col5.metric("MTTR (min)", f"{(kpis.get('mttr_minutes') or 0):.1f}")

if not weekly.empty:
    weekly["week_start"] = pd.to_datetime(weekly["week_start"])
    fig_weekly = px.line(
        weekly,
        x="week_start",
        y="ticket_count",
        color="priority",
        line_group="client_name",
        title="Weekly Ticket Volume by Client and Priority",
    )
    st.plotly_chart(fig_weekly, use_container_width=True)

if not sla.empty:
    sla["week_start"] = pd.to_datetime(sla["week_start"])
    fig_sla = px.line(
        sla,
        x="week_start",
        y=["response_compliance_rate", "resolution_compliance_rate"],
        title="SLA Compliance Trend",
    )
    st.plotly_chart(fig_sla, use_container_width=True)

left, right = st.columns(2)
with left:
    if not root_causes.empty:
        top_root = (
            root_causes.groupby("root_cause_code", as_index=False)["ticket_count"]
            .sum()
            .sort_values("ticket_count", ascending=False)
            .head(10)
        )
        fig_root = px.bar(
            top_root,
            x="ticket_count",
            y="root_cause_code",
            orientation="h",
            title="Top Root Causes",
        )
        st.plotly_chart(fig_root, use_container_width=True)

with right:
    if not aging.empty:
        fig_aging = px.bar(aging, x="bucket", y="ticket_count", title="Open Ticket Aging Buckets")
        st.plotly_chart(fig_aging, use_container_width=True)

st.subheader("High-Risk Open Tickets (Closest to SLA Breach)")
if high_risk.empty:
    st.info("No high-risk open tickets in selected filters.")
else:
    st.dataframe(
        high_risk[
            [
                "ticket_number",
                "client_name",
                "priority",
                "status",
                "opened_at",
                "resolution_due_at",
                "minutes_to_breach",
            ]
        ].sort_values("minutes_to_breach")
    )
