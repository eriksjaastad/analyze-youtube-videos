"""The Whisper fallback transcribes real audio end to end (#9286).

av 19 dropped the av.open() keyword faster-whisper 1.2.1 passes, so every
call failed and transcribe_with_whisper() returned None. This runs the real
decoder and model on a short spoken fixture. It needs the whisper extra and,
on first run, downloads the "base" model from Hugging Face:

    uv run --extra whisper pytest tests/test_whisper_fallback.py
"""
from pathlib import Path

import pytest

pytest.importorskip("faster_whisper", reason="needs `uv run --extra whisper`")

from scripts.librarian import transcribe_with_whisper

FIXTURE = Path(__file__).parent / "fixtures" / "whisper_hello.wav"


def test_transcribe_with_whisper_returns_spoken_words():
    transcript = transcribe_with_whisper(FIXTURE)

    assert transcript is not None
    assert "fox" in transcript.lower()
