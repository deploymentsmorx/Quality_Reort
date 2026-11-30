"""PDF and Excel for the Metco incoming inspection formats."""

from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle

from app.incoming_formats import FORMATS

OBS = ("m1", "m2", "m3", "m4", "m5")


def _job(job) -> dict:
    if isinstance(job, dict):
        return job
    return {
        "part_number": job.part_number,
        "part_name": job.part_name,
        "revision": job.revision,
        "customer": job.customer,
        "supplier_name": job.supplier_name,
        "report_date": job.report_date,
        "serial_number": job.serial_number,
        "work_order": getattr(job, "po_number", "") or job.work_order,
        "doc_number": job.doc_number,
        "po_number": getattr(job, "po_number", "") or job.work_order,
        "grn_number": getattr(job, "grn_number", "") or "",
        "sample_size": getattr(job, "sample_size", "") or "",
        "inspection_result": getattr(job, "inspection_result", "") or "",
        "prepared_by": getattr(job, "prepared_by", "") or "",
        "approved_by": getattr(job, "approved_by", "") or "",
        "report_format": getattr(job, "report_format", "") or "",
    }


def _text(row: dict, key: str) -> str:
    return str(row.get(key) or "")


def build_incoming_pdf(job, rows: list[dict]) -> bytes:
    return _render(job, rows, excel=False)


def build_incoming_xlsx(job, rows: list[dict]) -> bytes:
    return _render(job, rows, excel=True)


def _render(job, rows: list[dict], excel: bool) -> bytes:
    meta = _job(job)
    spec = FORMATS[meta.get("report_format") or ""]
    ordered = sorted(rows, key=lambda row: int(row.get("sort_index") or 0))
    header = [
        ["Company", spec["company"], "Format", spec["name"]],
        ["Part / Drg No", meta.get("part_number") or spec["part_number"], "PO No.", meta.get("po_number") or ""],
        ["Rev No.", meta.get("revision") or "", "GRN No.", meta.get("grn_number") or ""],
        ["Part name", meta.get("part_name") or spec["part_name"], "Serial No.", meta.get("serial_number") or ""],
        ["Customer", meta.get("customer") or spec.get("customer") or "", "Date", meta.get("report_date") or ""],
        ["Supplier", meta.get("supplier_name") or "", "Sample size", meta.get("sample_size") or "100% checked by vendor"],
    ]
    table_head = ["Sl", "Parameter", "Specification", "Tolerance", "Measuring tool", "1", "2", "3", "4", "5", "Remark"]
    body = []
    section = ""
    for row in ordered:
        area = _text(row, "work_area")
        if area and area != section:
            section = area
            body.append([section] + [""] * (len(table_head) - 1))
        body.append(
            [
                _text(row, "balloon_no"),
                _text(row, "characteristic"),
                _text(row, "nominal"),
                _text(row, "tol_text"),
                _text(row, "instrument"),
                *[_text(row, key) for key in OBS],
                _text(row, "sheet_result"),
            ]
        )
    footer = [
        [f"Result: {meta.get('inspection_result') or ''}     ACCEPTED  /  REJECTED  /  ACCEPTED ON DEVIATION"],
        [f"Prepared By: {meta.get('prepared_by') or ''}", "", "", "", "", f"Approved By: {meta.get('approved_by') or ''}"],
    ]
    if excel:
        return _xlsx(spec["title"], header, table_head, body, footer)
    return _pdf(spec["title"], header, table_head, body, footer)


def _pdf(title: str, header: list, table_head: list, body: list, footer: list) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), leftMargin=18, rightMargin=18, topMargin=16, bottomMargin=16)
    data = [[title] + [""] * (len(table_head) - 1)]
    for left_l, left_v, right_l, right_v in header:
        data.append([left_l, left_v, "", right_l, right_v] + [""] * (len(table_head) - 5))
    data.append(table_head)
    section_rows = set()
    for line in body:
        if line[1] == "" and line[0]:
            section_rows.add(len(data))
        data.append(line)
    for line in footer:
        padded = line + [""] * (len(table_head) - len(line))
        data.append(padded[: len(table_head)])
    table = Table(data, repeatRows=len(header) + 2)
    style = [
        ("SPAN", (0, 0), (-1, 0)),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0e6b66")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("BACKGROUND", (0, len(header) + 1), (-1, len(header) + 1), colors.HexColor("#d9ebe9")),
        ("FONTNAME", (0, len(header) + 1), (-1, len(header) + 1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#9bb8b6")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]
    for index in section_rows:
        style.append(("SPAN", (0, index), (-1, index)))
        style.append(("BACKGROUND", (0, index), (-1, index), colors.HexColor("#eef6f5")))
        style.append(("FONTNAME", (0, index), (-1, index), "Helvetica-Bold"))
    table.setStyle(TableStyle(style))
    doc.build([table])
    return buffer.getvalue()


def _xlsx(title: str, header: list, table_head: list, body: list, footer: list) -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = "Incoming"
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToPage = True
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
    thin = Border(
        left=Side(style="thin", color="9BB8B6"),
        right=Side(style="thin", color="9BB8B6"),
        top=Side(style="thin", color="9BB8B6"),
        bottom=Side(style="thin", color="9BB8B6"),
    )
    width = len(table_head)
    sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=width)
    sheet.cell(1, 1, title).font = Font(name="Arial", bold=True, color="FFFFFF", size=14)
    sheet.cell(1, 1).fill = PatternFill("solid", fgColor="0E6B66")
    sheet.cell(1, 1).alignment = Alignment(horizontal="center")
    row_index = 2
    for left_l, left_v, right_l, right_v in header:
        sheet.cell(row_index, 1, left_l).font = Font(name="Arial", bold=True, size=9)
        sheet.cell(row_index, 2, left_v)
        sheet.cell(row_index, 4, right_l).font = Font(name="Arial", bold=True, size=9)
        sheet.cell(row_index, 5, right_v)
        row_index += 1
    head_row = row_index
    for col, text in enumerate(table_head, start=1):
        cell = sheet.cell(head_row, col, text)
        cell.font = Font(name="Arial", bold=True, size=9)
        cell.fill = PatternFill("solid", fgColor="D9EBE9")
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
        cell.border = thin
    row_index = head_row + 1
    for line in body:
        section = line[1] == "" and bool(line[0])
        for col, text in enumerate(line, start=1):
            cell = sheet.cell(row_index, col, text)
            cell.font = Font(name="Arial", bold=section, size=9)
            cell.border = thin
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            if section:
                cell.fill = PatternFill("solid", fgColor="EEF6F5")
        if section:
            sheet.merge_cells(start_row=row_index, start_column=1, end_row=row_index, end_column=width)
        row_index += 1
    for line in footer:
        sheet.merge_cells(start_row=row_index, start_column=1, end_row=row_index, end_column=width)
        sheet.cell(row_index, 1, "  ".join(part for part in line if part)).font = Font(name="Arial", size=9)
        row_index += 1
    for index, size in enumerate([8, 36, 28, 14, 16, 12, 12, 12, 12, 12, 16], start=1):
        sheet.column_dimensions[get_column_letter(index)].width = size
    sheet.row_dimensions[1].height = 22
    sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()
