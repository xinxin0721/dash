"""Tests for dash.testing.plugin screenshot hook (pytest_runtest_makereport).

Uses pytest's ``pytester`` fixture to run real subprocess tests that exercise
the plugin hook end-to-end.  A mock fixture with a ``take_snapshot`` method
stands in for the real dash_duo / dash_br / dashr / dashjl fixtures so that
tests run without a browser.
"""

import json

import pytest

pytest_plugins = ["pytester"]

DASH_FIXTURE_NAMES = ("dash_duo", "dash_br", "dashr", "dashjl", "dash_duo_mp")


def _log_path(pytester):
    """Return the absolute path for the snapshot log file inside pytester's dir."""
    return str(pytester.path / "snapshot_log.json")


def _make_mock_fixture(pytester, fixture_name="dash_duo", *, teardown_fail=False):
    """Create a conftest with a mock fixture that records ``take_snapshot`` calls.

    If *teardown_fail* is True the mock's ``__exit__`` raises, simulating a
    teardown-phase error.
    """
    lp = _log_path(pytester)
    exit_body = (
        'raise RuntimeError("teardown exploded")'
        if teardown_fail
        else "pass"
    )
    pytester.makeconftest(
        f"""
import json

import pytest


class MockDashFixture:
    def take_snapshot(self, name):
        with open({lp!r}, "a") as f:
            f.write(json.dumps({{"name": name}}) + "\\n")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        {exit_body}


@pytest.fixture
def {fixture_name}():
    with MockDashFixture() as f:
        yield f
"""
    )


def _read_snapshot_log(pytester):
    """Return the list of snapshot-name strings, or [] if the log is absent."""
    log_path = pytester.path / "snapshot_log.json"
    if not log_path.exists():
        return []
    return [json.loads(line)["name"] for line in log_path.read_text().splitlines()]


# ---------------------------------------------------------------------------
# call-phase failure
# ---------------------------------------------------------------------------


def test_call_failure_triggers_snapshot(pytester):
    """A failure inside the test body should produce a ``*_call`` snapshot."""
    _make_mock_fixture(pytester)
    pytester.makepyfile(
        """
def test_fail_call(dash_duo):
    assert False, "body failure"
"""
    )
    result = pytester.runpytest("-v")
    result.assert_outcomes(failed=1)

    snaps = _read_snapshot_log(pytester)
    assert len(snaps) == 1
    assert snaps[0] == "test_fail_call_call"


# ---------------------------------------------------------------------------
# setup-phase failure
# ---------------------------------------------------------------------------


def test_setup_failure_triggers_snapshot(pytester):
    """An error during fixture setup should produce a ``*_setup`` snapshot.

    The dash fixture itself is created successfully (so ``take_snapshot``
    exists), then a second fixture that depends on it raises to simulate a
    setup-phase error.  Both fixtures live in the same conftest to avoid
    ``makeconftest`` overwriting the first one.
    """
    lp = _log_path(pytester)
    pytester.makeconftest(
        f"""
import json

import pytest


class MockDashFixture:
    def take_snapshot(self, name):
        with open({lp!r}, "a") as f:
            f.write(json.dumps({{"name": name}}) + "\\n")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


@pytest.fixture
def dash_duo():
    with MockDashFixture() as f:
        yield f


@pytest.fixture(autouse=True)
def _blow_up_setup(dash_duo):
    # dash_duo is already in funcargs; now raise to fail setup
    raise RuntimeError("setup exploded")
"""
    )
    pytester.makepyfile(
        """
def test_fail_setup(dash_duo):
    pass
"""
    )
    result = pytester.runpytest("-v")
    result.assert_outcomes(errors=1)

    snaps = _read_snapshot_log(pytester)
    assert len(snaps) == 1
    assert snaps[0] == "test_fail_setup_setup"


# ---------------------------------------------------------------------------
# teardown-phase failure
# ---------------------------------------------------------------------------


