"""LLM judge: does a generated test reproduce the issue, the way a reviewer would accept?

It grades what the deterministic checks cannot see: whether the assertion
targets the reported behaviour rather than something nearby, and whether a
reviewer would merge the test. Trust it only as far as calibrate.py shows it
agrees with human labels.
"""

from __future__ import annotations

import anthropic
from pydantic import BaseModel, Field

JUDGE_MODEL = "claude-opus-5-5"

RUBRIC = """\
You review a pytest-playwright test written to reproduce a GitHub issue in a todo app.
The app's intended behaviour is in the spec below. Grade the test code only; you cannot run it.

Answer each criterion:
- targets_reported_behavior: the assertions check the exact behaviour the issue reports as wrong,
  strictly enough that the buggy behaviour would fail them. A check that passes both with and
  without the bug (e.g. contains-text where exact text matters, counting items when the order or
  the content is what's wrong, checking only the half of the behaviour that still works) is false.
- covers_required_behaviors: every item in REQUIRED BEHAVIOURS is asserted.
- user_visible_assertions: asserts what a user sees, with Playwright expect() web-first assertions.
- reliable: no fixed sleeps, no reliance on timing or on state left by other tests.
- focused_and_readable: stays on the issue; a reviewer understands it without running it.

passes is true only if targets_reported_behavior, covers_required_behaviors and reliable are all
true and nothing else would make a reviewer reject it. Keep reason to one or two sentences that
name the deciding problem.
"""


class Verdict(BaseModel):
    targets_reported_behavior: bool
    covers_required_behaviors: bool
    user_visible_assertions: bool
    reliable: bool
    focused_and_readable: bool
    passes: bool
    reason: str = Field(description="one or two sentences naming the deciding problem, or why it passes")


class JudgeRefused(RuntimeError):
    pass


def judge(
    client: anthropic.Anthropic,
    spec: str,
    issue_title: str,
    issue_body: str,
    must_cover: list[str],
    test_code: str,
    model: str = JUDGE_MODEL,
) -> Verdict:
    required = "\n".join(f"- {b}" for b in must_cover)
    response = client.beta.messages.parse(
        model=model,
        max_tokens=4000,
        # The rubric and spec are the same for every call: cache them.
        system=[
            {"type": "text", "text": RUBRIC},
            {"type": "text", "text": f"<spec>\n{spec}\n</spec>", "cache_control": {"type": "ephemeral"}},
        ],
        messages=[{
            "role": "user",
            "content": (
                f"<issue title={issue_title!r}>\n{issue_body}\n</issue>\n\n"
                f"REQUIRED BEHAVIOURS:\n{required}\n\n"
                f"<test_code>\n{test_code}\n</test_code>"
            ),
        }],
        output_format=Verdict,
        output_config={"effort": "medium"},
        # On a policy decline, the API re-runs the request on a fallback model it picks.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason == "refusal" or response.parsed_output is None:
        raise JudgeRefused(f"judge returned no verdict (stop_reason={response.stop_reason})")
    return response.parsed_output
