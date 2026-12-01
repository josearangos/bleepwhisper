# Feature Specification: Automatic Profanity Detection (Optional Word List)

**Feature Branch**: `006-auto-profanity-detection`

**Created**: 2026-11-27

**Status**: Draft

**Input**: User description: "Automatically detect profane/vulgar words in the transcription without requiring the user to upload a word list. Uploading a custom .txt word list becomes optional: when provided, it is used (alone or combined with automatic detection); when omitted, the app identifies vulgar words automatically and masks them."

## Context

Today every Bleeper run requires a forbidden-words `.txt` file, from the CLI (`--words FILE`) and
from the web UI (the "Forbidden words" upload). Most users simply want "remove the swear words";
writing a list by hand is slow, error-prone, and needs a vocabulary of slang the user may not know,
especially for songs in another language.

This feature ships Bleeper with a **built-in profanity lexicon** so the tool can identify vulgar
words automatically. The custom word list becomes optional: it can extend the built-in detection or
replace it entirely.

## Clarifications

### Session 2026-11-27

- Q: When the user uploads a `.txt` list without choosing a mode, what is the default? → A: `combined` (built-in lexicon plus the custom list); users who need the previous exact behavior choose `custom` mode.
- Q: Which built-in lexicon(s) are used when automatic detection is active? → A: Always all built-in lexicons together, regardless of the set or detected language, so mixed-language songs are covered. (This version ships only the Spanish lexicon; see the 2026-11-30 session.)
- Q: What kinds of words does the built-in lexicon include? → A: Strong profanity, sexual vulgarity and widely recognized slurs; mild words (e.g. "damn", "hell", "darn") are excluded, and there are no severity levels. (Extended by the sex/drug answers below.)
- Q: Can users exclude specific built-in words (an exceptions/allow-list)? → A: No, not in this version; users who need exact control use `custom` mode.
- Q: Can users see the built-in lexicon before processing? → A: Yes: a CLI option prints it and the web UI offers it as a `.txt` download; it is never written to logs.
- Q: Should the lexicon also cover sex and drug references? → A: Yes (user request after planning): explicit sexual terms and illegal-drug references are added, under the same "most common meaning" rule; ambiguous slang (e.g. `perico`, `coca`, `mota`, `polvo`) stays out.
- Q: Should the known limitation of recognizer self-censoring ("f***") be recorded? → A: Yes: documented as an edge case and an out-of-scope assumption; such words are not masked in this version.

### Session 2026-11-30

- Q: Should formal and clinical sex and drug terms (e.g. "sexo", "pene", "prostituta", "narco") be masked, or only slang and vulgar words? → A: Masked: sex and drug references are included in every register. Words whose common meaning is something else (e.g. "coca", "polvo", "hierba", "perico") stay out.
- Q: How is detection quality (SC-002, SC-003) checked without a labelled reference set? → A: A manual check on one Spanish recording with known profanity and one clean recording; no reference set is built in this version.
- Q: How is the feature kept within the ~2 hour budget? → A: Only the Spanish lexicon ships in this version; English (and other languages) are deferred to a later feature. All five user stories stay in scope.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Mask profanity without providing a word list (Priority: P1)

A podcaster or radio programmer has a recording with swearing and no word list. They run Bleeper
with only the audio and a mask choice (preset, custom sound or song style). Bleeper transcribes the
audio, recognizes the vulgar words using its built-in Spanish lexicon, masks them,
and writes the masked audio plus the report.

**Why this priority**: This is the core value: zero-setup censoring. It removes the biggest
friction in the current workflow and on its own is a usable MVP.

**Independent Test**: Process a short recording (or a synthetic transcription in unit tests)
containing two common Spanish swear words and one neutral word, without any word list. The two
swear words are masked, the neutral word is not, and the report lists both masked words.

**Acceptance Scenarios**:

1. **Given** an audio file with profanity and no word list, **When** the user runs the CLI with only
   a mask option and an output path, **Then** the run succeeds and every word in the built-in
   Spanish lexicon is masked.
2. **Given** the web UI, **When** the user uploads audio, picks a mask and leaves the word-list
   upload empty, **Then** the job runs and the result matches the CLI result for the same inputs.
3. **Given** an audio file with no profanity and no word list, **When** it is processed, **Then** the
   run succeeds, nothing is masked, and the user is told no forbidden words were found.
4. **Given** a Spanish recording with Spanish profanity, **When** it is processed without a word
   list, **Then** the Spanish vulgar words are masked.
5. **Given** a song that mixes Spanish and English lyrics, **When** it is processed without a word
   list, **Then** the Spanish vulgar words are masked, whatever language was set or detected;
   English words are masked only if they are in the user's custom list.

---

### User Story 2 - Add my own words on top of automatic detection (Priority: P2)

A radio station has house rules beyond generic profanity (for example a competitor's brand name or
a slur specific to a region). The user uploads their `.txt` list; Bleeper masks both the built-in
profanity and the user's words.

**Why this priority**: Keeps the existing custom-list capability valuable while gaining automatic
coverage; most real users want "the usual swear words plus a few of mine".

