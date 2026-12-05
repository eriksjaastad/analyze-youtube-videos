"""The filing step hands each saved report to ai-memory's video_lessons (#9337)."""
import subprocess
from unittest.mock import MagicMock

from scripts import librarian
from scripts.librarian import send_to_brain  # the real one; conftest stubs the module attribute


def test_send_to_brain_runs_video_lessons_on_the_report(tmp_path, monkeypatch):
    calls = []

    def run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(librarian, "AI_MEMORY_DIR", tmp_path)
    report = tmp_path / "report.md"

    assert send_to_brain(report) is True
    cmd, kwargs = calls[0]
    assert cmd[-3:] == ["-m", "scripts.video_lessons", str(report.resolve())]
    assert cmd[:3] == ["doppler", "run", "--"]
    assert kwargs["cwd"] == tmp_path


def test_send_to_brain_failure_only_warns(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(subprocess, "run",
                        lambda cmd, **kw: subprocess.CompletedProcess(cmd, 2, "", "no such report"))
    with caplog.at_level("WARNING", logger=librarian.logger.name):
        assert send_to_brain(tmp_path / "missing.md") is False
    assert "exit 2" in caplog.text and "no such report" in caplog.text


def test_send_to_brain_missing_tool_only_warns(tmp_path, monkeypatch, caplog):
    def run(cmd, **kw):
        raise FileNotFoundError("doppler")

    monkeypatch.setattr(subprocess, "run", run)
    with caplog.at_level("WARNING", logger=librarian.logger.name):
        assert send_to_brain(tmp_path / "r.md") is False
    assert "lesson not written" in caplog.text


def test_save_mode_sends_the_saved_report_to_the_brain(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(librarian, "send_to_brain", sent.append)
    monkeypatch.setattr(librarian, "LIBRARY_DIR", tmp_path / "library")
    analysis = tmp_path / "analysis.md"
    analysis.write_text("Workflow only, no claim table.", encoding="utf-8")
    data = {
        "title": "A video", "channel": "Chan", "date": "20261201",
        "url": "https://youtu.be/abc123", "video_id": "abc123", "view_count": 0,
        "like_count": 0, "duration_string": "1:00", "tags": [], "chapters": [],
        "transcript": "",
    }
    monkeypatch.setattr(librarian, "get_video_data", lambda *a, **k: dict(data))
    args = MagicMock(analysis_file=str(analysis), no_whisper=True, subdir=None,
                     dry_run=False, data_file=None)

    assert librarian.process_single_video("https://youtu.be/abc123", args) is True
    assert len(sent) == 1 and sent[0].exists() and sent[0].suffix == ".md"
