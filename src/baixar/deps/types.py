"""Data types for dependency detection and setup status."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class DepStatus(str, Enum):
    PENDING = "pending"
    CHECKING = "checking"
    OK = "ok"
    MISSING = "missing"
    OPTIONAL_MISSING = "optional_missing"
    INSTALLING = "installing"
    ERROR = "error"


@dataclass(frozen=True)
class DepSpec:
    key: str
    label: str
    required: bool = True
    description: str = ""


@dataclass(frozen=True)
class DepResult:
    key: str
    label: str
    status: DepStatus
    required: bool = True
    version: str = ""
    source: str = ""
    path: Path | None = None
    detail: str = ""
    progress: int | None = None