def test_teardown_failure_triggers_snapshot(pytester):
    """An error during fixture teardown should produce a ``*_teardown`` snapshot.

    The mock's ``__exit__`` raises.  The fixture object is already in
    ``item.funcargs`` and already has ``take_snapshot``, so the hook fires.
    """
    _make_mock_fixture(pytester, teardown_fail=True)
    pytester.makepyfile(
        """
def test_fail_teardown(dash_duo):
    pass  # test body passes; teardown blows up
"""
    )
    result = pytester.runpytest("-v")
    result.assert_outcomes(passed=1, errors=1)

    snaps = _read_snapshot_log(pytester)
    assert len(snaps) == 1
    assert snaps[0] == "test_fail_teardown_teardown"


# ---------------------------------------------------------------------------
# no snapshot on success
# ---------------------------------------------------------------------------


def test_no_snapshot_on_pass(pytester):
    """A passing test must not trigger any snapshot."""
    _make_mock_fixture(pytester)
    pytester.makepyfile(
        """
def test_pass(dash_duo):
    assert True
"""
    )
    result = pytester.runpytest("-v")
    result.assert_outcomes(passed=1)

    assert _read_snapshot_log(pytester) == []


# ---------------------------------------------------------------------------
# non-dash fixtures are ignored
# ---------------------------------------------------------------------------


def test_non_dash_fixture_no_snapshot(pytester):
    """A fixture without ``take_snapshot`` must not trigger screenshot logic."""
    pytester.makeconftest(
        """
import pytest

@pytest.fixture
def my_fixture():
    return 42
"""
    )
    pytester.makepyfile(
        """
def test_fail_non_dash(my_fixture):
    assert False, "not a dash fixture"
"""
    )
    result = pytester.runpytest("-v")
    result.assert_outcomes(failed=1)

    assert _read_snapshot_log(pytester) == []


# ---------------------------------------------------------------------------
# multiple-phase failures produce distinct snapshots
# ---------------------------------------------------------------------------


def test_multi_phase_failures_produce_distinct_snapshots(pytester):
    """When both the test body and teardown fail, each gets its own snapshot."""
    _make_mock_fixture(pytester, teardown_fail=True)
    pytester.makepyfile(
        """
def test_multi_fail(dash_duo):
    assert False, "body failed"
"""
    )
    result = pytester.runpytest("-v")
    result.assert_outcomes(failed=1, errors=1)

    snaps = _read_snapshot_log(pytester)
    assert len(snaps) == 2
    assert "test_multi_fail_call" in snaps
    assert "test_multi_fail_teardown" in snaps


# ---------------------------------------------------------------------------
# all recognised dash fixture names trigger snapshots
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("fixture_name", list(DASH_FIXTURE_NAMES))
def test_all_dash_fixture_names_trigger_snapshot(pytester, fixture_name):
    """Every dash-like fixture name should trigger a snapshot on failure."""
    _make_mock_fixture(pytester, fixture_name=fixture_name)
    pytester.makepyfile(
        f"""
def test_dash_fixture_fail({fixture_name}):
    assert False
"""
    )
    result = pytester.runpytest("-v")
    result.assert_outcomes(failed=1)

    snaps = _read_snapshot_log(pytester)
    assert len(snaps) == 1
    assert snaps[0] == "test_dash_fixture_fail_call"


# ---------------------------------------------------------------------------
# snapshot call exception is swallowed
# ---------------------------------------------------------------------------


def test_snapshot_exception_is_swallowed(pytester):
    """If take_snapshot itself raises, the test outcome must not be affected."""
    pytester.makeconftest(
        """
import pytest


class BrokenSnapshotFixture:
    def take_snapshot(self, name):
        raise OSError("disk full")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


@pytest.fixture
def dash_duo():
    with BrokenSnapshotFixture() as f:
        yield f
"""
    )
    pytester.makepyfile(
        """
def test_broken_snapshot(dash_duo):
    assert False
"""
    )
    result = pytester.runpytest("-v")
    # The test should still be reported as failed (not error)
    result.assert_outcomes(failed=1)
