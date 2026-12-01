# Contract: JSON report

The report stays a JSON array, one object per masked span, sorted by `start`.

## `custom` mode — unchanged (byte-identical to the previous version)

```json
[
  { "word": "heck", "start": 12.34, "end": 12.79 }
]
```

## `auto` / `combined` mode

```json
[
  { "word": "mierda", "start": 3.1, "end": 3.42, "source": "builtin" },
  { "word": "acme", "start": 12.34, "end": 12.79, "source": "custom" }
]
```

Song-style fields (`style`, `requested_style`) from feature 005 combine as before; `source` comes
after them.

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `word` | string | yes | matched words of the span, space-joined |
| `start` | number (s, 3 decimals) | yes | |
| `end` | number (s, 3 decimals) | yes | |
| `source` | `"builtin" \| "custom" \| "both"` | `auto`/`combined` only | `both` when a merged span joins matches from both sources; a word present in both lists counts as `custom` |

The detection mode and lexicon languages are not written to the report; they are on
`ProcessResult` and shown by the CLI and the UI. An empty array still means nothing was masked.
