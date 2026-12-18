from playwright.sync_api import Page, expect


def test_issue_006_toggle_all_uncompletes_when_all_done(page: Page):
    """Issue 006: toggle-all cannot make completed items active again."""
    page.goto("/")
    new = page.get_by_placeholder("What needs to be done?")
    for title in ["a", "b"]:
        new.fill(title)
        new.press("Enter")
    toggle_all = page.get_by_label("Mark all as complete")
    toggle_all.click()
    expect(page.locator(".todo-list li.completed")).to_have_count(2)
    toggle_all.click()
    expect(page.locator(".todo-list li.completed")).to_have_count(0)
    expect(page.locator(".todo-count")).to_have_text("2 items left")
