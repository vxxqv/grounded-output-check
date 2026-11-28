"""CLI for auditing or comparing model outputs against local fixtures."""

import argparse
import json
import sys

from . import InputError, audit, compare, load_fixtures, read_records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify citation sources and quotation spans in structured AI outputs.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, summary in (("audit", "Check one run"), ("compare", "Check two runs for citation regressions")):
        entry = commands.add_parser(name, help=summary)
        entry.add_argument("--sources", required=True, help="local source records (JSON Lines)")
        entry.add_argument("--cases", required=True, help="fixture case definitions (JSON Lines)")
        entry.add_argument("--format", choices=("text", "json"), default="text")
        if name == "audit":
            entry.add_argument("--answers", required=True, help="model answers (JSON Lines)")
        else:
            entry.add_argument("--baseline", required=True, help="baseline model answers (JSON Lines)")
            entry.add_argument("--candidate", required=True, help="candidate model answers (JSON Lines)")
    args = parser.parse_args(argv)
    try:
        fixtures = load_fixtures(args.sources, args.cases)
        if args.command == "audit":
            report = audit(fixtures, read_records(args.answers)).report()
        else:
            report = compare(audit(fixtures, read_records(args.baseline)), audit(fixtures, read_records(args.candidate)))
    except (InputError, OSError, UnicodeError) as error:
        print(f"Input error: {error}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        outcome = "PASS" if report["passed"] else "FAIL"
        if args.command == "compare":
            print(f"{outcome} | {len(report['regressions'])} regressions | {len(report['fixes'])} fixes")
            for identifier in report["regressions"]:
                print(f"  regression {identifier!r}")
            for identifier in report["new_unexpected_answers"]:
                print(f"  new unexpected answer {identifier!r}")
        else:
            print(f"{outcome} | {report['passed_cases']}/{report['total_cases']} cases passed")
            for case in report["cases"]:
                for problem in case["problems"]:
                    number = f" citation {problem['citation']}" if problem["citation"] else ""
                    print(f"  case {case['id']!r}{number}: {problem['code']}")
            for identifier in report["unexpected_answers"]:
                print(f"  unexpected answer {identifier!r}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
