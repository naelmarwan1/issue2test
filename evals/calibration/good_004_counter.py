from playwright.sync_api import Page, expect


def test_issue_004_counter_counts_only_active_items(page: Page):
    """Issue 004: completing items does not lower the 'items left' counter."""
    page.goto("/")
    new = page.get_by_placeholder("What needs to be done?")
    for title in ["a", "b", "c"]:
        new.fill(title)
        new.press("Enter")
    page.get_by_role("checkbox", name="Toggle a").check()
    page.get_by_role("checkbox", name="Toggle b").check()
    expect(page.locator(".todo-count")).to_have_text("1 item left")
