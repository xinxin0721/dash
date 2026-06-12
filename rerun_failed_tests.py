import sys
import xml.etree.ElementTree as ET
import subprocess


def _build_nodeid(classname, name):
    """Convert JUnit XML classname and test name to a pytest node ID.

    classname is a dotted module path, optionally followed by class names
    (CamelCase segments). Examples:
        "tests.unit.test_foo" + "test_bar"
            -> "tests/unit/test_foo.py::test_bar"
        "tests.unit.test_foo.TestClass" + "test_bar"
            -> "tests/unit/test_foo.py::TestClass::test_bar"
    """
    if not classname:
        return name
    parts = classname.split(".")
    module_parts = []
    class_parts = []
    for i, part in enumerate(parts):
        if part and part[0].isupper() and module_parts:
            class_parts = parts[i:]
            break
        module_parts.append(part)
    file_path = "/".join(module_parts) + ".py"
    components = [file_path] + class_parts + [name]
    return "::".join(components)


def parse_test_results(file_path):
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
            failed_tests.append(_build_nodeid(classname, name))
    return failed_tests


def rerun_failed_tests(failed_tests):
    if failed_tests:
        print("Initial failed tests:", failed_tests)
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "--headless"] + failed_tests,
            capture_output=True,
            text=True,
        )
        print(result.stdout)
        print(result.stderr)
        return result
    else:
        print("All tests passed.")
        return None


if __name__ == "__main__":
    report_path = "test-reports/junit_intg.xml"
    try:
        failed = parse_test_results(report_path)
    except FileNotFoundError:
        print(f"Report file not found: {report_path}")
        sys.exit(1)
    result = rerun_failed_tests(failed)
    if result is not None:
        sys.exit(result.returncode)
