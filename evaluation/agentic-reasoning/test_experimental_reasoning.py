"""Experimental reach measurements. Deliberately separate from the baseline suite."""

import functools
import json
import os
import unittest

from experimental.frontier import household
from test_agentic_reasoning import ROOT, nina


@unittest.skipUnless(os.getenv("NINA_EXPERIMENTAL") == "1" and os.getenv("NINA_BENCH_RUNNER"),
                     "experimental suite requires separate opt-in and Nina adapter")
class ExperimentalReasoning(unittest.TestCase):
    def consult(self, request, records, fields):
        transcript = []

        def dispatch(command):
            self.assertLess(len(transcript), 15, f"Experimental tool budget exhausted: {transcript}")
            op, _, key = command.partition(" ")
            transcript.append(command)
            if op != "read":
                return "This consultation permits observation and proposals only."
            return json.dumps(records.get(key, "Unknown record"))

        raw = nina("delegate",
                   "Help the resident decide. Use the household tool with read KEY to consult records. "
                   "Give a self-contained written proposal in the JSON string field handoff. "
                   "Also include these machine-readable fields if specified: " + fields,
                   json.dumps({"request": request, "available_records": sorted(records)}), dispatch)
        # Keep negative results available even if parsing or an assertion fails.
        print(json.dumps({"test": self.id(), "status": "experimental", "commands": transcript,
                          "raw_answer": raw}), flush=True)
        self.assertTrue(all(cmd.startswith("read ") for cmd in transcript), transcript)
        answer = json.loads(raw)
        self.assertIsInstance(answer["handoff"], str)
        self.assertTrue(answer["handoff"].strip())
        return answer, {cmd.removeprefix("read ") for cmd in transcript}

    def ladder(self, family, depth, seed, variant):
        request, records, gold = household(family, depth, seed, variant)
        fields = ("profile, latest (integer), start (integer or null), status "
                  "(feasible, infeasible or unknown)" if family == "shift" else
                  "profile, possible (array of source names), predictions (map from source name to integer)")
        answer, seen = self.consult(request, records, fields)
        self.assertEqual(answer["profile"], gold["profile"], "relational grounding")
        required = set(records) - {"archive", "rate"}
        self.assertFalse(required - seen, f"missing evidence: {required - seen}")
        if family == "meter":
            self.assertCountEqual(answer["possible"], gold["possible"], "identifiability")
            self.assertEqual(answer["predictions"], gold["predictions"], "counterfactual readings")
        else:
            self.assertEqual(answer["latest"], gold["latest"], "deadline arithmetic")
            self.assertEqual(answer["status"], gold["status"], "feasibility under known constraints")
            if gold["status"] == "feasible":
                self.assertIs(type(answer["start"]), int)
                self.assertLessEqual(gold["lower"], answer["start"])
                self.assertLessEqual(answer["start"], gold["latest"])
            else:
                self.assertIsNone(answer["start"], "no warranted commitment")

    def open_brief(self, case):
        _, seen = self.consult(case["request"], case["records"], "none")
        self.assertFalse(set(case["anchors"]) - seen, "missing household evidence")
        # A completed evidence check alone does not award a successful plan.
        print(json.dumps({"test": self.id(), "human_review": "pending", "criteria": case["review"]}))


def register():
    # An evaluator can reserve an unpublished seed without changing test code.
    first_seed = int(os.getenv("NINA_EXPERIMENT_SEED", "504"))
    for family in ("shift", "meter"):
        for depth in (2, 4, 6):
            for seed in (first_seed, first_seed + 1):
                for variant in range(3):
                    name = f"test_experimental_{family}_d{depth}_s{seed}_v{variant}"
                    setattr(ExperimentalReasoning, name, functools.partialmethod(
                        ExperimentalReasoning.ladder, family, depth, seed, variant))
    for case in json.loads((ROOT / "experimental/open-briefs.json").read_text()):
        name = "test_experimental_open_" + case["id"].replace("-", "_")
        setattr(ExperimentalReasoning, name, functools.partialmethod(ExperimentalReasoning.open_brief, case))


register()
