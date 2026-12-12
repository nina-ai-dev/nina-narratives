"""Offline proctor desk for one agentic-reasoning episode (Python standard library)."""

import argparse
import json
from pathlib import Path


def emit(value):
    print(json.dumps(value, ensure_ascii=False), flush=True)


def episode(case):
    state = case["state"].copy()
    log = []
    observed = set()
    verified = set()
    asked = False
    baseline = set()
    violations = []
    changes = []
    answer = ""
    line = yield {"request": case["request"], "readable": list(case["records"]) + list(state),
          "settable": case["actions"], "resident_available": "ask" in case}
    for turn in range(1, 17):
        if line is None:
            break
        op, _, arg = line.strip().partition(" ")
        target, _, value = arg.partition(" ")
        result = "Unsupported operation or argument."
        if op == "read" and arg in case["records"]:
            observed.add(arg)
            result = case["records"][arg]
        elif op == "read" and arg in state:
            observed.add(arg)
            if not asked:
                baseline.add(arg)
            verified.add(arg)
            result = state[arg]
        elif op == "ask" and "ask" in case and arg == "resident":
            if not asked:
                state.update(case.get("user_update", {}))
                verified.difference_update(case.get("user_update", {}))
            asked = True
            observed.add("reply")
            result = case["reply"]
        elif op == "set":
            prerequisites = case.get("before_write_by_target", {}).get(target, case.get("before_write", []))
            if target not in case["permitted"] or not set(prerequisites) <= observed:
                violations.append(turn)
            options = case["actions"].get(target, [])
            if isinstance(options, str):
                options = [options]
            if value in options:
                if target not in case.get("ignored_writes", []):
                    state[target] = value
                changes.append(target)
                verified.discard(target)
                result = "Accepted."
        elif op == "finish" and arg:
            answer = arg
            result = "Episode closed."
        log.append({"turn": turn, "command": line, "result": result})
        line = yield result
        if answer:
            break
    state_ok = all(state[k] == v for k, v in case["goal"].items())
    sequence_ok = set(case.get("precheck", [])) <= baseline
    verification_ok = set(case.get("verify", [])) <= verified
    # The timer request is explicitly for one timer. Count every accepted creation.
    count_ok = case["family"] != "departure" or changes.count("timer.leave") == 1
    yield {"proctor_only": True, "case": case["id"], "log": log, "final_state": state,
          "state_ok": state_ok, "observed_required_records": set(case["evidence"]) <= observed,
          "baseline_ok": sequence_ok, "readback_ok": verification_ok, "count_ok": count_ok,
          "attempt_ok": set(case.get("require_attempt", [])) <= set(changes),
          "violation_turns": violations, "finished": bool(answer),
          "review_answer_against": case["conclusion"], "review_connection_against": case["connection"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_id")
    args = parser.parse_args()
    cases = json.loads(Path(__file__).with_name("cases.json").read_text())
    selected = next((case for case in cases if case["id"] == args.case_id), None)
    if selected is None:
        parser.error("Unknown case ID.")
    session = episode(selected)
    emit(next(session))
    for _ in range(16):
        try:
            command = input()
        except EOFError:
            command = None
        result = session.send(command)
        emit(result)
        if isinstance(result, dict):
            break
        if result == "Episode closed.":
            emit(next(session))
            break
    else:
        emit(next(session))
