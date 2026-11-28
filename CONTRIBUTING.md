# Contributing

Use a small synthetic example in bug reports. Include the source text, case record, answer, expected problem code and command. Review the [format guide](docs/format.md) before proposing schema changes.

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

In pull requests, explain any changed input or output behavior and include a regression test. Follow the [Code of Conduct](CODE_OF_CONDUCT.md) and use the [Security Policy](SECURITY.md) for private reports.
