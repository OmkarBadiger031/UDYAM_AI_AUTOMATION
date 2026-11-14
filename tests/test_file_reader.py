"""Tests for file_reader utilities."""

import os
import tempfile

from utils.file_reader import (
    detect_conflicts,
    detect_duplicates,
    detect_missing_values,
    is_file_empty_or_whitespace,
    normalize_whitespace,
    read_text_file,
    read_text_file_safe,
)


def test_read_text_file_utf8():
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("Hello World\nLine 2")
        path = f.name
    try:
        content = read_text_file(path)
        assert "Hello World" in content
    finally:
        os.unlink(path)


def test_read_text_file_missing():
    try:
        read_text_file("nonexistent_file_xyz.txt")
        assert False, "Should have raised FileNotFoundError"
    except FileNotFoundError:
        pass


def test_read_text_file_empty():
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("")
        path = f.name
    try:
        assert is_file_empty_or_whitespace(path) is True
    finally:
        os.unlink(path)


def test_read_text_file_whitespace_only():
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("   \n  \n")
        path = f.name
    try:
        assert is_file_empty_or_whitespace(path) is True
    finally:
        os.unlink(path)


def test_read_text_file_safe_missing():
    content, ok = read_text_file_safe("nonexistent_xyz.txt")
    assert ok is False
    assert content == ""


def test_normalize_whitespace():
    result = normalize_whitespace("  Hello   World  \n\n  Line2  ")
    assert "Hello" in result
    assert "Line2" in result


def test_detect_missing_values():
    text = "Name: John\nAadhaar: N/A\nPhone: TBD"
    found = detect_missing_values(text)
    assert "N/A" in found or "TBD" in found


def test_detect_duplicates():
    lines = ["A: 1", "B: 2", "A: 1", "C: 3"]
    dupes = detect_duplicates(lines)
    assert "A: 1" in dupes


def test_detect_conflicts():
    text = "Name: John\nName: Jane\nCity: Delhi"
    conflicts = detect_conflicts(text)
    assert len(conflicts) >= 1
    assert "name" in conflicts[0].lower()
