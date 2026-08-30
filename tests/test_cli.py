import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from printseal.cli import main

POLICY = {
    "name": "demo",
    "build_volume_mm": [220, 220, 250],
    "max_hotend_c": 260,
    "max_bed_c": 110,
    "max_feed_mm_min": 6000,
    "min_extrusion_temp_c": 180,
    "require_homing": True,
    "allowed_commands": ["G1", "G21", "G28", "G90", "M82", "M104"],
}


class CliTests(unittest.TestCase):
    def test_json_report_is_written_and_exit_is_zero_for_clean_input(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            gcode = root / "clean.gcode"
            policy = root / "policy.json"
            output = root / "report.json"
            gcode.write_text(
                "G21\nG90\nM82\nG28\nM104 S200\nG1 Z0.2 F1200\nG1 X5 Y5 E1\n", encoding="utf-8"
            )
            policy.write_text(json.dumps(POLICY), encoding="utf-8")

            code = main(
                [
                    "audit",
                    str(gcode),
                    "--policy",
                    str(policy),
                    "--format",
                    "json",
                    "--output",
                    str(output),
                ]
            )

            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["findings"], [])

    def test_bad_policy_is_an_actionable_input_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            gcode = root / "job.gcode"
            policy = root / "policy.json"
            gcode.write_text("G1 X1\n", encoding="utf-8")
            policy.write_text("{}", encoding="utf-8")
            errors = io.StringIO()

            with contextlib.redirect_stderr(errors):
                code = main(["audit", str(gcode), "--policy", str(policy)])

            self.assertEqual(code, 2)
            self.assertIn("build_volume_mm", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
