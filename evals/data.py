"""Load the golden set, thresholds and spec."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "evals" / "golden"
SPEC = (ROOT / "docs" / "app-spec.md").read_text()
THRESHOLDS = json.loads((ROOT / "evals" / "thresholds.json").read_text())


@dataclass
class Case:
    id: str
    bug: str
    must_cover: list[str]
    title: str
    body: str
    notes: str = ""
    issue_path: Path = field(default=Path())


def load_cases(only: list[str] | None = None) -> list[Case]:
    cases = []
    for raw in json.loads((GOLDEN / "cases.json").read_text()):
        if only and raw["id"] not in only:
            continue
        path = GOLDEN / "issues" / f"{raw['id']}.md"
        first, _, rest = path.read_text().partition("\n")
        cases.append(Case(
            id=raw["id"], bug=raw["bug"], must_cover=raw["must_cover"], notes=raw.get("notes", ""),
            title=first.lstrip("# ").strip(), body=rest.strip(), issue_path=path,
        ))
    if only and len(cases) != len(set(only)):
        missing = set(only) - {c.id for c in cases}
        raise SystemExit(f"unknown case ids: {sorted(missing)}")
    return cases
