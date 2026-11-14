import pytest

from automation.portal_inspector import PortalInspector


class FakeElement:
    def __init__(
        self,
        tag="input",
        name="",
        element_id="",
        input_type="text",
        value="",
        placeholder="",
        visible=True,
        enabled=True,
        text="",
        options=None,
    ):
        self.tag = tag
        self.name = name
        self.element_id = element_id
        self.input_type = input_type
        self.value = value
        self.placeholder = placeholder
        self.visible = visible
        self.enabled = enabled
        self.text = text
        self.options = options or []

    def get_attribute(self, attribute):
        attributes = {
            "name": self.name,
            "id": self.element_id,
            "type": self.input_type,
            "value": self.value,
            "placeholder": self.placeholder,
        }
        return attributes.get(attribute)

    def is_visible(self):
        return self.visible

    def is_enabled(self):
        return self.enabled

    def inner_text(self):
        return self.text

    def locator(self, selector):
        if selector == "option":
            return FakeLocator(self.options)
        return FakeLocator([])

    def all(self):
        return self.options


class FakeLocator:
    def __init__(self, elements=None):
        self.elements = elements or []

    def all(self):
        return self.elements

    def count(self):
        return len(self.elements)

    def nth(self, index):
        return self.elements[index]

    @property
    def first(self):
        return self.elements[0] if self.elements else FakeElement()


class FakePage:
    def __init__(self, elements=None):
        self.elements = elements or []

    def locator(self, selector):
        if selector == "select":
            return FakeLocator(
                [e for e in self.elements if e.tag == "select"]
            )

        if selector == "input[type='radio']":
            return FakeLocator(
                [e for e in self.elements
                 if e.tag == "input" and e.input_type == "radio"]
            )

        if selector == "input[type='checkbox']":
            return FakeLocator(
                [e for e in self.elements
                 if e.tag == "input" and e.input_type == "checkbox"]
            )

        if selector == "button, input[type='submit'], input[type='button']":
            return FakeLocator(
                [e for e in self.elements
                 if e.tag == "button"
                 or (e.tag == "input"
                     and e.input_type in ("submit", "button"))]
            )

        if selector == "textarea":
            return FakeLocator(
                [e for e in self.elements if e.tag == "textarea"]
            )

        if selector.startswith("input"):
            return FakeLocator(
                [e for e in self.elements
                 if e.tag == "input"
                 and e.input_type in (
                     "text", "email", "tel", "number",
                     "date", "month", "url", "search"
                 )]
            )

        return FakeLocator([])


def create_inspector(elements=None):
    page = FakePage(elements)
    return PortalInspector(page)


def test_detect_text_input():
    inspector = create_inspector([
        FakeElement(name="username", input_type="text")
    ])
    fields = inspector.detect_form_fields()
    assert len(fields["text_inputs"]) == 1


def test_detect_email_input():
    inspector = create_inspector([
        FakeElement(name="email", input_type="email")
    ])
    fields = inspector.detect_form_fields()
    assert len(fields["text_inputs"]) == 1


def test_detect_textarea():
    inspector = create_inspector([
        FakeElement(tag="textarea", name="address")
    ])
    fields = inspector.detect_form_fields()
    assert "textareas" in fields
    assert len(fields["textareas"]) == 1


def test_detect_dropdown():
    inspector = create_inspector([
        FakeElement(tag="select", name="state")
    ])
    fields = inspector.detect_form_fields()
    assert len(fields["dropdowns"]) == 1


def test_detect_radio_button():
    inspector = create_inspector([
        FakeElement(input_type="radio", name="gender")
    ])
    fields = inspector.detect_form_fields()
    assert len(fields["radio_buttons"]) == 1


def test_detect_checkbox():
    inspector = create_inspector([
        FakeElement(input_type="checkbox", name="agreement")
    ])
    fields = inspector.detect_form_fields()
    assert len(fields["checkboxes"]) == 1


def test_detect_button():
    inspector = create_inspector([
        FakeElement(tag="button", text="Continue")
    ])
    fields = inspector.detect_form_fields()
    assert len(fields["buttons"]) == 1


def test_detect_multiple_field_types():
    inspector = create_inspector([
        FakeElement(name="username", input_type="text"),
        FakeElement(name="email", input_type="email"),
        FakeElement(tag="textarea", name="address"),
        FakeElement(tag="select", name="state"),
        FakeElement(input_type="radio", name="gender"),
        FakeElement(input_type="checkbox", name="agree"),
        FakeElement(tag="button", text="Continue"),
    ])

    fields = inspector.detect_form_fields()

    assert len(fields["text_inputs"]) == 2
    assert len(fields["textareas"]) == 1
    assert len(fields["dropdowns"]) == 1
    assert len(fields["radio_buttons"]) == 1
    assert len(fields["checkboxes"]) == 1
    assert len(fields["buttons"]) == 1


def test_empty_page():
    inspector = create_inspector([])
    fields = inspector.detect_form_fields()

    assert len(fields["text_inputs"]) == 0
    assert len(fields["dropdowns"]) == 0
    assert len(fields["radio_buttons"]) == 0
    assert len(fields["checkboxes"]) == 0
    assert len(fields["buttons"]) == 0


def test_discovered_fields_are_saved():
    inspector = create_inspector([
        FakeElement(name="username", input_type="text")
    ])
    fields = inspector.detect_form_fields()
    assert inspector.discovered_fields == fields


def test_hidden_text_input_is_not_detected():
    inspector = create_inspector([
        FakeElement(
            name="hidden_field",
            input_type="text",
            visible=False,
        )
    ])

    fields = inspector.detect_form_fields()
    assert len(fields["text_inputs"]) == 0


def test_disabled_text_input_is_not_detected():
    inspector = create_inspector([
        FakeElement(
            name="disabled_field",
            input_type="text",
            enabled=False,
        )
    ])

    fields = inspector.detect_form_fields()
    assert len(fields["text_inputs"]) == 0