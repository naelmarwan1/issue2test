"""Offline tests for the eval harness itself: no model calls.

The calibration tests double as fixtures: every test labelled `pass` must be a
true fail-to-pass, so if a checker regresses, this file fails first.
"""

import json
from pathlib import Path

import pytest

from app.serve import serve
from evals.calibrate import cohens_kappa
from evals.checks import changed_files, fail_to_pass, static_checks
from evals.data import ROOT, load_cases
from evals.run_evals import markdown, summarize

CAL = ROOT / "evals" / "calibration"
LABELS = [json.loads(line) for line in (CAL / "labels.jsonl").read_text().splitlines() if line.strip()]
GOOD = [r for r in LABELS if r["label"] == "pass"]
BUG_FOR = {c.id: c.bug for c in load_cases()}


@pytest.fixture(scope="module")
def fixed_url():
    server, url = serve()
    yield url
    server.shutdown()


@pytest.mark.parametrize("row", GOOD, ids=[r["test_file"] for r in GOOD])
def test_good_seed_tests_are_fail_to_pass(row, fixed_url):
    server, buggy_url = serve([BUG_FOR[row["case_id"]]])
    try:
        result = fail_to_pass(CAL / row["test_file"], buggy_url, fixed_url, ROOT)
    finally:
        server.shutdown()
    assert result.ok, result.fixed.output_tail + result.buggy.output_tail


@pytest.mark.parametrize("case", load_cases(), ids=lambda c: c.id)
def test_every_golden_case_has_a_fail_to_pass_reference(case, fixed_url):
    """Proves each case's bug is real and that a correct test can catch it."""
    server, buggy_url = serve([case.bug])
    try:
        result = fail_to_pass(ROOT / "evals" / "golden" / "reference" / f"{case.id}.py", buggy_url, fixed_url, ROOT)
    finally:
        server.shutdown()
    assert result.ok, result.fixed.output_tail + result.buggy.output_tail


def test_vacuous_test_is_not_fail_to_pass(fixed_url):
    server, buggy_url = serve(["no-trim"])
    try:
        result = fail_to_pass(CAL / "bad_001_trim_vacuous.py", buggy_url, fixed_url, ROOT)
    finally:
        server.shutdown()
    assert result.passes_on_fixed and not result.fails_on_buggy


def test_static_flags_sleeps():
    result = static_checks(CAL / "bad_007_sleep.py")
    assert not result.ok
    assert any("sleep" in p for p in result.problems)


def test_static_flags_missing_file_and_bug_switch(tmp_path):
    assert static_checks(tmp_path / "nope.py").problems == ["test file was not written"]
    cheat = tmp_path / "test_cheat.py"
    cheat.write_text("from playwright.sync_api import expect\n\ndef test_x(page):\n    page.evaluate('window.BUGS')\n    expect(page).to_have_title('Todos')\n")
    assert any("defect switch" in p for p in static_checks(cheat).problems)


def test_static_flags_all_skipped(tmp_path):
    f = tmp_path / "test_skip.py"
    f.write_text("import pytest\nfrom playwright.sync_api import expect\n\n@pytest.mark.skip(reason='x')\ndef test_x(page):\n    expect(page).to_have_title('Todos')\n")
    assert "every test is skipped" in static_checks(f).problems


def test_collection_error_does_not_count_as_reproducing(tmp_path, fixed_url):
    f = tmp_path / "test_broken.py"
    f.write_text("import does_not_exist\n\ndef test_x():\n    pass\n")
    result = fail_to_pass(f, fixed_url, fixed_url, ROOT)
    assert not result.fails_on_buggy and not result.ok


def test_changed_files():
    assert changed_files({"a": "1", "b": "2"}, {"a": "1", "b": "3", "c": "4"}) == ["b", "c"]
    assert changed_files({"a": "1"}, {}) == ["a"]


def test_cohens_kappa():
    assert cohens_kappa([True, False, True, False], [True, False, True, False]) == 1.0
    assert cohens_kappa([True, True, False, False], [True, False, True, False]) == 0.0
    assert cohens_kappa([True, True, True], [True, True, True]) == 1.0
    assert round(cohens_kappa([True, True, True, False], [True, True, False, False]), 2) == 0.5


def test_unknown_bug_rejected():
    with pytest.raises(ValueError):
        serve(["not-a-bug"])


def test_summary_and_gate():
    rows = [
        {"id": "a", "agent": {"cost_usd": 0.2, "turns": 5}, "static": {"ok": True, "problems": []},
         "fail_to_pass": {"ok": True}, "untouched": True, "judge": {"passes": True, "reason": "ok"}},
        {"id": "b", "error": "boom"},
    ]
    metrics, gates = summarize(rows, with_judge=True)
    assert metrics["fail_to_pass_rate"] == 0.5 and metrics["errors"] == 1
    assert not all(ok for *_, ok in gates)
    md = markdown(rows, metrics, gates, with_judge=True)
    assert "| a | ✅" in md and "boom" in md
