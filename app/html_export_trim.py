"""Trim job rows to pen-filled content only for HTML/PDF export."""

from __future__ import annotations

from app.incoming_formats import observation_keys


def _text(row: dict, key: str) -> str:
    return str(row.get(key) or "").strip()


def row_has_pen(row: dict, measure_keys: list[str]) -> bool:
    if any(_text(row, key) for key in measure_keys):
        return True
    if _text(row, "sheet_result"):
        return True
    return False


def rows_for_export(rows: list[dict], kind: str) -> list[dict]:
    """Export the full printed form; pen cells are overlaid without dropping sections or tables."""
    return rows