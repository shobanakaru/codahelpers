from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StudyInputRow:
    mrno: str
    accesionno: str


@dataclass(frozen=True)
class StudyResultRow:
    uid: str
    mrno: str
    accesionno: str
    status: str
