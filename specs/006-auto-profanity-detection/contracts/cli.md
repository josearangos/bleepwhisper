# Contract: CLI changes

```bash
bleeper INPUT [--words FILE] [--detect {auto,combined,custom}]
        (--mask FILE | --preset {beep,tone,noise} | --style {vocal-dropout,reverse,dip})
        -o OUTPUT [--dip-db DB] [--model NAME] [--lang CODE] [--padding MS] [--report FILE]
bleeper --list-builtin
```

| Option | Default | Description |
|--------|---------|-------------|
| `--words FILE` | — | **Now optional.** Custom word list, same format as before. |
| `--detect MODE` | `combined` with `--words`, `auto` without | **New.** `auto`: built-in lexicon only; `combined`: built-in + `--words`; `custom`: `--words` only (previous behavior). |
| `--list-builtin` | — | **New.** Print the built-in lexicon (Spanish) in word-list format and exit `0`. No other argument is required; any other argument is ignored. |

`INPUT`, `-o` and exactly one of `--mask` / `--preset` / `--style` are still required for a
masking run; missing ones produce the usual `error: ...` with exit code `1`.

## Errors (exit 1)

| Situation | Message (stderr) |
|-----------|------------------|
| `--detect custom` without `--words` | `error: custom detection needs a word list; pass --words FILE or use --detect auto.` |
| `--detect auto` with `--words` | `error: --words has no effect with --detect auto; remove it or use --detect combined.` |
| `--detect` other value | argparse choices error, exit 1 |

## Examples

```bash
bleeper episode.mp3 --preset beep -o out/clean.wav                         # auto
bleeper episode.mp3 --words extra.txt --preset beep -o out/clean.wav       # combined
bleeper episode.mp3 --words words.txt --detect custom --preset beep -o out/clean.wav  # previous behavior
bleeper --list-builtin > my-words.txt
```

## Output (stdout)

One new line, `describe_detection(result)`, printed after the count:

```text
Masked 3 spans.
Detection: combined (built-in es + your list) · 2 built-in, 1 custom
Output: out/clean.wav
Report: out/clean.json
```
