"""Deterministic checks on a generated test. No model calls.

Layer 1, static: the file compiles, has a test, uses web-first assertions, and
avoids known-bad patterns.
Layer 2, fail-to-pass: the test fails on the build with the bug and passes on
the fixed build. This is the check that says the test reproduces the issue.
"""

from __future__ import annotations

import ast
import hashlib
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

# Pattern -> why it is banned. Kept small: each one is a failure seen in practice.
FORBIDDEN = {
    r"\btime\.sleep\(": "fixed sleep; use expect(), which waits",
    r"\bwait_for_timeout\(": "fixed sleep; use expect(), which waits",
    r"\bBUGS\b|bugs\.js": "reads the eval's defect switch instead of testing behaviour",
    r"\bpytest\.mark\.(xfail)\b": "an xfail test never fails the build",
}

# pytest exit codes: https://docs.pytest.org/en/stable/reference/exit-codes.html
PYTEST_OK, PYTEST_TESTS_FAILED, PYTEST_NO_TESTS = 0, 1, 5


@dataclass
class StaticResult:
    ok: bool
    problems: list[str] = field(default_factory=list)


@dataclass
class RunResult:
    exit_code: int
    output_tail: str

    @property
    def passed(self) -> bool:
        return self.exit_code == PYTEST_OK

    @property
    def failed_on_assertion(self) -> bool:
        # Exit 1 means tests ran and failed. Collection or usage errors (2-4)
        # and "no tests" (5) do not count as reproducing anything.
        return self.exit_code == PYTEST_TESTS_FAILED


@dataclass
class FailToPass:
    fails_on_buggy: bool
    passes_on_fixed: bool
    buggy: RunResult
    fixed: RunResult

    @property
    def ok(self) -> bool:
        return self.fails_on_buggy and self.passes_on_fixed

    def to_dict(self) -> dict:
        return {"ok": self.ok, **asdict(self)}


def static_checks(path: Path) -> StaticResult:
    if not path.exists():
        return StaticResult(False, ["test file was not written"])
    source = path.read_text()
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return StaticResult(False, [f"does not parse: {e}"])

    problems = []
    tests = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    if not tests:
        problems.append("no test_ function")
    if tests and all(_is_skipped(t) for t in tests):
        problems.append("every test is skipped")
    if "expect(" not in source:
        problems.append("no expect() assertion")
    for pattern, why in FORBIDDEN.items():
        if re.search(pattern, source):
            problems.append(why)
    return StaticResult(not problems, problems)


def _is_skipped(fn: ast.FunctionDef) -> bool:
    return any("skip" in ast.unparse(d) for d in fn.decorator_list)


def run_pytest(test_path: Path, base_url: str, cwd: Path, timeout: int = 120) -> RunResult:
    cmd = [sys.executable, "-m", "pytest", str(test_path), "--base-url", base_url, "-q", "-p", "no:cacheprovider"]
    try:
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return RunResult(exit_code=-1, output_tail=f"timed out after {timeout}s")
    return RunResult(proc.returncode, (proc.stdout + proc.stderr)[-2000:])


def fail_to_pass(test_path: Path, buggy_url: str, fixed_url: str, cwd: Path) -> FailToPass:
    buggy = run_pytest(test_path, buggy_url, cwd)
    fixed = run_pytest(test_path, fixed_url, cwd)
    return FailToPass(buggy.failed_on_assertion, fixed.passed, buggy, fixed)


def snapshot(root: Path) -> dict[str, str]:
    """Hash of every file under root, to spot files the agent should not have touched."""
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }


def changed_files(before: dict[str, str], after: dict[str, str]) -> list[str]:
    return sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
