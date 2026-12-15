"""PDF and Excel for the Metco incoming inspection formats."""

from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.checks import remark_for_row, status_for_actual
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
        "work_order": getattr(job, "work_order", "") or "",
        "doc_number": job.doc_number,
        "po_number": getattr(job, "po_number", "") or "",
        "grn_number": getattr(job, "grn_number", "") or "",
        "sample_size": getattr(job, "sample_size", "") or "",
        "lot_size": getattr(job, "lot_size", "") or "",
        "inspection_result": getattr(job, "inspection_result", "") or "",
        "prepared_by": getattr(job, "prepared_by", "") or "",
        "approved_by": getattr(job, "approved_by", "") or "",
        "report_format": getattr(job, "report_format", "") or "",
        "company_name": getattr(job, "company_name", "") or "",
        "job_number": getattr(job, "job_number", "") or "",
        "material": getattr(job, "material", "") or "",
        "finish_treatment": getattr(job, "finish_treatment", "") or "",
        "mass": getattr(job, "mass", "") or "",
        "heat_no": getattr(job, "heat_no", "") or "",
        "project_no": getattr(job, "project_no", "") or "",
        "stage": getattr(job, "stage", "") or "",
        "test_reports": getattr(job, "test_reports", "") or "",
        "previous_fai": getattr(job, "previous_fai", "") or "",
        "visual_inspection": getattr(job, "visual_inspection", "") or "",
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


def _param_label(text: str) -> str:
    raw = str(text or "").strip()
    if not raw:
        return ""
    parts = raw.split(None, 1)
    if parts and parts[0].rstrip(".").isdigit() and len(parts) > 1:
        return parts[1].strip()
    if raw.upper().startswith("SEC  "):
        return raw.split("  ", 1)[-1].strip()
    return raw


def _is_sec_row(row: dict) -> bool:
    balloon = _text(row, "balloon_no").strip().upper()
    char = _text(row, "characteristic").strip()
    return balloon == "SEC" or char.upper().startswith("SEC  ")


def _tata_logo_paths() -> tuple:
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    assets = root / "frontend" / "report-templates" / "assets"
    return assets / "tata_wordmark.png", assets / "tata_logo.png"


def _xlsx_png(path, height_px: int):
    """Resize the PNG so Excel cannot keep the original 200px width."""
    from PIL import Image as PILImage

    raw = PILImage.open(path).convert("RGBA")
    ratio = height_px / max(raw.height, 1)
    size = (max(1, int(raw.width * ratio)), height_px)
    out = io.BytesIO()
    raw.resize(size, PILImage.Resampling.LANCZOS).save(out, format="PNG")
    out.seek(0)
    img = XLImage(out)
    img.width = size[0]
    img.height = size[1]
    return img


