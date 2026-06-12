from unittest.mock import patch, MagicMock
import os
import sys

import pytest

# Allow importing the script from the repo root.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
from rerun_failed_tests import parse_test_results, rerun_failed_tests


# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

BASIC_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<testsuite name="suite" tests="3" errors="0" failures="1">
  <testcase classname="tests.integration.test_foo" name="test_pass" time="0.1"/>
  <testcase classname="tests.integration.test_foo" name="test_fail" time="0.2">
    <failure message="assert False">AssertionError</failure>
  </testcase>
  <testcase classname="tests.integration.test_bar" name="test_also_pass" time="0.05"/>
</testsuite>
"""

ERROR_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<testsuite name="suite" tests="2" errors="1" failures="0">
  <testcase classname="tests.integration.test_setup" name="test_broken" time="0.0">
    <error message="fixture not found">FixtureNotFound</error>
  </testcase>
  <testcase classname="tests.integration.test_setup" name="test_ok" time="0.1"/>
</testsuite>
"""

MIXED_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<testsuite name="suite" tests="3" errors="1" failures="1">
  <testcase classname="tests.test_a" name="test_fail" time="0.1">
    <failure message="oops">fail</failure>
  </testcase>
  <testcase classname="tests.test_b" name="test_err" time="0.0">
    <error message="boom">err</error>
  </testcase>
  <testcase classname="tests.test_c" name="test_ok" time="0.1"/>
</testsuite>
"""

PARAM_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<testsuite name="suite" tests="1" errors="0" failures="1">
  <testcase classname="tests.integration.test_param"
            name="test_func[hello world-42]" time="0.1">
    <failure message="assert False">fail</failure>
  </testcase>
</testsuite>
"""

ALL_PASSED_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<testsuite name="suite" tests="2" errors="0" failures="0">
  <testcase classname="tests.test_ok" name="test_a" time="0.1"/>
  <testcase classname="tests.test_ok" name="test_b" time="0.1"/>
</testsuite>
"""


def _write_xml(tmp_path, content, name="junit.xml"):
    p = tmp_path / name
    p.write_text(content, encoding="utf-8")
    return str(p)


# ---------------------------------------------------------------------------
# parse_test_results
# ---------------------------------------------------------------------------


class TestParseTestResults:
    def test_parse_failure(self, tmp_path):
        path = _write_xml(tmp_path, BASIC_XML)
        result = parse_test_results(path)
        expected = os.path.join("tests", "integration", "test_foo.py") + "::test_fail"
        assert result == [expected]

    def test_parse_error(self, tmp_path):
        path = _write_xml(tmp_path, ERROR_XML)
        result = parse_test_results(path)
        expected = os.path.join("tests", "integration", "test_setup.py") + "::test_broken"
        assert result == [expected]

    def test_parse_failure_and_error(self, tmp_path):
        path = _write_xml(tmp_path, MIXED_XML)
        result = parse_test_results(path)
        assert len(result) == 2
        assert os.path.join("tests", "test_a.py") + "::test_fail" in result
        assert os.path.join("tests", "test_b.py") + "::test_err" in result

    def test_parse_all_passed(self, tmp_path):
        path = _write_xml(tmp_path, ALL_PASSED_XML)
        result = parse_test_results(path)
        assert result == []

    def test_parse_parametrized(self, tmp_path):
        path = _write_xml(tmp_path, PARAM_XML)
        result = parse_test_results(path)
        assert len(result) == 1
        # The full parameterized name with brackets and spaces must be preserved.
        nodeid = result[0]
        assert "test_func[hello world-42]" in nodeid
        assert nodeid.endswith("::test_func[hello world-42]")

    def test_file_not_found(self, tmp_path):
        bogus = str(tmp_path / "does_not_exist.xml")
        with pytest.raises(FileNotFoundError, match="Test report not found"):
            parse_test_results(bogus)


# ---------------------------------------------------------------------------
# rerun_failed_tests
# ---------------------------------------------------------------------------


class TestRerunFailedTests:
    def test_rerun_calls_pytest_with_list(self):
        failed = [
            os.path.join("tests", "test_a.py") + "::test_x",
            os.path.join("tests", "test_b.py") + "::test_y[param]",
        ]
        mock_result = MagicMock(returncode=1, stdout="out", stderr="err")

        with patch("rerun_failed_tests.subprocess.run", return_value=mock_result) as mock_run:
            result = rerun_failed_tests(failed)

        mock_run.assert_called_once()
        args = mock_run.call_args
        cmd = args[0][0]
        # Must be a list, not a string.
        assert isinstance(cmd, list)
        # Must use sys.executable -m pytest.
        assert cmd[0] == sys.executable
        assert cmd[1] == "-m"
        assert cmd[2] == "pytest"
        assert "--headless" in cmd
        # Each nodeid must be a separate list element — no shell splitting.
        for nodeid in failed:
            assert nodeid in cmd
        assert result is mock_result

    def test_rerun_empty_list(self):
        with patch("rerun_failed_tests.subprocess.run") as mock_run:
            result = rerun_failed_tests([])

        mock_run.assert_not_called()
        assert result is None

    def test_rerun_shell_false(self):
        """Ensure subprocess.run is NOT called with shell=True."""
        failed = [os.path.join("tests", "test_a.py") + "::test_x"]
        mock_result = MagicMock(returncode=0, stdout="", stderr="")

        with patch("rerun_failed_tests.subprocess.run", return_value=mock_result) as mock_run:
            rerun_failed_tests(failed)

        kwargs = mock_run.call_args[1]
        assert kwargs.get("shell") is not True
