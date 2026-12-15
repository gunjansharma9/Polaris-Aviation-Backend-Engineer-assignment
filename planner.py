"""Plan a day with two crews.

How to run:
    python planner.py "Example input.json"
"""

import json
import sys

MAX_CREWS = 2
MIN_CONNECTION = 15   # minimum minutes between one arrival and the next departure
MAX_SPAN = 90         # maximum minutes from first departure to last arrival


class InvalidPlan(Exception):
    pass


# ---------------------------------------------------------------------------
# Step 1: rules for a single duty
# ---------------------------------------------------------------------------

def duty_problems(leg_ids, legs):
    """Return a list of everything wrong with a duty.

    leg_ids is the duty, e.g. ["L1", "L2"].
    legs is a dict from leg ID to the leg, e.g. legs["L1"]["arrive"].
    An empty list means the duty is legal.
    """
    problems = []

    # Check every pair of legs that follow each other.
    for i in range(len(leg_ids) - 1):
        this_leg = legs[leg_ids[i]]
        next_leg = legs[leg_ids[i + 1]]

        if this_leg["destination"] != next_leg["origin"]:
            problems.append(leg_ids[i] + " and " + leg_ids[i + 1]
                            + " do not meet at the same station")

        gap = next_leg["depart"] - this_leg["arrive"]
        if gap < MIN_CONNECTION:
            problems.append(leg_ids[i] + " to " + leg_ids[i + 1]
                            + " connection is only " + str(gap) + " min")

    # Check the whole duty, from first departure to last arrival.
    first_leg = legs[leg_ids[0]]
    last_leg = legs[leg_ids[-1]]
    span = last_leg["arrive"] - first_leg["depart"]
    if span > MAX_SPAN:
        problems.append("span is " + str(span) + " min")

    return problems


def is_legal(leg_ids, legs):
    return len(duty_problems(leg_ids, legs)) == 0


def waiting_time(leg_ids, legs):
    """Total minutes the crew waits on the ground between legs."""
    total = 0
    for i in range(len(leg_ids) - 1):
        total += legs[leg_ids[i + 1]]["depart"] - legs[leg_ids[i]]["arrive"]
    return total


# ---------------------------------------------------------------------------
# Step 2: choose the best plan
# ---------------------------------------------------------------------------

def score(duty_ids, legs, proposals):
    """Score a set of duties. A smaller score is better.

    We compare (legs covered, crews used, waiting time) in that order.
    Legs covered is negative so that "more legs" counts as smaller.
    """
    legs_covered = 0
    total_wait = 0
    for duty in duty_ids:
        legs_covered += len(proposals[duty])
        total_wait += waiting_time(proposals[duty], legs)
    return (-legs_covered, len(duty_ids), total_wait)


def share_a_leg(duty_a, duty_b, proposals):
    for leg_id in proposals[duty_a]:
        if leg_id in proposals[duty_b]:
            return True
    return False


def choose_duties(legs, proposals):
    """Pick the best duties for two crews.

    There are at most 12 duties and 2 crews, so we simply try every option:
    no duty, each duty alone, and each pair of duties. Trying everything
    means we can never miss the best answer.
    """
    # Only legal duties can be used. Sorting keeps the result the same
    # every time; when two options tie, the first one found wins.
    legal = []
    for duty in sorted(proposals):
        if is_legal(proposals[duty], legs):
            legal.append(duty)

    # Build the list of every option.
    options = [[]]
    for duty in legal:
        options.append([duty])
    for i in range(len(legal)):
        for j in range(i + 1, len(legal)):
            if not share_a_leg(legal[i], legal[j], proposals):
                options.append([legal[i], legal[j]])

    # Keep the option with the best score.
    best = options[0]
    for option in options:
        if score(option, legs, proposals) < score(best, legs, proposals):
            best = option
    return best