def _tata_exact_xlsx(meta: dict, spec: dict, by_page: dict[int, list[dict]], keys: list[str], total: int) -> bytes:
    """Excel layout matching Word/HTML/PDF TATA sheet, including logos and section banners."""
    book = Workbook()
    thin = Border(
        left=Side(style="thin", color="111111"),
        right=Side(style="thin", color="111111"),
        top=Side(style="thin", color="111111"),
        bottom=Side(style="thin", color="111111"),
    )
    thick_side = Side(style="medium", color="000000")
    lab_fill = PatternFill("solid", fgColor="ECECEC")
    hd_fill = PatternFill("solid", fgColor="D9D9D9")
    nok_font = Font(name="Arial", bold=True, size=9, color="B91C1C")
    nok_fill = PatternFill("solid", fgColor="FEE2E2")
    ok_font = Font(name="Arial", bold=True, size=9, color="166534")
    ok_fill = PatternFill("solid", fgColor="CFEEDD")
    fail_fill = PatternFill("solid", fgColor="FFC5C0")
    fail_font = Font(name="Arial", size=9, color="B91C1C")
    pass_font = Font(name="Arial", size=9, color="166534")

    def apply_box(r1, c1, r2, c2):
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                cell = sheet.cell(r, c)
                b = cell.border or thin
                cell.border = Border(
                    left=thick_side if c == c1 else (b.left or thin.left),
                    right=thick_side if c == c2 else (b.right or thin.right),
                    top=thick_side if r == r1 else (b.top or thin.top),
                    bottom=thick_side if r == r2 else (b.bottom or thin.bottom),
                )
    wordmark, logo = _tata_logo_paths()
    pages = sorted(by_page.keys()) or [1]
    total_sheets = len(pages)
    first = True
    for idx, page_no in enumerate(pages, start=1):
        sheet = book.active if first else book.create_sheet()
        first = False
        sheet.title = f"Sheet {idx}"[:31]
        sheet.page_setup.orientation = "landscape"
        sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
        sheet.page_setup.fitToPage = True
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0
        sheet.page_setup.scale = 100
        widths = [8, 14, 16, 8, 10, 16, 12, 10, 10, 10, 10, 10, 10, 12]
        for index, width in enumerate(widths, start=1):
            sheet.column_dimensions[get_column_letter(index)].width = width

        row = 1
        sheet.merge_cells(start_row=row, start_column=1, end_row=row + 1, end_column=14)
        sheet.row_dimensions[row].height = 26
        sheet.row_dimensions[row + 1].height = 26
        if wordmark.is_file():
            sheet.add_image(_xlsx_png(wordmark, 32), "A1")
        if logo.is_file():
            # Column M = one cell left of last column N.
            sheet.add_image(_xlsx_png(logo, 36), "L1")
        row = 3

        loc = meta.get("company_name") or "ECity/Vemagal"
        if str(loc).upper().startswith("TATA"):
            loc = "ECity/Vemagal"
        supplier = meta.get("supplier_name") or ""
        part = meta.get("part_number") or ""
        desc = meta.get("part_name") or ""
        irn = meta.get("doc_number") or ""
        if str(irn).upper().startswith("HQA-TMP"):
            irn = ""
        date = meta.get("report_date") or ""
        if " " in date and "/" in date.split(" ", 1)[0]:
            date = date.split(" ", 1)[0]
        sheet_no = f"{idx} OF {total_sheets}"

        def put(r, c, text, *, bold=False, fill=None, center=False, merge=None):
            cell = sheet.cell(r, c, text)
            cell.font = Font(name="Arial", bold=bold, size=9)
            cell.border = thin
            cell.alignment = Alignment(
                horizontal="center" if center else "left",
                vertical="center",
                wrap_text=True,
            )
            if fill is not None:
                cell.fill = fill
            if merge:
                sheet.merge_cells(
                    start_row=r, start_column=c, end_row=merge[0], end_column=merge[1]
                )
            return cell

        grid_top = row
        if idx == 1:
            put(row, 1, f"Location : {loc}", bold=True, fill=lab_fill, merge=(row, 2))
            put(row, 3, "INSPECTION REPORT - Mechanical", bold=True, fill=hd_fill, center=True, merge=(row, 14))
            row += 1
            supplier_r = row
            header_rows = [
                [("Supplier Name & Code:", 1, 2), (supplier, 3, 5), ("Qty. Offered:", 6, 6), (meta.get("mass") or "", 7, 7),
                 ("Lot size:", 8, 9), (meta.get("lot_size") or "", 10, 10), ("Inspection Report No.:", 11, 13), (irn, 14, 14)],
                [("Date :", 11, 13), (date, 14, 14)],
                [("Part/Drg. No :", 1, 2), (part, 3, 5), ("Issue No.:", 6, 6), (meta.get("revision") or "", 7, 7),
                 ("Sample size:", 8, 9), (meta.get("sample_size") or "", 10, 10), ("Previous FAI No & Date", 11, 13), (meta.get("previous_fai") or "", 14, 14)],
                [("Description :", 1, 2), (desc, 3, 5), ("PO No:", 6, 6), (meta.get("po_number") or "", 7, 7),
                 ("Project No.", 8, 9), (meta.get("project_no") or "", 10, 10), ("W.O/ Receipt No.:", 11, 13), (meta.get("work_order") or "", 14, 14)],
                [("Raw Material:", 1, 2), (meta.get("material") or "", 3, 5), ("Heat No.:", 6, 6), (meta.get("heat_no") or "", 7, 10),
                 ("Route Card No:", 11, 13), (meta.get("grn_number") or "", 14, 14)],
                [("Finishing", 1, 2), (meta.get("finish_treatment") or "", 3, 5), ("Test Reports", 6, 6), (meta.get("test_reports") or "", 7, 10),
                 ("Sheet No.:", 11, 13), (sheet_no, 14, 14)],
                [("Stage", 6, 6), (meta.get("stage") or "", 7, 10),
                 ("Part Serial No.:", 11, 13), (meta.get("serial_number") or "", 14, 14)],
            ]
            date_r = supplier_r + 1
            fin_r = supplier_r + 5
            stage_r = supplier_r + 6
            for i, blocks in enumerate(header_rows):
                for text, c1, c2 in blocks:
                    bold = text.endswith(":") or text in {"Finishing", "Stage", "Test Reports", "Previous FAI No & Date", "Project No.", "Sheet No.:"}
                    fill = lab_fill if bold and text else None
                    end_r = row
                    if i == 0 and c2 <= 10:
                        end_r = date_r
                    elif i == 5 and c2 <= 5:
                        end_r = stage_r
                    merge = (end_r, c2) if end_r > row or c2 > c1 else None
                    put(row, c1, text, bold=bold, fill=fill, merge=merge)
                    for c in range(c1, c2 + 1):
                        for r in range(row, end_r + 1):
                            sheet.cell(r, c).border = thin
                            if fill:
                                sheet.cell(r, c).fill = fill
                row += 1
        else:
            put(row, 1, "INSPECTION REPORT - Additional Sheet", bold=True, fill=hd_fill, center=True, merge=(row, 14))
            row += 1
            put(row, 1, "Part/Drg. No :", bold=True, fill=lab_fill, merge=(row, 2))
            put(row, 3, part, merge=(row, 5))
            put(row, 6, "Description :", bold=True, fill=lab_fill, merge=(row, 6))
            put(row, 7, desc, merge=(row, 9))
            put(row, 10, "Inspection Report No.", bold=True, fill=lab_fill, merge=(row, 11))
            put(row, 12, irn, merge=(row, 13))
            put(row, 14, f"Sheet: {sheet_no}")
            row += 1

        heads = [
            "SR / CH. NO.",
            "Parameters",
            "Specification",
            "Zone",
            "Tol.",
            "Instrument/ Jig/Fixture",
            "Inst. ID No",
            "Part SR. No. & Actual Dimensions",
            "",
            "",
            "",
            "",
            "",
            "Remarks",
        ]
        for col, text in enumerate(heads, start=1):
            put(row, col, text, bold=True, fill=hd_fill, center=True)
        sheet.merge_cells(start_row=row, start_column=8, end_row=row, end_column=13)
        act_head = row
        row += 1
        serial = meta.get("serial_number") or ""
        for col in range(1, 15):
            put(row, col, "", fill=hd_fill, center=True)
        put(row, 8, serial, center=True, fill=hd_fill)
        # Same as HTML: SR…Inst. ID and Remarks span both header rows.
        for col in (1, 2, 3, 4, 5, 6, 7, 14):
            sheet.merge_cells(start_row=act_head, start_column=col, end_row=row, end_column=col)
        sheet.merge_cells(start_row=row, start_column=9, end_row=row, end_column=13)
        act_top = row
        row += 1
        body_top = row

        for hit in by_page.get(page_no) or []:
            if _is_sec_row(hit):
                banner = _param_label(_text(hit, "characteristic")) or _text(hit, "work_area")
                put(row, 1, "")
                put(row, 2, banner, bold=True, center=True, merge=(row, 3))
                put(row, 4, "", merge=(row, 14))
                row += 1
                continue
            vals = [_text(hit, key) for key in keys]
            while len(vals) < 6:
                vals.append("")
            auto = remark_for_row(hit)
            remark = auto or _text(hit, "sheet_result")
            line = [
                _text(hit, "balloon_no"),
                _param_label(_text(hit, "characteristic")),
                _text(hit, "nominal"),
                _text(hit, "unit"),
                _text(hit, "tol_text"),
                _text(hit, "instrument"),
                _text(hit, "instrument_id"),
                *vals[:6],
                remark,
            ]
            for col, text in enumerate(line, start=1):
                cell = put(row, col, text, center=True)
                if 8 <= col <= 13:
                    status = status_for_actual(hit, vals[col - 8] if col - 8 < len(vals) else "")
                    if status == "fail":
                        cell.font = fail_font
                        cell.fill = fail_fill
                    elif status in {"pass", "boundary"}:
                        cell.font = pass_font
                        cell.fill = ok_fill
                if col == 14:
                    token = str(remark).strip().lower()
                    if token == "not ok":
                        cell.font = nok_font
                        cell.fill = nok_fill
                    elif token == "ok":
                        cell.font = ok_font
                        cell.fill = ok_fill
            row += 1
        act_bottom = max(act_top, row - 1)

        if idx == 1:
            put(row, 1, f"Visual Inspection : {meta.get('visual_inspection') or ''}", merge=(row, 14))
            row += 1
        put(row, 1, "Remarks:", merge=(row, 14))
        row += 1
        sig_r = row
        put(row, 1, "Inspected By:(Signature & Date):", merge=(row, 5))
        put(row, 6, "Witnessed/Approved By:(Signature & Date):", merge=(row, 10))
        put(row, 11, "Customer (If Applicable):(Signature & Date):", merge=(row, 14))
        sheet.row_dimensions[sig_r].height = 56
        apply_box(sig_r, 1, sig_r, 5)
        apply_box(sig_r, 6, sig_r, 10)
        apply_box(sig_r, 11, sig_r, 14)
        row += 1
        put(row, 1, "HQA-TMP12-v3.0")
        put(row, 6, "Internal use only", center=True)
        put(row, 14, f"{idx} of {total_sheets}", center=True)
        apply_box(act_head, 8, act_bottom, 13)
        apply_box(grid_top, 1, row, 14)

    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def _esc(text) -> str:
    return (str(text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")) or "&nbsp;"


def _tata_exact_pdf(meta: dict, spec: dict, by_page: dict[int, list[dict]], keys: list[str], total: int) -> bytes:
    """Landscape A4 PDF matching Excel tabs: page-1 full header, page-2+ Additional Sheet."""
    buffer = io.BytesIO()
    page_w = landscape(A4)[0]
    margin = 6 * mm
    usable = page_w - 2 * margin
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
    )

    lab_bg = colors.HexColor("#ECECEC")
    hd_bg = colors.HexColor("#D9D9D9")
    ink = colors.HexColor("#111111")
    # Same relative widths as Excel (14 cols).
    raw_w = [8, 14, 16, 8, 10, 16, 12, 10, 10, 10, 10, 10, 10, 12]
    col_w = [usable * (w / sum(raw_w)) for w in raw_w]

    sty_lab = ParagraphStyle("tLab", fontName="Helvetica-Bold", fontSize=7, leading=8.5, textColor=ink)
    sty_val = ParagraphStyle("tVal", fontName="Helvetica", fontSize=7.5, leading=9, textColor=ink)
    sty_val_c = ParagraphStyle("tValC", fontName="Helvetica", fontSize=7.5, leading=9, textColor=ink, alignment=1)
    sty_hd = ParagraphStyle("tHd", fontName="Helvetica-Bold", fontSize=7, leading=8.5, textColor=ink, alignment=1)
    sty_title = ParagraphStyle("tTitle", fontName="Helvetica-Bold", fontSize=11, leading=13, textColor=ink, alignment=1)
    sty_cell = ParagraphStyle("tCell", fontName="Helvetica", fontSize=7, leading=8.5, textColor=ink, alignment=1)
    sty_banner = ParagraphStyle("tBan", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=ink, alignment=1)
    sty_foot = ParagraphStyle("tFoot", fontName="Helvetica", fontSize=7, leading=8, textColor=ink)
    sty_fill = ParagraphStyle("tFill", fontName="Helvetica-Bold", fontSize=7.5, leading=9, textColor=colors.HexColor("#0A2A9C"), alignment=1)
    sty_ok = ParagraphStyle("tOk", parent=sty_cell, textColor=colors.HexColor("#166534"), fontName="Helvetica-Bold")
    sty_nok = ParagraphStyle(
        "nok",
        parent=sty_cell,
        textColor=colors.HexColor("#B91C1C"),
        fontName="Helvetica-Bold",
    )
    sty_act_ok = ParagraphStyle("tActOk", parent=sty_cell, textColor=colors.HexColor("#166534"))
    sty_act_fail = ParagraphStyle("tActFail", parent=sty_cell, textColor=colors.HexColor("#B91C1C"), fontName="Helvetica-Bold")
    ok_bg = colors.HexColor("#CFEEDD")
    fail_bg = colors.HexColor("#FFC5C0")

    def P(text, style):
        return Paragraph(_esc(text), style)

    def grid_style(extra=None):
        base = [
            ("GRID", (0, 0), (-1, -1), 0.5, ink),
            ("BOX", (0, 0), (-1, -1), 1.5, ink),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]
        if extra:
            base.extend(extra)
        return TableStyle(base)

    loc = meta.get("company_name") or "ECity/Vemagal"
    if str(loc).upper().startswith("TATA"):
        loc = "ECity/Vemagal"
    supplier = meta.get("supplier_name") or ""
    part = meta.get("part_number") or ""
    desc = meta.get("part_name") or ""
    irn = meta.get("doc_number") or ""
    if str(irn).upper().startswith("HQA-TMP"):
        irn = ""
    date = meta.get("report_date") or ""
    if " " in date and "/" in date.split(" ", 1)[0]:
        date = date.split(" ", 1)[0]
    serial = meta.get("serial_number") or ""
    wordmark, logo = _tata_logo_paths()

    pages = sorted(by_page.keys()) or [1]
    total_sheets = len(pages)
    flow = []
    for index, page_no in enumerate(pages):
        sheet_no = f"{index + 1} OF {total_sheets}"

        blocks = []

        # Brand / logos
        brand_cells = ["", ""]
        if wordmark.is_file():
            img = RLImage(str(wordmark))
            img.drawHeight = 12 * mm
            img.drawWidth = min(70 * mm, img.imageWidth * (12 * mm / max(img.imageHeight, 1)))
            brand_cells[0] = img
        else:
            brand_cells[0] = P("TATA ADVANCED SYSTEMS", sty_lab)
        if logo.is_file():
            img = RLImage(str(logo))
            img.drawHeight = 14 * mm
            img.drawWidth = min(22 * mm, img.imageWidth * (14 * mm / max(img.imageHeight, 1)))
            brand_cells[1] = img
        else:
            brand_cells[1] = P("TATA", sty_lab)
        brand = Table([[brand_cells[0], brand_cells[1]]], colWidths=[usable * 0.72, usable * 0.28])
        brand.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ALIGN", (0, 0), (0, 0), "LEFT"),
                    ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ]
            )
        )
        blocks.append(brand)
        blocks.append(Spacer(1, 2))

        if index == 0:
            header_data = [
                [P(f"Location : {loc}", sty_lab), "", P("INSPECTION REPORT - Mechanical", sty_title)]
                + [""] * 11,
            ]
            header_spans = [("SPAN", (0, 0), (1, 0)), ("SPAN", (2, 0), (13, 0))]
            header_bg = [
                ("BACKGROUND", (0, 0), (1, 0), lab_bg),
                ("BACKGROUND", (2, 0), (13, 0), hd_bg),
            ]
            rows_def = [
                [
                    (P("Supplier Name & Code:", sty_lab), 2, lab_bg),
                    (P(supplier, sty_val), 3, None),
                    (P("Qty. Offered:", sty_lab), 1, lab_bg),
                    (P(meta.get("mass") or "", sty_val_c), 1, None),
                    (P("Lot size:", sty_lab), 2, lab_bg),
                    (P(meta.get("lot_size") or "", sty_val_c), 1, None),
                    (P("Inspection Report No.:", sty_lab), 3, lab_bg),
                    (P(irn, sty_fill), 1, None),
                ],
                [
                    (P("", sty_val), 2, None),
                    (P("", sty_val), 3, None),
                    (P("", sty_val), 1, None),
                    (P("", sty_val), 1, None),
                    (P("", sty_val), 2, None),
                    (P("", sty_val), 1, None),
                    (P("Date :", sty_lab), 3, lab_bg),
                    (P(date, sty_fill), 1, None),
                ],
                [
                    (P("Part/Drg. No :", sty_lab), 2, lab_bg),
                    (P(part, sty_val), 3, None),
                    (P("Issue No.:", sty_lab), 1, lab_bg),
                    (P(meta.get("revision") or "", sty_val_c), 1, None),
                    (P("Sample size:", sty_lab), 2, lab_bg),
                    (P(meta.get("sample_size") or "", sty_val_c), 1, None),
                    (P("Previous FAI No & Date", sty_lab), 3, lab_bg),
                    (P(meta.get("previous_fai") or "", sty_val), 1, None),
                ],
                [
                    (P("Description :", sty_lab), 2, lab_bg),
                    (P(desc, sty_val), 3, None),
                    (P("PO No:", sty_lab), 1, lab_bg),
                    (P(meta.get("po_number") or "", sty_val_c), 1, None),
                    (P("Project No.", sty_lab), 2, lab_bg),
                    (P(meta.get("project_no") or "", sty_val_c), 1, None),
                    (P("W.O/ Receipt No.:", sty_lab), 3, lab_bg),
                    (P(meta.get("work_order") or "", sty_val), 1, None),
                ],
                [
                    (P("Raw Material:", sty_lab), 2, lab_bg),
                    (P(meta.get("material") or "", sty_val), 3, None),
                    (P("Heat No.:", sty_lab), 1, lab_bg),
                    (P(meta.get("heat_no") or "", sty_val), 4, None),
                    (P("Route Card No:", sty_lab), 3, lab_bg),
                    (P(meta.get("grn_number") or "", sty_val), 1, None),
                ],
                [
                    (P("Finishing", sty_lab), 2, lab_bg),
                    (P(meta.get("finish_treatment") or "", sty_val), 3, None),
                    (P("Test Reports", sty_lab), 1, lab_bg),
                    (P(meta.get("test_reports") or "", sty_val), 4, None),
                    (P("Sheet No.:", sty_lab), 3, lab_bg),
                    (P(sheet_no, sty_val_c), 1, None),
                ],
                [
                    (P("", sty_val), 2, None),
                    (P("", sty_val), 3, None),
                    (P("Stage", sty_lab), 1, lab_bg),
                    (P(meta.get("stage") or "", sty_val), 4, None),
                    (P("Part Serial No.:", sty_lab), 3, lab_bg),
                    (P(serial, sty_fill), 1, None),
                ],
            ]
            for row_def in rows_def:
                cells = []
                spans_row = []
                bgs = []
                col = 0
                for para, span, bg in row_def:
                    cells.append(para)
                    for _ in range(span - 1):
                        cells.append("")
                    if span > 1:
                        spans_row.append(("SPAN", (col, len(header_data)), (col + span - 1, len(header_data))))
                    if bg is not None:
                        bgs.append(("BACKGROUND", (col, len(header_data)), (col + span - 1, len(header_data)), bg))
                    col += span
                header_data.append(cells)
                header_spans.extend(spans_row)
                header_bg.extend(bgs)
            header_spans.extend(
                [
                    ("SPAN", (0, 1), (1, 2)),
                    ("SPAN", (2, 1), (4, 2)),
                    ("SPAN", (5, 1), (5, 2)),
                    ("SPAN", (6, 1), (6, 2)),
                    ("SPAN", (7, 1), (8, 2)),
                    ("SPAN", (9, 1), (9, 2)),
                    ("SPAN", (0, 6), (1, 7)),
                    ("SPAN", (2, 6), (4, 7)),
                ]
            )
            hdr = Table(header_data, colWidths=col_w)
            hdr.setStyle(grid_style(header_spans + header_bg))
            blocks.append(hdr)
            blocks.append(Spacer(1, 3))
        else:
            add_data = [
                [P("INSPECTION REPORT - Additional Sheet", sty_title)] + [""] * 13,
                [
                    P("Part/Drg. No :", sty_lab),
                    "",
                    P(part, sty_val),
                    "",
                    "",
                    P("Description :", sty_lab),
                    P(desc, sty_val),
                    "",
                    "",
                    P("Inspection Report No.", sty_lab),
                    "",
                    P(irn, sty_fill),
                    "",
                    P(f"Sheet: {sheet_no}", sty_val_c),
                ],
            ]
            add = Table(add_data, colWidths=col_w)
            add.setStyle(
                grid_style(
                    [
                        ("SPAN", (0, 0), (13, 0)),
                        ("BACKGROUND", (0, 0), (13, 0), hd_bg),
                        ("SPAN", (0, 1), (1, 1)),
                        ("BACKGROUND", (0, 1), (1, 1), lab_bg),
                        ("SPAN", (2, 1), (4, 1)),
                        ("SPAN", (6, 1), (8, 1)),
                        ("BACKGROUND", (5, 1), (5, 1), lab_bg),
                        ("SPAN", (9, 1), (10, 1)),
                        ("BACKGROUND", (9, 1), (10, 1), lab_bg),
                        ("SPAN", (11, 1), (12, 1)),
                    ]
                )
            )
            blocks.append(add)
            blocks.append(Spacer(1, 3))

        # Column headers (14 cols: 6 actual-dimension slots)
        head1 = [
            P("SR / CH. NO.", sty_hd),
            P("Parameters", sty_hd),
            P("Specification", sty_hd),
            P("Zone", sty_hd),
            P("Tol.", sty_hd),
            P("Instrument/ Jig/Fixture", sty_hd),
            P("Inst. ID No", sty_hd),
            P("Part SR. No. & Actual Dimensions", sty_hd),
            "",
            "",
            "",
            "",
            "",
            P("Remarks", sty_hd),
        ]
        head2 = [""] * 7 + [P(serial, sty_fill)] + [""] * 5 + [""]
        body = [head1, head2]
        body_spans = [("SPAN", (7, 0), (12, 0))]
        body_bg = [
            ("BACKGROUND", (0, 0), (-1, 0), hd_bg),
            ("BACKGROUND", (0, 1), (-1, 1), hd_bg),
        ]
        row_i = 2
        for hit in by_page.get(page_no) or []:
            if _is_sec_row(hit):
                banner = _param_label(_text(hit, "characteristic")) or _text(hit, "work_area")
                body.append([P("", sty_cell), P(banner, sty_banner)] + [P("", sty_cell)] * 12)
                body_spans.append(("SPAN", (1, row_i), (2, row_i)))
                body_spans.append(("SPAN", (3, row_i), (13, row_i)))
                row_i += 1
                continue
            vals = [_text(hit, key) for key in keys]
            while len(vals) < 6:
                vals.append("")
            auto = remark_for_row(hit)
            remark = auto or _text(hit, "sheet_result")
            token = str(remark).strip().lower()
            remark_style = sty_cell
            if token == "not ok":
                remark_style = sty_nok
                body_bg.append(("BACKGROUND", (13, row_i), (13, row_i), fail_bg))
            elif token == "ok":
                remark_style = sty_ok
                body_bg.append(("BACKGROUND", (13, row_i), (13, row_i), ok_bg))
            act_cells = []
            for i, v in enumerate(vals[:6]):
                status = status_for_actual(hit, v)
                if status == "fail":
                    act_cells.append(P(v, sty_act_fail))
                    body_bg.append(("BACKGROUND", (7 + i, row_i), (7 + i, row_i), fail_bg))
                elif status in {"pass", "boundary"}:
                    act_cells.append(P(v, sty_act_ok))
                    body_bg.append(("BACKGROUND", (7 + i, row_i), (7 + i, row_i), ok_bg))
                else:
                    act_cells.append(P(v, sty_fill if i == 0 and v else sty_cell))
            line = [
                P(_text(hit, "balloon_no"), sty_cell),
                P(_param_label(_text(hit, "characteristic")), sty_cell),
                P(_text(hit, "nominal"), sty_cell),
                P(_text(hit, "unit"), sty_cell),
                P(_text(hit, "tol_text"), sty_cell),
                P(_text(hit, "instrument"), sty_cell),
                P(_text(hit, "instrument_id"), sty_cell),
                *act_cells,
                P(remark, remark_style),
            ]
            body.append(line)
            row_i += 1

        data_tbl = Table(body, colWidths=col_w, repeatRows=2)
        last_body = max(1, row_i - 1)
        data_tbl.setStyle(
            grid_style(
                body_spans
                + body_bg
                + [
                    ("BOX", (7, 0), (12, last_body), 1.5, ink),
                    ("SPAN", (0, 0), (0, 1)),
                    ("SPAN", (1, 0), (1, 1)),
                    ("SPAN", (2, 0), (2, 1)),
                    ("SPAN", (3, 0), (3, 1)),
                    ("SPAN", (4, 0), (4, 1)),
                    ("SPAN", (5, 0), (5, 1)),
                    ("SPAN", (6, 0), (6, 1)),
                    ("SPAN", (13, 0), (13, 1)),
                    ("SPAN", (8, 1), (12, 1)),
                ]
            )
        )
        blocks.append(data_tbl)
        blocks.append(Spacer(1, 3))

        if index == 0:
            vis = Table(
                [[P(f"Visual Inspection : {meta.get('visual_inspection') or ''}", sty_val)]],
                colWidths=[usable],
            )
            vis.setStyle(grid_style())
            blocks.append(vis)
            qty = Table(
                [
                    [
                        P("Inspected Quantity:", sty_val),
                        P("Accepted:", sty_val),
                        P("Rejected:", sty_val),
                    ]
                ],
                colWidths=[usable * 0.36, usable * 0.32, usable * 0.32],
            )
            qty.setStyle(grid_style())
            blocks.append(qty)

        remarks = Table([[P("Remarks:", sty_val)]], colWidths=[usable])
        remarks.setStyle(grid_style())
        blocks.append(remarks)

        if index == 0:
            note = Table(
                [[P("Note : Please capture all Notes from the drawing", sty_foot)]],
                colWidths=[usable],
            )
            note.setStyle(grid_style())
            blocks.append(note)

        sig = Table(
            [
                [
                    P("Inspected By:(Signature & Date):", sty_foot),
                    P("Witnessed/Approved By:(Signature & Date):", sty_foot),
                    P("Customer (If Applicable):(Signature & Date):", sty_foot),
                ]
            ],
            colWidths=[usable * 0.36, usable * 0.36, usable * 0.28],
            rowHeights=[18 * mm],
        )
        sig.setStyle(
            grid_style(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("BOX", (0, 0), (0, 0), 1.5, ink),
                    ("BOX", (1, 0), (1, 0), 1.5, ink),
                    ("BOX", (2, 0), (2, 0), 1.5, ink),
                ]
            )
        )
        blocks.append(sig)
        blocks.append(Spacer(1, 2))
        foot = Table(
            [
                [
                    P("HQA-TMP12-v3.0", sty_foot),
                    P("Internal use only", ParagraphStyle("mid", parent=sty_foot, alignment=1, fontName="Helvetica-Oblique")),
                    P(f"{index + 1} of {total_sheets}", ParagraphStyle("right", parent=sty_foot, alignment=2)),
                ]
            ],
            colWidths=[usable * 0.33, usable * 0.34, usable * 0.33],
        )
        foot.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        blocks.append(foot)

        # Same as Excel print: full column width, natural height (no shrink-to-fit).
        # Extra rows continue on the next landscape page instead of compressing the sheet.
        flow.extend(blocks)
        if index < len(pages) - 1:
            flow.append(PageBreak())

    doc.build(flow)
    return buffer.getvalue()


