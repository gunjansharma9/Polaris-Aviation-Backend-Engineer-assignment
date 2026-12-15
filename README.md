# Plan a day with two crews

Python 3.8+ with no third-party packages (see `requirements.txt`).

All commands are run from this folder (`polaris-backend-assignment`).

## Run the planner on a JSON file

```
python planner.py "Example input.json"
```

It prints `{"plans": [...]}`: one entry for `base`, then one per update in input order.

## Run the tests

```
python -m unittest discover tests -v
```

## Layout

- `planner.py`
  - `duty_problems` / `is_legal`: duty rules (stations match, connections of at least 15 minutes, span of at most 90 minutes).
  - `choose_duties`: tries every option (no duty, one duty, two duties) and keeps the best.
  - `timetables`: applies the updates cumulatively.
  - `validation_errors` / `validate_plan`: the separately callable validator. `plan_day` runs it on every plan before returning.
- `tests/test_duty_validation.py`: exact 90-minute and 15-minute boundaries, station matching, and the validator's accept/reject cases.
- `tests/test_planner.py`: the worked example, a case where choosing the longest duty first loses coverage, and the tie-breaks.
- `tests/test_replanning.py`: updates adding up, a plan that becomes invalid after an update, and the example from DECISIONS.md.
- `DECISIONS.md`: written answers.
