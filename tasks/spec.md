# Spec: PrintSeal 0.1.0

## Objective

PrintSeal is an offline, read-only command-line auditor for plain 3D-printer G-code. A user supplies a G-code file and a small machine-policy JSON file. PrintSeal parses the actual motion, extrusion, temperature, homing, and persistence commands, simulates the relevant modal state, and emits a deterministic report with exact source lines, severity, reason, and a repair action.

The v0.1.0 user story is: “Before I put a downloaded or generated G-code file on a printer, I want a machine-specific, reviewable safety report without connecting the printer or opening a GUI.” The product must never upload, start, modify, or silently repair a print file.

### Positioning and non-overlap evidence

The research baseline was checked against representative projects rather than search snippets alone:

| Near project | What it does | PrintSeal difference |
|---|---|---|
| [little-did-I-know/Gcode](https://github.com/little-did-I-know/Gcode) | Browser editor, 3D viewer, simulation, and modification | No browser, visualization, or file editing; policy audit only |
| [alex-mextner/3d-cli](https://github.com/alex-mextner/3d-cli) | CAD export, mesh validation, printability, collision and silhouette gates | Starts from G-code and checks execution safety state, not CAD/mesh geometry |
| [text-to-cad G-code skill](https://github.com/earthtojake/text-to-cad/tree/main/skills/gcode) | Slicer orchestration and generic generated-G-code checks | No slicer orchestration; user-owned policy and line-level audit evidence |
| [DLANSAMA/platecli](https://github.com/DLANSAMA/platecli) | Download, slice, upload, and printer workflow with confirmation gates | No network, printer integration, upload, or physical action |
| [AllwineDesigns/stl_cmd](https://github.com/AllwineDesigns/stl_cmd) | Binary STL manipulation and topology commands | Does not inspect G-code or printer modal state |
| [bbc/ttml-validator](https://github.com/bbc/ttml-validator) | Constraint validation for subtitle documents | Different domain and execution model; included to reject the crowded subtitle-lint direction |

This is a focused policy interpreter, not a claim that no similar tool exists anywhere on GitHub. Its differentiator is the combination of an explicit, versioned machine policy, stateful execution simulation, deterministic line evidence, and CI-friendly exit codes in a dependency-free package.

## Tech Stack

- Python 3.11+.
- Standard library at runtime: `argparse`, `dataclasses`, `json`, `math`, `pathlib`, `re`.
- `unittest` for tests; no network service, printer SDK, GUI, or runtime dependency.
- `setuptools` build backend for a wheel and source distribution.

## Commands

From the repository root:

```text
python -m printseal audit examples/suspicious.gcode --policy examples/ender3.policy.json --format text
python -m printseal audit examples/clean.gcode --policy examples/ender3.policy.json --format json --output report.json
python -m printseal audit examples/suspicious.gcode --policy examples/ender3.policy.json --format markdown --output report.md
python -m unittest discover -s tests -v
python scripts/check.py
python -m build --no-isolation
```

The formal entry point is `printseal`. `python -m printseal` is the documented fallback. Audit exit codes are 0 for no error or warning findings, 1 when findings exist, and 2 for invalid input, policy, or output arguments.

## Project Structure

```text
printseal/
  __main__.py       module entry point
  cli.py            argument parsing and reporters
  model.py          policy, state, finding, and report data types
  parser.py         line parsing and modal state simulation
  rules.py          safety rules over parsed events
  report.py         deterministic text, JSON, and Markdown output
examples/           clean and suspicious real G-code plus policy
tests/              unit and end-to-end tests using real fixture files
scripts/check.py    one local acceptance gate
tasks/              specification, plan, and task checklist
.github/workflows/  CI invoking the same acceptance gate
```

## Code Style

Use typed, small functions with immutable input records where practical. Keep parser state explicit; do not hide errors behind defaults. Example:

```python
def finding(code: str, severity: Severity, line: int, message: str, fix: str) -> Finding:
    return Finding(code=code, severity=severity, line=line,
                   message=message, fix=fix)
```

Output is stable: findings sort by source line, then rule code; JSON keys and report fields have a documented order; numeric values use finite decimal JSON numbers.

## Testing Strategy

- Parser unit tests: comments, malformed words, units, absolute/relative motion and extrusion, temperature, homing, and persistence commands.
- Rule tests: each error/warning rule has a real input and expected line/code.
- Integration tests: invoke the CLI against committed clean and suspicious fixtures and assert exit code plus report content.
- Failure tests: missing file, invalid policy, malformed numeric field, output directory failure, and unknown command behavior.
- Packaging smoke test: build a wheel, install it into a temporary clean virtual environment, and execute the installed console entry point against a fixture.

## Boundaries

- Always: remain offline and read-only; preserve source line evidence; fail with actionable errors; run the complete acceptance gate before release; stage only this repository's paths.
- Ask first: none for routine implementation under this user authorization; stop only for interactive authentication or a materially expanded external action.
- Never: connect to a printer, upload/start/modify G-code, execute G-code, commit secrets, claim that static analysis proves physical safety, or swallow parser errors.

## v0.1.0 Policy Rules

The policy file defines `build_volume_mm`, `max_hotend_c`, `max_bed_c`, `max_feed_mm_min`, `min_extrusion_temp_c`, `require_homing`, and `allowed_commands`. The simulator reports:

- movement outside X/Y/Z limits;
- motion before required homing;
- positive extrusion before a known hotend target reaches the minimum extrusion temperature;
- hotend or bed targets above policy maximums;
- feed rates above the policy limit;
- persistent or safety-bypass commands such as `M500`, `M502`, `M211 S0`, and firmware-specific unknown commands;
- malformed commands and empty/no-motion inputs as input findings.

## Success Criteria

- [ ] Real G-code is parsed and simulated, not hard-coded fixture output.
- [ ] Clean fixture exits 0; suspicious fixture exits 1 with line-specific findings.
- [ ] Invalid input/policy exits 2 with a useful stderr message.
- [ ] JSON, Markdown, and text reports are deterministic and include remediation.
- [ ] Tests, static compilation, packaging, clean-environment installation, and installed CLI smoke test pass through `python scripts/check.py`.
- [ ] README documents problem, audience, install, 60-second demo, input/output, limitations, and failure recovery.
- [ ] CI invokes the same acceptance gate.
- [ ] A public default branch, v0.1.0 tag, published release asset, anonymous remote verification, and Gmail notification are verified before claiming release complete.

## Open Questions

None blocking v0.1.0. Firmware-specific macros are intentionally warnings unless explicitly allowed by policy; physical safety remains the operator's responsibility.
