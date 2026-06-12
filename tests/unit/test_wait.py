"""Unit tests for dash.testing.wait helper classes using a fake webdriver."""

import pytest
from selenium.common.exceptions import WebDriverException

from dash.testing.wait import (
    contains_class,
    contains_text,
    style_to_equal,
    class_to_equal,
    text_to_equal,
)


# ---------------------------------------------------------------------------
# Fake driver / element stubs
# ---------------------------------------------------------------------------

class FakeElement:
    """Minimal stand-in for a Selenium WebElement."""

    def __init__(self, text="", attrs=None, css_props=None):
        self.text = text
        self._attrs = attrs or {}
        self._css_props = css_props or {}

    def get_attribute(self, name):
        if name not in self._attrs:
            return None
        return self._attrs[name]

    def value_of_css_property(self, prop):
        return self._css_props.get(prop, "")


class FakeDriver:
    """Minimal stand-in for a Selenium WebDriver.

    `_elements` maps CSS selectors to FakeElement instances.
    If a selector is not present, `find_element` raises WebDriverException.
    """

    def __init__(self, elements=None):
        self._elements = elements or {}

    def find_element(self, by, value):
        if value not in self._elements:
            raise WebDriverException(f"no such element: {value}")
        return self._elements[value]


# ---------------------------------------------------------------------------
# contains_class tests
# ---------------------------------------------------------------------------

class TestContainsClass:
    def test_returns_true_when_class_present(self):
        driver = FakeDriver({"#s": FakeElement(attrs={"class": "foo bar baz"})})
        cond = contains_class("#s", "bar", timeout=1)
        assert cond(driver) is True

    def test_returns_false_when_class_absent(self):
        driver = FakeDriver({"#s": FakeElement(attrs={"class": "foo baz"})})
        cond = contains_class("#s", "bar", timeout=1)
        assert cond(driver) is False

    def test_message_shows_actual_class(self):
        driver = FakeDriver({"#s": FakeElement(attrs={"class": "foo baz"})})
        cond = contains_class("#s", "bar", timeout=5)
        msg = cond.message(driver)
        assert "#s" in msg
        assert "bar" in msg
        assert "foo baz" in msg
        assert "5s" in msg

    def test_message_selector_not_found(self):
        driver = FakeDriver()
        cond = contains_class("#missing", "bar", timeout=3)
        msg = cond.message(driver)
        assert "#missing not found" in msg


# ---------------------------------------------------------------------------
# style_to_equal tests
# ---------------------------------------------------------------------------

class TestStyleToEqual:
    def test_returns_true_on_match(self):
        driver = FakeDriver({"#s": FakeElement(css_props={"display": "none"})})
        cond = style_to_equal("#s", "display", "none", timeout=1)
        assert cond(driver) is True

    def test_returns_false_on_mismatch(self):
        driver = FakeDriver({"#s": FakeElement(css_props={"display": "block"})})
        cond = style_to_equal("#s", "display", "none", timeout=1)
        assert cond(driver) is False

    def test_message_shows_actual_style(self):
        driver = FakeDriver({"#s": FakeElement(css_props={"display": "block"})})
        cond = style_to_equal("#s", "display", "none", timeout=5)
        msg = cond.message(driver)
        assert "#s" in msg
        assert "display" in msg
        assert "none" in msg
        assert "block" in msg
        assert "5s" in msg

    def test_message_selector_not_found(self):
        driver = FakeDriver()
        cond = style_to_equal("#gone", "display", "none", timeout=2)
        msg = cond.message(driver)
        assert "#gone not found" in msg


# ---------------------------------------------------------------------------
# class_to_equal tests
# ---------------------------------------------------------------------------

class TestClassToEqual:
    def test_returns_true_on_exact_match(self):
        driver = FakeDriver({"#s": FakeElement(attrs={"class": "ready"})})
        cond = class_to_equal("#s", "ready", timeout=1)
        assert cond(driver) is True

    def test_returns_false_on_mismatch(self):
        driver = FakeDriver({"#s": FakeElement(attrs={"class": "loading"})})
        cond = class_to_equal("#s", "ready", timeout=1)
        assert cond(driver) is False

    def test_message_shows_actual_class(self):
        driver = FakeDriver({"#s": FakeElement(attrs={"class": "loading"})})
        cond = class_to_equal("#s", "ready", timeout=4)
        msg = cond.message(driver)
        assert "#s" in msg
        assert "ready" in msg
        assert "loading" in msg
        assert "4s" in msg

    def test_message_selector_not_found(self):
        driver = FakeDriver()
        cond = class_to_equal("#nope", "ready", timeout=2)
        msg = cond.message(driver)
        assert "#nope not found" in msg


# ---------------------------------------------------------------------------
# text_to_equal – existing message format must not change
# ---------------------------------------------------------------------------

class TestTextToEqual:
    def test_message_format_preserved(self):
        driver = FakeDriver({"#s": FakeElement(text="hello")})
        cond = text_to_equal("#s", "world", timeout=3)
        msg = cond.message(driver)
        assert "text -> world not found within 3s" in msg
        assert "found: hello" in msg

    def test_message_selector_not_found(self):
        driver = FakeDriver()
        cond = text_to_equal("#gone", "x", timeout=1)
        msg = cond.message(driver)
        assert "#gone not found" in msg


# ---------------------------------------------------------------------------
# contains_text – existing message format must not change
# ---------------------------------------------------------------------------

class TestContainsText:
    def test_message_format_preserved(self):
        driver = FakeDriver({"#s": FakeElement(text="hello world")})
        cond = contains_text("#s", "xyz", timeout=3)
        msg = cond.message(driver)
        assert "text -> xyz not found inside element within 3s" in msg
        assert "found: hello world" in msg

    def test_message_selector_not_found(self):
        driver = FakeDriver()
        cond = contains_text("#gone", "x", timeout=1)
        msg = cond.message(driver)
        assert "#gone not found" in msg
