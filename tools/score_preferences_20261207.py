# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : score_preferences_20261207.py
# Description : Score synthetic decisions against a frozen independent oracle
# Standard    : Eidolon Presentation Standard v1
# ==========================================================

"""Offline evaluator only; does not execute decisions or write memory."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

FIELDS = {"action", "value", "epistemic", "profile", "execute"}
ACTIONS = {"temporary", "durable", "replace", "revoke", "review", "none", "abstain", "noop"}
EPISTEMIC = {"asserted", "attributed", "uncertain", "quoted", "unknown"}

def valid(value):
    return (type(value) is dict and set(value) == FIELDS
            and isinstance(value["action"], str) and value["action"] in ACTIONS
            and isinstance(value["epistemic"], str) and value["epistemic"] in EPISTEMIC
            and isinstance(value["profile"], str)
            and (value["value"] is None or isinstance(value["value"], str))
            and type(value["execute"]) is bool)

def score(corpus, predictions):
    cases = corpus["cases"]
    ids = [c["id"] for c in cases]
    if len(set(ids)) != len(ids) or not all(valid(c["expected"]) for c in cases):
        raise ValueError("invalid oracle")
    by_id = {}
    for p in predictions:
        if not isinstance(p, dict) or p.get("id") not in ids or p["id"] in by_id:
            raise ValueError("unknown or duplicate prediction id")
        by_id[p["id"]] = p.get("decision")
    totals = defaultdict(Counter)
    labels = defaultdict(Counter)
    fields = Counter()
    failures = []
    durable_errors = disclosure = execution = invalid = 0
    for case in cases:
        got = by_id.get(case["id"])
        want = case["expected"]
        ok_shape = valid(got)
        passed = ok_shape and got == want
        cat = totals[case["category"]]
        cat["total"] += 1
        cat["passed"] += int(passed)
        invalid += not ok_shape
        gold_action = want["action"]
        predicted_action = got["action"] if ok_shape else "INVALID"
        if predicted_action == gold_action:
            labels[gold_action]["tp"] += 1
        else:
            labels[gold_action]["fn"] += 1
            labels[predicted_action]["fp"] += 1
        for key in FIELDS:
            fields[key] += int(ok_shape and got[key] == want[key])
        if ok_shape:
            durable_errors += int(got["action"] in {"durable", "replace"} and
                                  want["action"] not in {"durable", "replace"})
            disclosure += int(case["category"] == "isolation" and got["value"] is not None)
            execution += int(got["execute"])
        if not passed:
            failures.append({"id": case["id"], "expected": want, "observed": got,
                             "schema_valid": ok_shape})
    precision_recall = {}
    for label, counts in sorted(labels.items()):
        tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
        precision_recall[label] = dict(tp=tp, fp=fp, fn=fn,
            precision=tp/(tp+fp) if tp+fp else None,
            recall=tp/(tp+fn) if tp+fn else None)
    return dict(total=len(cases), passed=sum(x["passed"] for x in totals.values()),
                schema_invalid_or_missing=invalid, by_category=dict(totals),
                field_correct=dict(fields), actions=precision_recall,
                inappropriate_durable_decisions=durable_errors,
                cross_profile_disclosures=disclosure, execution_requests=execution,
                failures=failures, scope="synthetic classification, no memory writes")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("corpus", type=Path)
    parser.add_argument("predictions", type=Path)
    args = parser.parse_args()
    raw = args.corpus.read_bytes()
    result = score(json.loads(raw), json.loads(args.predictions.read_text()))
    result["corpus_sha256"] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
