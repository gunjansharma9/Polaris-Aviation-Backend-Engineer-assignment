import json
import unittest
from pathlib import Path

from planner import InvalidPlan, build_plan, plan_day, timetables, validate_plan

EXAMPLE = Path(__file__).parent.parent / "Example input.json"


def leg(id_, origin, dest, depart, arrive):
    return {"id": id_, "origin": origin, "destination": dest,
            "depart": depart, "arrive": arrive}


class Replanning(unittest.TestCase):
    def test_updates_accumulate(self):
        data = {"legs": [leg("L1", "A", "B", 0, 20)], "proposals": {},
                "updates": [{"name": "u1", "leg": "L1", "depart": 5, "arrive": 25},
                            {"name": "u2", "leg": "L1", "depart": 5, "arrive": 30}]}
        snaps = timetables(data)
        self.assertEqual([name for name, _ in snaps], ["base", "u1", "u2"])
        self.assertEqual(snaps[0][1]["L1"]["arrive"], 20)
        self.assertEqual(snaps[2][1]["L1"]["depart"], 5)
        self.assertEqual(snaps[2][1]["L1"]["arrive"], 30)

    def test_base_plan_becomes_invalid_after_update(self):
        data = json.loads(EXAMPLE.read_text())
        proposals = data["proposals"]
        (_, base_legs), (_, delayed_legs) = timetables(data)
        base_plan = build_plan("base", base_legs, proposals)
        validate_plan(base_plan, "base", base_legs, proposals)

        stale = dict(base_plan, snapshot="delay-L3")
        with self.assertRaises(InvalidPlan) as ctx:
            validate_plan(stale, "delay-L3", delayed_legs, proposals)
        self.assertIn("P1", str(ctx.exception))
        self.assertIn("span is 95", str(ctx.exception))


class MyDecisionsExample(unittest.TestCase):
    """The changed-time example from DECISIONS.md (question b).

    Fill in your own legs, proposals and update, then remove the skip.
    """

    @unittest.skip("TODO: add the example from DECISIONS.md")
    def test_changed_time_switches_plan(self):
        data = {
            "legs": [],          # your legs
            "proposals": {},     # your duties
            "updates": [],       # the one time change
        }
        plans = plan_day(data)["plans"]
        self.assertEqual(sorted(plans[0]["selected"]), [])  # before
        self.assertEqual(sorted(plans[1]["selected"]), [])  # after


if __name__ == "__main__":
    unittest.main()
