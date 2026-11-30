import unittest
from scripts.phase5dy_resq_programtest_runtime import (
    EXPECTED_TESTS, parse_test_output, SUMMARY, TEST_LINE,
)


class ProgramTestRuntimeTests(unittest.TestCase):
    def test_expected_suite_contains_all_pinned_runtime_tests(self):
        self.assertEqual(len(EXPECTED_TESTS), 31)

    def test_parse_all_expected_tests_and_summaries(self):
        names = sorted(EXPECTED_TESTS)
        log = "\n".join(f"test {name} ... ok" for name in names)
        log += "\ntest result: ok. 31 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out;"
        result = parse_test_output(log)
        self.assertEqual(result["expected_tests_observed"], 31)
        self.assertEqual(result["passed"], 31)
        self.assertEqual(result["failed"], 0)
        self.assertEqual(result["missing_expected_tests"], [])

    def test_missing_expected_test_is_visible(self):
        log = "test test_record_delivery_happy_path ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;"
        result = parse_test_output(log)
        self.assertEqual(result["expected_tests_observed"], 1)
        self.assertEqual(len(result["missing_expected_tests"]), 30)

    def test_failed_test_is_not_reported_as_pass(self):
        log = "test test_record_delivery_happy_path ... FAILED\ntest result: FAILED. 0 passed; 1 failed; 0 ignored;"
        result = parse_test_output(log)
        self.assertEqual(result["failed_test_lines"], 1)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(result["passed"], 0)


if __name__ == "__main__":
    unittest.main()