def _render_tata(meta: dict, spec: dict, ordered: list[dict], keys: list[str], excel: bool) -> bytes:
    by_page: dict[int, list[dict]] = {}
    for row in ordered:
        page = int(row.get("page_no") or 1)
        by_page.setdefault(page, []).append(row)
    pages = sorted(by_page.keys()) or [1]
    total = len(pages) if pages else 1
    if excel:
        return _tata_exact_xlsx(meta, spec, by_page, keys, total)
    return _tata_exact_pdf(meta, spec, by_page, keys, total)


def build_xlsx_from_preview_html(html: str, kind: str = "") -> bytes:
    """Excel from the on-screen edited HTML — one tab per .sheet, cell text as shown."""
    import html as html_lib
    import re

    from app.html_report import _extract_sheet_blocks

    sheets = _extract_sheet_blocks(html)
    if not sheets:
        raise ValueError("No editable sheets found in preview HTML.")

    book = Workbook()
    first = True
    thin = Border(
        left=Side(style="thin", color="111111"),
        right=Side(style="thin", color="111111"),
        top=Side(style="thin", color="111111"),
        bottom=Side(style="thin", color="111111"),
    )
    for index, block in enumerate(sheets, start=1):
        sheet = book.active if first else book.create_sheet()
        first = False
        sheet.title = f"Sheet {index}"[:31]
        sheet.page_setup.orientation = "landscape"
        sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
        # Pull every table row; colspan is expanded as empty neighbors for a readable grid.
        rows = re.findall(r"<tr[\s\S]*?</tr>", block, flags=re.I)
        excel_row = 1
        for tr in rows:
            cells = re.findall(r"<t[hd]([^>]*)>([\s\S]*?)</t[hd]>", tr, flags=re.I)
            col = 1
            for attrs, inner in cells:
                colspan = 1
                m = re.search(r'colspan\s*=\s*"?(\d+)"?', attrs, flags=re.I)
                if m:
                    colspan = max(1, int(m.group(1)))
                text = re.sub(r"<[^>]+>", " ", inner)
                text = html_lib.unescape(re.sub(r"\s+", " ", text)).strip()
                cell = sheet.cell(excel_row, col, text)
                cell.font = Font(name="Arial", size=9)
                cell.border = thin
                cell.alignment = Alignment(wrap_text=True, vertical="center")
                if colspan > 1:
                    sheet.merge_cells(
                        start_row=excel_row,
                        start_column=col,
                        end_row=excel_row,
                        end_column=col + colspan - 1,
                    )
                    for c in range(col, col + colspan):
                        sheet.cell(excel_row, c).border = thin
                col += colspan
            excel_row += 1
        for c in range(1, 16):
            sheet.column_dimensions[get_column_letter(c)].width = 12

    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()
