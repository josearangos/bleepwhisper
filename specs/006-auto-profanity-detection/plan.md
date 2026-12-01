# Implementation Plan: Automatic Profanity Detection (Optional Word List)

**Branch**: `006-auto-profanity-detection` | **Date**: 2026-11-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/006-auto-profanity-detection/spec.md`

## Summary

Ship a curated, plain-text Spanish lexicon (profanity, sex and drug terms in every register, slurs)
inside the core package and make the custom word list optional. A new pure module `bleeper.core.lexicon` loads the bundled
lexicon(s) and builds the final list of forbidden entries for a **detection mode** (`auto`,
`combined`, `custom`), tagging each entry with its source (`builtin` / `custom`). Matching,
padding, merging and masking stay exactly as they are; the source simply travels from entry →
match → span → report entry. `process_audio` accepts `words_path=None` and a new `detection`
argument; the CLI gains `--detect` and `--list-builtin` and makes `--words` optional; the UI makes
the word-list upload optional, adds a detection selector and a "download built-in list" button.
The report stays a JSON array; entries gain a `source` field only when built-in detection is
active, so `custom` runs stay byte-identical to today. No new dependencies. See
[research.md](research.md).

## Technical Context

**Language/Version**: Python ≥ 3.10

**Primary Dependencies**: Existing only (faster-whisper, numpy, soundfile, ffmpeg; Gradio for the
UI). Lexicons are read with the standard library `importlib.resources`.

**Storage**: Files only. One new package-data text file (`lexicons/es.txt`; one file per language, English
deferred per research R10) in the same format as a custom word list.

**Testing**: pytest; matching/lexicon tests on synthetic transcriptions with the existing fake
transcriber; whisper-marked tests stay optional.

**Target Platform**: macOS / Linux desktop and the existing Docker image, CPU only

**Project Type**: Single Python package (core library + CLI + Gradio UI)

**Performance Goals**: Lexicon load + matching adds < 50 ms per run (a few hundred entries against
a few thousand transcript tokens); end-to-end time still dominated by transcription.

**Constraints**: Offline; lexicon never written to logs or the report; `custom` mode output and
report byte-identical to the previous version; existing `--words` invocations keep their syntax;
old `jobs.json` files keep loading.

**Scale/Scope**: One new core module (~100 lines) + one Spanish lexicon file (~430 active entries);
small edits to `words`, `matching`, `models`, `spans`, `report`, `pipeline`, CLI and UI
(`submit`, `worker`, `jobs`, `app`); ~2 h, of which lexicon curation is the largest single item; scope was cut to Spanish only
to stay within budget (research R10).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Pre-research | Post-design |
|-----------|------|--------------|-------------|
| I. Core-first | Lexicon loading, mode resolution and source tagging live in `bleeper.core`; CLI/UI only pass `detection` and display results; CLI ↔ UI parity | ✅ | ✅ [python-api](contracts/python-api.md), [ui](contracts/ui.md) parity rule |
| II. Offline, CPU, private | Lexicons are bundled package data, never fetched; no lexicon or transcript text in logs | ✅ | ✅ R1, R7 |
| III. Audio correctness | Built-in entries go through the same `normalize` / whole-word / phrase / padding / merge path; masking untouched | ✅ | ✅ R3 |
| IV. Code quality | Typed, ruff-clean; one small single-purpose module; no bundled audio | ✅ | ✅ R1 |
| V. Testing | Pure lexicon/mode/source functions unit-tested without Whisper; fake transcriber for pipeline, CLI and parity tests | ✅ | ✅ [quickstart](quickstart.md) §1 |
| VI. User experience | Exit codes 0/1/2 kept; actionable errors (`custom` without list, `auto` with a list); UI jobs still background; report keeps `word/start/end` | ✅ | ✅ [cli](contracts/cli.md), [report](contracts/report.md) |
| VII. Simplicity & scope | ~2 h; no new dependency; no ML classifier, no allow-list, no severity levels | ✅ | ✅ spec Clarifications; Spanish-only cut (R10) |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/006-auto-profanity-detection/
├── plan.md              # This file
├── research.md          # Phase 0: R1–R9 decisions
├── data-model.md        # Phase 1: DetectionMode, Lexicon, ForbiddenEntry/Match/Span/ReportEntry/ProcessResult/Job changes
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── python-api.md    # process_audio(words_path=None, detection=...), DETECTION_MODES, builtin lexicon API
│   ├── cli.md           # --words optional, --detect, --list-builtin
│   ├── report.md        # `source` field
│   └── ui.md            # optional upload, detection selector, built-in list download
├── deferred/
│   └── en.txt           # English lexicon draft, not shipped (research R10)
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks) — not created here
```

### Source Code (repository root)

```text
src/bleeper/
├── core/
│   ├── lexicons/
│   │   └── es.txt       # NEW: Spanish built-in lexicon (package data)
│   ├── lexicon.py       # NEW: DETECTION_MODES, LEXICON_LANGUAGES, load_builtin, builtin_text,
│   │                    #      resolve_detection, validate_detection, build_entries,
│   │                    #      describe_detection
│   ├── words.py         # ForbiddenEntry.source; load_words(..., allow_empty)
│   ├── matching.py      # Match carries the entry's source
│   ├── spans.py         # Span.sources (union when merging)
│   ├── models.py        # Match.source, Span.sources, ReportEntry.source, ProcessResult.detection/lexicon_languages
│   ├── report.py        # to_report(..., with_source)
│   ├── pipeline.py      # words_path optional, detection param, validation, entries via build_entries
│   └── __init__.py      # export DETECTION_MODES, LEXICON_LANGUAGES, builtin_text, describe_detection
├── cli.py               # --words optional, --detect, --list-builtin, detection summary line
└── ui/
    ├── submit.py        # DETECTIONS mapping; words optional; detection validation
    ├── worker.py        # pass words_path/None and detection; store detection summary
    ├── jobs.py          # Job.detection, has_words, detection_summary (defaults for old jobs.json)
    └── app.py           # optional upload label, detection radio, built-in list download, summary

pyproject.toml           # [tool.setuptools.package-data] bleeper.core = ["lexicons/*.txt"]
README.md                # usage without --words, --detect, --list-builtin

tests/
├── unit/
│   ├── test_lexicon.py          # NEW: load, Spanish entries, format reusable as custom list,
│   │                            #      forbidden-content guard, mode resolution, merge/dedupe/source
│   ├── test_words.py            # source field, allow_empty
│   ├── test_matching.py         # source propagated
│   ├── test_spans.py            # sources union on merge
│   ├── test_report.py           # `source` present only when requested; custom output unchanged
│   ├── test_ui_submit.py        # words optional, detection validation
│   ├── test_ui_jobs.py          # old jobs.json without new fields still loads
│   └── test_ui_worker.py        # detection passed through, summary stored
└── integration/
    ├── test_pipeline.py         # auto / combined / custom end-to-end with fake transcriber
    ├── test_cli.py              # no --words, --detect errors, --list-builtin, --help
    ├── test_ui_app.py           # optional upload, detection radio, new queued message, download
    └── test_ui_parity.py        # CLI ↔ UI identical output for auto and combined
```

**Structure Decision**: Keep the existing single-package layout. Lexicon data and logic go into the
core; matching gains only a pass-through `source`; interfaces map options and display results.

## Complexity Tracking

None.
