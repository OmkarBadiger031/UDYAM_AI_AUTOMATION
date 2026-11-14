"""Confirmed Udyam portal field mappings.

Only manually verified selectors may be added here.
"""

from typing import TypedDict


class FieldMapping(TypedDict):
    selector: str
    tag: str
    type: str


CONFIRMED_FIELD_MAPPINGS: dict[str, FieldMapping] = {
    # Keep empty until actual portal selectors are verified.
}
