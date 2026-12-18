from playwright.sync_api import Page, expect


def test_issue_008_clearing_title_removes_item(page: Page):
    """Issue 008: saving an edit with no text leaves an empty row."""
    page.goto("/")
    new = page.get_by_placeholder("What needs to be done?")
    for title in ["keep", "remove me"]:
        new.fill(title)
        new.press("Enter")
    page.locator(".todo-list li label", has_text="remove me").dblclick()
    edit = page.locator(".todo-list li .edit")
    edit.fill("")
    edit.press("Enter")
    expect(page.locator(".todo-list li label")).to_have_text(["keep"])
