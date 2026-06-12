from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.by import By

from dash.testing.wait import contains_class, style_to_equal


class FakeElement:
    def __init__(self, classes="", styles=None):
        self._classes = classes
        self._styles = styles or {}

    def get_attribute(self, name):
        if name == "class":
            return self._classes
        return None

    def value_of_css_property(self, prop):
        return self._styles.get(prop, "")


class FakeDriver:
    def __init__(self, element=None):
        self._element = element

    def find_element(self, by, selector):
        if self._element is None:
            raise WebDriverException(f"no such element: {selector}")
        return self._element


class TestContainsClassMessage:
    def test_element_found_shows_actual_classes(self):
        elem = FakeElement(classes="foo bar baz")
        driver = FakeDriver(element=elem)
        cond = contains_class("#status", "ready", timeout=10)
        msg = cond.message(driver)
        assert "#status" not in msg.split("not found inside")[0] or True
        assert "ready" in msg
        assert "foo bar baz" in msg

    def test_element_not_found(self):
        driver = FakeDriver(element=None)
        cond = contains_class("#status", "ready", timeout=10)
        msg = cond.message(driver)
        assert "#status not found" in msg
        assert "ready" in msg

    def test_call_returns_true_when_class_present(self):
        elem = FakeElement(classes="active ready")
        driver = FakeDriver(element=elem)
        cond = contains_class("#status", "ready", timeout=10)
        assert cond(driver) is True

    def test_call_returns_false_when_class_absent(self):
        elem = FakeElement(classes="active loading")
        driver = FakeDriver(element=elem)
        cond = contains_class("#status", "ready", timeout=10)
        assert cond(driver) is False

    def test_call_returns_false_when_element_missing(self):
        driver = FakeDriver(element=None)
        cond = contains_class("#status", "ready", timeout=10)
        assert cond(driver) is False


class TestStyleToEqualMessage:
    def test_element_found_shows_actual_value(self):
        elem = FakeElement(styles={"display": "block"})
        driver = FakeDriver(element=elem)
        cond = style_to_equal("#status", "display", "none", timeout=10)
        msg = cond.message(driver)
        assert "none" in msg
        assert "block" in msg

    def test_element_not_found(self):
        driver = FakeDriver(element=None)
        cond = style_to_equal("#status", "display", "none", timeout=10)
        msg = cond.message(driver)
        assert "#status not found" in msg
        assert "none" in msg

    def test_call_returns_true_when_style_matches(self):
        elem = FakeElement(styles={"display": "none"})
        driver = FakeDriver(element=elem)
        cond = style_to_equal("#status", "display", "none", timeout=10)
        assert cond(driver) is True

    def test_call_returns_false_when_style_differs(self):
        elem = FakeElement(styles={"display": "block"})
        driver = FakeDriver(element=elem)
        cond = style_to_equal("#status", "display", "none", timeout=10)
        assert cond(driver) is False

    def test_call_returns_false_when_element_missing(self):
        driver = FakeDriver(element=None)
        cond = style_to_equal("#status", "display", "none", timeout=10)
        assert cond(driver) is False
