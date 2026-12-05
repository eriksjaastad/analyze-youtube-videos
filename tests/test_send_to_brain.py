"""The filing step hands each saved report to ai-memory's video_lessons (#9337)."""
import subprocess
from unittest.mock import MagicMock

import pytest

from scripts import librarian
from scripts.librarian import send_to_brain  # the real one; conftest stubs the module attribute


def test_send_to_brain_runs_video_lessons_with_absolute_paths(tmp_path, monkeypatch):
    calls = []

    def run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(subprocess, "run", run)
    memory = tmp_path / "ai-memory"
    monkeypatch.setattr(librarian, "AI_MEMORY_DIR", memory)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(librarian, "LIBRARY_DIR", librarian.Path("lib"))  # relative, like the default

    assert send_to_brain(librarian.Path("lib/agentic-work/report.md")) is True
    cmd, kwargs = calls[0]
    assert cmd == [
        "doppler", "run", "--", "uv", "run", "python", "-m", "scripts.video_lessons",
        "--library", str(tmp_path / "lib"), str(tmp_path / "lib" / "agentic-work" / "report.md"),
    ]
    assert kwargs["cwd"] == memory


def _failing(kind):
    def run(cmd, **kw):
        if kind == "exit":
            return subprocess.CompletedProcess(cmd, 2, "", "no such report")
        if kind == "missing":
            raise FileNotFoundError("doppler")
        raise subprocess.TimeoutExpired(cmd, 300)
    return run


@pytest.mark.parametrize("kind", ["exit", "missing", "timeout"])
def test_send_to_brain_failure_only_warns(kind, tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(subprocess, "run", _failing(kind))
    with caplog.at_level("WARNING", logger=librarian.logger.name):
        assert send_to_brain(tmp_path / "r.md") is False
    assert "lesson not written" in caplog.text
    if kind == "exit":
        assert "exit 2" in caplog.text and "no such report" in caplog.text


DATA = {
    "title": "A video", "channel": "Chan", "date": "20261201",
    "url": "https://youtu.be/abc123", "video_id": "abc123", "view_count": 0,
    "like_count": 0, "duration_string": "1:00", "tags": [], "chapters": [],
    "transcript": "",
}


def _save(tmp_path, monkeypatch):
    monkeypatch.setattr(librarian, "LIBRARY_DIR", tmp_path / "library")
    analysis = tmp_path / "analysis.md"
    analysis.write_text("Workflow only, no claim table.", encoding="utf-8")
    monkeypatch.setattr(librarian, "get_video_data", lambda *a, **k: dict(DATA))
    args = MagicMock(analysis_file=str(analysis), no_whisper=True, subdir="agentic-work",
                     dry_run=False, data_file=None)
    return librarian.process_single_video("https://youtu.be/abc123", args)


def test_save_mode_sends_the_saved_report_to_the_brain(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(librarian, "send_to_brain", sent.append)
    assert _save(tmp_path, monkeypatch) is True
    assert len(sent) == 1 and sent[0].exists() and sent[0].parent.name == "agentic-work"


@pytest.mark.parametrize("kind", ["exit", "missing", "timeout"])
def test_save_mode_keeps_report_and_index_when_the_brain_fails(kind, tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(librarian, "send_to_brain", send_to_brain)  # the real helper
    monkeypatch.setattr(subprocess, "run", _failing(kind))
    with caplog.at_level("WARNING", logger=librarian.logger.name):
        assert _save(tmp_path, monkeypatch) is True
    assert "lesson not written" in caplog.text
    assert list((tmp_path / "library" / "agentic-work").glob("*.md"))
    assert "abc123" in (tmp_path / "library" / "index.yaml").read_text(encoding="utf-8")
