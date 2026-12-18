from playwright.sync_api import expect

# The app is local and fast: fail in 3 s instead of Playwright's default 5 s.
expect.set_options(timeout=3_000)
