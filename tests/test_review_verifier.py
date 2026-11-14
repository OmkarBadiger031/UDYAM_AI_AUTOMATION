from unittest.mock import MagicMock

from automation.review_verifier import ReviewVerifier


def create_verifier():
    browser = MagicMock()
    form_filler = MagicMock()
    return ReviewVerifier(browser, form_filler)


def create_page(url, title, body):
    page = MagicMock()
    page.url = url
    page.title.return_value = title
    page.locator.return_value.inner_text.return_value = body
    return page


def test_review_url_is_detected():
    verifier = create_verifier()

    page = create_page(
        "https://example.com/review",
        "Application Review",
        "Review your application details",
    )

    assert verifier._is_review_stage(page) is True


def test_summary_url_is_detected():
    verifier = create_verifier()

    page = create_page(
        "https://example.com/summary",
        "Application Summary",
        "Application information",
    )

    assert verifier._is_review_stage(page) is True


def test_ordinary_registration_page_is_not_review():
    verifier = create_verifier()

    page = create_page(
        "https://example.com/register",
        "Udyam Registration",
        "Enter your Aadhaar number and verify OTP",
    )

    assert verifier._is_review_stage(page) is False


def test_submit_word_alone_is_not_review():
    verifier = create_verifier()

    page = create_page(
        "https://example.com/register",
        "Udyam Registration",
        "Submit your Aadhaar number to receive OTP",
    )

    assert verifier._is_review_stage(page) is False
