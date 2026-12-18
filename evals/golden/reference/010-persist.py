from playwright.sync_api import Page, expect


def test_issue_010_todos_survive_reload(page: Page):
    """Issue 010: todos are gone after a page refresh."""
    page.goto("/")
    new = page.get_by_placeholder("What needs to be done?")
    for title in ["pay rent", "book dentist"]:
        new.fill(title)
        new.press("Enter")
    expect(page.locator(".todo-list li")).to_have_count(2)
    page.reload()
    expect(page.locator(".todo-list li label")).to_have_text(["pay rent", "book dentist"])
