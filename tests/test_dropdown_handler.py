
from playwright.sync_api import sync_playwright

from automation.browser import BrowserManager
from automation.dropdown_handler import DropdownHandler


def create_handler(html):
    playwright = sync_playwright().start()
    browser = playwright.chromium.launch(headless=True)
    page = browser.new_page()
    page.set_content(html)

    manager = BrowserManager()
    manager.page = page

    handler = DropdownHandler(manager)

    return playwright, browser, page, handler


def test_select_state_successfully():
    playwright, browser, page, handler = create_handler("""
        <label for="state">State</label>
        <select id="state">
            <option value="">Select State</option>
            <option value="karnataka">Karnataka</option>
            <option value="maharashtra">Maharashtra</option>
        </select>
    """)

    try:
        assert handler.select_state("Karnataka") is True
        assert page.locator("#state").input_value() == "karnataka"
    finally:
        browser.close()
        playwright.stop()


def test_missing_dropdown_returns_false():
    playwright, browser, page, handler = create_handler("""
        <p>No dropdown available</p>
    """)

    try:
        assert handler.select_state("Karnataka") is False
    finally:
        browser.close()
        playwright.stop()


def test_missing_option_returns_false():
    playwright, browser, page, handler = create_handler("""
        <label for="state">State</label>
        <select id="state">
            <option value="karnataka">Karnataka</option>
        </select>
    """)

    try:
        assert handler.select_state("Goa") is False
    finally:
        browser.close()
        playwright.stop()


def test_ambiguous_dropdown_is_not_selected():
    playwright, browser, page, handler = create_handler("""
        <label for="state1">State</label>
        <select id="state1">
            <option value="karnataka">Karnataka</option>
        </select>

        <label for="state2">State</label>
        <select id="state2">
            <option value="maharashtra">Maharashtra</option>
        </select>
    """)

    try:
        assert handler.select_state("Karnataka") is False
    finally:
        browser.close()
        playwright.stop()


def test_dependent_dropdown_waits_for_options():
    playwright, browser, page, handler = create_handler("""
        <label for="district">District</label>
        <select id="district">
            <option value="">Select District</option>
        </select>

        <script>
            setTimeout(() => {
                const option = document.createElement("option");
                option.value = "belagavi";
                option.textContent = "Belagavi";
                document.getElementById("district").appendChild(option);
            }, 300);
        </script>
    """)

    try:
        assert handler.wait_for_dependent_dropdown(
            "District",
            timeout_ms=3000,
        ) is True
    finally:
        browser.close()
        playwright.stop()


def test_hidden_dropdown_is_not_selected():
    playwright, browser, page, handler = create_handler("""
        <label for="state">State</label>
        <select id="state" style="display:none">
            <option value="karnataka">Karnataka</option>
        </select>
    """)

    try:
        assert handler.select_state("Karnataka") is False
    finally:
        browser.close()
        playwright.stop()


def test_disabled_dropdown_is_not_selected():
    playwright, browser, page, handler = create_handler("""
        <label for="state">State</label>
        <select id="state" disabled>
            <option value="karnataka">Karnataka</option>
        </select>
    """)

    try:
        assert handler.select_state("Karnataka") is False
    finally:
        browser.close()
        playwright.stop()


def test_duplicate_option_text_is_not_selected():
    playwright, browser, page, handler = create_handler("""
        <label for="state">State</label>
        <select id="state">
            <option value="ka1">Karnataka</option>
            <option value="ka2">Karnataka</option>
        </select>
    """)

    try:
        assert handler.select_state("Karnataka") is False
        assert page.locator("#state").input_value() == "ka1"
    finally:
        browser.close()
        playwright.stop()


def test_conditional_dropdown_becomes_visible():
    playwright, browser, page, handler = create_handler("""
        <label for="organisation">Organisation Type</label>
        <select id="organisation">
            <option value="">Select</option>
            <option value="company">Company</option>
        </select>

        <div id="conditional" style="display:none">
            <label for="details">Details</label>
            <select id="details">
                <option value="">Select</option>
                <option value="other">Other</option>
            </select>
        </div>

        <script>
            document.getElementById("organisation")
                .addEventListener("change", function() {
                    document.getElementById("conditional").style.display = "block";
                });
        </script>
    """)

    try:
        assert handler.handle_conditional_visibility(
            "Organisation Type",
            "Company",
            "Details",
        ) is True

        assert page.locator("#details").is_visible()
    finally:
        browser.close()
        playwright.stop()


def test_selection_verification_detects_match_and_mismatch():
    playwright, browser, page, handler = create_handler("""
        <label for="state">State</label>
        <select id="state">
            <option value="">Select</option>
            <option value="karnataka">Karnataka</option>
            <option value="maharashtra">Maharashtra</option>
        </select>
    """)

    try:
        assert handler.select_state("Karnataka") is True

        assert handler.verify_selection(
            "State",
            "Karnataka",
        ) is True

        assert handler.verify_selection(
            "State",
            "Maharashtra",
        ) is False
    finally:
        browser.close()
        playwright.stop()


def test_partial_option_match_is_rejected():
    playwright, browser, page, handler = create_handler("""
        <label for="state">State</label>
        <select id="state">
            <option value="">Select State</option>
            <option value="north">North Karnataka</option>
            <option value="karnataka">Karnataka</option>
        </select>
    """)

    try:
        assert handler.select_state("Karna") is False
        assert page.locator("#state").input_value() == ""
    finally:
        browser.close()
        playwright.stop()


def test_option_with_empty_value_is_rejected():
    playwright, browser, page, handler = create_handler("""
        <label for="state">State</label>
        <select id="state">
            <option value="">Karnataka</option>
            <option value="maharashtra">Maharashtra</option>
        </select>
    """)

    try:
        assert handler.select_state("Karnataka") is False
        assert page.locator("#state").input_value() == ""
    finally:
        browser.close()
        playwright.stop()