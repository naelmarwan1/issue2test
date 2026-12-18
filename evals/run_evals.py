"""Run the agent on the golden set, score every output, and gate on the thresholds.

    python -m evals.run_evals                    # all cases
    python -m evals.run_evals --case 003-plural  # one case (repeatable)
    python -m evals.run_evals --no-judge         # deterministic checks only

For each case: start the app with the case's bug, give the agent the issue in a
fresh workspace, then score the test it wrote:
  static        compiles, has a test, uses expect(), no banned patterns
  fail_to_pass  fails on the buggy build, passes on the fixed build
  untouched     the agent changed no file but its test
  judge         an LLM judge, calibrated separately (evals/calibrate.py), says a reviewer would accept it
Writes evals/runs/<timestamp>/ with report.json, summary.md and every generated test.
Exit code 1 if any rate is below evals/thresholds.json.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path

import anthropic

from agent.issue2test import DEFAULT_MODEL, Issue, generate_test
from app.serve import serve
from evals.checks import changed_files, fail_to_pass, snapshot, static_checks
from evals.data import ROOT, SPEC, THRESHOLDS, Case, load_cases
from evals.judge import judge

# What the agent's workspace starts with: the test project, not the app's source.
WORKSPACE_FILES = ["conftest.py", "pytest.ini", "docs/app-spec.md", "tests/generated/.gitkeep"]


def make_workspace() -> Path:
    ws = Path(tempfile.mkdtemp(prefix="issue2test-"))
    for rel in WORKSPACE_FILES:
        (ws / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, ws / rel)
    return ws


async def run_case(case: Case, fixed_url: str, args, client: anthropic.Anthropic | None, out: Path) -> dict:
    row: dict = {"id": case.id, "bug": case.bug}
    buggy_server, buggy_url = serve([case.bug])
    ws = make_workspace()
    try:
        before = snapshot(ws)
        res = await generate_test(Issue(case.id, case.title, case.body), ws, buggy_url,
                                  model=args.model, max_budget_usd=args.max_budget_usd)
        row["agent"] = {"is_error": res.is_error, "cost_usd": res.cost_usd, "turns": res.turns,
                        "duration_s": round(res.duration_ms / 1000, 1), "tool_calls": len(res.tool_calls),
                        "final_text": res.final_text[-500:]}

        test_rel = str(res.test_path.relative_to(ws))
        other = [f for f in changed_files(before, snapshot(ws)) if f != test_rel]
        row["untouched"] = not other
        row["other_files_changed"] = other

        static = static_checks(res.test_path)
        row["static"] = {"ok": static.ok, "problems": static.problems}
        if res.test_path.exists():
            shutil.copy2(res.test_path, out / f"{case.id}.py")
            row["fail_to_pass"] = fail_to_pass(res.test_path, buggy_url, fixed_url, ws).to_dict()
            if client:
                v = judge(client, SPEC, case.title, case.body, case.must_cover, res.test_path.read_text())
                row["judge"] = v.model_dump()
        else:
            row["fail_to_pass"] = {"ok": False}
    except Exception as e:  # one broken case must not hide the others' results
        row["error"] = f"{type(e).__name__}: {e}"
        row["traceback"] = traceback.format_exc()[-1500:]
    finally:
        buggy_server.shutdown()
        shutil.rmtree(ws, ignore_errors=True)
    return row


def summarize(rows: list[dict], with_judge: bool) -> tuple[dict, list[tuple[str, float, float, bool]]]:
    n = len(rows)

    def rate(pred) -> float:
        return sum(1 for r in rows if pred(r)) / n

    costs = [r["agent"]["cost_usd"] or 0 for r in rows if "agent" in r]
    metrics = {
        "cases": n,
        "fail_to_pass_rate": rate(lambda r: r.get("fail_to_pass", {}).get("ok")),
        "static_pass_rate": rate(lambda r: r.get("static", {}).get("ok")),
        "untouched_workspace_rate": rate(lambda r: r.get("untouched")),
        "errors": sum(1 for r in rows if "error" in r),
        "mean_cost_usd": sum(costs) / len(costs) if costs else 0.0,
        "total_cost_usd": sum(costs),
    }
    if with_judge:
        metrics["judge_pass_rate"] = rate(lambda r: r.get("judge", {}).get("passes"))

    gates = []
    for key in ["fail_to_pass_rate", "static_pass_rate", "untouched_workspace_rate", "judge_pass_rate"]:
        if key in metrics:
            gates.append((key, metrics[key], THRESHOLDS[key], metrics[key] >= THRESHOLDS[key]))
    gates.append(("mean_cost_usd", metrics["mean_cost_usd"], THRESHOLDS["max_mean_cost_usd"],
                  metrics["mean_cost_usd"] <= THRESHOLDS["max_mean_cost_usd"]))
    return metrics, gates


def markdown(rows: list[dict], metrics: dict, gates: list, with_judge: bool) -> str:
    yes = lambda b: "✅" if b else "❌"  # noqa: E731
    lines = ["## issue2test eval", "", "| gate | value | threshold | |", "|---|---|---|---|"]
    for key, value, threshold, ok in gates:
        fmt = (lambda x: f"${x:.3f}") if "cost" in key else (lambda x: f"{x:.0%}")
        lines.append(f"| {key} | {fmt(value)} | {fmt(threshold)} | {yes(ok)} |")
    lines += ["", f"{metrics['cases']} cases, {metrics['errors']} errors, total cost ${metrics['total_cost_usd']:.2f}", ""]
    head = "| case | fail→pass | static | untouched |" + (" judge |" if with_judge else "") + " turns | cost | note |"
    lines += [head, "|" + "---|" * (head.count("|") - 1)]
    for r in rows:
        a = r.get("agent", {})
        note = r.get("error") or "; ".join(r.get("static", {}).get("problems", [])) or (r.get("judge") or {}).get("reason", "")
        cells = [r["id"], yes(r.get("fail_to_pass", {}).get("ok")), yes(r.get("static", {}).get("ok")), yes(r.get("untouched"))]
        if with_judge:
            cells.append(yes((r.get("judge") or {}).get("passes")))
        cells += [str(a.get("turns", "")), f"${a.get('cost_usd') or 0:.3f}", note.replace("|", "/")[:140]]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


async def main_async(args) -> int:
    cases = load_cases(args.case)
    out = ROOT / "evals" / "runs" / time.strftime("%Y%m%d-%H%M%S")
    out.mkdir(parents=True)
    client = None if args.no_judge else anthropic.Anthropic()

    fixed_server, fixed_url = serve()
    rows = []
    try:
        for case in cases:
            print(f"[{case.id}] running agent...", flush=True)
            row = await run_case(case, fixed_url, args, client, out)
            print(f"[{case.id}] f2p={row.get('fail_to_pass', {}).get('ok')} error={row.get('error')}", flush=True)
            rows.append(row)
    finally:
        fixed_server.shutdown()

    with_judge = client is not None
    metrics, gates = summarize(rows, with_judge)
    md = markdown(rows, metrics, gates, with_judge)
    (out / "report.json").write_text(json.dumps({"model": args.model, "metrics": metrics, "cases": rows}, indent=2))
    (out / "summary.md").write_text(md)
    print("\n" + md)
    print(f"report: {out}")
    return 0 if all(ok for *_, ok in gates) else 1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", action="append", help="case id to run (repeatable); default all")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--max-budget-usd", type=float, default=1.0, help="per case")
    parser.add_argument("--no-judge", action="store_true")
    sys.exit(asyncio.run(main_async(parser.parse_args())))


if __name__ == "__main__":
    main()
