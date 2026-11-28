import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from grounded_output_check import Case, Fixtures, InputError, audit, compare, load_fixtures, read_records


class CitationTest(unittest.TestCase):
    def setUp(self):
        self.sources = {"a": "🌱 grows in soil.", "b": "This source was withheld."}
        self.fixture = Fixtures(self.sources, {"one": Case(("a",)), "two": Case((), False)})
        self.valid_citation = {"source_id": "a", "start": 2, "end": 7, "quote": "grows"}
        self.answers = {
            "one": {"answer": "It grows.", "citations": [self.valid_citation]},
            "two": {"answer": "No source was provided.", "citations": []},
        }

    def result_with(self, **change):
        changed = {**self.answers, "one": {"answer": "It grows.", "citations": [self.valid_citation | change]}}
        return audit(self.fixture, changed).cases[0].problems

    def test_exact_unicode_code_point_span_and_abstention(self):
        result = audit(self.fixture, self.answers)
        self.assertTrue(result.passed)
        self.assertEqual(result.report()["passed_cases"], 2)
        self.assertEqual(self.result_with(start=3, end=8)[0].code, "quote_mismatch")

    def test_source_must_exist_and_be_allowed_for_the_case(self):
        self.assertEqual(self.result_with(source_id="imaginary")[0].code, "unknown_source")
        self.assertEqual(self.result_with(source_id="b", start=0, end=4, quote="This")[0].code, "source_outside_case")

    def test_invalid_spans_and_quotes_are_rejected(self):
        for change in ({"start": True}, {"end": -1}, {"end": 100}, {"start": 2.0}, {"start": 8, "end": 3}):
            with self.subTest(change=change):
                self.assertEqual(self.result_with(**change)[0].code, "invalid_span")
        self.assertEqual(self.result_with(quote=" ")[0].code, "malformed_quote")
        self.assertEqual(self.result_with(quote="growing")[0].code, "quote_mismatch")

    def test_citation_requirements_and_bad_answer_shape(self):
        result = audit(self.fixture, {"one": {"answer": "", "citations": []}, "two": {"answer": "Missing", "citations": 42}})
        self.assertEqual([p.code for p in result.cases[0].problems], ["empty_answer", "citation_required"])
        self.assertEqual(result.cases[1].problems[0].code, "malformed_citations")

    def test_missing_and_unexpected_cases_are_reported(self):
        result = audit(self.fixture, {"three": {"answer": "Unexpected", "citations": []}})
        self.assertEqual(result.unexpected_answers, ("three",))
        self.assertTrue(all(case.problems[0].code == "missing_answer" for case in result.cases))

    def test_regressions_fixes_and_new_unexpected_answers(self):
        good = audit(self.fixture, self.answers)
        broken = audit(self.fixture, {"two": self.answers["two"], "extra": self.answers["two"]})
        result = compare(good, broken)
        self.assertFalse(result["passed"])
        self.assertEqual(result["regressions"], ["one"])
        self.assertEqual(result["new_unexpected_answers"], ["extra"])
        self.assertEqual(compare(broken, good)["fixes"], ["one"])
        self.assertTrue(compare(broken, broken)["passed"])

    def test_fingerprint_ignores_record_order_and_changes_with_source_text(self):
        reordered = Fixtures(dict(reversed(self.sources.items())), dict(reversed(self.fixture.cases.items())))
        self.assertEqual(reordered.fingerprint, self.fixture.fingerprint)
        altered = Fixtures({**self.sources, "a": "Changed"}, self.fixture.cases)
        with self.assertRaisesRegex(InputError, "same fixtures"):
            compare(audit(self.fixture, self.answers), audit(altered, self.answers))


class InputAndCliTest(unittest.TestCase):
    def test_duplicate_ids_and_json_fields_are_input_errors(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "records.jsonl"
            path.write_text('{"id":"a"}\n{"id":"a"}\n', encoding="utf-8-sig")
            with self.assertRaisesRegex(InputError, "duplicate id"):
                read_records(path)
            path.write_text('{"id":"a","id":"b"}\n', encoding="utf-8")
            with self.assertRaisesRegex(InputError, "duplicate JSON field"):
                read_records(path)

    def test_case_configuration_requires_existing_sources_and_boolean_setting(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            sources, cases = root / "sources.jsonl", root / "cases.jsonl"
            sources.write_text('{"id":"a","text":"good"}\n', encoding="utf-8")
            cases.write_text('{"id":"case","source_ids":["absent"]}\n', encoding="utf-8")
            with self.assertRaisesRegex(InputError, "unknown fixture source"):
                load_fixtures(sources, cases)
            cases.write_text('{"id":"case","source_ids":["a"],"require_citations":0}\n', encoding="utf-8")
            with self.assertRaisesRegex(InputError, "boolean"):
                load_fixtures(sources, cases)

    def test_installed_cli_example_and_exit_codes(self):
        root = Path(__file__).resolve().parents[1]
        fixture = ["--sources", "examples/sources.jsonl", "--cases", "examples/cases.jsonl"]
        command = [sys.executable, "-m", "grounded_output_check"]
        result = subprocess.run(command + ["audit", *fixture, "--answers", "examples/baseline.jsonl", "--format", "json"],
                                cwd=root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["passed_cases"], 3)
        result = subprocess.run(command + ["compare", *fixture, "--baseline", "examples/baseline.jsonl",
                              "--candidate", "examples/candidate.jsonl", "--format", "json"],
                              cwd=root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["regressions"], ["cache-window", "warm-build"])
        result = subprocess.run(command + ["audit", *fixture, "--answers", "examples/missing.jsonl"],
                                cwd=root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Input error", result.stderr)
