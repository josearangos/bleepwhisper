import importlib
import re
from collections.abc import Callable
from pathlib import Path

import pytest

from bleeper.core import InvalidInputError
from bleeper.ui import submit
from bleeper.ui.jobs import JobStatus, JobStore
from bleeper.ui.submit import create_job, validate_submission


def test_create_job_happy_path(
    store: JobStore, make_tone: Callable[..., Path], words_file: Callable[..., Path]
) -> None:
    audio = make_tone("Interview.WAV", seconds=1.0)
    words = words_file(["damn"])
    audio_bytes, words_bytes = audio.read_bytes(), words.read_bytes()

    job = create_job(
        store, audio, words, language="Spanish", preset="Classic beep", custom_mask=None
    )

    assert job.status == JobStatus.QUEUED
    assert job.progress == 0
    assert job.filename == "Interview.WAV"
    assert job.language == "Spanish"
    assert job.language_code == "es"
    assert job.mask == "beep"
    assert re.fullmatch(r"[0-9a-f]{12}", job.id)
    assert store.get(job.id) == job
    job_dir = store.data_dir / "jobs" / job.id
    assert (job_dir / "input.wav").read_bytes() == audio_bytes
    assert (job_dir / "words.txt").read_bytes() == words_bytes
    assert audio.read_bytes() == audio_bytes
    assert words.read_bytes() == words_bytes


def rejected(store: JobStore, message: str, **inputs: object) -> str:
    """Submit with defaults overridden by `inputs`; assert it fails and leaves no trace."""
    args = {"language": "Auto", "preset": "Classic beep", "custom_mask": None} | inputs
    with pytest.raises(InvalidInputError) as info:
        create_job(store, **args)  # type: ignore[arg-type]
    assert message in str(info.value)
    assert store.list() == []
    assert not (store.data_dir / "jobs").exists()
    return str(info.value)


@pytest.fixture
def valid(make_tone: Callable[..., Path], words_file: Callable[..., Path]) -> dict[str, Path]:
    return {"audio": make_tone("talk.wav", seconds=2.0), "words": words_file(["damn"])}


def test_no_audio(store: JobStore, valid: dict[str, Path]) -> None:
    assert (
        rejected(store, "", audio=None, words=valid["words"])
        == "Please upload an audio file (.wav or .mp3)."
    )


def test_wrong_audio_type(store: JobStore, valid: dict[str, Path], tmp_path: Path) -> None:
    ogg = tmp_path / "song.ogg"
    ogg.write_bytes(b"OggS")
    assert (
        rejected(store, "", audio=ogg, words=valid["words"])
        == "Unsupported audio format '.ogg'. Use a .wav or .mp3 file."
    )


