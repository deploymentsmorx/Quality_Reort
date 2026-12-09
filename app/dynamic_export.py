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
    # TATA: match Excel (landscape A4, page-1 full header, page-2+ Additional Sheet).
    # HTML→PDF was crushing column widths and mangling page-1 format.
    if kind == "tata_mechanical":
        return build_pdf_tabular(job, rows)
    if spec.get("html_template"):
        return build_pdf_from_html_template(job, rows)
    return build_pdf_tabular(job, rows)


def build_dynamic_xlsx(job, rows: list[dict]) -> bytes:
    return build_xlsx_tabular(job, rows)