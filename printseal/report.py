"""Stable report encoders."""

from __future__ import annotations

import json

from .model import AuditReport


def as_dict(report: AuditReport) -> dict[str, object]:
    return {
        "schema_version": 1,
        "policy": report.policy_name,
        "source_lines": report.source_lines,
        "summary": report.summary,
        "findings": [
            {
                "code": finding.code,
                "severity": finding.severity.value,
                "line": finding.line,
                "message": finding.message,
                "fix": finding.fix,
            }
            for finding in report.findings
        ],
    }


def render_json(report: AuditReport) -> str:
    return json.dumps(as_dict(report), indent=2, ensure_ascii=False) + "\n"


def render_text(report: AuditReport) -> str:
    status = "PASS" if report.exit_code == 0 else "REVIEW"
    lines = [f"PrintSeal {status} | policy={report.policy_name}", "Summary:"]
    for key, value in report.summary.items():
        lines.append(f"  {key}: {value}")
    if report.findings:
        lines.append("Findings:")
        for finding in report.findings:
            lines.append(
                f"  [{finding.severity.value.upper()}] line {finding.line} {finding.code}: {finding.message}"
            )
            lines.append(f"    fix: {finding.fix}")
    else:
        lines.append("Findings: none")
    return "\n".join(lines) + "\n"


def render_markdown(report: AuditReport) -> str:
    status = "PASS" if report.exit_code == 0 else "REVIEW"
    lines = [f"# PrintSeal {status}", "", f"Policy: `{report.policy_name}`", "", "## Summary", ""]
    lines.extend(f"- **{key}**: {value}" for key, value in report.summary.items())
    lines.extend(["", "## Findings", ""])
    if report.findings:
        lines.extend(
            f"- **{finding.severity.value.upper()} `{finding.code}`** (line {finding.line}): {finding.message}\n  - Fix: {finding.fix}"
            for finding in report.findings
        )
    else:
        lines.append("No findings.")
    return "\n".join(lines) + "\n"
