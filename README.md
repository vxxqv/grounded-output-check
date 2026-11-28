# Grounded Output Check

[![CI](https://github.com/vxxqv/grounded-output-check/actions/workflows/ci.yml/badge.svg)](https://github.com/vxxqv/grounded-output-check/actions/workflows/ci.yml)

Find broken citations in AI answers before a prompt, model, or retrieval change ships. The checker looks for sources the model actually received and verifies quotations against exact character spans. It runs offline with Python 3.11 or newer and has no runtime dependencies.

## Try it

```bash
git clone https://github.com/vxxqv/grounded-output-check.git
cd grounded-output-check
python -m pip install .
grounded-output-check audit --sources examples/sources.jsonl --cases examples/cases.jsonl --answers examples/baseline.jsonl
```

```text
PASS | 3/3 cases passed
```

Compare the baseline with the included candidate to see two regressions. One answer quotes a real document that was outside its retrieved context. The other changes the unit inside a quotation.

```bash
grounded-output-check compare --sources examples/sources.jsonl --cases examples/cases.jsonl \
  --baseline examples/baseline.jsonl --candidate examples/candidate.jsonl --format json
```

The input contract has three parts.

| File | Records |
| --- | --- |
| Sources | Source ID and exact text shown to the model |
| Cases | Case ID, allowed source IDs and whether it requires a citation |
| Answers | Case ID, answer, and citations with source IDs, quotes and character spans |

`audit` checks every case. `compare` checks the same fixtures against two runs and reports regressions and fixes by case ID. Reports include a fixture fingerprint to make comparisons reproducible. Exit code `0` means the check passed, `1` means a case failed or regressed, and `2` means an input was invalid.

This is a quotation and source-provenance check. Give separate reviews to whether the cited text supports the claim and whether the answer is correct. The distinction follows the evaluation dimensions in [ALCE](https://arxiv.org/abs/2305.14627).

- [Input and output formats](docs/format.md)
- [How to use the check in CI](docs/ci.md)
- [Scope and evaluation design](docs/design.md)
- [Contributing](CONTRIBUTING.md) · [Releases](https://github.com/vxxqv/grounded-output-check/releases/latest) · [MIT license](LICENSE)
