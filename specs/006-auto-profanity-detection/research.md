# Research: Automatic Profanity Detection

No `NEEDS CLARIFICATION` remained in the Technical Context; the decisions below resolve the design
questions raised by the spec and its clarifications (2026-11-27).

## R1 — How the lexicons are stored and loaded

- **Decision**: One UTF-8 text file per language under `src/bleeper/core/lexicons/`; this version
  ships only `es.txt` (Spanish-only scope, 2026-11-30), in exactly
  the custom word-list format (one word or phrase per line, `#` comments). Loaded with
  `importlib.resources.files("bleeper.core") / "lexicons" / f"{lang}.txt"` and parsed with the
  existing `parse_words`. Declared as package data in `pyproject.toml`
  (`[tool.setuptools.package-data] "bleeper.core" = ["lexicons/*.txt"]`) so `pip install .` and
  the Docker image include them.
- **Rationale**: Reviewable, diffable data (FR-015); zero new parsing code; the downloaded list is
  directly reusable as a custom list (FR-017). `importlib.resources` is stdlib and works from wheels.
- **Alternatives considered**: a Python module with a list literal (harder to review/export);
  a third-party profanity package (new dependency, English-centric, violates Principle VII);
  downloading a list at runtime (violates Principle II).

## R2 — Lexicon content and curation rules

- **Decision**: Each file contains strong profanity, sexual vulgarity, explicit sexual terms,
  illegal-drug references and widely recognized slurs (FR-016, extended on 2026-11-27 at the
  user's request), with explicit variants: plural, feminine/masculine, common derived forms (`-ing`,
  `-ed`, `-er`, Spanish `-ada`, `-ado`, diminutives that keep the vulgar meaning) and common
  phrases (`hijo de puta`, `hijo de la chingada`). Spanish covers general and widespread Latin American
  forms (`src/bleeper/core/lexicons/es.txt`, ~430 active entries, researched on
  2026-11-27 from Wikipedia "Spanish profanity", the LDNOOBW `es` list and press/glossary
  articles per country); the Colombian entries from `samples/groserias_colombianas.txt` are reused **except** its
  test words (`doble`, `triple`, `dios`, `prueba`, `sonido`) and words whose common meaning is
  innocent (`chimba`, `sapo`, …). Excluded: mild insults (`idiota`, `bastardo`,
  `carajo`) and words whose most common meaning is innocent, also after accents are removed
  (`jíbaro` = `jibaro`, a Puerto Rican cultural term; `mondá` = `monda`, "peels"; `huevá` =
  `hueva`, fish roe), plus abbreviations with common other meanings (`hp`, `lpm`). The English
  draft (~260 entries) is kept in `specs/006-auto-profanity-detection/deferred/en.txt` for a later
  feature.
- **Borderline rule**: a word is included only if, in everyday speech of that language, its
  most frequent meaning is vulgar. Applied: `joder`, `coño`, `mierda` (ES) included (strong in Spain/LatAm
  broadcasting); `huevón`, `boludo`, `pendejo` included; `huevo(s)`, `concha`, `polla`, `paja`,
  `bicho` excluded (common innocent meanings). The rule and these examples are written as a header
  comment in each file so future edits follow it.
- **Sex and drugs**: explicit terms (`porno`, `orgía`, `masturbar`, `bellaco`, `cocaína`,
  `marihuana`, `bareta`, `tusi`, `basuco`, `falopa`, `traqueto`) are active, and so are formal and
  clinical terms (`sexo`, `pene`, `vagina`, `semen`, `condón`, `prostituta`, `narco`; user decision
  2026-11-30). Slang whose common meaning is something else (`perico`, `coca`, `mota`, `polvo`,
  `porro`, `hierba`, `cristal`, `piedra`, `heroína`) is only listed, commented out, in the file's
  REVIEW section.
- **Guard test**: `test_lexicon.py` keeps a short hand-written deny list (the mild, ambiguous and
  accent-collision words above, plus frequent short words such as `con`, `as`, `mi`, `pico`) and
  asserts none of them is in the lexicon. The exact list is in task T009.
- **Rationale**: Low false positives (SC-003) matter more than exhaustiveness for a default that
  runs without the user choosing words; ambiguous words remain available via a custom list.
- **Alternatives considered**: large community lists (thousands of entries, many ambiguous, unclear
  licenses); severity tiers (out of scope per clarification Q3).

## R3 — Matching and source propagation

- **Decision**: `ForbiddenEntry` gains `source: Literal["builtin", "custom"]`. `find_matches` is
  unchanged except that each `Match` copies its entry's `source`. `build_spans` unions the sources
  of merged matches into `Span.sources: frozenset[str]`. The report entry `source` is `"builtin"`
  or `"custom"` when the span has one source, and `"both"` when merging joined adjacent matches
  from different sources.
- **Rationale**: Keeps Principle III's pipeline untouched; the only change is a pass-through tag.
  The longest-match rule already in `find_matches` keeps working across sources.
- **Alternatives considered**: matching built-in and custom entries in two passes (would break the
  longest-match rule and double-count overlaps).

## R4 — Merging the two sources and duplicates (FR-007)

