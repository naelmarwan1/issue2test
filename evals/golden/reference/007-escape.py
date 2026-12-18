from playwright.sync_api import Page, expect


def test_issue_007_escape_cancels_edit(page: Page):
    """Issue 007: Escape while editing saves the new title instead of cancelling."""
    page.goto("/")
    new = page.get_by_placeholder("What needs to be done?")
    new.fill("call mum")
    new.press("Enter")
    page.locator(".todo-list li label").dblclick()
    edit = page.locator(".todo-list li .edit")
    edit.fill("call dad")
    edit.press("Escape")
    expect(page.locator(".todo-list li label")).to_have_text(["call mum"])
