# Contract: Python API changes (`bleeper.core`)

## `process_audio`

```python
process_audio(
    input_path: str | Path,
    words_path: str | Path | None,       # CHANGED: may be None
    output_path: str | Path,
    *,
    detection: str | None = None,        # NEW: "auto" | "combined" | "custom" | None
    mask_path=None, preset=None, style=None, dip_db=None,
    model="small", language=None, padding_ms=80, report_path=None,
    progress=None, transcriber=None,
) -> ProcessResult
```

- `detection=None` resolves to `"combined"` when `words_path` is given, else `"auto"`.
- Raises `InvalidInputError` before decoding when:
  - `detection == "custom"` and `words_path is None`;
  - `detection == "auto"` and `words_path is not None`;
  - `detection` is not one of `DETECTION_MODES`;
  - `words_path` is given but missing/unreadable/not UTF-8 (unchanged messages);
  - `detection == "custom"` and the list has no entries (unchanged message).
- In `combined`, an empty list is allowed (built-in entries only).
- `language` only affects transcription; the lexicons are always all of `LEXICON_LANGUAGES`.
- Existing calls `process_audio(inp, words, out, preset=...)` behave as `combined` (clarification
  Q1). Calls that need the previous exact behavior pass `detection="custom"`.

## New exports

| Name | Kind | Description |
|------|------|-------------|
| `DETECTION_MODES` | `tuple[str, ...]` | `("auto", "combined", "custom")` |
| `LEXICON_LANGUAGES` | `tuple[str, ...]` | `("es",)` |
| `builtin_text()` | `() -> str` | the lexicons as one custom-list-format text, one `# --- <code> ---` section per language |
| `describe_detection(result)` | `(ProcessResult) -> str` | one-line summary for interfaces |
| `load_words(path, *, allow_empty=False)` | changed | see data model |

## `ProcessResult`

Adds `detection: str` and `lexicon_languages: tuple[str, ...]` (see [data-model](../data-model.md)).
