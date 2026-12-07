"""PDF and Excel for the Metco incoming inspection formats."""

from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.incoming_formats import FORMATS, observation_keys, observation_labels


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
        "lot_size": getattr(job, "lot_size", "") or "",
        "inspection_result": getattr(job, "inspection_result", "") or "",
        "prepared_by": getattr(job, "prepared_by", "") or "",
        "approved_by": getattr(job, "approved_by", "") or "",
        "report_format": getattr(job, "report_format", "") or "",
        "company_name": getattr(job, "company_name", "") or "",
        "job_number": getattr(job, "job_number", "") or "",
    }


def _text(row: dict, key: str) -> str:
    return str(row.get(key) or "")


def build_incoming_pdf(job, rows: list[dict]) -> bytes:
    return _render(job, rows, excel=False)


def build_incoming_xlsx(job, rows: list[dict]) -> bytes:
    return _render(job, rows, excel=True)


def _render(job, rows: list[dict], excel: bool) -> bytes:
    meta = _job(job)
    kind = meta.get("report_format") or ""
    spec = FORMATS[kind]
    keys = observation_keys(kind)
    labels = observation_labels(kind)
    ordered = sorted(rows, key=lambda row: int(row.get("sort_index") or 0))
    if kind == "tata_mechanical":
        return _render_tata(meta, spec, ordered, keys, excel)
    form_line = " ".join(part for part in (spec.get("form_no"), spec.get("form_rev"), spec.get("form_date")) if part)
    company_line = (meta.get("company_name") or spec.get("company") or "").strip()
    report_title = (spec.get("title") or "INSPECTION REPORT").strip()
    header = [
        ["Part / Drg No", meta.get("part_number") or spec["part_number"], "PO No.", meta.get("po_number") or ""],
        ["Rev No.", meta.get("revision") or "", "Lot size", meta.get("lot_size") or ""],
        ["Part name", meta.get("part_name") or spec["part_name"], "Serial No.", meta.get("serial_number") or ""],
        ["Customer", meta.get("customer") or spec.get("customer") or "", "Date", meta.get("report_date") or ""],
        ["Supplier", meta.get("supplier_name") or "", "GRN No.", meta.get("grn_number") or ""],
        ["Sample size", meta.get("sample_size") or "100% checked by vendor", "Note", spec.get("note") or ""],
    ]
    family = spec.get("family") or "incoming"
    if family == "annexure":
        table_head = ["Sl. No.", "BOM Item No.", "Part No.", "Desription", "Part Serial No.", "IR No."]
    elif family == "ctq":
        table_head = ["Sl No", "Characteristics", "Value", "Tol", "Instrument", *labels, "Result", "Remarks"]
    elif family == "tld_mini":
        table_head = ["Item No.", "Description / Parameter", "Min", "Max", "Instrument Used", *labels, "Status", "Remarks"]
    elif family == "mechanical":
        inst_col = ["Inst. ID No"] if spec.get("format") in {"tata", "pooja", "ie"} else []
        table_head = ["Sr", "Parameters", "Specification", "Zone", "Tol.", "Instrument/ Jig/Fixture", *inst_col, *labels, "Remarks"]
    elif family == "tmx":
        table_head = ["Sl no", "Parameter Description", "Dim", "Tol", "Instrument Used", *labels, "Result", "Remarks"]
    else:
        table_head = ["Sl", "Parameter", "Specification", "Tolerance", "Measuring tool", *labels, "Remark"]
    body = []
    section = ""
    for row in ordered:
        area = _text(row, "work_area")
        if area and area != section and family not in {"annexure", "ctq"}:
            section = area
            body.append([section] + [""] * (len(table_head) - 1))
        if family == "annexure":
            line = [
                _text(row, "balloon_no"),
                _text(row, "instrument_id"),
                _text(row, "nominal"),
                _text(row, "instrument"),
                _text(row, "m1"),
                _text(row, "m2"),
            ]
        elif family == "ctq":
            line = [
                _text(row, "balloon_no"),
                _text(row, "characteristic"),
                _text(row, "nominal"),
                _text(row, "tol_text"),
                _text(row, "instrument"),
                *[_text(row, key) for key in keys],
                _text(row, "sheet_result"),
                _text(row, "ocr_note"),
            ]
        elif family == "tld_mini":
            line = [
                _text(row, "balloon_no"),
                _text(row, "characteristic"),
                _text(row, "unit"),
                _text(row, "tol_text"),
                _text(row, "instrument"),
                *[_text(row, key) for key in keys],
                _text(row, "sheet_result"),
                _text(row, "ocr_note"),
            ]
        elif family == "mechanical":
            line = [
                _text(row, "balloon_no"),
                _text(row, "characteristic"),
                _text(row, "nominal"),
                _text(row, "unit"),
                _text(row, "tol_text"),
                _text(row, "instrument"),
            ]
            if spec.get("format") in {"tata", "pooja", "ie"}:
                line.append(_text(row, "instrument_id"))
            line.extend([_text(row, key) for key in keys])
            line.append(_text(row, "sheet_result"))
        elif family == "tmx":
            line = [
                _text(row, "balloon_no"),
                _text(row, "characteristic"),
                _text(row, "nominal"),
                _text(row, "tol_text"),
                _text(row, "instrument"),
                *[_text(row, key) for key in keys],
                _text(row, "sheet_result"),
                "",
            ]
        else:
            line = [
                _text(row, "balloon_no"),
                _text(row, "characteristic"),
                _text(row, "nominal"),
                _text(row, "tol_text"),
                _text(row, "instrument"),
                *[_text(row, key) for key in keys],
                _text(row, "sheet_result"),
            ]
        body.append(line)
    footer = [
        [f"Result: {meta.get('inspection_result') or ''}     ACCEPTED  /  REJECTED  /  ACCEPTED ON DEVIATION"],
        [f"Prepared By: {meta.get('prepared_by') or ''}", "", "", "", "", f"Approved By: {meta.get('approved_by') or ''}"],
    ]
    portrait = family in {"incoming", "tmx", "ctq", "annexure"} and kind not in {
        "ie_master",
        "tata_mechanical",
        "pooja_mechanical",
        "ie_mechanical",
        "tld_mini_gse2",
    }
    if excel:
        return _xlsx(report_title, company_line, form_line, header, table_head, body, footer, portrait=portrait)
    return _pdf(
        report_title,
        company_line,
        form_line,
        header,
        table_head,
        body,
        footer,
        kind=kind,
        family=family,
    )


