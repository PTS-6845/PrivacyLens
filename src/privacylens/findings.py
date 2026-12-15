"""Finding model and risk classification for PrivacyLens."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class Severity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

    @property
    def rank(self) -> int:
        return {"low": 1, "medium": 2, "high": 3}[self.value]


# Central risk rules. Field names emitted by parsers are matched by prefix.
_HIGH_PREFIXES = (
    "gps",
    "tracked_changes",
    "comments",
    "hidden_sheet",
)
_MEDIUM_PREFIXES = (
    "author",
    "creator",
    "last_modified_by",
    "company",
    "manager",
    "artist",
    "title",
    "keywords",
    "subject",
    "xmp_metadata",
    "exif_present",
)
# Everything else (software, dates, make/model, ...) is low.


def classify(field_name: str) -> Severity:
    name = field_name.lower()
    if name.startswith(_HIGH_PREFIXES):
        return Severity.HIGH
    if name.startswith(_MEDIUM_PREFIXES):
        return Severity.MEDIUM
    return Severity.LOW


@dataclass
class Finding:
    field: str
    value: str
    severity: Severity | None = None

    def __post_init__(self) -> None:
        if self.severity is None:
            self.severity = classify(self.field)

    def to_dict(self) -> dict:
        return {
            "field": self.field,
            "value": self.value,
            "severity": self.severity.value,
        }


@dataclass
class ScanResult:
    path: Path
    format: str
    findings: list[Finding] = field(default_factory=list)
    error: str | None = None

    @property
    def overall_risk(self) -> Severity | None:
        """Highest severity among findings, or None if the file is clean."""
        if not self.findings:
            return None
        return max((f.severity for f in self.findings), key=lambda s: s.rank)

    def to_dict(self) -> dict:
        risk = self.overall_risk
        return {
            "path": str(self.path),
            "format": self.format,
            "overall_risk": risk.value if risk else None,
            "error": self.error,
            "findings": [f.to_dict() for f in self.findings],
        }
