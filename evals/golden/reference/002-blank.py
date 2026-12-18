from playwright.sync_api import Page, expect


def test_issue_002_whitespace_title_adds_nothing(page: Page):
    """Issue 002: a whitespace-only title creates a blank todo."""
    page.goto("/")
    new = page.get_by_placeholder("What needs to be done?")
    new.fill("real item")
    new.press("Enter")
    new.fill("   ")
    new.press("Enter")
    expect(page.locator(".todo-list li")).to_have_count(1)
