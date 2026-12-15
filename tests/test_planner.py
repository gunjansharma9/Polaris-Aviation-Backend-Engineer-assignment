import json
import unittest
from pathlib import Path

from planner import build_plan, choose_duties, is_legal, plan_day

EXAMPLE = Path(__file__).parent.parent / "Example input.json"


def leg(id_, origin, dest, depart, arrive):
    return {"id": id_, "origin": origin, "destination": dest,
            "depart": depart, "arrive": arrive}


def legs_by_id(*legs):
    return {l["id"]: l for l in legs}


class WorkedExample(unittest.TestCase):
    def test_example_input_file(self):
        data = json.loads(EXAMPLE.read_text())
        plans = plan_day(data)["plans"]

        self.assertEqual(plans[0], {"snapshot": "base",
                                    "selected": ["P1", "P4"],
                                    "uncovered": [], "status": "COMPLETE"})
        delayed = plans[1]
        self.assertEqual(delayed["snapshot"], "delay-L3")
        # P2+P4 and P3+P4 tie; either is acceptable.
        self.assertIn(sorted(delayed["selected"]), (["P2", "P4"], ["P3", "P4"]))
        self.assertEqual(len(delayed["uncovered"]), 1)
        self.assertEqual(delayed["status"], "PARTIAL")


class Selection(unittest.TestCase):
    def test_longest_duty_first_loses_coverage(self):
        # Greedy would take the 3-leg D_LONG and then nothing else fits
        # (3 legs). D_A + D_B together cover all 4.
        legs = legs_by_id(
            leg("L1", "A", "B", 0, 20),
            leg("L2", "B", "C", 35, 55),
            leg("L3", "C", "D", 70, 90),
            leg("L4", "D", "E", 105, 120),
        )
        proposals = {"D_LONG": ["L2", "L3", "L4"],
                     "D_A": ["L1", "L2"], "D_B": ["L3", "L4"]}
        self.assertTrue(is_legal(proposals["D_LONG"], legs))
        self.assertEqual(sorted(choose_duties(legs, proposals)), ["D_A", "D_B"])

    def test_tie_on_coverage_prefers_fewer_crews(self):
        legs = legs_by_id(leg("L1", "A", "B", 0, 20), leg("L2", "B", "C", 40, 60))
        proposals = {"BOTH": ["L1", "L2"], "ONE": ["L1"], "TWO": ["L2"]}
        self.assertEqual(choose_duties(legs, proposals), ["BOTH"])

    def test_tie_on_crews_prefers_less_waiting(self):
        legs = legs_by_id(
            leg("L1", "A", "B", 0, 20), leg("L2", "B", "C", 35, 55),
            leg("L3", "B", "C", 60, 80),
        )
        proposals = {"LONG_WAIT": ["L1", "L3"], "SHORT_WAIT": ["L1", "L2"]}
        self.assertEqual(choose_duties(legs, proposals), ["SHORT_WAIT"])

    def test_never_more_than_two_crews(self):
        legs = legs_by_id(*(leg(f"L{i}", "A", "B", i * 10, i * 10 + 5)
                            for i in range(3)))
        proposals = {f"D{i}": [f"L{i}"] for i in range(3)}
        plan = build_plan("base", legs, proposals)
        self.assertEqual(len(plan["selected"]), 2)
        self.assertEqual(len(plan["uncovered"]), 1)
        self.assertEqual(plan["status"], "PARTIAL")

    def test_empty_input_is_complete(self):
        self.assertEqual(plan_day({"legs": [], "proposals": {}, "updates": []}),
                         {"plans": [{"snapshot": "base", "selected": [],
                                     "uncovered": [], "status": "COMPLETE"}]})

    def test_legs_without_proposals_are_uncovered(self):
        data = {"legs": [leg("L1", "A", "B", 0, 20)], "proposals": {},
                "updates": []}
        self.assertEqual(plan_day(data)["plans"][0]["uncovered"], ["L1"])


if __name__ == "__main__":
    unittest.main()
