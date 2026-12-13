"""Filled reports: same row data, dynamic PDF or Excel per selected format."""

from __future__ import annotations

from app.html_report import build_incoming_pdf as build_pdf_from_html_template
from app.incoming_export import build_incoming_pdf as build_pdf_tabular
from app.incoming_export import build_incoming_xlsx as build_xlsx_tabular
from app.incoming_formats import FORMATS


def _format_id(job) -> str:
    if isinstance(job, dict):
        return str(job.get("report_format") or "")
    return str(getattr(job, "report_format", "") or "")


def build_dynamic_pdf(job, rows: list[dict]) -> bytes:
    kind = _format_id(job)
    spec = FORMATS.get(kind) or {}
    # TATA Save PDF must use the same filled HTML as Open filled format.
    if spec.get("html_template"):
        try:
            return build_pdf_from_html_template(job, rows)
        except Exception:
            if kind == "tata_mechanical":
                return build_pdf_tabular(job, rows)
            raise
    return build_pdf_tabular(job, rows)


def build_dynamic_xlsx(job, rows: list[dict]) -> bytes:
    return build_xlsx_tabular(job, rows)