def _page_size(kind: str, family: str):
    if kind in {"ie_master", "tata_mechanical", "pooja_mechanical", "ie_mechanical", "tld_mini_gse2"}:
        return landscape(A4)
    if family in {"incoming", "tmx"}:
        return A4
    return landscape(A4)


def _pdf(
    report_title: str,
    company: str,
    form_line: str,
    header: list,
    table_head: list,
    body: list,
    footer: list,
    *,
    kind: str = "",
    family: str = "",
) -> bytes:
    """Dynamic table PDF: all rows, extra pages when the table is long."""
    buffer = io.BytesIO()
    page_size = _page_size(kind, family)
    doc = SimpleDocTemplate(buffer, pagesize=page_size, leftMargin=18, rightMargin=18, topMargin=16, bottomMargin=16)
    label = ParagraphStyle("lab", fontName="Helvetica", fontSize=8, leading=10)
    value = ParagraphStyle("val", fontName="Helvetica-Bold", fontSize=8, leading=10, alignment=1)
    head = ParagraphStyle("hd", fontName="Helvetica-Bold", fontSize=7, leading=9, textColor=colors.white)
    cell = ParagraphStyle("cl", fontName="Helvetica", fontSize=7, leading=9)
    company_style = ParagraphStyle("co", fontName="Helvetica-Bold", fontSize=11, leading=13, alignment=1)
    title_style = ParagraphStyle("rt", fontName="Helvetica-Bold", fontSize=14, leading=16, alignment=1)
    usable = page_size[0] - 36

    def paragraph(text, style):
        return Paragraph((str(text or "").replace("&", "&amp;").replace("<", "&lt;")) or "&nbsp;", style)

    identity = []
    if company:
        identity.append([paragraph(company, company_style), "", "", ""])
    identity.append([paragraph(report_title, title_style), "", "", ""])
    if form_line:
        identity.append([paragraph(form_line, company_style), "", "", ""])
    for left_l, left_v, right_l, right_v in header:
        identity.append([paragraph(left_l, label), paragraph(left_v, value), paragraph(right_l, label), paragraph(right_v, value)])
    for line in footer:
        identity.append([paragraph("  ".join(part for part in line if part), label), "", "", ""])
    id_table = Table(identity, colWidths=[usable * 0.18, usable * 0.32, usable * 0.18, usable * 0.32])
    banner_rows = (1 if company else 0) + 1 + (1 if form_line else 0)
    spans = [("SPAN", (0, row), (-1, row)) for row in range(banner_rows)]
    id_table.setStyle(
        TableStyle(
            spans
            + [
                ("SPAN", (0, -2), (-1, -2)),
                ("SPAN", (0, -1), (-1, -1)),
                ("GRID", (0, 0), (-1, -1), 0.6, colors.black),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F4F1EA")),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    data = [[paragraph(text, head) for text in table_head]]
    section_rows = []
    for line in body:
        if line[1] == "" and line[0]:
            section_rows.append(len(data))
            data.append([paragraph(line[0], head)] + [""] * (len(table_head) - 1))
        else:
            data.append([paragraph(text, cell) for text in line])
    obs_n = max(len(table_head) - 6, 1)
    widths = [26, 120, 78, 46, 48] + [34] * obs_n + [48]
    scale = usable / sum(widths)
    table = Table(data, colWidths=[item * scale for item in widths], repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1C2430")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#1C2430")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("BACKGROUND", (5, 1), (4 + obs_n, -1), colors.HexColor("#FFF8E8")),
    ]
    for index in section_rows:
        style.append(("SPAN", (0, index), (-1, index)))
        style.append(("BACKGROUND", (0, index), (-1, index), colors.HexColor("#1C2430")))
    table.setStyle(TableStyle(style))
    doc.build([id_table, Spacer(1, 8), table])
    return buffer.getvalue()


def _xlsx(
    report_title: str,
    company: str,
    form_line: str,
    header: list,
    table_head: list,
    body: list,
    footer: list,
    *,
    portrait: bool = False,
) -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = "Incoming"
    sheet.page_setup.orientation = "portrait" if portrait else "landscape"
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
    row_index = 1
    sheet.merge_cells(start_row=row_index, start_column=1, end_row=row_index, end_column=width)
    sheet.cell(row_index, 1, report_title).font = Font(name="Arial", bold=True, color="FFFFFF", size=14)
    sheet.cell(row_index, 1).fill = PatternFill("solid", fgColor="0E6B66")
    sheet.cell(row_index, 1).alignment = Alignment(horizontal="center")
    row_index += 1
    if company:
        sheet.merge_cells(start_row=row_index, start_column=1, end_row=row_index, end_column=width)
        sheet.cell(row_index, 1, company).font = Font(name="Arial", bold=True, size=11)
        sheet.cell(row_index, 1).alignment = Alignment(horizontal="center")
        row_index += 1
    if form_line:
        sheet.merge_cells(start_row=row_index, start_column=1, end_row=row_index, end_column=width)
        sheet.cell(row_index, 1, form_line).alignment = Alignment(horizontal="center")
        row_index += 1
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
    sizes = [8, 32, 24, 14, 16] + [11] * max(width - 6, 1) + [14]
    for index, size in enumerate(sizes, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = size
    sheet.row_dimensions[1].height = 22
    sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def _tata_sheet_header(meta: dict, spec: dict, page_no: int, total: int) -> list[list[str]]:
    part = meta.get("part_number") or spec["part_number"]
    part_name = meta.get("part_name") or spec["part_name"]
    supplier = meta.get("supplier_name") or "INGENIOUS ENGINEERING PVT LTD"
    report_no = meta.get("doc_number") or meta.get("job_number") or "IE-R-02"
    loc = meta.get("company_name") or "ECity/Vemagal"
    if page_no == 1:
        return [
            ["Location :", loc, "Inspection Report No.:", report_no],
            ["Supplier Name & Code:", supplier, "Date :", meta.get("report_date") or ""],
            ["Part/Drg. No :", part, "Issue No.:", meta.get("revision") or "01"],
            ["Description :", part_name, "Qty. Offered:", meta.get("mass") or "1"],
            ["Raw Material:", meta.get("material") or "S690QL", "Lot size:", meta.get("lot_size") or "2"],
            ["Finishing", meta.get("finish_treatment") or "", "Sample size:", meta.get("sample_size") or "1"],
            ["Stage", meta.get("stage") or "Machining", "Sheet No.:", f"{page_no} OF {total}"],
            ["PO No:", meta.get("po_number") or "5100069913", "Part Serial No.:", meta.get("serial_number") or ""],
            ["Visual Inspection :", meta.get("visual_inspection") or "", "W.O/ Receipt No.:", meta.get("work_order") or "NA"],
        ]
    return [
        ["Part/Drg. No :", part, "Sheet", f"{page_no} of {total}"],
        ["Description :", part_name, "Inspection Report No.", report_no],
    ]


def _render_tata(meta: dict, spec: dict, ordered: list[dict], keys: list[str], excel: bool) -> bytes:
    by_page: dict[int, list[dict]] = {}
    for row in ordered:
        page = int(row.get("page_no") or 1)
        by_page.setdefault(page, []).append(row)
    pages = sorted(by_page.keys()) or [1]
    total = max(pages) if pages else 1
    brand = spec.get("company") or "TATA ADVANCED SYSTEMS"
    form_line = " ".join(part for part in (spec.get("form_no"), spec.get("form_rev")) if part)
    serial = (meta.get("serial_number") or "IE-02").strip()
    table_head = [
        "SR / CH. NO.",
        "Parameters",
        "Specification",
        "Zone",
        "Tol.",
        "Instrument/ Jig/Fixture",
        "Inst. ID No",
        serial,
        "Remarks",
    ]
    if excel:
        body: list[list[str]] = []
        for page_no in pages:
            body.append([f"--- Sheet {page_no} ---"] + [""] * (len(table_head) - 1))
            for row in by_page[page_no]:
                body.append(
                    [
                        _text(row, "balloon_no"),
                        _text(row, "characteristic"),
                        _text(row, "nominal"),
                        _text(row, "unit"),
                        _text(row, "tol_text"),
                        _text(row, "instrument"),
                        _text(row, "instrument_id"),
                        *[_text(row, key) for key in keys],
                        _text(row, "sheet_result"),
                    ]
                )
        header = _tata_sheet_header(meta, spec, 1, total)
        footer = [[f"Form {form_line} · Internal use only"]]
        return _xlsx(spec["title"], brand, form_line, header, table_head, body, footer)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), leftMargin=18, rightMargin=18, topMargin=16, bottomMargin=16)
    label = ParagraphStyle("lab", fontName="Helvetica", fontSize=8, leading=10)
    value = ParagraphStyle("val", fontName="Helvetica-Bold", fontSize=8, leading=10, alignment=1)
    head = ParagraphStyle("hd", fontName="Helvetica-Bold", fontSize=7, leading=9, textColor=colors.white)
    cell = ParagraphStyle("cl", fontName="Helvetica", fontSize=7, leading=9)
    brand_style = ParagraphStyle("br", fontName="Helvetica-Bold", fontSize=13, leading=15, alignment=1)
    title_style = ParagraphStyle("rt", fontName="Helvetica-Bold", fontSize=12, leading=14, alignment=1)
    usable = landscape(A4)[0] - 36

    def paragraph(text, style):
        return Paragraph((str(text or "").replace("&", "&amp;").replace("<", "&lt;")) or "&nbsp;", style)

    flow = []
    for index, page_no in enumerate(pages):
        title = spec["title"] if page_no == 1 else spec.get("title_continuation") or "INSPECTION REPORT - Additional Sheet"
        header = _tata_sheet_header(meta, spec, page_no, total)
        identity = [
            [paragraph(title, title_style), "", "", ""],
        ]
        for left_l, left_v, right_l, right_v in header:
            identity.append([paragraph(left_l, label), paragraph(left_v, value), paragraph(right_l, label), paragraph(right_v, value)])
        id_table = Table(identity, colWidths=[usable * 0.18, usable * 0.32, usable * 0.18, usable * 0.32])
        spans = [("SPAN", (0, 0), (-1, 0))]
        id_table.setStyle(
            TableStyle(
                spans
                + [
                    ("GRID", (0, 0), (-1, -1), 0.6, colors.black),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8E8E8")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        data = [[paragraph(text, head) for text in table_head]]
        for row in by_page[page_no]:
            line = [
                _text(row, "balloon_no"),
                _text(row, "characteristic"),
                _text(row, "nominal"),
                _text(row, "unit"),
                _text(row, "tol_text"),
                _text(row, "instrument"),
                _text(row, "instrument_id"),
                *[_text(row, key) for key in keys],
                _text(row, "sheet_result"),
            ]
            data.append([paragraph(text, cell) for text in line])
        widths = [26, 88, 70, 30, 40, 72, 52, 52, 48]
        scale = usable / sum(widths)
        table = Table(data, colWidths=[item * scale for item in widths], repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D0D0D0")),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.black),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BACKGROUND", (7, 1), (7, -1), colors.HexColor("#FFF8E8")),
                ]
            )
        )
        flow.extend([id_table, Spacer(1, 8), table])
        if page_no == 1:
            flow.append(Spacer(1, 6))
            flow.append(
                Table(
                    [[paragraph("Note : Please capture all Notes from the drawing", label)]],
                    colWidths=[usable],
                )
            )
        if index < len(pages) - 1:
            flow.append(PageBreak())
    doc.build(flow)
    return buffer.getvalue()
