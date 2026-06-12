import argparse
from unittest.mock import MagicMock

import pytest

from dash.testing.plugin import _positive_int


class TestPositiveInt:
    def test_valid_positive(self):
        assert _positive_int("10") == 10
        assert _positive_int("1") == 1
        assert _positive_int("999") == 999

    def test_zero_raises(self):
        with pytest.raises(argparse.ArgumentTypeError, match="positive integer"):
            _positive_int("0")

    def test_negative_raises(self):
        with pytest.raises(argparse.ArgumentTypeError, match="positive integer"):
            _positive_int("-1")
        with pytest.raises(argparse.ArgumentTypeError, match="positive integer"):
            _positive_int("-100")

    def test_non_integer_raises(self):
        with pytest.raises(argparse.ArgumentTypeError, match="invalid int value"):
            _positive_int("abc")
        with pytest.raises(argparse.ArgumentTypeError, match="invalid int value"):
            _positive_int("3.5")


class TestWaitTimeoutOption:
    """Test --dash-wait-timeout option registration and default value."""

    def test_default_is_10(self, pytestconfig):
        assert pytestconfig.getoption("dash_wait_timeout") == 10

    def test_option_registered(self, pytestconfig):
        """The option should be known to the parser."""
        val = pytestconfig.getoption("dash_wait_timeout")
        assert isinstance(val, int)


class TestFixtureReceivesWaitTimeout:
    """Verify that all browser fixtures forward wait_timeout to the constructor."""

    def test_dash_br_passes_wait_timeout(self, monkeypatch, request, tmpdir):
        from dash.testing import plugin

        calls = []

        class FakeBrowser:
            def __init__(self, **kwargs):
                calls.append(kwargs)

            def __enter__(self):
                return self

            def __exit__(self, *a):
                pass

        monkeypatch.setattr(plugin, "Browser", FakeBrowser)

        # Get the underlying function from the fixture
        raw_fn = plugin.dash_br.__wrapped__
        gen = raw_fn(request, tmpdir)
        next(gen)
        try:
            next(gen)
        except StopIteration:
            pass

        assert "wait_timeout" in calls[-1]
        assert calls[-1]["wait_timeout"] == 10  # default

    def test_dash_duo_passes_wait_timeout(self, monkeypatch, request, tmpdir):
        from dash.testing import plugin

        calls = []

        class FakeComposite:
            def __init__(self, server, **kwargs):
                calls.append(kwargs)

            def __enter__(self):
                return self

            def __exit__(self, *a):
                pass

        monkeypatch.setattr(plugin, "DashComposite", FakeComposite)

        raw_fn = plugin.dash_duo.__wrapped__
        gen = raw_fn(request, MagicMock(), tmpdir)
        next(gen)
        try:
            next(gen)
        except StopIteration:
            pass

        assert "wait_timeout" in calls[-1]
        assert calls[-1]["wait_timeout"] == 10

    def test_dash_duo_mp_passes_wait_timeout(self, monkeypatch, request, tmpdir):
        from dash.testing import plugin

        calls = []

        class FakeComposite:
            def __init__(self, server, **kwargs):
                calls.append(kwargs)

            def __enter__(self):
                return self

            def __exit__(self, *a):
                pass

        monkeypatch.setattr(plugin, "DashComposite", FakeComposite)

        raw_fn = plugin.dash_duo_mp.__wrapped__
        gen = raw_fn(request, MagicMock(), tmpdir)
        next(gen)
        try:
            next(gen)
        except StopIteration:
            pass

        assert "wait_timeout" in calls[-1]
        assert calls[-1]["wait_timeout"] == 10

    def test_dashr_passes_wait_timeout(self, monkeypatch, request, tmpdir):
        from dash.testing import plugin

        calls = []

        class FakeComposite:
            def __init__(self, server, **kwargs):
                calls.append(kwargs)

            def __enter__(self):
                return self

            def __exit__(self, *a):
                pass

        monkeypatch.setattr(plugin, "DashRComposite", FakeComposite)

        raw_fn = plugin.dashr.__wrapped__
        gen = raw_fn(request, MagicMock(), tmpdir)
        next(gen)
        try:
            next(gen)
        except StopIteration:
            pass

        assert "wait_timeout" in calls[-1]
        assert calls[-1]["wait_timeout"] == 10

    def test_dashjl_passes_wait_timeout(self, monkeypatch, request, tmpdir):
        from dash.testing import plugin

        calls = []

        class FakeComposite:
            def __init__(self, server, **kwargs):
                calls.append(kwargs)

            def __enter__(self):
                return self

            def __exit__(self, *a):
                pass

        monkeypatch.setattr(plugin, "DashJuliaComposite", FakeComposite)

        raw_fn = plugin.dashjl.__wrapped__
        gen = raw_fn(request, MagicMock(), tmpdir)
        next(gen)
        try:
            next(gen)
        except StopIteration:
            pass

        assert "wait_timeout" in calls[-1]
        assert calls[-1]["wait_timeout"] == 10
