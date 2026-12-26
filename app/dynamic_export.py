"""Filled reports: same row data, dynamic PDF or Excel per selected format."""

from __future__ import annotations

from app.html_report import build_incoming_pdf as build_pdf_from_html_template
from app.html_report import build_pdf_from_preview_html
from app.incoming_export import build_incoming_pdf as build_pdf_tabular
from app.incoming_export import build_incoming_xlsx as build_xlsx_tabular
from app.incoming_export import build_xlsx_from_preview_html
from app.incoming_formats import FORMATS
from app.preview_store import load_preview_html


def _format_id(job) -> str:
    if isinstance(job, dict):
        return str(job.get("report_format") or "")
    return str(getattr(job, "report_format", "") or "")


def _job_id(job) -> int | None:
    if isinstance(job, dict):
        value = job.get("id")
    else:
        value = getattr(job, "id", None)
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def build_dynamic_pdf(job, rows: list[dict]) -> bytes:
    kind = _format_id(job)
    if kind == "tata_mechanical":
        from app.tata_master import build_tata_pdf

        return build_tata_pdf(job, rows)
    spec = FORMATS.get(kind) or {}
    job_id = _job_id(job)
    preview = load_preview_html(job_id) if job_id else None
    # On-screen edits (APK/web) must appear in the downloaded PDF.
    if preview:
        return build_pdf_from_preview_html(preview, kind)
    if spec.get("html_template"):
        try:
            return build_pdf_from_html_template(job, rows)
        except Exception:
            if kind == "tata_mechanical":
                return build_pdf_tabular(job, rows)
            raise
    return build_pdf_tabular(job, rows)


def build_dynamic_xlsx(job, rows: list[dict]) -> bytes:
    kind = _format_id(job)
    if kind == "tata_mechanical":
        from app.tata_master import build_tata_xlsx

        return build_tata_xlsx(job, rows)
    job_id = _job_id(job)
    preview = load_preview_html(job_id) if job_id else None
    if preview:
        try:
            return build_xlsx_from_preview_html(preview, kind)
        except Exception:
            pass
    return build_xlsx_tabular(job, rows)
