import sys
import textwrap
from unittest import mock

import pytest

from rerun_failed_tests import _build_nodeid, parse_test_results, rerun_failed_tests


# ---------------------------------------------------------------------------
# _build_nodeid
# ---------------------------------------------------------------------------


class TestBuildNodeid:
    def test_simple_module(self):
        nodeid = _build_nodeid("tests.unit.test_foo", "test_bar")
        assert nodeid == "tests/unit/test_foo.py::test_bar"

    def test_with_class(self):
        nodeid = _build_nodeid("tests.unit.test_foo.TestClass", "test_bar")
        assert nodeid == "tests/unit/test_foo.py::TestClass::test_bar"

    def test_nested_class(self):
        nodeid = _build_nodeid(
            "tests.unit.test_foo.TestOuter.TestInner", "test_bar"
        )
        assert nodeid == "tests/unit/test_foo.py::TestOuter::TestInner::test_bar"

    def test_parameterized_name_with_brackets(self):
        nodeid = _build_nodeid(
            "tests.integration.test_cb", "test_func[param1-param2]"
        )
        assert nodeid == "tests/integration/test_cb.py::test_func[param1-param2]"

    def test_parameterized_name_with_spaces(self):
        nodeid = _build_nodeid(
            "tests.integration.test_cb", "test_func[hello world]"
        )
        assert nodeid == "tests/integration/test_cb.py::test_func[hello world]"

    def test_empty_classname(self):
        assert _build_nodeid("", "test_bar") == "test_bar"

    def test_single_module(self):
        assert _build_nodeid("test_foo", "test_bar") == "test_foo.py::test_bar"


# ---------------------------------------------------------------------------
# parse_test_results
# ---------------------------------------------------------------------------

JUNIT_FAILURE_ONLY = textwrap.dedent("""\
    <?xml version="1.0" ?>
    <testsuite tests="2" failures="1" errors="0">
      <testcase classname="tests.integration.test_cb" name="test_pass"/>
      <testcase classname="tests.integration.test_cb" name="test_fail">
        <failure message="AssertionError">assert 1 == 2</failure>
      </testcase>
    </testsuite>
""")

JUNIT_ERROR_ONLY = textwrap.dedent("""\
    <?xml version="1.0" ?>
    <testsuite tests="2" failures="0" errors="1">
      <testcase classname="tests.integration.test_cb" name="test_pass"/>
      <testcase classname="tests.integration.test_collect" name="test_setup_boom">
        <error message="collection error">ImportError</error>
      </testcase>
    </testsuite>
""")

JUNIT_FAILURE_AND_ERROR = textwrap.dedent("""\
    <?xml version="1.0" ?>
    <testsuite tests="3" failures="1" errors="1">
      <testcase classname="tests.integration.test_cb" name="test_fail">
        <failure message="AssertionError">assert False</failure>
      </testcase>
      <testcase classname="tests.integration.test_collect" name="test_setup_boom">
        <error message="ImportError">cannot import</error>
      </testcase>
      <testcase classname="tests.integration.test_cb" name="test_pass"/>
    </testsuite>
""")

JUNIT_ALL_PASSED = textwrap.dedent("""\
    <?xml version="1.0" ?>
    <testsuite tests="2" failures="0" errors="0">
      <testcase classname="tests.unit.test_foo" name="test_a"/>
      <testcase classname="tests.unit.test_foo" name="test_b"/>
    </testsuite>
""")

JUNIT_PARAMETERIZED = textwrap.dedent("""\
    <?xml version="1.0" ?>
    <testsuite tests="1" failures="1" errors="0">
      <testcase classname="tests.integration.test_cb" name="test_func[with spaces (and parens)]">
        <failure message="failed">boom</failure>
      </testcase>
    </testsuite>
""")

JUNIT_NESTED_TESTSUITES = textwrap.dedent("""\
    <?xml version="1.0" ?>
    <testsuites>
      <testsuite tests="1" failures="1" errors="1">
        <testcase classname="tests.unit.test_a" name="test_fail">
          <failure message="fail"/>
        </testcase>
        <testcase classname="tests.unit.test_b" name="test_err">
          <error message="err"/>
        </testcase>
      </testsuite>
    </testsuites>
""")