**Independent Test**: Process a recording containing one built-in swear word and one custom word
with a list containing only the custom word. Both are masked.

**Acceptance Scenarios**:

1. **Given** a custom word list and the default detection mode, **When** a file is processed,
   **Then** words from both the built-in lexicon and the custom list are masked.
2. **Given** a word present in both sources, **When** it is matched, **Then** it is masked once and
   reported once.

---

### User Story 3 - Use only my own list (Priority: P2)

Some users need exact control (for example a children's channel with a strict, curated list, or a
user who wants to mask names only). They choose a "custom list only" mode, and Bleeper masks only
the words from their file, exactly as it does today.

**Why this priority**: Preserves today's behavior for existing scripts and users who need precise
control, and avoids masking words they intentionally want to keep.

**Independent Test**: Process a recording with a built-in swear word and a custom word using
"custom list only" mode; only the custom word is masked.

**Acceptance Scenarios**:

1. **Given** "custom list only" mode and a word list, **When** a file is processed, **Then** only
   words from the custom list are masked.
2. **Given** "custom list only" mode and no word list, **When** the user starts a run, **Then** it
   fails before processing with a clear message that a word list is required for that mode.

---

### User Story 4 - See why each word was masked (Priority: P3)

The user wants to audit the result: for each masked word, the report shows whether it came from
the built-in lexicon or from the custom list, and which detection mode was used.

**Why this priority**: Automatic detection can produce false positives; knowing the source makes
it easy to decide whether to switch modes or adjust the list.

**Independent Test**: Run in combined mode with one built-in and one custom match; the report
labels each entry with its source and states the detection mode.

**Acceptance Scenarios**:

1. **Given** a completed run with built-in detection, **When** the user opens the report, **Then**
   each masked entry has its `word`, `start`, `end`, and its source (`builtin`, `custom`, or `both`
   when a merged span joins words from the two sources).
2. **Given** a completed run, **When** the user reads the CLI output or the web UI job details,
   **Then** they see the detection mode, the lexicon languages used, and how many masked words
   came from each source.

---

### User Story 5 - Inspect the built-in word list (Priority: P3)

Before trusting automatic detection, the user wants to see which words Bleeper will mask. From the
CLI they print the built-in lexicon; from the web UI they download it as a `.txt`. They can edit
that file and reuse it in `custom` mode.

**Why this priority**: Builds trust in automatic detection and gives a starting point for a curated
list, but processing works without it.

**Independent Test**: Run the CLI's list option and download the file from the UI; both contain the
same Spanish entries, in the custom word-list format, and no audio is processed.

**Acceptance Scenarios**:

1. **Given** the CLI, **When** the user runs the list option, **Then** the built-in entries are
   printed (with a heading per language) and the command exits with code `0` without needing an input file.
2. **Given** the web UI, **When** the user clicks the download, **Then** they get a `.txt` file that
   is accepted unchanged as a custom word list.

---

### Edge Cases

- **Language not covered by the lexicon** (e.g. English or French audio): built-in detection still
  runs with the Spanish lexicon; it simply finds nothing beyond Spanish. The run never
  fails because of the spoken language; users needing other languages add a custom list.
- **Accent-free collisions**: matching removes accents, so a vulgar entry can collide with an
  innocent word spelled without the accent (e.g. "jíbaro" / "jibaro", "mondá" / "monda"); such
  entries are excluded from the lexicon (see next item).
- **Words that are vulgar only in context** (e.g. words with innocent meanings): the built-in
  lexicon contains only words that are vulgar in their common meaning; ambiguous words are
  excluded so false positives stay low.
- **Substrings**: built-in detection follows the same whole-word rule as custom lists
  (`ass` never matches `class`).
- **Inflections and spelling variants** (plurals, gerunds, common derived forms): the lexicon lists
  the common variants explicitly; there is no fuzzy matching.
- **Multi-word expressions** in the lexicon (e.g. vulgar phrases) match consecutive words, like
  phrases in custom lists.
- **Empty custom list** (only comments/blank lines) in combined mode: treated as no custom words;
  the run proceeds with built-in detection only.
- **Custom list invalid** (unreadable or not UTF-8): fails with the same error as today, in every
  mode.
- **Transcript already censored by the speech recognizer** (known limitation): the recognizer
  sometimes writes a profane word with asterisks (e.g. "f***" or "s**t") instead of the word.
  After normalization this becomes a fragment ("f", "s t") that matches no lexicon entry, so that
  word is **not** masked, in every mode. The run still succeeds; this case is not detected or
  reported in this version, and users should listen to the output when full coverage matters.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST ship with a built-in profanity lexicon covering Spanish (general and
  Latin American usage), bundled with the tool and usable fully offline. Other languages are out of
  scope for this version.
