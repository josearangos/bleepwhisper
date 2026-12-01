# Quickstart: validate automatic profanity detection

Prerequisites: `uv pip install -e ".[dev]"`, `ffmpeg` on `PATH`. Sections 1–2 need no Whisper model.

## 1. Automated checks (offline, no model)

```bash
ruff format --check && ruff check
pytest
```

Expected: all pass. Coverage of this feature: `tests/unit/test_lexicon.py` (Spanish lexicon loads,
deny-list guard, mode resolution, merge/dedupe/source), `test_words.py`,
`test_matching.py`, `test_spans.py`, `test_report.py`, `test_ui_submit.py`, `test_ui_jobs.py`,
`test_ui_worker.py`, and `tests/integration/test_pipeline.py`, `test_cli.py`, `test_ui_app.py`,
`test_ui_parity.py` with the fake transcriber.

## 2. CLI contract without audio

```bash
bleeper --list-builtin | head          # exit 0, "# --- es ---" section
bleeper --list-builtin > /tmp/builtin.txt && grep -c . /tmp/builtin.txt
bleeper x.wav --detect custom --preset beep -o out.wav; echo $?   # error about word list, 1
bleeper x.wav --words /tmp/builtin.txt --detect auto --preset beep -o out.wav; echo $?  # 1
```

See [contracts/cli.md](contracts/cli.md) for the exact messages.

## 3. End-to-end with a model (manual, local samples)

```bash
mkdir -p out
# auto: no word list (US1)
bleeper samples/prueba_parcero.wav --preset beep -o out/auto.wav --lang es
cat out/auto.json            # entries with "source": "builtin"

# combined: extra custom word (US2)
printf 'parcero\n' > /tmp/extra.txt
bleeper samples/prueba_parcero.wav --words /tmp/extra.txt --preset beep -o out/combined.wav --lang es

# custom: previous behavior (US3) — report has no "source" field
bleeper samples/prueba_parcero.wav --words samples/groserias_colombianas.txt --detect custom \
  --preset beep -o out/custom.wav --lang es
```

Expected: stdout shows the `Detection:` line ([contracts/cli.md](contracts/cli.md)); the report
follows [contracts/report.md](contracts/report.md). Manual quality check (spec SC-002, SC-003):

- **SC-002**: listen to `samples/prueba_parcero.wav` and write down the profane words in it (skip
  any the recognizer clearly misheard). At least 90% of them must appear in `out/auto.json`.
- **SC-003**: run `auto` on a clean Spanish recording (no profanity, e.g. a news clip); fewer than
  1 mask per 10 minutes of audio.

Note both results in the PR description.

## 4. Web UI

```bash
bleeper-ui
```

- Upload audio only, keep "Automatic", submit → job finishes; details show
  `Detection: auto (built-in es) · N built-in`.
- Click "Download built-in word list", upload that file with "My list only" → accepted.
- Choose "My list only" without a list → `❌` error, no job created.
- Same inputs as section 3 → WAV and report identical to the CLI ([contracts/ui.md](contracts/ui.md)).
