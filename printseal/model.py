"""Domain types for policy-driven G-code auditing."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class Policy:
    name: str
    build_volume_mm: tuple[float, float, float]
    max_hotend_c: float
    max_bed_c: float
    max_feed_mm_min: float
    min_extrusion_temp_c: float
    require_homing: bool
    allowed_commands: frozenset[str]

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> Policy:
        volume = data.get("build_volume_mm")
        if (
            not isinstance(volume, list)
            or len(volume) != 3
            or not all(isinstance(v, (int, float)) for v in volume)
        ):
            raise ValueError("build_volume_mm must contain exactly three numbers")
        required = ("max_hotend_c", "max_bed_c", "max_feed_mm_min", "min_extrusion_temp_c")
        missing = [key for key in required if key not in data]
        if missing:
            raise ValueError(f"missing policy field: {missing[0]}")
        if any(float(value) <= 0 for value in volume) or any(
            float(data[key]) <= 0 for key in required
        ):
            raise ValueError("policy limits must be positive")
        commands = data.get("allowed_commands", [])
        if not isinstance(commands, list) or not all(
            isinstance(command, str) for command in commands
        ):
            raise ValueError("allowed_commands must be a list of strings")
        volume_mm = (float(volume[0]), float(volume[1]), float(volume[2]))
        return cls(
            name=str(data.get("name", "unnamed-printer")),
            build_volume_mm=volume_mm,
            max_hotend_c=float(data["max_hotend_c"]),
            max_bed_c=float(data["max_bed_c"]),
            max_feed_mm_min=float(data["max_feed_mm_min"]),
            min_extrusion_temp_c=float(data["min_extrusion_temp_c"]),
            require_homing=bool(data.get("require_homing", True)),
            allowed_commands=frozenset(command.upper() for command in commands),
        )


@dataclass(frozen=True)
class Finding:
    code: str
    severity: Severity
    line: int
    message: str
    fix: str


@dataclass(frozen=True)
class AuditReport:
    policy_name: str
    source_lines: int
    findings: tuple[Finding, ...]
    summary: dict[str, int | float]

    @property
    def exit_code(self) -> int:
        return 1 if self.findings else 0
