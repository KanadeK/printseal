"""Command-line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .audit import audit_text
from .model import Policy
from .parser import ParseError
from .report import render_json, render_markdown, render_text


def _arguments() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="printseal", description="Audit 3D-printer G-code against a machine policy."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    audit = commands.add_parser("audit", help="read and audit a G-code file")
    audit.add_argument("input", type=Path)
    audit.add_argument("--policy", required=True, type=Path)
    audit.add_argument("--format", choices=("text", "json", "markdown"), default="text")
    audit.add_argument("--output", type=Path, help="write the report; default is stdout")
    return parser


def _load_policy(path: Path) -> Policy:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read policy {path}: {error}") from error
    if not isinstance(data, dict):
        raise TypeError("policy root must be a JSON object")
    return Policy.from_mapping(data)


def main(argv: list[str] | None = None) -> int:
    args = _arguments().parse_args(argv)
    if args.command != "audit":
        raise AssertionError("argparse accepted an unsupported command")
    try:
        text = args.input.read_text(encoding="utf-8")
        policy = _load_policy(args.policy)
        report = audit_text(text, policy)
        rendered = {"text": render_text, "json": render_json, "markdown": render_markdown}[
            args.format
        ](report)
        if args.output:
            args.output.write_text(rendered, encoding="utf-8", newline="\n")
        else:
            sys.stdout.write(rendered)
        return report.exit_code
    except (OSError, UnicodeError, ParseError, TypeError, ValueError) as error:
        print(f"printseal: error: {error}", file=sys.stderr)
        return 2