def build_plan(snapshot, legs, proposals):
    selected = choose_duties(legs, proposals)

    covered = []
    for duty in selected:
        covered += proposals[duty]

    uncovered = []
    for leg_id in legs:
        if leg_id not in covered:
            uncovered.append(leg_id)

    if len(uncovered) == 0:
        status = "COMPLETE"
    else:
        status = "PARTIAL"

    return {"snapshot": snapshot, "selected": selected,
            "uncovered": uncovered, "status": status}


# ---------------------------------------------------------------------------
# Step 3: the validator (checks a plan, does not check it is the best one)
# ---------------------------------------------------------------------------

def validation_errors(plan, snapshot, legs, proposals):
    """Return a list of errors in the plan. An empty list means it is valid."""
    errors = []

    # Snapshot label
    if plan.get("snapshot") != snapshot:
        errors.append("wrong snapshot: " + str(plan.get("snapshot")))

    # Selected duties
    selected = plan.get("selected")
    if not isinstance(selected, list):
        errors.append("selected must be a list")
        return errors
    if len(selected) > MAX_CREWS:
        errors.append("more duties than crews")
    if len(selected) != len(set(selected)):
        errors.append("the same duty is selected twice")

    covered = []
    for duty in selected:
        if duty not in proposals:
            errors.append("unknown duty " + str(duty))
            continue
        for problem in duty_problems(proposals[duty], legs):
            errors.append("duty " + duty + " is illegal: " + problem)
        for leg_id in proposals[duty]:
            if leg_id in covered:
                errors.append("leg " + leg_id + " is in more than one duty")
            covered.append(leg_id)

    # Uncovered legs: every leg not flown, each listed exactly once
    should_be_uncovered = []
    for leg_id in legs:
        if leg_id not in covered:
            should_be_uncovered.append(leg_id)

    uncovered = plan.get("uncovered")
    if not isinstance(uncovered, list):
        errors.append("uncovered must be a list")
    elif len(uncovered) != len(set(uncovered)):
        errors.append("a leg is listed twice in uncovered")
    elif sorted(uncovered) != sorted(should_be_uncovered):
        errors.append("uncovered should be " + str(should_be_uncovered))

    # Status
    if len(should_be_uncovered) == 0:
        right_status = "COMPLETE"
    else:
        right_status = "PARTIAL"
    if plan.get("status") != right_status:
        errors.append("status should be " + right_status)

    return errors


def validate_plan(plan, snapshot, legs, proposals):
    """Raise InvalidPlan if anything is wrong with the plan."""
    errors = validation_errors(plan, snapshot, legs, proposals)
    if errors:
        raise InvalidPlan(str(plan.get("snapshot")) + ": " + "; ".join(errors))


# ---------------------------------------------------------------------------
# Step 4: apply the updates one by one and plan each timetable
# ---------------------------------------------------------------------------

def copy_legs(legs):
    copy = {}
    for leg_id in legs:
        copy[leg_id] = dict(legs[leg_id])
    return copy


def timetables(data):
    """Return a list of (snapshot name, legs): base first, then each update.

    Updates add up: the second update is applied on top of the first.
    """
    legs = {}
    for leg in data.get("legs", []):
        legs[leg["id"]] = dict(leg)

    result = [("base", copy_legs(legs))]
    for update in data.get("updates", []):
        legs[update["leg"]]["depart"] = update["depart"]
        legs[update["leg"]]["arrive"] = update["arrive"]
        result.append((update["name"], copy_legs(legs)))
    return result


def plan_day(data):
    proposals = data.get("proposals", {})
    plans = []
    for snapshot, legs in timetables(data):
        plan = build_plan(snapshot, legs, proposals)
        validate_plan(plan, snapshot, legs, proposals)
        plans.append(plan)
    return {"plans": plans}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print('Usage: python planner.py "Example input.json"')
        sys.exit(2)
    with open(sys.argv[1], encoding="utf-8") as f:
        data = json.load(f)
    print(json.dumps(plan_day(data), indent=2))
