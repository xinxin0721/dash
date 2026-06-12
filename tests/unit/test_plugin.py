"""Tests for dash.testing.plugin snapshot hook across setup/call/teardown phases."""

from pathlib import Path

import pytest

pytest_plugins = ["pytester"]

_CONFTEST_HEADER = """
import pytest
from pathlib import Path
import dash.testing.plugin as _plugin
_plugin._installed = True

LOG = Path(__file__).parent / "snapshot_log.txt"

class FakeDuo:
    def take_snapshot(self, name):
        with open(LOG, "a") as f:
            f.write(name + "\\n")

"""


def _read_log(pytester):
    log = pytester.path / "snapshot_log.txt"
    if not log.exists():
        return []
    return log.read_text().strip().splitlines()


class TestSnapshotOnFailure:
    def test_call_failure(self, pytester):
        """Snapshot is taken with _call suffix when the test body fails."""
        pytester.makeconftest(
            _CONFTEST_HEADER
            + """
@pytest.fixture
def dash_duo():
    yield FakeDuo()
"""
        )
        pytester.makepyfile(
            """
            def test_boom(dash_duo):
                assert False
            """
        )
        result = pytester.runpytest()
        result.assert_outcomes(failed=1)
        assert _read_log(pytester) == ["test_boom_call"]

    def test_setup_failure(self, pytester):
        """Snapshot is taken with _setup suffix when a fixture after dash_duo fails."""
        pytester.makeconftest(
            _CONFTEST_HEADER
            + """
@pytest.fixture
def dash_duo():
    yield FakeDuo()

@pytest.fixture
def exploding_fixture():
    raise RuntimeError("setup boom")
"""
        )
        pytester.makepyfile(
            """
            def test_boom(dash_duo, exploding_fixture):
                pass
            """
        )
        result = pytester.runpytest()
        result.assert_outcomes(errors=1)
        assert _read_log(pytester) == ["test_boom_setup"]

    def test_teardown_failure(self, pytester):
        """Snapshot is taken with _teardown suffix when fixture teardown fails."""
        pytester.makeconftest(
            _CONFTEST_HEADER
            + """
@pytest.fixture
def dash_duo():
    yield FakeDuo()

@pytest.fixture
def bad_teardown():
    yield
    raise RuntimeError("teardown boom")
"""
        )
        pytester.makepyfile(
            """
            def test_ok(dash_duo, bad_teardown):
                pass
            """
        )
        result = pytester.runpytest()
        result.assert_outcomes(passed=1, errors=1)
        assert _read_log(pytester) == ["test_ok_teardown"]

    def test_multiple_phases_get_distinct_names(self, pytester):
        """Call and teardown failures produce two snapshots with different names."""
        pytester.makeconftest(
            _CONFTEST_HEADER
            + """
@pytest.fixture
def dash_duo():
    yield FakeDuo()

@pytest.fixture
def bad_teardown():
    yield
    raise RuntimeError("teardown boom")
"""
        )
        pytester.makepyfile(
            """
            def test_double(dash_duo, bad_teardown):
                assert False
            """
        )
        result = pytester.runpytest()
        result.assert_outcomes(failed=1, errors=1)
        log = _read_log(pytester)
        assert "test_double_call" in log
        assert "test_double_teardown" in log
        assert len(log) == 2


class TestSnapshotNotTriggered:
    def test_no_dash_fixture(self, pytester):
        """No snapshot when the test has no Dash fixture."""
        pytester.makeconftest(
            """
import dash.testing.plugin as _plugin
_plugin._installed = True
"""
        )
        pytester.makepyfile(
            """
            def test_plain():
                assert False
            """
        )
        result = pytester.runpytest()
        result.assert_outcomes(failed=1)
        assert _read_log(pytester) == []

    def test_fixture_without_take_snapshot(self, pytester):
        """No snapshot when dash_duo lacks take_snapshot method."""
        pytester.makeconftest(
            """
import pytest
import dash.testing.plugin as _plugin
_plugin._installed = True

class BrokenDuo:
    pass

@pytest.fixture
def dash_duo():
    yield BrokenDuo()
"""
        )
        pytester.makepyfile(
            """
            def test_boom(dash_duo):
                assert False
            """
        )
        result = pytester.runpytest()
        result.assert_outcomes(failed=1)
        assert _read_log(pytester) == []

    def test_passing_test(self, pytester):
        """No snapshot when the test passes."""
        pytester.makeconftest(
            _CONFTEST_HEADER
            + """
@pytest.fixture
def dash_duo():
    yield FakeDuo()
"""
        )
        pytester.makepyfile(
            """
            def test_ok(dash_duo):
                pass
            """
        )
        result = pytester.runpytest()
        result.assert_outcomes(passed=1)
        assert _read_log(pytester) == []


class TestSnapshotExceptionHandling:
    def test_take_snapshot_exception_is_swallowed(self, pytester):
        """If take_snapshot raises, the exception is caught and does not propagate."""
        pytester.makeconftest(
            """
import pytest
import dash.testing.plugin as _plugin
_plugin._installed = True

class ExplodingDuo:
    def take_snapshot(self, name):
        raise OSError("screenshot failed")

@pytest.fixture
def dash_duo():
    yield ExplodingDuo()
"""
        )
        pytester.makepyfile(
            """
            def test_boom(dash_duo):
                assert False
            """
        )
        result = pytester.runpytest("-s")
        result.assert_outcomes(failed=1)
        result.stdout.fnmatch_lines(["*screenshot failed*"])
