# Todo app: behaviour and page structure

The app under test follows the [TodoMVC app spec](https://github.com/tastejs/todomvc/blob/master/app-spec.md). This page lists what tests can rely on.

## Behaviour

- **Add.** Type in the "What needs to be done?" input and press Enter. The title is trimmed. An empty or whitespace-only title adds nothing. The input clears after an add.
- **Complete.** Each item has a checkbox. A completed item gets the `completed` class.
- **Delete.** Each item has a delete button (`×`, accessible name `Delete <title>`).
- **Edit.** Double-click an item's label to edit it. Enter or blur saves the trimmed title. Saving an empty title deletes the item. Escape cancels and keeps the old title.
- **Toggle all.** The "Mark all as complete" checkbox completes every item, or, when all are already complete, makes them all active again.
- **Counter.** The footer shows the number of *active* items: `1 item left`, `2 items left`, `0 items left`.
- **Filters.** Links `All` (`#/`), `Active` (`#/active`) and `Completed` (`#/completed`). The current one has the `selected` class. The filter follows the URL hash.
- **Clear completed.** The "Clear completed" button shows only when at least one item is completed, and removes completed items only.
- **Persistence.** Items are saved to `localStorage` and survive a page reload.
- The main list and the footer are hidden when there are no items.

## Page structure

| Element | Locator |
|---|---|
| New-todo input | `page.get_by_placeholder("What needs to be done?")` |
| Items | `page.locator(".todo-list li")` (`get_by_test_id` is not available) |
| Item label | `page.locator(".todo-list li label")` |
| Item checkbox | `page.locator(".todo-list li .toggle")`, or `get_by_role("checkbox", name="Toggle <title>")` |
| Delete button | `get_by_role("button", name="Delete <title>")` (visible on the item row) |
| Edit input | `page.locator(".todo-list li .edit")` |
| Toggle all | `page.get_by_label("Mark all as complete")` |
| Counter | `page.locator(".todo-count")` |
| Filters | `page.get_by_role("link", name="Active")` etc. |
| Clear completed | `page.get_by_role("button", name="Clear completed")` |

## Running tests

Tests use pytest-playwright's `page` fixture. Open the app with `page.goto("/")`; the base URL comes from `--base-url`:

```bash
python -m pytest tests/generated/test_issue_42.py --base-url http://127.0.0.1:8000
```
