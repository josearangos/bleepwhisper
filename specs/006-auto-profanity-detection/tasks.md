---

description: "Task list for automatic profanity detection with an optional word list"
---

# Tasks: Automatic Profanity Detection (Optional Word List)

**Input**: Design documents from `/specs/006-auto-profanity-detection/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (python-api.md, cli.md,
report.md, ui.md), quickstart.md

**Tests**: Included. Constitution Principle V requires pytest tests for every module and
model-free tests for matching. Existing tests may only be **extended or pinned to
`detection="custom"`**, never weakened: `custom` mode must stay byte-identical to the previous
version (SC-004).

**Organization**: Tasks are grouped by user story (US1–US5 from spec.md).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US5)

## Path Conventions

Single project: `src/bleeper/core/`, `src/bleeper/cli.py`, `src/bleeper/ui/`, `tests/unit/`,
`tests/integration/` at the repository root. Run commands with the repo venv
(`.venv/bin/python -m pytest`, `.venv/bin/ruff`). Canonical values everywhere (core, CLI, UI,
report): detection modes `"auto"`, `"combined"`, `"custom"`; sources `"builtin"`, `"custom"`,
`"both"`; lexicon languages `("es",)` (Spanish only in this feature, research R10). All code and comments in English.

---

## Phase 1: Setup

- [X] T001 Create and switch to branch `006-auto-profanity-detection` from the current `HEAD` (the spec folder `specs/006-auto-profanity-detection/` and the lexicon `src/bleeper/core/lexicons/es.txt` are uncommitted and must come along; the English draft stays in `specs/006-auto-profanity-detection/deferred/en.txt` and is not shipped), then run `.venv/bin/ruff format --check && .venv/bin/ruff check && .venv/bin/python -m pytest` and record that everything passes on the untouched code (baseline for SC-004)
- [X] T002 [P] In `pyproject.toml`, add `[tool.setuptools.package-data]` with `"bleeper.core" = ["lexicons/*.txt"]` so `pip install .` and the Docker image ship the lexicons (research R1); reinstall with `uv pip install -e ".[dev]"` and confirm `importlib.resources.files("bleeper.core").joinpath("lexicons/es.txt").is_file()` is `True`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Lexicon loading, entry sources, detection-mode resolution/validation and the new
`process_audio` parameters that every story needs. Behavior for existing callers that pass a word
list changes to `combined` (clarification Q1); existing tests that assert exact reports are pinned
to `custom` here.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T003 In `src/bleeper/core/words.py`, add `source: str = "custom"` as the last field of the frozen dataclass `ForbiddenEntry` (data-model: `"builtin" | "custom"`, default `"custom"`); add a keyword-only `source: str = "custom"` parameter to `parse_words(text, *, source="custom")` that is set on every entry; add keyword-only `allow_empty: bool = False` to `load_words(path, *, allow_empty=False)` so that, when `True`, an empty/comment-only file returns `[]` instead of raising "no forbidden words found in …" (all other errors unchanged)
- [X] T004 Create `src/bleeper/core/lexicon.py` (docstring "Built-in profanity lexicons and detection-mode resolution (pure)."; `from __future__ import annotations`; fully typed; stdlib `importlib.resources` only, plus `bleeper.core.errors` and `bleeper.core.words`). Define `DETECTION_MODES = ("auto", "combined", "custom")`, `LEXICON_LANGUAGES = ("es",)` (Spanish only, research R10); `load_builtin() -> list[ForbiddenEntry]` reading `lexicons/<code>.txt` for each language in order via `importlib.resources.files("bleeper.core")`, parsing with `parse_words(text, source="builtin")` and dropping entries whose `tokens` already appeared (first language wins), cached with `functools.lru_cache(maxsize=1)` returning a tuple; `resolve_detection(detection: str | None, has_words: bool) -> str` returning `detection` if given else `"combined"` when `has_words` else `"auto"`; `validate_detection(detection: str | None, has_words: bool) -> None` raising `InvalidInputError` with exactly these messages (contracts/cli.md): unknown mode → `f"unknown detection mode '{detection}'. Choose one of: auto, combined, custom."`; `"custom"` without words → `"custom detection needs a word list; pass --words FILE or use --detect auto."`; `"auto"` with words → `"--words has no effect with --detect auto; remove it or use --detect combined."`; and `build_entries(detection: str, custom: Sequence[ForbiddenEntry]) -> list[ForbiddenEntry]` returning: `auto` → built-in entries; `custom` → `custom` unchanged; `combined` → custom entries first, then built-in entries whose `tokens` are not already present (research R4: a word in both lists is tagged `custom`)
- [X] T005 [P] Review and finalize `src/bleeper/core/lexicons/es.txt` against FR-016 and research R2: every active line must parse with `parse_words`, there are no duplicate token tuples, and the commented `# REVIEW` sections stay commented out. Formal and clinical sex and drug terms (`sexo`, `pene`, `condón`, `prostituta`, `narco`) are active by design; do not add entries whose most common meaning is something else, also after accents are removed (e.g. `chimba`, `concha`, `coca`, `jibaro`, `monda`, `hueva`)
- [X] T006 In `src/bleeper/core/models.py`, extend `ProcessResult` with `detection: str = "custom"` and `lexicon_languages: tuple[str, ...] = ()` (data-model.md) after `notes`
- [X] T007 In `src/bleeper/core/pipeline.py`, change `process_audio` so `words_path: str | Path | None` accepts `None` (keep it as the second positional parameter) and add keyword parameter `detection: str | None = None` (first keyword, before `mask_path`). In `_validate`, call `validate_detection(detection, words_path is not None)` first, and only check `words_path.is_file()` when it is not `None`. In the body: `mode = resolve_detection(detection, words_path is not None)`; `custom = load_words(words_path, allow_empty=(mode == "combined")) if words_path is not None else []`; `entries = build_entries(mode, custom)`; matching then uses `entries` exactly as today. Return `ProcessResult(..., detection=mode, lexicon_languages=LEXICON_LANGUAGES if mode != "custom" else ())`. Masking, styles and report writing stay unchanged in this task
- [X] T008 In `src/bleeper/core/__init__.py`, export `DETECTION_MODES` and `LEXICON_LANGUAGES` and add them to `__all__` (keep the list sorted)
- [X] T009 [P] Create `tests/unit/test_lexicon.py` with foundational tests: `load_builtin()` returns entries all tagged `"builtin"`, contains `hijueputa`, `mierda` and the formal term `sexo`, has no duplicate token tuples, and contains none of this deny list (research R2; compare normalized single-token tuples): `chimba, concha, polla, huevo, huevos, paja, bicho, cuca, pico, pito, perra, zorra, sapo, carajo, coger, coca, perico, polvo, porro, hierba, mota, heroina, idiota, bastardo, con, as, mi, negro, hueva, jibaro, monda, mondas, hp, lpm, cachondo`; `resolve_detection` truth table (`None`+words→`combined`, `None`+no words→`auto`, explicit value passed through); `validate_detection` raises the three exact messages from T004 and accepts every valid combination; `build_entries` for each mode, including that a token tuple present in both lists appears once with `source == "custom"`
- [X] T010 [P] Extend `tests/unit/test_words.py`: `parse_words("a", source="builtin")[0].source == "builtin"`; default source is `"custom"`; `load_words(empty_file, allow_empty=True) == []`; `load_words(empty_file)` still raises the existing "no forbidden words found" error
- [X] T011 In `src/bleeper/cli.py`, make `--words` optional (remove `required=True`; help: "optional UTF-8 word list, one word or phrase per line; # comments ignored") and add `--detect` with `choices=DETECTION_MODES`, `metavar="MODE"`, help "auto: built-in lexicon only; combined: built-in + --words; custom: --words only (default: combined with --words, auto without)"; pass `args.words` (may be `None`) and `detection=args.detect` to `process_audio`. This is done in Phase 2 (not US1) because T007 changes the default with a word list to `combined` and accepts empty lists, which breaks `test_words_file_without_entries` until it is pinned. Then pin existing tests that assert exact reports or legacy behavior to custom mode so they keep proving SC-004: add `detection="custom"` to the `process_audio(...)` calls in `tests/integration/test_pipeline.py` whose assertions compare `result.report` / report JSON to exact values, and add `"--detect", "custom"` to the CLI argument lists in `tests/integration/test_cli.py` for `test_words_file_without_entries`, `test_zero_padding_masks_exact_word` and any other test comparing an exact report. Do not change any expected value
- [X] T012 Extend `tests/integration/test_pipeline.py` with validation tests (fake transcriber, no model) for `process_audio`: `detection="custom"` with `words_path=None`; `detection="auto"` with a words file; `detection="nope"` → each raises `InvalidInputError` with the T004 message before transcription (assert the fake transcriber's `calls == []`)

**Checkpoint**: `pytest` and ruff green; `process_audio(..., None, ...)` validates; built-in entries load.

---

## Phase 3: User Story 1 - Mask profanity without providing a word list (Priority: P1) 🎯 MVP

**Goal**: Users run Bleeper with only audio and a mask (CLI and web UI); vulgar words from the
Spanish lexicon are masked.

**Independent Test**: With a fake transcript containing `mierda`, `hijueputa` and `hola`, and no word
list, the first two are masked, `hola` is not, and the CLI and UI produce identical output.

### Tests for User Story 1

- [X] T013 [P] [US1] Add to `tests/integration/test_pipeline.py`: `process_audio(src, None, out, preset="beep", transcriber=fake([" mierda" 0.5–0.8, " hola" 1.0–1.4, " hijueputa" 2.0–2.6]))` masks exactly two spans (`mierda`, `hijueputa`), `result.detection == "auto"`, `result.lexicon_languages == ("es",)`; with `language="en"` and with `language="fr"` passed, the same two words are still masked (clarification Q2, FR-009, US1 scenario 5); a transcript with no listed words produces output identical to the input and an empty report (US1 scenario 3)
- [X] T014 [P] [US1] Add to `tests/integration/test_cli.py`: `bleeper INPUT --preset beep -o OUT` (no `--words`) exits 0 and masks a fake-transcribed `mierda`; `--detect custom` without `--words` exits 1 with `"custom detection needs a word list"`; `--words FILE --detect auto` exits 1 with `"--words has no effect with --detect auto"`; `--detect nope` exits 1; extend `test_help_documents_options_defaults_and_exit_codes` so `--detect` appears in `--help` (FR-012)
- [X] T015 [P] [US1] Update `tests/integration/test_ui_app.py` for the new form (written first; passes after T020): pass `detection=` as a keyword to every `app.submit_handler(...)` call (`"Automatic"` unless the test needs another); change the expected queued status from `"talk.wav (2 forbidden words, mask: beep)"` to `"talk.wav (detection: Automatic, mask: beep). 2 forbidden words from your list."`; in `test_submit_deletes_uploads`, a comment-only list is now **accepted** with `"Automatic"` and **rejected** (`❌`, uploads kept, no job) with `"My list only"`; add a test that submitting audio without a word list creates a job

### Implementation for User Story 1

- [X] T016 [P] [US1] In `src/bleeper/ui/submit.py`, add `DETECTIONS: dict[str, str | None] = {"Automatic": None, "Built-in only": "auto", "My list only": "custom"}`; add keyword parameter `detection: str = "Automatic"` to `create_job(...)` and `validate_submission(...)` (last parameter, so existing callers keep working). In `validate_submission`, replace the "Please upload a forbidden words file" error with the same rules as the core but UI wording (contracts/ui.md, no CLI flags): `"My list only"` without words → `'"My list only" needs a word list: upload one or choose Automatic.'`; `"Built-in only"` with words → `'"Built-in only" does not use your word list: remove it or choose Automatic.'`; and, when `words` is given, call `load_words(words, allow_empty=DETECTIONS[detection] != "custom")`; return the entry count (0 when no list). In `create_job`, copy `words.txt` only when `words` is not `None`
- [X] T017 [P] [US1] In `src/bleeper/ui/jobs.py`, extend `Job` with `detection: str | None = None` (the UI choice mapped through `DETECTIONS`, later replaced by the resolved mode), `has_words: bool = True` and `detection_summary: str | None = None` (data-model.md); in `from_dict`, fill missing keys with these defaults (`detection="custom"`, `has_words=True`, `detection_summary=None`) so a `jobs.json` written by an older version still loads and is not moved to `jobs.json.corrupt`; extend `finish(...)` with keyword `detection: str | None = None, detection_summary: str | None = None` that are stored when given
- [X] T018 [US1] In `src/bleeper/ui/submit.py` `create_job`, set `Job(..., detection=DETECTIONS[detection], has_words=words is not None)` (depends on T016, T017)
- [X] T019 [US1] In `src/bleeper/ui/worker.py`, pass `job_dir / "words.txt" if job.has_words else None` as `words_path` and `detection=job.detection` to `process_audio`, and call `store.finish(..., detection=result.detection)` (summary text added in US4)
- [X] T020 [US1] In `src/bleeper/ui/app.py`, change the words upload label to `"Forbidden words (optional)"`, add `detection = gr.Radio(list(DETECTIONS), value="Automatic", label="Detection")` under it, pass it through `submit_handler(..., detection)` to `create_job(..., detection=detection)` and add it to the `submit.click` inputs; in `submit_handler`, count words only when a list was uploaded and change the queued message to `f"✅ Job {job.id} queued: {job.filename} (detection: {detection}, mask: {job.mask})."`, appending `f" {count} forbidden word{'s' if count != 1 else ''} from your list."` only when a list was uploaded
- [X] T021 [P] [US1] Update `tests/unit/test_ui_submit.py`: replace `test_no_words` with a test that `create_job(..., words=None)` succeeds with the default `"Automatic"` and does not create `words.txt`; add rejections for `detection="My list only"` without words and `detection="Built-in only"` with words (exact UI messages from T016, which must not contain `--`); an empty list is accepted with `"Automatic"` and rejected with `"My list only"`
- [X] T022 [P] [US1] Extend `tests/unit/test_ui_jobs.py`: a `jobs.json` entry without `detection`, `has_words` and `detection_summary` loads with the defaults and `store.notice is None`; `to_dict()`/`from_dict()` round-trips the new fields
- [X] T023 [US1] Extend `tests/integration/test_ui_parity.py`: with no word list and `"Automatic"`, the UI worker output WAV and report bytes equal the CLI run without `--words` (fake transcriber containing `mierda`)

**Checkpoint**: US1 works end-to-end from CLI and UI with no word list.

---

## Phase 4: User Story 2 - Add my own words on top of automatic detection (Priority: P2)

**Goal**: A custom list adds words on top of the built-in lexicons (default when a list is given).

**Independent Test**: Transcript with built-in `mierda` and custom `acme`; list contains only
`acme`; both are masked once each.

- [X] T024 [P] [US2] Add to `tests/integration/test_pipeline.py`: with a list `["acme"]` and no `detection`, both `mierda` and `acme` are masked and `result.detection == "combined"`; with a list `["mierda"]`, `mierda` is masked once and reported once (FR-007); an empty/comment-only list in combined mode runs and masks only built-in words (spec edge case)
- [X] T025 [P] [US2] Add to `tests/integration/test_cli.py`: `--words list.txt` without `--detect` masks built-in and custom words; `--words empty.txt` (comments only) without `--detect` exits 0
- [X] T026 [US2] Add to `tests/integration/test_ui_parity.py`: CLI `--words list.txt` vs UI `"Automatic"` with the same list → identical WAV and report bytes

**Checkpoint**: US2 verified; no new production code beyond Phase 2 is expected (fix any gap found).

---

## Phase 5: User Story 3 - Use only my own list (Priority: P2)

**Goal**: `custom` mode reproduces the previous behavior exactly.

**Independent Test**: Transcript with built-in `mierda` and custom `heck`; `--detect custom` with
list `["heck"]` masks only `heck` and the report has no `source` key.

- [X] T027 [P] [US3] Add to `tests/integration/test_pipeline.py`: `detection="custom"` with `["heck"]` and a transcript containing `mierda` and `heck` masks only `heck`; `result.lexicon_languages == ()`; the report JSON equals `[{"word": "heck", "start": …, "end": …}]` with no `source` key (SC-004)
- [X] T028 [P] [US3] Add to `tests/integration/test_ui_parity.py`: `"My list only"` in the UI vs `--detect custom` in the CLI → identical WAV and report bytes

**Checkpoint**: US3 verified; legacy output unchanged.

---

## Phase 6: User Story 4 - See why each word was masked (Priority: P3)

**Goal**: Report entries carry their source in `auto`/`combined`; CLI and UI show the detection
mode, languages and per-source counts.

**Independent Test**: Combined run with one built-in and one custom match → report entries have
`"source": "builtin"` and `"source": "custom"`; CLI prints
`Detection: combined (built-in es + your list) · 1 built-in, 1 custom`.

### Tests for User Story 4

- [X] T029 [P] [US4] Extend `tests/unit/test_matching.py`: a `Match` produced from an entry with `source="builtin"` has `source == "builtin"`; the existing longest-match rule still drops a shorter entry from the other source inside a longer match
- [X] T030 [P] [US4] Extend `tests/unit/test_spans.py`: two overlapping matches with sources `builtin` and `custom` merge into one span with `sources == frozenset({"builtin", "custom"})`; a single match keeps its one source
- [X] T031 [P] [US4] Extend `tests/unit/test_report.py`: `ReportEntry("x", 1.0, 2.0).to_dict()` still has no `source` key; `to_report(spans, sr, with_source=True)` sets `"builtin"`, `"custom"` or `"both"` per span; `with_source=False` (default) sets none; `source` is emitted after `style`/`requested_style`
- [X] T032 [P] [US4] Add to `tests/unit/test_lexicon.py` tests for `describe_detection` with exactly these outputs: `"Detection: auto (built-in es) · 2 built-in"`, `"Detection: combined (built-in es + your list) · 2 built-in, 1 custom"`, `"Detection: custom (your list)"`; when nothing was masked the `· …` counts part is omitted; a `"both"` entry counts as one in each source

### Implementation for User Story 4

- [X] T033 [US4] In `src/bleeper/core/models.py`, add `source: str = "custom"` to `Match`, `sources: frozenset[str] = frozenset({"custom"})` to `Span`, and `source: str | None = None` to `ReportEntry`, whose `to_dict()` adds `"source"` (after `style`/`requested_style`) only when not `None`
- [X] T034 [US4] In `src/bleeper/core/matching.py`, set `Match(text, first.start, last.end, entry.source)`; in `src/bleeper/core/spans.py`, carry each match's source and union it into `Span.sources` when merging (keep the merge rule identical)
- [X] T035 [US4] In `src/bleeper/core/report.py`, add keyword `with_source: bool = False` to `to_report(...)`: when true, set each entry's `source` to the single element of `span.sources`, or `"both"` when it has two
- [X] T036 [US4] In `src/bleeper/core/pipeline.py`, call `to_report(..., with_source=(mode != "custom"))` in both the style and mask branches (contracts/report.md)
- [X] T037 [US4] In `src/bleeper/core/lexicon.py`, add `describe_detection(result: ProcessResult) -> str` producing the T032 strings from `result.detection`, `result.lexicon_languages` and the `source` of `result.report` entries; export it from `src/bleeper/core/__init__.py`
- [X] T038 [US4] In `src/bleeper/cli.py`, print `describe_detection(result)` on its own line right after the "Masked N spans." / "No forbidden words found…" line (contracts/cli.md)
- [X] T039 [US4] In `src/bleeper/ui/worker.py`, pass `detection_summary=describe_detection(result)` to `store.finish(...)`; in `src/bleeper/ui/app.py` `render_details`, append `job.detection_summary` on its own paragraph to the done summary when it is not `None`
- [X] T040 [US4] Add to `tests/integration/test_cli.py` and `tests/unit/test_ui_worker.py`: a combined run prints/stores the exact detection line, and the report JSON has `"source"` on every entry

**Checkpoint**: Sources visible in reports, CLI and UI.

---

## Phase 7: User Story 5 - Inspect the built-in word list (Priority: P3)

**Goal**: Users can print or download the built-in lexicons before processing.

**Independent Test**: `bleeper --list-builtin` exits 0 without INPUT and prints the Spanish
section; the UI download contains the same text and is accepted unchanged as a custom list.

- [X] T041 [P] [US5] In `src/bleeper/core/lexicon.py`, add `builtin_text() -> str` returning `"# Bleeper built-in lexicon\n"` followed, per language in `LEXICON_LANGUAGES`, by `f"\n# --- {code} ---\n"` and the `original` of each active entry of that language, one per line, ending with a newline (research R7); export it from `src/bleeper/core/__init__.py`
- [X] T042 [US5] In `src/bleeper/cli.py`, add `--list-builtin` (`action="store_true"`, help "print the built-in lexicon (Spanish) as a word list and exit"). Make `INPUT` `nargs="?"`, `-o` not required and the mask group not required at the argparse level; after parsing, if `--list-builtin` print `builtin_text()` to stdout and return 0; otherwise raise the usual `error: … Run 'bleeper --help' for usage.` (exit 1) when INPUT, `-o` or exactly one of `--mask/--preset/--style` is missing, keeping today's messages for the "both"/"neither" cases so `test_argument_errors_exit_1` passes unchanged
- [X] T043 [US5] In `src/bleeper/ui/app.py` `build_app`, write `builtin_text()` once to `store.data_dir / "builtin-words.txt"` and add `gr.DownloadButton("Download built-in word list", value=<that path>)` next to the words upload (contracts/ui.md)
- [X] T044 [P] [US5] Add tests: in `tests/unit/test_lexicon.py`, `parse_words(builtin_text())` yields the same token tuples as `load_builtin()` and the text contains `# --- es ---`; in `tests/integration/test_cli.py`, `main(["--list-builtin"])` returns 0 and prints `# --- es ---`, `main([])` still returns 1, and `--list-builtin` appears in `--help`; in `tests/integration/test_ui_app.py`, `build_app` creates `builtin-words.txt` in the data dir and that file is accepted by `validate_submission(..., detection="My list only")`

**Checkpoint**: All five stories functional.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T045 [P] Update `README.md`: usage line and options table (`--words` optional, `--detect`, `--list-builtin`), a short "Automatic detection" section (modes, Spanish lexicon only in this version, what it contains, including formal sex and drug terms, and what it excludes, how to enable REVIEW entries, report `source` field), the web UI form description (optional list, Detection radio, download button) and the known limitation that words the recognizer writes with asterisks (`f***`) are not masked
- [X] T046 [P] Verify privacy rules (FR-014, Principle II): grep `src/bleeper` for `log.` / `logging` calls and confirm none receives lexicon or transcript text; confirm `builtin_text()` is only printed by `--list-builtin`
- [X] T047 Run `.venv/bin/ruff format && .venv/bin/ruff check && .venv/bin/python -m pytest` and fix every failure; confirm the default run needs no network or Whisper model
- [X] T048 Execute `specs/006-auto-profanity-detection/quickstart.md` sections 2–4 manually (section 3 needs the local `samples/` files and a Whisper model) and note SC-002/SC-003 observations in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: after Setup; blocks all stories. T011 (CLI flags + pinning) runs after T007/T008.
- **US1 (Phase 3)**: after Phase 2. MVP.
- **US2 (Phase 4)** and **US3 (Phase 5)**: after Phase 2; mostly tests of Phase 2 behavior; UI parity tasks (T026, T028) need US1's UI changes (T016–T020).
- **US4 (Phase 6)**: after Phase 2; T039 needs T017/T019 from US1.
- **US5 (Phase 7)**: after Phase 2; T043 touches `app.py` after T020.
- **Polish (Phase 8)**: after the desired stories.

### Within Each Story

- Tests are written first and should fail before implementation.
- Core (`models` → `matching`/`spans` → `report` → `pipeline` → `lexicon`) before CLI/UI.
- Tasks touching the same file (`pipeline.py`, `cli.py`, `app.py`, `submit.py`) run sequentially.

### Parallel Opportunities

- Phase 1: T002 alongside T001's baseline run.
- Phase 2: T005, T009, T010 in parallel once T003/T004 exist.
- US1: T013, T014, T015 together; T016, T017 together; T021, T022 together.
- US4: T029–T032 together.
- US2, US3 and US5 test tasks can run in parallel with each other after Phase 2.

## Parallel Example: User Story 1

```bash
# Tests first, in parallel:
Task: "T013 auto-mode pipeline tests in tests/integration/test_pipeline.py"
Task: "T014 CLI tests without --words in tests/integration/test_cli.py"
Task: "T015 new form behavior in tests/integration/test_ui_app.py"
# Then independent UI modules in parallel:
Task: "T016 DETECTIONS + optional words in src/bleeper/ui/submit.py"
Task: "T017 Job fields + from_dict defaults in src/bleeper/ui/jobs.py"
```

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 → Phase 2 → Phase 3.
2. Stop and validate: CLI and UI mask profanity with no word list; `pytest` green.

### Incremental Delivery

1. MVP (US1) → 2. US2 + US3 (mostly tests; confirm combined/custom semantics) → 3. US4 (sources
in report and summaries) → 4. US5 (list/download) → 5. Polish (README, quickstart).
