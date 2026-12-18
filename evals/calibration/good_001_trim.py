import re

from playwright.sync_api import Page, expect


def test_issue_001_new_todo_title_is_trimmed(page: Page):
    """Issue 001: a todo added with surrounding spaces keeps them."""
    page.goto("/")
    page.get_by_placeholder("What needs to be done?").fill("   buy milk  ")
    page.get_by_placeholder("What needs to be done?").press("Enter")
    # A string expectation collapses whitespace, so it would pass on the bug: match exactly.
    expect(page.locator(".todo-list li label")).to_have_text(re.compile(r"^buy milk$"))
