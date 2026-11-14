"""Context-aware browser guard against final Udyam submission.

This is an additional browser-side precaution, not an absolute
security boundary. The workflow must still stop before submission.
"""

from __future__ import annotations

from playwright.sync_api import BrowserContext, Page


GUARD_SCRIPT = r"""
(() => {
    if (window.__udyamSubmitGuardInstalled) return;

    const state = {
        installed: true,
        armed: false,
        blockedAttempts: 0
    };

    window.__udyamSubmitGuardInstalled = true;
    window.__udyamSubmitGuard = state;

    function isSubmitControl(element) {
        if (!element) return false;

        const tag = (element.tagName || "").toLowerCase();
        const type = (element.getAttribute("type") || "").toLowerCase();

        const text = [
            element.innerText || "",
            element.value || "",
            element.getAttribute("aria-label") || ""
        ].join(" ").toLowerCase();

        const submitType =
            (tag === "input" && type === "submit") ||
            (tag === "button" && (!type || type === "submit"));

        return submitType || /\b(submit|register)\b/i.test(text);
    }

    document.addEventListener("click", (event) => {
        if (!state.armed) return;

        const target = event.target;
        const control = target && target.closest
            ? target.closest("button, input, [role='button']")
            : null;

        if (isSubmitControl(control)) {
            event.preventDefault();
            event.stopImmediatePropagation();
            state.blockedAttempts++;
        }
    }, true);

    document.addEventListener("submit", (event) => {
        if (!state.armed) return;

        event.preventDefault();
        event.stopImmediatePropagation();
        state.blockedAttempts++;
    }, true);

    const originalSubmit = HTMLFormElement.prototype.submit;

    HTMLFormElement.prototype.submit = function () {
        if (state.armed) {
            state.blockedAttempts++;
            return;
        }

        return originalSubmit.call(this);
    };

    const originalRequestSubmit =
        HTMLFormElement.prototype.requestSubmit;

    if (originalRequestSubmit) {
        HTMLFormElement.prototype.requestSubmit = function (...args) {
            if (state.armed) {
                state.blockedAttempts++;
                return;
            }

            return originalRequestSubmit.apply(this, args);
        };
    }
})();
"""


class SubmitGuard:
    """Installs and activates a context-aware submission guard."""

    def __init__(self) -> None:
        self.page: Page | None = None
        self.context: BrowserContext | None = None
        self._armed = False
        self._attached_pages: set[int] = set()

    def install(
        self,
        page: Page,
        context: BrowserContext | None = None,
    ) -> bool:
        """Install the guard for the browser context."""

        if page is None:
            raise ValueError("A valid Playwright page is required.")

        self.page = page
        self.context = context or page.context

        self.context.add_init_script(GUARD_SCRIPT)
        self.context.on("page", self._attach_page)

        for existing_page in self.context.pages:
            self._attach_page(existing_page)

        page.evaluate(GUARD_SCRIPT)

        return self.is_installed()

    def _attach_page(self, page: Page) -> None:
        """Track a page and synchronize its guard state."""

        page_id = id(page)

        if page_id in self._attached_pages:
            return

        self._attached_pages.add(page_id)

        page.on(
            "domcontentloaded",
            lambda: self._sync_page_state(page)
        )

        self._sync_page_state(page)

    def _sync_page_state(self, page: Page) -> bool:
        """Synchronize the Python-controlled armed state."""

        if page.is_closed():
            return False

        try:
            page.evaluate(GUARD_SCRIPT)

            page.evaluate(
                """(armed) => {
                    if (!window.__udyamSubmitGuard) {
                        throw new Error("Guard is missing.");
                    }

                    window.__udyamSubmitGuard.armed = armed;
                }""",
                self._armed,
            )

            return bool(
                page.evaluate(
                    "() => Boolean(window.__udyamSubmitGuardInstalled)"
                    " && Boolean(window.__udyamSubmitGuard)"
                )
            )

        except Exception:
            return False

    def arm(self) -> bool:
        """Activate the guard on all currently open pages."""

        if self.page is None or self.context is None:
            raise RuntimeError("Install the guard first.")

        self._armed = True

        pages = self.context.pages

        if not pages:
            return False

        for page in pages:
            if not self._sync_page_state(page):
                return False

        return self.is_armed()

    def is_installed(self) -> bool:
        """Verify installation on the original page."""

        if self.page is None or self.page.is_closed():
            return False

        try:
            return bool(
                self.page.evaluate(
                    "() => Boolean(window.__udyamSubmitGuardInstalled)"
                    " && Boolean(window.__udyamSubmitGuard)"
                )
            )

        except Exception:
            return False

    def is_armed(self) -> bool:
        """Verify that every open page has an armed guard."""

        if self.page is None or self.context is None:
            return False

        pages = self.context.pages

        if not pages:
            return False

        for page in pages:
            if page.is_closed():
                continue

            try:
                state = page.evaluate(
                    """() => ({
                        installed: Boolean(
                            window.__udyamSubmitGuardInstalled
                        ),
                        armed: Boolean(
                            window.__udyamSubmitGuard?.armed
                        )
                    })"""
                )

                if not state["installed"] or not state["armed"]:
                    return False

            except Exception:
                return False

        return True

    def blocked_attempts(self) -> int:
        """Return blocked attempts from the original page."""

        if self.page is None or self.page.is_closed():
            return 0

        try:
            return int(
                self.page.evaluate(
                    "() => window.__udyamSubmitGuard?.blockedAttempts || 0"
                )
            )

        except Exception:
            return 0