"""Policy rules applied to the parser's real execution state."""

from __future__ import annotations

from .model import AuditReport, Finding, Policy, Severity
from .parser import Event, State, advance, parse_text

_KNOWN_COMMANDS = {
    "G0",
    "G1",
    "G2",
    "G3",
    "G4",
    "G20",
    "G21",
    "G28",
    "G90",
    "G91",
    "G92",
    "M18",
    "M82",
    "M83",
    "M84",
    "M104",
    "M106",
    "M107",
    "M109",
    "M117",
    "M118",
    "M140",
    "M190",
    "M211",
    "M303",
    "M500",
    "M502",
    "T0",
    "T1",
    "T2",
    "T3",
}


def _finding(code: str, severity: Severity, event: Event, message: str, fix: str) -> Finding:
    return Finding(code, severity, event.line, message, fix)


def audit_text(text: str, policy: Policy) -> AuditReport:
    return audit_events(parse_text(text), policy, len(text.splitlines()))


def audit_events(events: list[Event], policy: Policy, source_lines: int = 0) -> AuditReport:
    findings: list[Finding] = []
    current = State()
    for event in events:
        before = current
        if event.command not in policy.allowed_commands:
            findings.append(
                _finding(
                    "DISALLOWED_COMMAND" if event.command in _KNOWN_COMMANDS else "UNKNOWN_COMMAND",
                    Severity.WARNING,
                    event,
                    f"{event.command} is not listed in policy.allowed_commands",
                    f"Remove the command or explicitly review and allow {event.command} in the policy.",
                )
            )
        if event.command in {"M500"}:
            findings.append(
                _finding(
                    "PERSISTENT_CONFIG",
                    Severity.WARNING,
                    event,
                    "This command writes printer configuration to persistent storage",
                    "Review the setting change separately; omit M500 from untrusted print files.",
                )
            )
        if event.command == "M502":
            findings.append(
                _finding(
                    "PERSISTENT_CONFIG",
                    Severity.ERROR,
                    event,
                    "This command restores factory configuration and can erase tuned limits",
                    "Remove M502 and configure the printer deliberately outside the print file.",
                )
            )
        if event.command == "M211" and event.params.get("S") == 0:
            findings.append(
                _finding(
                    "SAFETY_BYPASS",
                    Severity.ERROR,
                    event,
                    "Software endstops are explicitly disabled",
                    "Remove M211 S0; keep firmware travel protection enabled.",
                )
            )
        if event.command in {"M104", "M109"} and "S" in event.params:
            target = event.params["S"]
            if target > policy.max_hotend_c:
                findings.append(
                    _finding(
                        "HOTEND_LIMIT",
                        Severity.ERROR,
                        event,
                        f"hotend target {target:g}C exceeds policy limit {policy.max_hotend_c:g}C",
                        "Lower the hotend target or use a policy matching the verified machine.",
                    )
                )
        if event.command in {"M140", "M190"} and "S" in event.params:
            target = event.params["S"]
            if target > policy.max_bed_c:
                findings.append(
                    _finding(
                        "BED_LIMIT",
                        Severity.ERROR,
                        event,
                        f"bed target {target:g}C exceeds policy limit {policy.max_bed_c:g}C",
                        "Lower the bed target or use a policy matching the verified machine.",
                    )
                )
        after = advance(before, event)
        if event.command in {"G0", "G1", "G2", "G3"}:
            has_xyz_motion = any(axis in event.params for axis in "XYZ")
            if policy.require_homing and has_xyz_motion and not before.homed:
                findings.append(
                    _finding(
                        "NOT_HOMED",
                        Severity.ERROR,
                        event,
                        "motion occurs before G28 homing",
                        "Home the printer before motion or set require_homing false only after review.",
                    )
                )
            limits = zip(("X", "Y", "Z"), (after.x, after.y, after.z), policy.build_volume_mm)
            for axis, value, limit in limits:
                if value < 0 or value > limit:
                    findings.append(
                        _finding(
                            "OUT_OF_BOUNDS",
                            Severity.ERROR,
                            event,
                            f"{axis} position {value:g}mm is outside 0..{limit:g}mm",
                            f"Keep {axis} within the policy build volume or verify the machine coordinate origin.",
                        )
                    )
            if after.feed_mm_min > policy.max_feed_mm_min:
                findings.append(
                    _finding(
                        "FEED_LIMIT",
                        Severity.ERROR,
                        event,
                        f"feed rate {after.feed_mm_min:g}mm/min exceeds policy limit {policy.max_feed_mm_min:g}mm/min",
                        "Lower F on this move or use a policy matching the verified machine.",
                    )
                )
            if after.extrusion_mm > before.extrusion_mm and (
                before.hotend_target is None or before.hotend_target < policy.min_extrusion_temp_c
            ):
                target_text = (
                    "unknown" if before.hotend_target is None else f"{before.hotend_target:g}C"
                )
                findings.append(
                    _finding(
                        "COLD_EXTRUSION",
                        Severity.ERROR,
                        event,
                        f"positive extrusion starts while hotend target is {target_text}",
                        "Set and verify a suitable hotend temperature before extrusion.",
                    )
                )
        current = after
    if not events:
        findings.append(
            Finding(
                "EMPTY_INPUT",
                Severity.ERROR,
                1,
                "file contains no executable G-code",
                "Provide a non-empty G-code file.",
            )
        )
    ordered = tuple(sorted(findings, key=lambda item: (item.line, item.code, item.message)))
    summary = {
        "events": len(events),
        "moves": current.move_count,
        "layers": current.layer_count,
        "distance_mm": round(current.distance_mm, 3),
        "extrusion_mm": round(current.extrusion_mm, 3),
    }
    return AuditReport(policy.name, source_lines, ordered, summary)
