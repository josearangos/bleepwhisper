# Data Model: Automatic Profanity Detection

All types are immutable dataclasses in `bleeper.core` unless noted. New fields have defaults so
existing callers and tests keep working.

## DetectionMode (new)

`Literal["auto", "combined", "custom"]`, exported as `DETECTION_MODES`.

| Mode | Built-in lexicons | Custom list | Custom list required |
|------|-------------------|-------------|----------------------|
| `auto` | yes | not allowed (error if given) | no |
| `combined` | yes | yes (may be empty) | no |
| `custom` | no | yes (must be non-empty) | yes |

Resolution when the caller passes `None`: `combined` if a word list path is given, else `auto`.

## Lexicon (new, data only)

- One UTF-8 file per language under `bleeper/core/lexicons/<code>.txt`, custom word-list format.
- `LEXICON_LANGUAGES = ("es",)`: all lexicons are always used (clarification Q2); this version
  ships only Spanish (research R10).
- Loaded entries are `ForbiddenEntry` with `source="builtin"`, deduplicated across languages by
  token tuple (first language wins).
- Validation (unit tests): each file parses to ≥ 1 entry, contains no entry from the deny list
  (research R2), and has no duplicate token tuples.

## ForbiddenEntry (changed, `core/words.py`)

| Field | Type | Notes |
|-------|------|-------|
| `original` | `str` | unchanged |
| `tokens` | `tuple[str, ...]` | unchanged; normalized |
| `source` | `"builtin" \| "custom"` | **new**, default `"custom"` |

`load_words(path, *, allow_empty=False)`: unchanged errors; with `allow_empty=True` an
empty/comment-only file returns `[]`.

## Match (changed, `core/models.py`)

Adds `source: str = "custom"`, copied from the matched entry.

## Span (changed)

Adds `sources: frozenset[str] = frozenset({"custom"})`: union of the sources of the matches merged
into the span.

## ReportEntry (changed)

Adds `source: str | None = None`. `to_dict` includes `"source"` only when not `None`.
`to_report(..., with_source: bool)` sets it to the single source, or `"both"` when
`span.sources` has two elements. `with_source` is true in `auto` and `combined` modes only.

## ProcessResult (changed)

| Field | Type | Notes |
|-------|------|-------|
| `detection` | `DetectionMode` | **new**, resolved mode; default `"custom"` |
| `lexicon_languages` | `tuple[str, ...]` | **new**; `LEXICON_LANGUAGES` (`("es",)`) in `auto`/`combined`, `()` in `custom` |

`describe_detection(result) -> str` (core helper, used by CLI and UI), e.g.
`"Detection: combined (built-in es + your list) · 2 built-in, 1 custom"`;
`"Detection: auto (built-in es)"`; `"Detection: custom (your list)"`.

## Job (changed, `ui/jobs.py`)

| Field | Type | Notes |
|-------|------|-------|
| `detection` | `str \| None` | **new**; the UI choice (`None` = Automatic) until finished, then the resolved mode |
| `has_words` | `bool` | **new**; whether `words.txt` was uploaded |
| `detection_summary` | `str \| None` | **new**; `describe_detection` text, set on finish |

`from_dict` uses defaults (`detection="custom"`, `has_words=True`, `detection_summary=None`) for
jobs written by older versions, so an old `jobs.json` is not treated as corrupt.

## State flow

```text
words file? ──┐
--detect ─────┴─► resolve_detection ─► validate ─► build_entries(custom + builtin, tagged)
                                                        │
transcription ─────────────────────────────────► find_matches (Match.source)
                                                        │
                                              build_spans (Span.sources)
                                                        │
                                   mask/style (unchanged) + to_report(with_source)
```
