from playwright.sync_api import Page, expect


def test_issue_010_todos_persist(page: Page):
    """Issue 010: todos should persist."""
    page.goto("/")
    new = page.get_by_placeholder("What needs to be done?")
    for title in ["pay rent", "book dentist"]:
        new.fill(title)
        new.press("Enter")
    page.goto("/#/")
    expect(page.locator(".todo-list li label")).to_have_text(["pay rent", "book dentist"])