- **Decision**: `build_entries(mode, custom)` returns custom entries first, then built-in entries
  whose token tuple is not already present. A word in both lists is therefore tagged `custom`
  (the user explicitly asked for it) and matched once.
- **Rationale**: One entry per token tuple guarantees a single match and a single report entry.

## R5 — Detection mode resolution and validation

- **Decision**: `DETECTION_MODES = ("auto", "combined", "custom")`. `resolve_detection(mode,
  has_words)` returns: `mode` if given, else `combined` when a list is given, else `auto`
  (FR-004). Validation (before any decoding, `InvalidInputError`, CLI exit 1):
  - `custom` without a list → "custom detection needs a word list; pass --words FILE or use
    --detect auto." (FR-008)
  - `auto` with a list → "--words has no effect with --detect auto; remove it or use --detect
    combined." (avoids silently ignoring a file the user provided)
  - unknown mode → list the valid modes.
- **Empty custom list**: `load_words(path, allow_empty=True)` in `combined` mode returns `[]` and
  the run continues with built-in entries only (spec edge case); `custom` mode keeps today's
  "no forbidden words found in …" error.
- **Language**: the lexicons used are always all of `LEXICON_LANGUAGES` (this version: `("es",)`),
  independent of `--lang` or the detected language (clarification Q2, FR-005, FR-009). The transcriber's language handling is
  unchanged.

## R6 — Report shape (FR-010) and backward compatibility

- **Decision**: The report stays a JSON **array** (the established contract, see
  `specs/005-song-profanity-mask/contracts/report.md`). When built-in detection is active
  (`auto` / `combined`) every entry gains `"source"`. In `custom` mode no field is added, so the
  report is byte-identical to the previous version (SC-004). The detection mode and lexicon
  languages are returned on `ProcessResult` (`detection`, `lexicon_languages`) and shown by the
  CLI summary and the UI job details instead of being written into the array.
- **Rationale**: Changing the top level to an object would break every existing consumer of the
  report (scripts, the UI download, tests). The mode is fully determined by the user's inputs and
  shown in both interfaces.
- **Spec update**: FR-010 and User Story 4 were reworded accordingly (see spec).
- **Alternatives considered**: a top-level object `{detection, languages, entries}` (breaking);
  repeating `detection` on every entry (redundant, and invisible when nothing is masked).

## R7 — Showing the lexicon (FR-014, FR-017)

- **Decision**: Core function `builtin_text() -> str` returns the lexicons as one custom-list-
  format text: a `# Bleeper built-in lexicon` header, then one `# --- <code> ---` section per
  language (this version: `# --- es ---`). CLI `--list-builtin` prints it to stdout and exits 0 (INPUT, mask and `-o` not
  required). The UI writes it once at startup to `<data dir>/builtin-words.txt` and exposes a
  `DownloadButton`. Nothing logs it; the report only contains matched words.
- **Rationale**: Printing on explicit request is not logging; the same text in both interfaces
  keeps parity; the file uploads unchanged as a custom list (US5 scenario 2).

## R8 — UI design

- **Decision**: Word-list upload label becomes "Forbidden words (optional)". New radio
  "Detection" with `Automatic` (→ `None`, resolved by the core: auto without a list, combined with
  one), `Built-in only` (→ `auto`), `My list only` (→ `custom`); default `Automatic`. `Job` gains
  `detection` (resolved mode) and `detection_summary` (text from `describe_detection`). The job
  details show e.g. "Detection: combined (built-in es + your list) · 2 built-in, 1 custom".
  `Job.from_dict` falls back to `detection="custom"` and `detection_summary=None` for entries
  written by older versions (otherwise an old `jobs.json` would be treated as corrupt).
- **Validation messages**: the UI shows its own wording, without CLI flags (Principle VI):
  `"My list only" needs a word list: upload one or choose Automatic.` and
  `"Built-in only" does not use your word list: remove it or choose Automatic.` The rules are the
  core's (`validate_detection`); only the text differs.
- **Rationale**: "Automatic" mirrors the CLI default exactly, so parity holds without UI logic.
  Per-word sources are in the downloadable report; the panel shows counts (spec US4 updated).

## R9 — Measuring SC-002 / SC-003

- **Decision**: Not automated (would need real recordings and a model). The quickstart includes a
  manual check on `samples/prueba_parcero.wav` (local, git-ignored) and a clean recording, reading
  the report. Automated tests cover detection on synthetic transcriptions.
- **Rationale**: Principle V forbids large committed audio and requires model-free default tests.

## R10 — Scope versus the ~2 hour budget (Principle VII)

- **Decision** (user, 2026-11-30): ship only the Spanish lexicon in this feature; keep all five user
  stories. The language-agnostic design (`LEXICON_LANGUAGES`, one file per language, per-language
  sections in `builtin_text()`) stays, so English is added later by dropping in `en.txt` and
  extending the tuple. No English collision rules are needed now (e.g. `con`, `negro`).
- **Rationale**: Lexicon curation and review was the largest single item; one language halves it and
  removes cross-language false positives.
- **Alternatives considered**: deferring US4/US5 instead (keeps both languages, loses the audit and
  inspection features).
