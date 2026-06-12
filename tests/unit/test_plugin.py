import argparse

import pytest

from dash.testing.consts import WAIT_TIMEOUT_DEFAULT
from dash.testing.plugin import _positive_int


# ---------------------------------------------------------------------------
# Unit tests for the _positive_int validator
# ---------------------------------------------------------------------------


class TestPositiveInt:
    def test_valid_values(self):
        assert _positive_int("1") == 1
        assert _positive_int("10") == 10
        assert _positive_int("20") == 20
        assert _positive_int("999") == 999

    def test_zero_raises(self):
        with pytest.raises(argparse.ArgumentTypeError, match="positive integer"):
            _positive_int("0")

    def test_negative_raises(self):
        with pytest.raises(argparse.ArgumentTypeError, match="positive integer"):
            _positive_int("-1")

    def test_non_numeric_raises(self):
        with pytest.raises(argparse.ArgumentTypeError, match="invalid int value"):
            _positive_int("abc")

    def test_float_string_raises(self):
        with pytest.raises(argparse.ArgumentTypeError, match="invalid int value"):
            _positive_int("1.5")


# ---------------------------------------------------------------------------
# Unit tests for the WAIT_TIMEOUT_DEFAULT constant
# ---------------------------------------------------------------------------


class TestWaitTimeoutDefault:
    def test_default_value(self):
        assert WAIT_TIMEOUT_DEFAULT == 10


# ---------------------------------------------------------------------------
# Integration tests using pytester to verify plugin option registration
# ---------------------------------------------------------------------------

pytest_plugins = ["pytester"]


class TestPluginOption:
    def test_default_wait_timeout(self, pytester):
        """Without --dash-wait-timeout the value should be 10."""
        pytester.makepyfile(
            """
            def test_default(request):
                assert request.config.getoption("dash_wait_timeout") == 10
            """
        )
        result = pytester.runpytest()
        result.assert_outcomes(passed=1)

    def test_custom_wait_timeout(self, pytester):
        """--dash-wait-timeout 20 should set the value to 20."""
        pytester.makepyfile(
            """
            def test_custom(request):
                assert request.config.getoption("dash_wait_timeout") == 20
            """
        )
        result = pytester.runpytest("--dash-wait-timeout", "20")
        result.assert_outcomes(passed=1)

    def test_zero_wait_timeout_fails(self, pytester):
        """--dash-wait-timeout 0 should produce an error."""
        pytester.makepyfile(
            """
            def test_should_not_run(request):
                assert False, "this test should never run"
            """
        )
        result = pytester.runpytest("--dash-wait-timeout", "0")
        result.stderr.fnmatch_lines(["*positive integer*"])

    def test_negative_wait_timeout_fails(self, pytester):
        """--dash-wait-timeout -5 should produce an error."""
        pytester.makepyfile(
            """
            def test_should_not_run(request):
                assert False, "this test should never run"
            """
        )
        result = pytester.runpytest("--dash-wait-timeout", "-5")
        result.stderr.fnmatch_lines(["*positive integer*"])

    def test_non_numeric_wait_timeout_fails(self, pytester):
        """--dash-wait-timeout abc should produce an error."""
        pytester.makepyfile(
            """
            def test_should_not_run(request):
                assert False, "this test should never run"
            """
        )
        result = pytester.runpytest("--dash-wait-timeout", "abc")
        result.stderr.fnmatch_lines(["*invalid int value*"])


# ---------------------------------------------------------------------------
# Test that wait_timeout is forwarded into the Browser / fixture construction
# ---------------------------------------------------------------------------


class TestFixtureWaitTimeout:
    """Verify that the wait_timeout parameter reaches the Browser constructor."""

    def test_browser_accepts_wait_timeout(self, tmpdir):
        """Browser.__init__ should accept and store wait_timeout."""
        from unittest.mock import patch, MagicMock

        with patch("dash.testing.browser.webdriver") as mock_wd:
            mock_driver = MagicMock()
            mock_driver.name = "chrome"
            mock_wd.Chrome.return_value = mock_driver

            from dash.testing.browser import Browser

            b = Browser(
                browser="Chrome",
                headless=True,
                download_path=tmpdir.mkdir("download").strpath,
                wait_timeout=25,
            )
            assert b.wait_timeout == 25

    def test_browser_default_wait_timeout(self, tmpdir):
        """Browser.__init__ should use WAIT_TIMEOUT_DEFAULT when not specified."""
        from unittest.mock import patch, MagicMock

        with patch("dash.testing.browser.webdriver") as mock_wd:
            mock_driver = MagicMock()
            mock_driver.name = "chrome"
            mock_wd.Chrome.return_value = mock_driver

            from dash.testing.browser import Browser

            b = Browser(
                browser="Chrome",
                headless=True,
                download_path=tmpdir.mkdir("download").strpath,
            )
            assert b.wait_timeout == WAIT_TIMEOUT_DEFAULT

    def test_all_fixtures_pass_wait_timeout(self):
        """All 5 browser fixtures should include wait_timeout in their source."""
        import inspect
        from dash.testing import plugin

        fixture_names = ["dash_br", "dash_duo", "dash_duo_mp", "dashr", "dashjl"]
        for name in fixture_names:
            source = inspect.getsource(getattr(plugin, name))
            assert "wait_timeout" in source, (
                f"fixture {name} does not pass wait_timeout"
            )
            assert 'dash_wait_timeout' in source, (
                f"fixture {name} does not read dash_wait_timeout option"
            )