def test_too_large(
    monkeypatch: pytest.MonkeyPatch, store: JobStore, valid: dict[str, Path]
) -> None:
    monkeypatch.setattr(submit, "MAX_BYTES", 1024**2 // 100)
    size = valid["audio"].stat().st_size / 1024**2
    message = rejected(store, "the limit is", **valid)
    assert message == (
        f"'talk.wav' is {size:.1f} MB; the limit is {submit.MAX_BYTES / 1024**2:g} MB. "
        "Trim or compress the file and try again."
    )


def test_exactly_at_size_limit_is_accepted(
    monkeypatch: pytest.MonkeyPatch, store: JobStore, valid: dict[str, Path]
) -> None:
    monkeypatch.setattr(submit, "MAX_BYTES", valid["audio"].stat().st_size)
    create_job(store, language="Auto", preset="Classic beep", custom_mask=None, **valid)
    assert len(store.list()) == 1


def test_unreadable_audio(store: JobStore, valid: dict[str, Path], tmp_path: Path) -> None:
    bad = tmp_path / "bad.wav"
    bad.write_bytes(b"not audio at all" * 64)
    rejected(
        store, "cannot read 'bad.wav': not a valid audio file", audio=bad, words=valid["words"]
    )


def test_zero_length_audio(
    store: JobStore, valid: dict[str, Path], make_tone: Callable[..., Path]
) -> None:
    empty = make_tone("empty.wav", seconds=0.0)
    assert (
        rejected(store, "", audio=empty, words=valid["words"])
        == "'empty.wav' contains no audio. Check the file."
    )


def test_too_long(monkeypatch: pytest.MonkeyPatch, store: JobStore, valid: dict[str, Path]) -> None:
    monkeypatch.setattr(submit, "MAX_SECONDS", 1.0)
    assert (
        rejected(store, "0:02 long; the limit is 30:00", **valid)
        == "'talk.wav' is 0:02 long; the limit is 30:00. Split the file and try again."
    )


def test_no_words_is_allowed_with_automatic(store: JobStore, valid: dict[str, Path]) -> None:
    job = create_job(store, valid["audio"], None, "Auto", "Classic beep", None)
    assert job.has_words is False
    assert not (store.job_dir(job.id) / "words.txt").exists()


def test_my_list_only_needs_words(store: JobStore, valid: dict[str, Path]) -> None:
    message = rejected(
        store, "needs a word list", audio=valid["audio"], words=None, detection="My list only"
    )
    assert "--" not in message


def test_built_in_only_rejects_words(store: JobStore, valid: dict[str, Path]) -> None:
    message = rejected(
        store,
        "does not use your word list",
        audio=valid["audio"],
        words=valid["words"],
        detection="Built-in only",
    )
    assert "--" not in message


def test_words_only_blanks_and_comments(
    store: JobStore, valid: dict[str, Path], words_file: Callable[..., Path]
) -> None:
    words = words_file(["", "# a comment", "   "], name="list.txt")
    assert validate_submission(valid["audio"], words, None, "Automatic") == 0
    message = rejected(
        store,
        "no forbidden words found",
        audio=valid["audio"],
        words=words,
        detection="My list only",
    )
    assert "list.txt" in message
    assert str(words.parent) not in message


def test_words_not_utf8(store: JobStore, valid: dict[str, Path], tmp_path: Path) -> None:
    words = tmp_path / "latin1.txt"
    words.write_bytes("groser\xeda\n".encode("latin-1"))
    rejected(store, "must be UTF-8", audio=valid["audio"], words=words)


def test_unreadable_custom_mask(store: JobStore, valid: dict[str, Path], tmp_path: Path) -> None:
    mask = tmp_path / "quack.wav"
    mask.write_bytes(b"garbage" * 100)
    message = rejected(store, "", custom_mask=mask, **valid)
    assert message.startswith("Custom mask: ")
    assert "quack.wav" in message


def test_custom_mask_overrides_preset(
    store: JobStore, valid: dict[str, Path], make_tone: Callable[..., Path]
) -> None:
    quack = make_tone("quack.wav", seconds=0.3, freq=700.0)
    job = create_job(store, language="Auto", preset="Low tone", custom_mask=quack, **valid)
    assert job.mask == "custom: quack.wav"
    assert (store.job_dir(job.id) / "mask.wav").read_bytes() == quack.read_bytes()

    plain = create_job(store, language="Auto", preset="Low tone", custom_mask=None, **valid)
    assert plain.mask == "tone"
    assert not list(store.job_dir(plain.id).glob("mask.*"))


def test_limits_and_model_follow_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BLEEPER_UI_MAX_UPLOAD_MB", "5")
    monkeypatch.setenv("BLEEPER_MODEL", "base")
    try:
        importlib.reload(submit)
        assert submit.MAX_BYTES == 5 * 1024 * 1024
        assert submit.MODEL == "base"
    finally:
        monkeypatch.delenv("BLEEPER_UI_MAX_UPLOAD_MB")
        monkeypatch.delenv("BLEEPER_MODEL")
        importlib.reload(submit)


def test_oversize_message_states_configured_limit(
    monkeypatch: pytest.MonkeyPatch, store: JobStore, valid: dict[str, Path]
) -> None:
    monkeypatch.setattr(submit, "MAX_BYTES", valid["audio"].stat().st_size - 1)
    message = rejected(store, "the limit is", **valid)
    assert f"the limit is {submit.MAX_BYTES / 1024**2:g} MB" in message


def test_song_masks_and_job_mapping(
    store: JobStore, make_tone: Callable[..., Path], words_file: Callable[..., Path]
) -> None:
    assert list(submit.MASKS.items())[3:] == [
        ("Song: vocal dropout", "vocal-dropout"),
        ("Song: reverse", "reverse"),
        ("Song: dip", "dip"),
    ]
    job = create_job(
        store,
        make_tone(seconds=1.0),
        words_file(["x"]),
        language="Auto",
        preset="Song: reverse",
        custom_mask=None,
    )
    assert job.mask == "reverse"
