import pytest
from playwright.sync_api import sync_playwright

from automation.submit_guard import SubmitGuard


FORM_ACTION = "https://example.test/submit"
TEST_URL = "https://example.test/popup"


@pytest.fixture
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            yield browser
        finally:
            browser.close()


@pytest.fixture
def context(browser):
    context = browser.new_context()
    try:
        yield context
    finally:
        context.close()


@pytest.fixture
def page(context):
    return context.new_page()


def fulfill_ok(route):
    route.fulfill(
        status=200,
        content_type="text/html",
        body="<html><body>OK</body></html>",
    )


def test_submit_guard_blocks_submit_button_and_form(page):
    page.set_content("""
        <form id="test-form">
            <button id="submit-button" type="submit">Submit</button>
        </form>

        <script>
            window.buttonClicked = false;
            window.formSubmitted = false;

            document.getElementById("submit-button")
                .addEventListener("click", () => {
                    window.buttonClicked = true;
                });

            document.getElementById("test-form")
                .addEventListener("submit", (event) => {
                    event.preventDefault();
                    window.formSubmitted = true;
                });
        </script>
    """)

    guard = SubmitGuard()

    assert guard.install(page) is True
    assert guard.arm() is True

    page.locator("#submit-button").click()

    assert page.evaluate("() => window.buttonClicked") is False
    assert page.evaluate("() => window.formSubmitted") is False
    assert guard.blocked_attempts() >= 1


def test_submit_guard_blocks_direct_form_submit(page):
    requests = []

    page.route(FORM_ACTION, fulfill_ok)
    page.on("request", lambda request: requests.append(request.url))

    page.set_content(f"""
        <form id="test-form" method="post" action="{FORM_ACTION}"></form>
        <script>window.stillSamePage = true;</script>
    """)

    guard = SubmitGuard()

    assert guard.install(page) is True
    assert guard.arm() is True

    page.evaluate("""
        () => document.getElementById("test-form").submit()
    """)

    page.wait_for_timeout(300)

    assert page.evaluate("() => window.stillSamePage") is True
    assert FORM_ACTION not in requests
    assert guard.blocked_attempts() >= 1


def test_submit_guard_blocks_request_submit(page):
    page.set_content("""
        <form id="test-form"></form>

        <script>
            window.formSubmitted = false;

            document.getElementById("test-form")
                .addEventListener("submit", (event) => {
                    event.preventDefault();
                    window.formSubmitted = true;
                });
        </script>
    """)

    guard = SubmitGuard()

    assert guard.install(page) is True
    assert guard.arm() is True

    page.evaluate("""
        () => document.getElementById("test-form").requestSubmit()
    """)

    assert page.evaluate("() => window.formSubmitted") is False
    assert guard.blocked_attempts() >= 1


def test_unarmed_guard_allows_manual_form_submission(page):
    page.set_content("""
        <form id="test-form"></form>

        <script>
            window.formSubmitted = false;

            document.getElementById("test-form")
                .addEventListener("submit", (event) => {
                    event.preventDefault();
                    window.formSubmitted = true;
                });
        </script>
    """)

    guard = SubmitGuard()

    assert guard.install(page) is True
    assert guard.is_armed() is False

    page.evaluate("""
        () => document.getElementById("test-form").requestSubmit()
    """)

    assert page.evaluate("() => window.formSubmitted") is True
    assert guard.blocked_attempts() == 0


def test_submit_guard_remains_armed_after_navigation(page):
    page.route("https://example.test/**", fulfill_ok)

    guard = SubmitGuard()

    assert guard.install(page) is True
    assert guard.arm() is True

    page.goto("https://example.test/")

    assert guard.is_installed() is True
    assert guard.is_armed() is True


def test_new_page_inherits_armed_guard(context, page):
    guard = SubmitGuard()

    assert guard.install(page) is True
    assert guard.arm() is True

    new_page = context.new_page()

    installed = new_page.evaluate(
        "() => Boolean(window.__udyamSubmitGuardInstalled)"
    )

    armed = new_page.evaluate(
        "() => Boolean(window.__udyamSubmitGuard?.armed)"
    )

    assert installed is True
    assert armed is True


def test_submit_guard_protects_actual_popup(context, page):
    context.route("https://example.test/**", fulfill_ok)

    page.set_content("""
        <a href="https://example.test/popup" target="_blank">
            Open popup
        </a>
    """)

    guard = SubmitGuard()

    assert guard.install(page) is True
    assert guard.arm() is True

    with page.expect_popup() as popup_info:
        page.locator("a").click()

    popup = popup_info.value
    popup.wait_for_load_state("domcontentloaded")

    installed = popup.evaluate(
        "() => Boolean(window.__udyamSubmitGuardInstalled)"
    )

    armed = popup.evaluate(
        "() => Boolean(window.__udyamSubmitGuard?.armed)"
    )

    assert installed is True
    assert armed is True


def test_is_armed_detects_unarmed_popup(context, page):
    context.route("https://example.test/**", fulfill_ok)

    guard = SubmitGuard()

    assert guard.install(page) is True
    assert guard.arm() is True

    popup = context.new_page()

    popup.goto(TEST_URL)
    popup.wait_for_load_state("domcontentloaded")

    # Let the page event handler finish synchronizing.
    popup.wait_for_timeout(300)

    popup.evaluate("""
        () => {
            window.__udyamSubmitGuard.armed = false;
        }
    """)

    assert guard.is_armed() is False