from types import SimpleNamespace

import pytest

from automation.browser import BrowserManager


OFFICIAL_URL = (
    "https://udyamregistration.gov.in/UdyamRegistration.aspx"
)


@pytest.fixture
def manager():
    return BrowserManager()


@pytest.mark.parametrize(
    "url",
    [
        OFFICIAL_URL,
        "https://udyamregistration.gov.in:443/UdyamRegistration.aspx",
    ],
)
def test_official_url_is_accepted(manager, url):
    assert manager._is_official_url(url) is True


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com",
        "http://udyamregistration.gov.in/UdyamRegistration.aspx",
        "https://udyamregistration.gov.in.evil.com/",
        "https://evil.com/udyamregistration.gov.in",
        "https://udyamregistration.gov.in:8443/",
        "https://user@udyamregistration.gov.in/",
        "javascript:alert(1)",
        "",
    ],
)
def test_unapproved_url_is_rejected(manager, url):
    assert manager._is_official_url(url) is False


def test_navigation_rejects_unapproved_url(manager):
    manager.page = SimpleNamespace()

    with pytest.raises(RuntimeError, match="does not match"):
        manager.navigate("https://example.com")


def test_navigation_rejects_modified_official_url(manager):
    manager.page = SimpleNamespace()

    with pytest.raises(RuntimeError, match="does not match"):
        manager.navigate(
            "https://udyamregistration.gov.in/another-page"
        )


class FakeRoute:
    def __init__(self):
        self.aborted = False
        self.continued = False

    def abort(self):
        self.aborted = True

    def continue_(self):
        self.continued = True


def make_request(url, is_main_frame=True):
    frame = SimpleNamespace(
        parent_frame=None if is_main_frame else object()
    )

    return SimpleNamespace(
        url=url,
        frame=frame,
        is_navigation_request=lambda: True,
    )


def test_navigation_guard_blocks_unapproved_main_frame(manager):
    route = FakeRoute()
    request = make_request("https://example.com")

    manager._guard_navigation(route, request)

    assert route.aborted is True
    assert route.continued is False


def test_navigation_guard_allows_official_main_frame(manager):
    route = FakeRoute()
    request = make_request(OFFICIAL_URL)

    manager._guard_navigation(route, request)

    assert route.continued is True
    assert route.aborted is False


def test_navigation_guard_allows_non_navigation_resource(manager):
    route = FakeRoute()

    request = SimpleNamespace(
        url="https://example.com/image.png",
        frame=SimpleNamespace(parent_frame=None),
        is_navigation_request=lambda: False,
    )

    manager._guard_navigation(route, request)

    assert route.continued is True
    assert route.aborted is False


def test_navigation_guard_allows_subframe_navigation(manager):
    route = FakeRoute()
    request = make_request(
        "https://example.com/iframe",
        is_main_frame=False,
    )

    manager._guard_navigation(route, request)

    assert route.continued is True
    assert route.aborted is False