class TestParseTestResults:
    def test_failure_detected(self, tmp_path):
        xml_file = tmp_path / "report.xml"
        xml_file.write_text(JUNIT_FAILURE_ONLY)
        result = parse_test_results(str(xml_file))
        assert result == ["tests/integration/test_cb.py::test_fail"]

    def test_error_detected(self, tmp_path):
        xml_file = tmp_path / "report.xml"
        xml_file.write_text(JUNIT_ERROR_ONLY)
        result = parse_test_results(str(xml_file))
        assert result == ["tests/integration/test_collect.py::test_setup_boom"]

    def test_failure_and_error(self, tmp_path):
        xml_file = tmp_path / "report.xml"
        xml_file.write_text(JUNIT_FAILURE_AND_ERROR)
        result = parse_test_results(str(xml_file))
        assert result == [
            "tests/integration/test_cb.py::test_fail",
            "tests/integration/test_collect.py::test_setup_boom",
        ]

    def test_all_passed(self, tmp_path):
        xml_file = tmp_path / "report.xml"
        xml_file.write_text(JUNIT_ALL_PASSED)
        result = parse_test_results(str(xml_file))
        assert result == []

    def test_parameterized_name(self, tmp_path):
        xml_file = tmp_path / "report.xml"
        xml_file.write_text(JUNIT_PARAMETERIZED)
        result = parse_test_results(str(xml_file))
        assert result == [
            "tests/integration/test_cb.py::test_func[with spaces (and parens)]"
        ]

    def test_nested_testsuites(self, tmp_path):
        xml_file = tmp_path / "report.xml"
        xml_file.write_text(JUNIT_NESTED_TESTSUITES)
        result = parse_test_results(str(xml_file))
        assert result == [
            "tests/unit/test_a.py::test_fail",
            "tests/unit/test_b.py::test_err",
        ]

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            parse_test_results("/nonexistent/path/report.xml")


# ---------------------------------------------------------------------------
# rerun_failed_tests
# ---------------------------------------------------------------------------


class TestRerunFailedTests:
    def test_no_failures_prints_all_passed(self, capsys):
        result = rerun_failed_tests([])
        assert result is None
        assert "All tests passed." in capsys.readouterr().out

    def test_calls_subprocess_with_list(self):
        fake_result = mock.Mock(stdout="ok\n", stderr="", returncode=0)
        with mock.patch("rerun_failed_tests.subprocess.run", return_value=fake_result) as mock_run:
            result = rerun_failed_tests(["tests/unit/test_foo.py::test_bar"])
            mock_run.assert_called_once()
            args = mock_run.call_args
            cmd = args[0][0]
            assert isinstance(cmd, list), "subprocess.run must be called with a list, not a string"
            assert cmd[0] == sys.executable
            assert cmd[1:3] == ["-m", "pytest"]
            assert "--headless" in cmd
            assert "tests/unit/test_foo.py::test_bar" in cmd
            # shell=True must NOT be used
            assert args[1].get("shell", False) is False

    def test_returns_subprocess_result(self):
        fake_result = mock.Mock(stdout="", stderr="", returncode=1)
        with mock.patch("rerun_failed_tests.subprocess.run", return_value=fake_result):
            result = rerun_failed_tests(["tests/unit/test_foo.py::test_a"])
            assert result is fake_result

    def test_parameterized_names_not_split(self):
        """Parameterized names with spaces/brackets must be passed as single list elements."""
        fake_result = mock.Mock(stdout="", stderr="", returncode=0)
        names = [
            "tests/integration/test_cb.py::test_func[with spaces]",
            "tests/integration/test_cb.py::test_func[a (b)]",
        ]
        with mock.patch("rerun_failed_tests.subprocess.run", return_value=fake_result) as mock_run:
            rerun_failed_tests(names)
            cmd = mock_run.call_args[0][0]
            # Each nodeid must appear as a separate, intact element
            for name in names:
                assert name in cmd
