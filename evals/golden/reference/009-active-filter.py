from playwright.sync_api import Page, expect


def test_issue_009_active_filter_hides_completed(page: Page):
    """Issue 009: the Active filter still lists completed items."""
    page.goto("/")
    new = page.get_by_placeholder("What needs to be done?")
    for title in ["done", "todo"]:
        new.fill(title)
        new.press("Enter")
    page.get_by_role("checkbox", name="Toggle done").check()
    page.get_by_role("link", name="Active").click()
    expect(page.locator(".todo-list li label")).to_have_text(["todo"])