- **FR-002**: The custom word list MUST be optional in both the CLI and the web UI.
- **FR-003**: The system MUST support three detection modes:
  - **auto**: built-in lexicon only;
  - **combined**: built-in lexicon plus the custom list;
  - **custom**: custom list only (today's behavior).
- **FR-004**: When no mode is chosen, the default MUST be **combined** if a custom list is given and
  **auto** if it is not.
- **FR-005**: Built-in detection MUST always use all built-in lexicons (in this version, Spanish),
  independent of the language set by the user or detected in the transcription.
- **FR-006**: Built-in lexicon entries MUST be matched with exactly the same rules as custom words:
  normalization (case, accents, punctuation), whole-word matching, phrase matching, padding and
  span merging.
- **FR-007**: A word matched by both the built-in lexicon and the custom list MUST be masked and
  reported once.
- **FR-008**: "custom" mode without a word list MUST fail before processing with an actionable
  error (CLI exit code `1`).
- **FR-009**: Built-in detection MUST NOT fail because of the spoken language; when the audio is in a
  language without a lexicon, the run completes and masks only what the lexicons and custom list
  match.
- **FR-010**: In `auto` and `combined` modes, each JSON report entry MUST include its source
  (`builtin`, `custom`, or `both` for a merged span). In `custom` mode the report MUST stay
  identical to the previous version. The report remains a list of entries; the detection mode and
  lexicon languages are shown by the CLI and the web UI for every run.
- **FR-011**: The web UI MUST let the user choose the detection mode, MUST allow starting a job
  without a word list (unless "custom" mode is chosen), and MUST show the detection mode and the
  number of masked words per source in the job details.
- **FR-012**: The CLI MUST expose the detection mode as an option, documented in `--help`, and MUST
  keep accepting today's invocations with `--words FILE` without changing their syntax.
- **FR-013**: The CLI and the web UI MUST produce identical masked audio and reports for identical
  inputs, mode and options.
- **FR-014**: The built-in lexicon content MUST NOT be written to logs or to the report; the report
  lists only the matched words, as today. Showing the lexicon on explicit request is covered by
  FR-017.
- **FR-015**: The built-in lexicon MUST be plain, reviewable data maintained in the project
  (not fetched at runtime), so it can be audited and extended.
- **FR-016**: The built-in lexicons MUST contain strong profanity, sexual vulgarity, sex terms
  (including formal and clinical ones such as "sexo" or "pene"), illegal-drug references (slang and
  formal, such as "narco") and widely recognized slurs. They MUST NOT contain mild insults (e.g.
  "idiota", "bastardo") or words whose most common meaning is something else, even without accents
  (e.g. "coca", "polvo", "hierba", "jibaro").
- **FR-017**: Users MUST be able to view the built-in lexicons before processing: the CLI MUST offer
  an option that prints them (grouped by language) and exits without processing audio, and the web
  UI MUST offer them as a downloadable `.txt` file in the same format as a custom word list, so it
  can be edited and reused in `custom` mode.

### Key Entities

- **Built-in Lexicon**: a per-language list of vulgar words and phrases shipped with the tool.
  Attributes: language code, entries.
- **Custom Word List**: the optional user-provided `.txt` file (same format as today).
- **Detection Mode**: `auto`, `combined` or `custom`; decides which sources are used.
- **Masked Entry (report)**: existing `word`, `start`, `end`, plus `source`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can censor a recording with only the audio and a mask choice, with zero
  additional files, in both the CLI and the web UI.
- **SC-002**: On a Spanish reference recording with known profanity, checked manually, at least
  90% of the profane words that were correctly transcribed are masked in "auto" mode.
- **SC-003**: On a clean Spanish recording (no profanity), checked manually, fewer than 1
  false-positive mask per 10 minutes of audio in "auto" mode.
- **SC-004**: Every existing invocation that passes a word list keeps working without changes to
  its arguments, and "custom" mode produces output identical to the previous version.
- **SC-005**: The default offline test run passes without network access or a speech model, with
  detection modes covered by tests on synthetic transcriptions.

## Assumptions

- **Offline lexicon, no AI classifier**: to respect the project's offline, CPU-only and limited
  dependency rules, detection is lexicon-based (a curated word list), not a machine-learning
  toxicity model. Context-aware detection is out of scope.
- **Languages**: only Spanish is supported in this version (to fit the ~2 hour budget); English and
  other languages can be added later by adding lexicon data. A draft English lexicon is kept in
  `specs/006-auto-profanity-detection/deferred/en.txt` for that follow-up.
- **Default for word-list users**: when a user supplies a list without choosing a mode, built-in
  detection is added on top (combined). This means existing runs with a word list may now mask
  more words than before; users who want the old exact behavior choose "custom" mode.
- **Lexicon scope**: see FR-016; severity levels (strong/mild filtering) are out of scope.
- **No allow-list**: removing specific built-in words for a run (an "exceptions" list) is out of
  scope; users needing that use "custom" mode with their own list.
- **Recognizer self-censoring is out of scope**: detecting or masking words the recognizer has
  already replaced with asterisks (see Edge Cases) is not handled in this version; SC-002 counts
  only profane words that were transcribed as words.
- The feature fits the ~2 hour build budget because it reuses the existing matcher, masker,
  report and job flow unchanged in behavior.
