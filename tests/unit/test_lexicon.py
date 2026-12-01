import pytest

from bleeper.core.errors import InvalidInputError
from bleeper.core.lexicon import (
    build_entries,
    builtin_text,
    describe_detection,
    load_builtin,
    resolve_detection,
    validate_detection,
)
from bleeper.core.matching import normalize
from bleeper.core.models import ProcessResult, ReportEntry
from bleeper.core.words import parse_words

DENY = (
    "chimba concha polla huevo huevos paja bicho cuca pico pito perra zorra sapo carajo coger "
    "coca perico polvo porro hierba mota heroina idiota bastardo con as mi negro hueva jibaro "
    "monda mondas hp lpm cachondo"
).split()


def test_builtin_entries_are_tagged_and_unique() -> None:
    entries = load_builtin()
    assert entries and all(e.source == "builtin" for e in entries)
    tokens = [e.tokens for e in entries]
    assert len(tokens) == len(set(tokens))
    for word in ("hijueputa", "mierda", "sexo"):
        assert (word,) in tokens


def test_builtin_excludes_ambiguous_words() -> None:
    tokens = {e.tokens for e in load_builtin()}
    for word in DENY:
        assert tuple(normalize(word)) not in tokens, word


def test_resolve_detection() -> None:
    assert resolve_detection(None, True) == "combined"
    assert resolve_detection(None, False) == "auto"
    assert resolve_detection("custom", True) == "custom"
    assert resolve_detection("auto", False) == "auto"


@pytest.mark.parametrize(
    ("detection", "has_words", "message"),
    [
        ("nope", True, "unknown detection mode 'nope'. Choose one of: auto, combined, custom."),
        (
            "custom",
            False,
            "custom detection needs a word list; pass --words FILE or use --detect auto.",
        ),
        (
            "auto",
            True,
            "--words has no effect with --detect auto; remove it or use --detect combined.",
        ),
    ],
)
def test_validate_detection_errors(detection: str, has_words: bool, message: str) -> None:
    with pytest.raises(InvalidInputError) as info:
        validate_detection(detection, has_words)
    assert str(info.value) == message


@pytest.mark.parametrize(
    ("detection", "has_words"),
    [(None, True), (None, False), ("auto", False), ("combined", True), ("combined", False)]
    + [("custom", True)],
)
def test_validate_detection_accepts(detection: str | None, has_words: bool) -> None:
    validate_detection(detection, has_words)


def test_build_entries_modes() -> None:
    custom = parse_words("acme\nmierda")
    builtin = load_builtin()
    assert build_entries("auto", custom) == builtin
    assert build_entries("custom", custom) == custom
    combined = build_entries("combined", custom)
    assert combined[:2] == custom
    assert [e.tokens for e in combined].count(("mierda",)) == 1
    assert next(e for e in combined if e.tokens == ("mierda",)).source == "custom"
    assert len(combined) == len(builtin) + 1


def result(detection: str, *sources: str) -> ProcessResult:
    report = [ReportEntry("x", 0.0, 1.0, source=s) for s in sources]
    languages = () if detection == "custom" else ("es",)
    return ProcessResult(None, None, report, "es", (), detection, languages)  # type: ignore[arg-type]


def test_describe_detection() -> None:
    assert (
        describe_detection(result("auto", "builtin", "builtin"))
        == "Detection: auto (built-in es) · 2 built-in"
    )
    assert (
        describe_detection(result("combined", "builtin", "builtin", "custom"))
        == "Detection: combined (built-in es + your list) · 2 built-in, 1 custom"
    )
    assert describe_detection(result("custom")) == "Detection: custom (your list)"
    assert describe_detection(result("auto")) == "Detection: auto (built-in es)"
    assert (
        describe_detection(result("combined", "both"))
        == "Detection: combined (built-in es + your list) · 1 built-in, 1 custom"
    )


def test_builtin_text_round_trips() -> None:
    text = builtin_text()
    assert "# --- es ---" in text and text.endswith("\n")
    assert [e.tokens for e in parse_words(text)] == [e.tokens for e in load_builtin()]
