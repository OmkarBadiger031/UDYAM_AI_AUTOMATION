"""Browser management for Playwright automation.

Launches Chromium, opens the Udyam portal, and manages the browser
session throughout the registration workflow.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Route,
    Request,
    sync_playwright,
)

from config import get_config
from utils.logger import get_logger

logger = get_logger("browser")

OFFICIAL_HOST = "udyamregistration.gov.in"


class BrowserManager:
    """Manages Playwright browser lifecycle and portal navigation."""

    def __init__(
        self,
        headless: bool | None = None,
        slow_mo: int | None = None,
    ):
        cfg = get_config()

        self.headless = headless if headless is not None else cfg.headless
        self.slow_mo = slow_mo if slow_mo is not None else cfg.slow_mo
        self.timeout_ms = cfg.timeout_ms
        self.navigation_timeout_ms = cfg.navigation_timeout_ms

        self._playwright: Any = None
        self.browser: Browser | None = None
        self.context: BrowserContext | None = None
        self.page: Page | None = None

        self.block_final_submit = cfg.block_final_submit
        self.allowed_portal_url = cfg.udyam_portal_url

    @staticmethod
    def _is_official_url(url: str) -> bool:
        """Check whether a URL belongs to the official HTTPS portal."""

        try:
            parsed = urlsplit(url)
            port = parsed.port
        except ValueError:
            return False

        return (
            parsed.scheme.lower() == "https"
            and parsed.hostname == OFFICIAL_HOST
            and parsed.username is None
            and parsed.password is None
            and port in (None, 443)
        )

    def _guard_navigation(self, route: Route, request: Request) -> None:
        """Block unexpected cross-domain main-frame navigation."""

        try:
            is_main_frame = (
                request.is_navigation_request()
                and request.frame.parent_frame is None
            )

            if is_main_frame and not self._is_official_url(request.url):
                logger.error(
                    "SAFETY: Blocked navigation to an unapproved URL."
                )
                route.abort()
                return

            route.continue_()

        except Exception as exc:
            logger.error(
                "Navigation safety check failed (%s). Blocking navigation.",
                type(exc).__name__,
            )
            route.abort()

    def launch(self) -> None:
        """Launch Chromium browser."""

        logger.info(
            "Launching Chromium (headless=%s, slow_mo=%s)",
            self.headless,
            self.slow_mo,
        )

        self._playwright = sync_playwright().start()

        self.browser = self._playwright.chromium.launch(
            headless=self.headless,
            slow_mo=self.slow_mo,
        )

        logger.info("Browser launched")

    def new_context(self) -> None:
        """Create a new browser context."""

        if not self.browser:
            raise RuntimeError(
                "Browser not launched. Call launch() first."
            )

        self.context = self.browser.new_context(
            viewport={"width": 1280, "height": 800},
            accept_downloads=True,
        )

        self.context.set_default_timeout(self.timeout_ms)

        self.context.set_default_navigation_timeout(
            self.navigation_timeout_ms
        )

        logger.info("Browser context created")

    def new_page(self) -> Page:
        """Open a new browser page."""

        if not self.context:
            raise RuntimeError(
                "Browser context not created. Call new_context() first."
            )

        self.page = self.context.new_page()

        self.page.set_default_timeout(self.timeout_ms)

        self.page.set_default_navigation_timeout(
            self.navigation_timeout_ms
        )

        # Apply the navigation safety check to page requests.
        self.page.route("**/*", self._guard_navigation)

        logger.info("New page opened")

        return self.page

    def navigate(self, url: str) -> None:
        """Navigate only to the configured official Udyam URL."""

        if not self.page:
            raise RuntimeError(
                "No page available. Call new_page() first."
            )

        if url != self.allowed_portal_url:
            raise RuntimeError(
                "SAFETY ERROR: Navigation URL does not match "
                "the configured Udyam portal URL."
            )

        if not self._is_official_url(url):
            raise RuntimeError(
                "SAFETY ERROR: Unapproved portal URL."
            )

        logger.info("Navigating to the configured Udyam portal")

        self.page.goto(
            url,
            wait_until="domcontentloaded",
        )

        # Verify the final destination after navigation.
        if not self._is_official_url(self.page.url):
            raise RuntimeError(
                "SAFETY ERROR: Browser reached an unapproved destination."
            )

        logger.info("Official portal page loaded")

    def wait_for_selector(
        self,
        selector: str,
        timeout_ms: int | None = None,
    ) -> Any:
        """Wait for a selector to appear."""

        if not self.page:
            raise RuntimeError("No page available")

        return self.page.wait_for_selector(
            selector,
            timeout=timeout_ms or self.timeout_ms,
        )

    def is_loaded(self) -> bool:
        """Check whether the browser page is open."""

        return self.page is not None and not self.page.is_closed()

    def screenshot(self, path: str) -> None:
        """Capture a screenshot."""

        if not self.page:
            logger.warning("Cannot screenshot: no page")
            return

        try:
            self.page.screenshot(
                path=path,
                full_page=True,
            )

            logger.info("Screenshot saved successfully")

        except Exception as exc:
            logger.warning("Screenshot failed (%s)", type(exc).__name__)

    def close(self) -> None:
        """Close browser resources safely and idempotently."""

        # Save references locally and clear object state first.
        browser = self.browser
        playwright = self._playwright

        self.browser = None
        self.context = None
        self.page = None
        self._playwright = None

        # Close Chromium if it was launched.
        try:
            if browser:
                browser.close()
                logger.info("Browser closed")

        except Exception as exc:
            logger.warning("Error closing browser (%s)", type(exc).__name__)

        # Stop Playwright even if browser.close() fails.
        try:
            if playwright:
                playwright.stop()
                logger.info("Playwright stopped")

        except Exception as exc:
            logger.warning("Error stopping Playwright (%s)", type(exc).__name__)

    def block_submit_button(self) -> bool:
        """Report whether final submission must remain blocked."""

        if self.block_final_submit:
            logger.info(
                "SAFETY GUARD: Final submission must remain blocked"
            )
            return True

        return False
