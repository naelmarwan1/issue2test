"""Check the judge against human labels before trusting its scores.

    python -m evals.calibrate            # judge every labelled test, report agreement
    python -m evals.calibrate --runs 3   # also measure how often the judge changes its mind

Labels live in evals/calibration/labels.jsonl, one per line:
    {"case_id": "001-trim", "test_file": "good_001_trim.py", "label": "pass", "labeler": "you", "note": ""}
test_file is relative to evals/calibration/. Exit code 1 if agreement or kappa is below the thresholds.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import anthropic

from evals.data import SPEC, THRESHOLDS, load_cases
from evals.judge import judge

CAL_DIR = Path(__file__).resolve().parent / "calibration"


def cohens_kappa(a: list[bool], b: list[bool]) -> float:
    """Agreement between two raters beyond chance. 1 = perfect, 0 = chance level."""
    if len(a) != len(b) or not a:
        raise ValueError("need two equal-length, non-empty label lists")
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    expected = pa * pb + (1 - pa) * (1 - pb)
    if expected == 1:  # both raters gave one label to everything
        return 1.0 if observed == 1 else 0.0
    return (observed - expected) / (1 - expected)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--labels", type=Path, default=CAL_DIR / "labels.jsonl")
    parser.add_argument("--runs", type=int, default=1, help="judge each test this many times")
    args = parser.parse_args()

    rows = [json.loads(line) for line in args.labels.read_text().splitlines() if line.strip()]
    cases = {c.id: c for c in load_cases()}
    client = anthropic.Anthropic()

    human, model, flips, confusion = [], [], 0, Counter()
    for row in rows:
        case = cases[row["case_id"]]
        code = (args.labels.parent / row["test_file"]).read_text()
        verdicts = [judge(client, SPEC, case.title, case.body, case.must_cover, code) for _ in range(args.runs)]
        votes = [v.passes for v in verdicts]
        majority = sum(votes) * 2 > len(votes)
        flips += len(set(votes)) > 1
        truth = row["label"] == "pass"
        human.append(truth)
        model.append(majority)
        confusion[(truth, majority)] += 1
        mark = "  " if truth == majority else "XX"
        print(f"{mark} {row['test_file']:38} human={row['label']:4} judge={'pass' if majority else 'fail'}  {verdicts[0].reason}")

    agreement = sum(h == m for h, m in zip(human, model)) / len(human)
    kappa = cohens_kappa(human, model)
    print(f"\n{len(rows)} labelled tests  agreement={agreement:.0%}  kappa={kappa:.2f}")
    print(f"judge said pass on human-fail: {confusion[(False, True)]}   judge said fail on human-pass: {confusion[(True, False)]}")
    if args.runs > 1:
        print(f"tests where the judge's {args.runs} runs disagreed: {flips}")
    if {r.get('labeler') for r in rows} == {"seed"}:
        print("note: every label is a seed label. Add labels of your own from real agent output before trusting this.")

    ok = agreement >= THRESHOLDS["judge_min_agreement"] and kappa >= THRESHOLDS["judge_min_kappa"]
    print("judge calibration:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
