from playwright.sync_api import Page, expect


def test_issue_005_clear_completed_keeps_active_items(page: Page):
    """Issue 005: Clear completed also deletes items that are not done."""
    page.goto("/")
    new = page.get_by_placeholder("What needs to be done?")
    for title in ["milk", "eggs", "bread"]:
        new.fill(title)
        new.press("Enter")
    page.get_by_role("checkbox", name="Toggle milk").check()
    page.get_by_role("checkbox", name="Toggle eggs").check()
    page.get_by_role("button", name="Clear completed").click()
    expect(page.locator(".todo-list li label")).to_have_text(["bread"])
