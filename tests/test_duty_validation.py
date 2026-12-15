import json
import unittest
from pathlib import Path

from planner import is_legal, timetables, validation_errors

EXAMPLE = Path(__file__).parent.parent / "Example input.json"


def leg(id_, origin, dest, depart, arrive):
    return {"id": id_, "origin": origin, "destination": dest,
            "depart": depart, "arrive": arrive}


def legs_by_id(*legs):
    return {l["id"]: l for l in legs}


class DutyRules(unittest.TestCase):
    def test_span_exact_boundary(self):
        # Exactly 90 minutes is legal; 91 is not.
        self.assertTrue(is_legal(["L1"], legs_by_id(leg("L1", "A", "B", 0, 90))))
        self.assertFalse(is_legal(["L1"], legs_by_id(leg("L1", "A", "B", 0, 91))))

    def test_span_boundary_across_legs_including_waits(self):
        base = [leg("L1", "A", "B", 0, 20), leg("L2", "B", "C", 35, 55)]
        ok = legs_by_id(*base, leg("L3", "C", "D", 70, 90))
        too_long = legs_by_id(*base, leg("L3", "C", "D", 70, 91))
        self.assertTrue(is_legal(["L1", "L2", "L3"], ok))
        self.assertFalse(is_legal(["L1", "L2", "L3"], too_long))

    def test_connection_exact_boundary(self):
        first = leg("L1", "A", "B", 0, 20)
        self.assertTrue(is_legal(
            ["L1", "L2"], legs_by_id(first, leg("L2", "B", "C", 35, 50))))
        self.assertFalse(is_legal(
            ["L1", "L2"], legs_by_id(first, leg("L2", "B", "C", 34, 50))))

    def test_stations_must_match(self):
        legs = legs_by_id(leg("L1", "A", "B", 0, 20), leg("L2", "C", "D", 40, 60))
        self.assertFalse(is_legal(["L1", "L2"], legs))


class Validator(unittest.TestCase):
    def setUp(self):
        data = json.loads(EXAMPLE.read_text())
        self.proposals = data["proposals"]
        (_, self.legs), _ = timetables(data)
        self.good = {"snapshot": "base", "selected": ["P1", "P4"],
                     "uncovered": [], "status": "COMPLETE"}

    def errors(self, **changes):
        return validation_errors(dict(self.good, **changes), "base",
                                 self.legs, self.proposals)

    def test_accepts_valid_plan(self):
        self.assertEqual(self.errors(), [])

    def test_accepts_legal_but_suboptimal_plan(self):
        self.assertEqual(self.errors(selected=["P2"],
                                     uncovered=["L3", "L4", "L5"],
                                     status="PARTIAL"), [])

    def test_rejects_wrong_snapshot(self):
        self.assertTrue(self.errors(snapshot="delay-L3"))

    def test_rejects_unknown_duty(self):
        self.assertTrue(self.errors(selected=["P1", "P9"]))

    def test_rejects_too_many_crews(self):
        self.assertTrue(self.errors(selected=["P2", "P4", "P3"]))

    def test_rejects_overlapping_duties(self):
        self.assertTrue(self.errors(selected=["P1", "P2"]))

    def test_rejects_duplicate_duty(self):
        self.assertTrue(self.errors(selected=["P4", "P4"]))

    def test_rejects_wrong_uncovered(self):
        self.assertTrue(self.errors(uncovered=["L3"]))
        self.assertTrue(self.errors(selected=["P2", "P4"],
                                    uncovered=["L3", "L3"], status="PARTIAL"))
        self.assertTrue(self.errors(selected=["P2", "P4"],
                                    uncovered=[], status="PARTIAL"))

    def test_rejects_wrong_status(self):
        self.assertTrue(self.errors(status="PARTIAL"))
        self.assertTrue(self.errors(selected=["P2", "P4"], uncovered=["L3"],
                                    status="COMPLETE"))


if __name__ == "__main__":
    unittest.main()
