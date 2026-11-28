# JSON Lines input and reports

Use one UTF-8 JSON object per line. IDs are unique within each file. Files allow blank lines. Export each case’s retrieved source IDs during evaluation so the model's output cannot choose its own allowed list.

## Source text

```json
{"id":"guide-v1","text":"The cache expires after 30 minutes."}
```

Record the text after preprocessing, exactly as it was shown to the model. If the prompt includes document chunks, store each chunk as its own source and use distinct IDs.

## Case settings

```json
{"id":"cache-lifetime","source_ids":["guide-v1"],"require_citations":true}
```

Set `require_citations` to `false` for cases that may have a valid answer without a quote. An evidence-free case can have an empty source list.

## Answer and citation

```json
{"id":"cache-lifetime","answer":"30 minutes.","citations":[{"source_id":"guide-v1","start":24,"end":34,"quote":"30 minutes"}]}
```

A span uses zero-based Unicode code-point offsets with an exclusive end. The check is `source_text[start:end] == quote`. Keep the same line endings, punctuation, and normalization between the saved source and the model context. Offsets counted as UTF-8 bytes or UTF-16 units must be converted before checking.

## Result details

`--format json` provides `schema_version`, `fixture_sha256`, the overall `passed` flag, and case details. A case can fail because an answer is missing, its citation list is malformed, its allowed sources were bypassed, or its recorded quotation differs from its span. The `citation` field is numbered from one. Reports keep case IDs, source IDs and problem codes so users can find a failure in the input files.

`compare` reports whole-case pass-to-fail regressions and fail-to-pass fixes. An unexpected answer ID that appears for the first time also fails the comparison. Both runs use the same parsed fixture fingerprint.
