"""Built-in profanity lexicons and detection-mode resolution (pure)."""

from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache
from importlib.resources import files

from bleeper.core.errors import InvalidInputError
from bleeper.core.models import ProcessResult
from bleeper.core.words import ForbiddenEntry, parse_words

DETECTION_MODES = ("auto", "combined", "custom")
LEXICON_LANGUAGES = ("es",)


@lru_cache(maxsize=1)
def _load_builtin() -> tuple[ForbiddenEntry, ...]:
    entries: list[ForbiddenEntry] = []
    seen: set[tuple[str, ...]] = set()
    for code in LEXICON_LANGUAGES:
        text = files("bleeper.core").joinpath(f"lexicons/{code}.txt").read_text(encoding="utf-8")
        for entry in parse_words(text, source="builtin"):
            if entry.tokens not in seen:
                seen.add(entry.tokens)
                entries.append(entry)
    return tuple(entries)


def load_builtin() -> list[ForbiddenEntry]:
    """All built-in entries, tagged `source="builtin"` (first language wins on duplicates)."""
    return list(_load_builtin())


def resolve_detection(detection: str | None, has_words: bool) -> str:
    if detection is not None:
        return detection
    return "combined" if has_words else "auto"


def validate_detection(detection: str | None, has_words: bool) -> None:
    if detection is not None and detection not in DETECTION_MODES:
        raise InvalidInputError(
            f"unknown detection mode '{detection}'. Choose one of: auto, combined, custom."
        )
    if detection == "custom" and not has_words:
        raise InvalidInputError(
            "custom detection needs a word list; pass --words FILE or use --detect auto."
        )
    if detection == "auto" and has_words:
        raise InvalidInputError(
            "--words has no effect with --detect auto; remove it or use --detect combined."
        )


def build_entries(detection: str, custom: Sequence[ForbiddenEntry]) -> list[ForbiddenEntry]:
    if detection == "auto":
        return load_builtin()
    if detection == "custom":
        return list(custom)
    present = {entry.tokens for entry in custom}
    return list(custom) + [e for e in load_builtin() if e.tokens not in present]


def builtin_text() -> str:
    """The built-in lexicon as a plain word list, accepted unchanged as a custom list."""
    parts = ["# Bleeper built-in lexicon\n"]
    for code in LEXICON_LANGUAGES:
        text = files("bleeper.core").joinpath(f"lexicons/{code}.txt").read_text(encoding="utf-8")
        parts.append(f"\n# --- {code} ---\n")
        parts.extend(f"{entry.original}\n" for entry in parse_words(text, source="builtin"))
    return "".join(parts)


def describe_detection(result: ProcessResult) -> str:
    """One line telling which detection mode ran and how many words each source masked."""
    languages = ", ".join(result.lexicon_languages)
    if result.detection == "auto":
        head = f"Detection: auto (built-in {languages})"
    elif result.detection == "combined":
        head = f"Detection: combined (built-in {languages} + your list)"
    else:
        return "Detection: custom (your list)"
    builtin = sum(e.source in ("builtin", "both") for e in result.report)
    custom = sum(e.source in ("custom", "both") for e in result.report)
    if not result.report:
        return head
    counts = [f"{builtin} built-in"]
    if result.detection == "combined":
        counts.append(f"{custom} custom")
    return f"{head} · {', '.join(counts)}"
