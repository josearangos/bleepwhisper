# Contract: Web UI changes

## Form

| Control | Change |
|---------|--------|
| "Forbidden words" file | Label → "Forbidden words (optional)". May be left empty. |
| "Detection" radio | **New.** `Automatic` (default → `detection=None`), `Built-in only` (→ `auto`), `My list only` (→ `custom`). |
| "Download built-in word list" button | **New.** Downloads `builtin-words.txt` = `builtin_text()`, written once at startup to the data dir. |

## Validation (before a job is created; message shown as `❌ ...`)

Same rules as the core (`validate_detection`), with UI wording that names form controls instead of
CLI flags:

| Situation | Message |
|-----------|---------|
| `My list only` without a list | `❌ "My list only" needs a word list: upload one or choose Automatic.` |
| `Built-in only` with a list | `❌ "Built-in only" does not use your word list: remove it or choose Automatic.` |

The existing list checks still apply when a list is uploaded. An empty list is accepted unless
`My list only`.

## Job flow

- `words.txt` is copied to the job dir only when uploaded; the worker passes `None` otherwise.
- The worker passes `detection` and stores `describe_detection(result)` on the job.
- Queued status line: `✅ Job <id> queued: <file> (detection: Automatic, mask: beep).` plus the
  forbidden-word count when a list was uploaded.
- Job details (done): existing summary plus the detection line, e.g.
  `Detection: auto (built-in es) · 3 built-in`. Per-word sources are in the downloadable report.

## Parity rule

For the same audio, list (or none), detection choice, mask and language, the UI's WAV and report
are byte-identical to the CLI's.
