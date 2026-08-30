import unittest

from printseal.audit import audit_text
from printseal.model import Policy

POLICY = Policy(
    name="demo-printer",
    build_volume_mm=(220.0, 220.0, 250.0),
    max_hotend_c=260.0,
    max_bed_c=110.0,
    max_feed_mm_min=6000.0,
    min_extrusion_temp_c=180.0,
    require_homing=True,
    allowed_commands=frozenset(
        {
            "G0",
            "G1",
            "G20",
            "G21",
            "G28",
            "G90",
            "G91",
            "M82",
            "M83",
            "M104",
            "M109",
            "M140",
            "M190",
        }
    ),
)


class AuditTests(unittest.TestCase):
    def test_clean_job_has_no_findings(self) -> None:
        report = audit_text(
            "G21\nG90\nM82\nG28\nM104 S200\nM140 S60\nG1 Z0.2 F1200\nG1 X10 Y10 E1 F1800\n",
            POLICY,
        )

        self.assertEqual(report.exit_code, 0)
        self.assertEqual(report.findings, ())
        self.assertEqual(report.summary["moves"], 2)
        self.assertEqual(report.summary["layers"], 1)

    def test_audit_reports_line_specific_safety_findings(self) -> None:
        report = audit_text(
            "G90\nG1 X240 Y2 F9000\nG1 E2\nM104 S300\nM140 S120\nM211 S0\nM500\nSET_VELOCITY_LIMIT VELOCITY=9000\n",
            POLICY,
        )

        self.assertEqual(report.exit_code, 1)
        codes = {finding.code for finding in report.findings}
        self.assertTrue(
            {
                "OUT_OF_BOUNDS",
                "NOT_HOMED",
                "COLD_EXTRUSION",
                "HOTEND_LIMIT",
                "BED_LIMIT",
                "FEED_LIMIT",
                "SAFETY_BYPASS",
                "PERSISTENT_CONFIG",
                "UNKNOWN_COMMAND",
            }.issubset(codes)
        )
        self.assertEqual(next(f for f in report.findings if f.code == "OUT_OF_BOUNDS").line, 2)
        self.assertTrue(all(f.fix for f in report.findings))

    def test_policy_rejects_invalid_limits(self) -> None:
        with self.assertRaisesRegex(ValueError, "build_volume_mm"):
            Policy.from_mapping({"build_volume_mm": [220, 220]})

    def test_feed_only_line_does_not_count_as_motion_before_homing(self) -> None:
        report = audit_text("G21\nG1 F6000\n", POLICY)

        self.assertNotIn("NOT_HOMED", {finding.code for finding in report.findings})


if __name__ == "__main__":
    unittest.main()
