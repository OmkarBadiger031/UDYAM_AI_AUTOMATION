"""Tests for safe Udyam form filling."""

from types import SimpleNamespace

from automation.form_filler import FormFiller


TEST_MAPPING = {
    "entrepreneur.name": {
        "selector": "#name",
        "tag": "input",
        "type": "text",
    }
}


class FakeElement:
    """Simulates a browser form element."""

    def __init__(
        self,
        tag="input",
        input_type="text",
        visible=True,
        enabled=True,
        readonly=False,
        value="",
        element_id="name",
    ):
        self.tag = tag
        self.input_type = input_type
        self.visible = visible
        self.enabled = enabled
        self.readonly = readonly
        self.value = value
        self.element_id = element_id

    def is_visible(self):
        return self.visible

    def is_enabled(self):
        return self.enabled

    def evaluate(self, script):
        return {
            "tag": self.tag,
            "type": self.input_type,
            "readOnly": self.readonly,
            "disabled": not self.enabled,
        }

    def fill(self, value):
        if not self.enabled or self.readonly:
            raise RuntimeError("Element is not editable")
        self.value = value

    def input_value(self):
        return self.value


class FakeLocator:
    """Simulates a Playwright locator."""

    def __init__(self, elements=None):
        self.elements = elements or []

    def count(self):
        return len(self.elements)

    def nth(self, index):
        return self.elements[index]


class FakePage:
    """Simulates a selector-aware browser page."""

    def __init__(self, elements=None):
        self.elements = elements or []

    def locator(self, selector):
        if not isinstance(selector, str):
            return FakeLocator([])

        if not selector.startswith("#"):
            return FakeLocator([])

        element_id = selector[1:]

        if not element_id:
            return FakeLocator([])

        matches = [
            element
            for element in self.elements
            if element.element_id == element_id
        ]

        return FakeLocator(matches)


def create_filler(page=None, mappings=None):
    """Create FormFiller without launching a real browser."""

    if page is None:
        page = FakePage()

    filler = FormFiller.__new__(FormFiller)

    filler.browser = SimpleNamespace(
        page=page,
        block_final_submit=True,
    )

    filler.inspector = None
    filler.cfg = None

    filler.field_mappings = (
        TEST_MAPPING if mappings is None else mappings
    )

    filler.filled_fields = {}
    filler.failed_fields = {}

    return filler


def empty_results():
    return {
        "filled": {},
        "failed": {},
        "skipped": {},
    }


def test_locate_visible_text_field():
    element = FakeElement()
    filler = create_filler(FakePage([element]))

    assert filler._locate_field("entrepreneur.name") is element


def test_hidden_field_is_rejected():
    element = FakeElement(visible=False)
    filler = create_filler(FakePage([element]))

    assert filler._locate_field("entrepreneur.name") is None


def test_disabled_field_is_rejected():
    element = FakeElement(enabled=False)
    filler = create_filler(FakePage([element]))

    assert filler._locate_field("entrepreneur.name") is None


def test_submit_button_is_rejected():
    element = FakeElement(input_type="submit")
    filler = create_filler(FakePage([element]))

    assert filler._locate_field("entrepreneur.name") is None


def test_checkbox_is_rejected():
    element = FakeElement(input_type="checkbox")
    filler = create_filler(FakePage([element]))

    assert filler._locate_field("entrepreneur.name") is None


def test_readonly_field_is_rejected():
    element = FakeElement(readonly=True)
    filler = create_filler(FakePage([element]))

    assert filler._locate_field("entrepreneur.name") is None


def test_field_without_confirmed_mapping_is_rejected():
    element = FakeElement()

    filler = create_filler(
        FakePage([element]),
        mappings={},
    )

    assert filler._locate_field("entrepreneur.name") is None


def test_duplicate_selector_is_rejected():
    first = FakeElement()
    second = FakeElement()

    filler = create_filler(FakePage([first, second]))

    assert filler._locate_field("entrepreneur.name") is None


def test_wrong_element_tag_is_rejected():
    element = FakeElement(tag="textarea")
    filler = create_filler(FakePage([element]))

    assert filler._locate_field("entrepreneur.name") is None


def test_wrong_input_type_is_rejected():
    element = FakeElement(input_type="email")
    filler = create_filler(FakePage([element]))

    assert filler._locate_field("entrepreneur.name") is None


def test_successful_field_filling():
    element = FakeElement()

    filler = create_filler(FakePage([element]))
    results = empty_results()

    filler._fill_mappings(
        {"entrepreneur.name": "Omkar"},
        results,
    )

    assert element.value == "Omkar"
    assert results["filled"]["entrepreneur.name"] == "verified"
    assert filler.filled_fields["entrepreneur.name"] == "Omkar"
    assert "entrepreneur.name" not in results["failed"]


def test_personal_value_is_not_stored_in_results():
    element = FakeElement()

    filler = create_filler(FakePage([element]))
    results = empty_results()

    filler._fill_mappings(
        {"entrepreneur.name": "Omkar"},
        results,
    )

    assert "Omkar" not in str(results)


def test_empty_value_is_skipped():
    filler = create_filler()
    results = empty_results()

    filler._fill_mappings(
        {"entrepreneur.name": ""},
        results,
    )

    assert "entrepreneur.name" in results["skipped"]


def test_missing_field_is_reported():
    filler = create_filler(FakePage())
    results = empty_results()

    filler._fill_mappings(
        {"entrepreneur.name": "Omkar"},
        results,
    )

    assert "entrepreneur.name" in results["failed"]


def test_verification_detects_successful_fill():
    element = FakeElement(value="Omkar")

    filler = create_filler(FakePage([element]))

    filler.filled_fields = {
        "entrepreneur.name": "Omkar",
    }

    result = filler.verify_all({})

    assert result["matched"] == 1
    assert result["mismatched"] == 0


def test_verification_detects_mismatch():
    element = FakeElement(value="Wrong Name")

    filler = create_filler(FakePage([element]))

    filler.filled_fields = {
        "entrepreneur.name": "Omkar",
    }

    result = filler.verify_all({})

    assert result["mismatched"] == 1
    assert result["matched"] == 0


def test_verification_does_not_pass_without_filled_fields():
    filler = create_filler()

    result = filler.verify_all({})

    assert result["matched"] == 0
    assert result["mismatched"] == 0


def test_final_submission_remains_blocked():
    filler = create_filler()

    assert filler.should_block_submit() is True


def test_selector_does_not_match_different_id():
    element = FakeElement(element_id="email")

    filler = create_filler(FakePage([element]))

    assert filler._locate_field("entrepreneur.name") is None