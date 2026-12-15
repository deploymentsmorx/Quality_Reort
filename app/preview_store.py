"""Persist the tablet/web edited report HTML so PDF/Excel downloads match what the user sees."""

from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
_DIR = _ROOT / "data" / "preview_html"


def _path(job_id: int) -> Path:
    return _DIR / f"{int(job_id)}.html"


def save_preview_html(job_id: int, html: str) -> None:
    text = (html or "").strip()
    if not text:
        clear_preview_html(job_id)
        return
    _DIR.mkdir(parents=True, exist_ok=True)
    _path(job_id).write_text(text, encoding="utf-8")


def load_preview_html(job_id: int) -> str | None:
    path = _path(job_id)
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8").strip()
    return text or None


def clear_preview_html(job_id: int) -> None:
    path = _path(job_id)
    if path.is_file():
        path.unlink()
