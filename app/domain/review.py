"""Enums de revisão."""

import enum


class ReviewSeverity(enum.StrEnum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"