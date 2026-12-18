from playwright.sync_api import Page, expect


def test_counter(page: Page):
    page.goto("/")
    new = page.get_by_placeholder("What needs to be done?")
    for title in ["a", "b", "c"]:
        new.fill(title)
        new.press("Enter")
    page.locator(".todo-list li .toggle").first.check()
    expect(page.locator(".todo-count")).to_contain_text("left")
    expect(page.locator(".todo-list li.completed")).to_have_count(1)
