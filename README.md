# PrintSeal

Offline, policy-aware safety audits for 3D-printer G-code.

PrintSeal reads a real `.gcode` file, simulates its modal motion and temperature state, and checks that execution against a machine policy you can review in version control. It never connects to a printer, uploads a file, starts a job, or edits the input.

## Why it exists

Slicer previews show geometry, but a downloaded or generated G-code file is still a low-level program for a physical machine. PrintSeal gives makers and CI pipelines a small, reviewable checkpoint for bounds, homing, extrusion temperature, feed rate, temperature limits, persistence commands, and unknown firmware commands.

It is deliberately not a slicer, visualizer, printer controller, or claim of physical safety. Firmware behavior, wiring, calibration, and the operator remain outside static analysis.

## 60-second demo

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/) or a normal Python virtual environment.

```powershell
uv venv
uv pip install .
uv run printseal audit examples/clean.gcode --policy examples/ender3.policy.json
uv run printseal audit examples/suspicious.gcode --policy examples/ender3.policy.json --format markdown
```

The clean file exits `0`. The intentionally unsafe file exits `1` and reports exact source lines such as `OUT_OF_BOUNDS`, `NOT_HOMED`, `COLD_EXTRUSION`, `HOTEND_LIMIT`, `BED_LIMIT`, `FEED_LIMIT`, `SAFETY_BYPASS`, `PERSISTENT_CONFIG`, and `UNKNOWN_COMMAND`.

## Installation

From a published wheel:

```powershell
python -m pip install printseal
printseal audit job.gcode --policy my-printer.json --format json --output report.json
```

From source:

```powershell
uv venv
uv pip install .
```

The runtime package uses only the Python standard library. `.[dev]` adds Ruff, mypy, and build tooling for contributors.

## Policy and output

The policy is explicit JSON. The example declares a 220×220×250 mm volume, thermal limits, a feed limit, a minimum extrusion target, homing requirement, and an allow-list of commands. Copy it and adjust values only for a machine you have verified.

```json
{
  "name": "my-printer",
  "build_volume_mm": [220, 220, 250],
  "max_hotend_c": 260,
  "max_bed_c": 110,
  "max_feed_mm_min": 6000,
  "min_extrusion_temp_c": 180,
  "require_homing": true,
  "allowed_commands": ["G0", "G1", "G21", "G28", "G90", "M82", "M104"]
}
```

Choose `text` for a terminal review, `json` for CI, or `markdown` for an issue/review attachment. Reports are deterministic and findings contain the line, rule code, explanation, and a repair action.

```powershell
printseal audit job.gcode --policy my-printer.json --format json --output report.json
```

Exit codes:

- `0`: no findings.
- `1`: the file parsed, but review findings exist.
- `2`: input, policy, parsing, or output error; fix the reported path/field and run again.

## Contributor verification

The single local release gate runs formatting, linting, type checking, unit/integration tests, bytecode compilation, wheel/sdist creation, isolated wheel installation, and installed-entry-point runs against both fixtures:

```powershell
uv pip install ".[dev]"
uv run python scripts/check.py
```

CI invokes the same `python scripts/check.py` command. To repair a failure, keep the first error, fix the indicated source or fixture, and rerun the gate; do not skip a test or lower a policy assertion. If a G-code finding is expected, review the source line and either remove the command or update the machine policy deliberately.

## Scope and limitations

- v0.1.0 supports common G0/G1/G2/G3 motion, G20/G21 units, G90/G91 coordinates, M82/M83 extrusion modes, G28, G92, common temperature commands, and explicit safety/persistence checks.
- Firmware macros and dialect-specific parameters are warnings unless allowed; this is not a complete firmware interpreter.
- Target temperatures are intent, not measured temperatures. Passing the report is not a substitute for a printer-specific dry run or human inspection.
- No automatic repair exists by design: the original G-code must remain unchanged.

## License

MIT. See [LICENSE](LICENSE).
