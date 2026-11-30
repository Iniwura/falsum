import unittest
from scripts.phase5dy_resq_programtest_runtime import (
    EXPECTED_TESTS, PHASE5DY_EXPECTED_TESTS, expected_suite_passed, parse_test_output, SUMMARY, TEST_LINE,
)


class ProgramTestRuntimeTests(unittest.TestCase):
    def test_expected_suite_contains_all_pinned_runtime_tests(self):
        self.assertEqual(len(EXPECTED_TESTS), 31)
        self.assertEqual(len(PHASE5DY_EXPECTED_TESTS), 32)

    def test_parse_all_expected_tests_and_summaries(self):
        names = sorted(PHASE5DY_EXPECTED_TESTS)
        log = "\n".join(f"test {name} ... ok" for name in names)
        log += "\ntest result: ok. 32 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out;"
        result = parse_test_output(log, expected_tests=PHASE5DY_EXPECTED_TESTS)
        self.assertEqual(result["expected_tests_observed"], 32)
        self.assertEqual(result["expected_tests_passed"], 32)
        self.assertEqual(result["expected_tests_not_passed"], [])
        self.assertEqual(result["passed"], 32)
        self.assertEqual(result["failed"], 0)
        self.assertEqual(result["ignored"], 0)
        self.assertTrue(expected_suite_passed(result, PHASE5DY_EXPECTED_TESTS))
        self.assertEqual(result["missing_expected_tests"], [])

    def test_missing_expected_test_is_visible(self):
        log = "test test_record_delivery_happy_path ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;"
        result = parse_test_output(log, expected_tests=PHASE5DY_EXPECTED_TESTS)
        self.assertEqual(result["expected_tests_observed"], 1)
        self.assertEqual(result["expected_tests_passed"], 1)
        self.assertEqual(len(result["missing_expected_tests"]), 31)
        self.assertEqual(len(result["expected_tests_not_passed"]), 31)
        self.assertFalse(expected_suite_passed(result, PHASE5DY_EXPECTED_TESTS))

    def test_failed_test_is_not_reported_as_pass(self):
        log = "test test_record_delivery_happy_path ... FAILED\ntest result: FAILED. 0 passed; 1 failed; 0 ignored;"
        result = parse_test_output(log, expected_tests=PHASE5DY_EXPECTED_TESTS)
        self.assertEqual(result["failed_test_lines"], 1)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(result["passed"], 0)


    def test_ignored_expected_test_fails_even_when_aggregate_passes(self):
        names = sorted(PHASE5DY_EXPECTED_TESTS)
        log = "\n".join(f"test {name} ... ok" for name in names[1:])
        log += f"\ntest {names[0]} ... ignored"
        log += "\ntest result: ok. 42 passed; 0 failed; 1 ignored;"
        result = parse_test_output(log, expected_tests=PHASE5DY_EXPECTED_TESTS)
        self.assertEqual(result["expected_tests_observed"], 32)
        self.assertEqual(result["expected_tests_passed"], 31)
        self.assertEqual(result["expected_tests_ignored"], 1)
        self.assertEqual(result["expected_tests_not_passed"], [names[0]])
        self.assertFalse(expected_suite_passed(result, PHASE5DY_EXPECTED_TESTS))

    def test_duplicate_expected_test_does_not_count_as_pass(self):
        names = sorted(PHASE5DY_EXPECTED_TESTS)
        log = "\n".join(f"test {name} ... ok" for name in names)
        log += f"\ntest {names[0]} ... ok"
        log += "\ntest result: ok. 33 passed; 0 failed; 0 ignored;"
        result = parse_test_output(log, expected_tests=PHASE5DY_EXPECTED_TESTS)
        self.assertEqual(result["expected_tests_observed"], 32)
        self.assertEqual(result["expected_tests_passed"], 31)
        self.assertEqual(result["expected_test_duplicate_names"], [names[0]])
        self.assertFalse(expected_suite_passed(result, PHASE5DY_EXPECTED_TESTS))
if __name__ == "__main__":
    unittest.main()
