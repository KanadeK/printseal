import unittest

from printseal.parser import ParseError, parse_text, simulate


class ParserTests(unittest.TestCase):
    def test_comments_and_modal_motion_are_parsed(self) -> None:
        events = parse_text("; header\nG90\nG1 X10 Y5 F1200 ; move\nM83\nG1 E2\n")

        self.assertEqual([event.command for event in events], ["G90", "G1", "M83", "G1"])
        state = simulate(events)
        self.assertEqual((state.x, state.y, state.z, state.e), (10.0, 5.0, 0.0, 2.0))
        self.assertEqual(state.feed_mm_min, 1200.0)

    def test_relative_units_are_applied_to_state(self) -> None:
        events = parse_text("G21\nG91\nG1 X2 Y3 Z0.2\nG1 X-1\n")

        state = simulate(events)

        self.assertEqual((state.x, state.y, state.z), (1.0, 3.0, 0.2))

    def test_malformed_parameter_reports_source_line(self) -> None:
        with self.assertRaisesRegex(ParseError, r"line 2.*X"):
            parse_text("G90\nG1 Xoops\n")


if __name__ == "__main__":
    unittest.main()
