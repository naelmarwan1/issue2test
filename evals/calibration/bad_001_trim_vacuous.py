from playwright.sync_api import Page, expect


def test_issue_001_trim(page: Page):
    """Issue 001: todo with spaces."""
    page.goto("/")
    page.get_by_placeholder("What needs to be done?").fill("   buy milk  ")
    page.get_by_placeholder("What needs to be done?").press("Enter")
    expect(page.locator(".todo-list li")).to_have_count(1)
    expect(page.locator(".todo-list li label")).to_contain_text("buy milk")
