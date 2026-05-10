from __future__ import annotations

import enum


class Priority(enum.StrEnum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class TicketStatus(enum.StrEnum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"
    REOPENED = "REOPENED"


class Category(enum.StrEnum):
    INCIDENT = "INCIDENT"
    BUG = "BUG"
    FEATURE_REQUEST = "FEATURE_REQUEST"
    ACCESS = "ACCESS"
    DATA_ISSUE = "DATA_ISSUE"


class UserRole(enum.StrEnum):
    ENGINEER = "ENGINEER"
    MANAGER = "MANAGER"
    ANALYST = "ANALYST"


class TicketEventType(enum.StrEnum):
    CREATED = "CREATED"
    STATUS_CHANGED = "STATUS_CHANGED"
    ASSIGNED = "ASSIGNED"
    COMMENTED = "COMMENTED"
    ROOT_CAUSE_ADDED = "ROOT_CAUSE_ADDED"
    REOPENED = "REOPENED"
    CLOSED = "CLOSED"


class RootCauseCode(enum.StrEnum):
    CONFIG = "CONFIG"
    DATA_QUALITY = "DATA_QUALITY"
    CODE_DEFECT = "CODE_DEFECT"
    INTEGRATION = "INTEGRATION"
    USER_ERROR = "USER_ERROR"
    INFRA = "INFRA"
    DEPENDENCY = "DEPENDENCY"
    UNKNOWN = "UNKNOWN"


class ClientTier(enum.StrEnum):
    STANDARD = "STANDARD"
    PREMIUM = "PREMIUM"
    ENTERPRISE = "ENTERPRISE"
