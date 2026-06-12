import os
import subprocess
import sys
import xml.etree.ElementTree as ET


def parse_test_results(file_path):
    """Parse a JUnit XML file and return a list of failed pytest nodeids.

    Collects testcases that contain either a <failure> or <error> child
    element, and constructs the pytest nodeid from the ``classname`` and
    ``name`` attributes (e.g. ``tests/test_foo.py::test_bar[param]``).

    Raises:
        FileNotFoundError: if *file_path* does not exist.
    """
    if not os.path.isfile(file_path):
        raise FileNotFoundError(
            f"Test report not found: {file_path}"
        )

    tree = ET.parse(file_path)
    root = tree.getroot()

    failed_tests = []
    for testcase in root.iter("testcase"):
        if (
            testcase.find("failure") is not None
            or testcase.find("error") is not None
        ):
            classname = testcase.get("classname", "")
            name = testcase.get("name", "")
            # Convert dotted module path to file path and build nodeid.
            # e.g. "tests.integration.test_foo" -> "tests/integration/test_foo.py"
            module_path = classname.replace(".", os.sep) + ".py"
            nodeid = f"{module_path}::{name}"
            failed_tests.append(nodeid)

    return failed_tests


def rerun_failed_tests(failed_tests):
    """Re-run *failed_tests* via pytest and return the CompletedProcess.

    Returns ``None`` when *failed_tests* is empty.
    """
    if not failed_tests:
        print("All tests passed.")
        return None

    print("Initial failed tests:", failed_tests)
    cmd = [sys.executable, "-m", "pytest", "--headless"] + failed_tests
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(result.stdout)
    print(result.stderr)
    return result


if __name__ == "__main__":
    report_path = "test-reports/junit_intg.xml"

    try:
        failed_tests = parse_test_results(report_path)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)

    result = rerun_failed_tests(failed_tests)
    if result is not None:
        sys.exit(result.returncode)
