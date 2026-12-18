from playwright.sync_api import Page, expect


def test_issue_007_escape(page: Page):
    """Issue 007: Escape should cancel the edit."""
    page.goto("/")
    new = page.get_by_placeholder("What needs to be done?")
    new.fill("call mum")
    new.press("Enter")
    page.wait_for_timeout(1000)
    page.locator(".todo-list li label").dblclick()
    page.wait_for_timeout(1000)
    page.locator(".todo-list li .edit").fill("call dad")
    page.keyboard.press("Escape")
    page.wait_for_timeout(1000)
    assert page.locator(".todo-list li label").inner_text() == "call mum"
