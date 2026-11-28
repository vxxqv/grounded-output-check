# Run a paired citation check in CI

Keep a stable set of cases, source chunks and baseline outputs. Build a candidate answer file in a separate step before running the comparison. Pair by case ID so both outputs use the same source allowance.

```yaml
- name: Install citation checker
  run: python -m pip install 'git+https://github.com/vxxqv/grounded-output-check.git@v0.1.0'
- name: Check for attribution regressions
  run: >-
    grounded-output-check compare
    --sources fixtures/sources.jsonl
    --cases fixtures/cases.jsonl
    --baseline fixtures/baseline.jsonl
    --candidate run/answers.jsonl
    --format json
```

Use `audit` for a single run with an absolute pass requirement. Use `compare` when introducing checks to a system with known failures. Review the detailed result even when the paired gate passes. Keep private source text and responses in an appropriately restricted environment and share a synthetic fixture if an issue needs public discussion.
