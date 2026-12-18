from playwright.sync_api import Page, expect


def test_issue_003_counter_singular(page: Page):
    """Issue 003: one active item reads '1 items left'."""
    page.goto("/")
    new = page.get_by_placeholder("What needs to be done?")
    new.fill("only one")
    new.press("Enter")
    expect(page.locator(".todo-count")).to_have_text("1 item left")
