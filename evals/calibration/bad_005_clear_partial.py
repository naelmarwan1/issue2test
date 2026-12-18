from playwright.sync_api import Page, expect


def test_issue_005_clear_completed(page: Page):
    """Issue 005: Clear completed."""
    page.goto("/")
    new = page.get_by_placeholder("What needs to be done?")
    for title in ["milk", "eggs", "bread"]:
        new.fill(title)
        new.press("Enter")
    page.get_by_role("checkbox", name="Toggle milk").check()
    page.get_by_role("button", name="Clear completed").click()
    expect(page.get_by_text("milk")).to_have_count(0)
