"""Deterministic attribution checks for structured AI answers."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path


class InputError(ValueError):
    """A required fixture or answer file could not be interpreted."""


@dataclass(frozen=True)
class Case:
    source_ids: tuple[str, ...]
    require_citations: bool = True


@dataclass(frozen=True)
class Fixtures:
    sources: dict[str, str]
    cases: dict[str, Case]

    @property
    def fingerprint(self) -> str:
        manifest = json.dumps(asdict(self), ensure_ascii=True, sort_keys=True, separators=(",", ":"))
        return sha256(manifest.encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Problem:
    code: str
    citation: int | None = None
    source_id: str | None = None


@dataclass(frozen=True)
class CaseResult:
    id: str
    checked_citations: int
    problems: tuple[Problem, ...]

    @property
    def passed(self) -> bool:
        return not self.problems


@dataclass(frozen=True)
class Audit:
    fixture_sha256: str
    cases: tuple[CaseResult, ...]
    unexpected_answers: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return not self.unexpected_answers and all(case.passed for case in self.cases)

    def report(self) -> dict:
        return {
            "schema_version": 1,
            "fixture_sha256": self.fixture_sha256,
            "passed": self.passed,
            "passed_cases": sum(case.passed for case in self.cases),
            "total_cases": len(self.cases),
            "unexpected_answers": self.unexpected_answers,
            "cases": [asdict(case) | {"passed": case.passed} for case in self.cases],
        }


def _object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def _invalid_constant(value: str):
    raise ValueError(f"invalid JSON constant {value}")


def read_records(path: str | Path) -> dict[str, dict]:
    """Index UTF-8 JSON Lines records by their unique non-empty `id` values."""
    records = {}
    with Path(path).open(encoding="utf-8-sig") as source:
        for number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line, object_pairs_hook=_object, parse_constant=_invalid_constant)
            except ValueError as error:
                raise InputError(f"{path}:{number}: {error}") from error
            identifier = row.get("id") if isinstance(row, dict) else None
            if not isinstance(identifier, str) or not identifier.strip():
                raise InputError(f"{path}:{number}: each record needs a non-empty string id")
            if identifier in records:
                raise InputError(f"{path}:{number}: duplicate id {identifier!r}")
            records[identifier] = row
    return records


def load_fixtures(source_file: str | Path, case_file: str | Path) -> Fixtures:
    sources = {}
    for identifier, row in read_records(source_file).items():
        text = row.get("text")
        if not isinstance(text, str) or not text.strip():
            raise InputError(f"Source {identifier!r} needs non-empty text")
        sources[identifier] = text
    cases = {}
    for identifier, row in read_records(case_file).items():
        allowed = row.get("source_ids")
        required = row.get("require_citations", True)
        if not isinstance(allowed, list) or any(not isinstance(item, str) for item in allowed):
            raise InputError(f"Case {identifier!r} needs an array of source_ids")
        if type(required) is not bool:
            raise InputError(f"Case {identifier!r} needs a boolean require_citations")
        if len(allowed) != len(set(allowed)):
            raise InputError(f"Case {identifier!r} repeats a source id")
        absent = set(allowed) - sources.keys()
        if absent:
            raise InputError(f"Case {identifier!r} references unknown fixture source(s): {sorted(absent)!r}")
        if required and not allowed:
            raise InputError(f"Case {identifier!r} requires citations and must include an allowed source")
        cases[identifier] = Case(tuple(sorted(allowed)), required)
    if not cases:
        raise InputError("At least one fixture case is required")
    return Fixtures(sources, cases)


def _citation_problem(sources: dict[str, str], case: Case, item: object, number: int) -> Problem | None:
    if not isinstance(item, dict) or not isinstance(item.get("source_id"), str):
        return Problem("malformed_citation", number)
    source_id = item["source_id"]
    text = sources.get(source_id)
    if text is None:
        return Problem("unknown_source", number, source_id)
    if source_id not in case.source_ids:
        return Problem("source_outside_case", number, source_id)
    start, end, quote = (item.get(field) for field in ("start", "end", "quote"))
    if type(start) is not int or type(end) is not int or not (0 <= start < end <= len(text)):
        return Problem("invalid_span", number, source_id)
    if not isinstance(quote, str) or not quote.strip():
        return Problem("malformed_quote", number, source_id)
    if text[start:end] != quote:
        return Problem("quote_mismatch", number, source_id)
    return None


def audit(fixtures: Fixtures, answers: dict[str, dict]) -> Audit:
    results = []
    for identifier, case in sorted(fixtures.cases.items()):
        answer = answers.get(identifier)
        if answer is None:
            results.append(CaseResult(identifier, 0, (Problem("missing_answer"),)))
            continue
        problems = []
        content, citations = answer.get("answer"), answer.get("citations")
        if not isinstance(content, str) or not content.strip():
            problems.append(Problem("empty_answer"))
        if not isinstance(citations, list):
            problems.append(Problem("malformed_citations"))
            citations = []
        elif not citations and case.require_citations:
            problems.append(Problem("citation_required"))
        for number, item in enumerate(citations, start=1):
            problem = _citation_problem(fixtures.sources, case, item, number)
            if problem is not None:
                problems.append(problem)
        results.append(CaseResult(identifier, len(citations), tuple(problems)))
    return Audit(fixtures.fingerprint, tuple(results), tuple(sorted(answers.keys() - fixtures.cases.keys())))


def compare(baseline: Audit, candidate: Audit) -> dict:
    """Report regressions and fixes for two runs over the same fixture set."""
    before = {case.id: case.passed for case in baseline.cases}
    after = {case.id: case.passed for case in candidate.cases}
    if baseline.fixture_sha256 != candidate.fixture_sha256 or before.keys() != after.keys():
        raise InputError("Baseline and candidate reports must use the same fixtures")
    regressions = [case for case in sorted(before) if before[case] and not after[case]]
    fixes = [case for case in sorted(before) if not before[case] and after[case]]
    new_unexpected = sorted(set(candidate.unexpected_answers) - set(baseline.unexpected_answers))
    return {
        "schema_version": 1,
        "fixture_sha256": baseline.fixture_sha256,
        "passed": not (regressions or new_unexpected),
        "regressions": regressions,
        "fixes": fixes,
        "new_unexpected_answers": new_unexpected,
        "baseline": baseline.report(),
        "candidate": candidate.report(),
    }
