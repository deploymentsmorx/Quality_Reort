"""Fill the TATA master Excel and PDF. The printed form stays the original file."""

from __future__ import annotations

import base64
import io
import re
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pymupdf as fitz

from app.checks import remark_for_row
from app.html_export_trim import rows_for_export

_ROOT = Path(__file__).resolve().parent.parent
_REF = _ROOT / "frontend" / "report-templates" / "reference"
MASTER_PDF = _REF / "MASTER_INSPECTION_TEMPLATE_with_header-NEW.pdf"
MASTER_XLSX = _REF / "MASTER_INSPECTION_TEMPLATE_with_header-NEW.xlsx"

# Blocks already drawn in the master workbook. Print area normally ends at row 60.
_XLSX_PAGES = (
    {"header": None, "data": 14, "count": 12, "end": 60},
    {"header": 33, "data": 36, "count": 23, "end": 60},
    {"header": 63, "data": 66, "count": 23, "end": 90},
    {"header": 94, "data": 97, "count": 23, "end": 121},
    {"header": 125, "data": 128, "count": 23, "end": 152},
)

_P1_ROWS = (248.2, 260.6, 273.2, 285.8, 298.4, 311.0, 323.6, 336.2, 348.8, 361.4, 374.0, 386.6, 398.4)
_P2_ROWS = (
    134.7, 147.0, 159.6, 172.2, 184.8, 197.5, 210.1, 222.6, 235.2, 247.9, 260.5,
    273.1, 285.6, 298.2, 310.9, 323.5, 336.1, 348.7, 361.3, 373.9, 386.5, 399.1, 411.7, 423.4,
)
_COLS = (49.0, 79.1, 136.2, 214.9, 254.7, 291.3, 367.7, 423.8, 479.3, 535.4, 591.0, 646.8, 702.8, 792.5)


def _job(job) -> dict:
    if isinstance(job, dict):
        return job
    keys = (
        "part_number", "part_name", "revision", "supplier_name", "report_date", "serial_number",
        "doc_number", "po_number", "grn_number", "sample_size", "lot_size", "mass", "material",
        "finish_treatment", "heat_no", "project_no", "work_order", "previous_fai", "visual_inspection",
        "dcr_no", "concession_no", "test_reports", "company_name", "accepted", "rejected",
    )
    return {key: getattr(job, key, "") or "" for key in keys}


def _text(row: dict, key: str) -> str:
    return str(row.get(key) or "").strip()


def _sheet(job: dict, key: str) -> str:
    return str(job.get(key) or "").strip()


def _param(row: dict) -> str:
    param = _text(row, "characteristic")
    label = param.split("  ", 1)[-1].strip() if "  " in param else param
    if label.isdigit():
        return ""
    return label


def _is_section(row: dict) -> bool:
    balloon = _text(row, "balloon_no").upper()
    param = _text(row, "characteristic")
    if balloon == "SEC" or param.upper().startswith("SEC  "):
        return True
    label = _param(row) or _text(row, "work_area")
    if not re.match(r"^(DETAIL|SECTION)\b|^(FRONT|SIDE|TOP|REAR|BOTTOM|END)\s+VIEW\b", label.upper()):
        return False
    has_measure = any(_text(row, key) for key in ("m1", "m2", "m3", "m4", "m5"))
    has_spec = bool(_text(row, "nominal"))
    return (not has_measure) and (not has_spec or bool(re.match(r"^(DETAIL|SECTION)\b", _text(row, "nominal").upper())))


def _section_label(row: dict) -> str:
    param = _text(row, "characteristic")
    area = _text(row, "work_area")
    label = param.split("  ", 1)[-1].strip() if "  " in param else param
    if label.upper().startswith("SEC "):
        label = label.split(None, 1)[-1]
    return re.sub(r"\s+", " ", (label or area).strip())


def _items(rows: list[dict]) -> list[dict]:
    items = []
    ordered = sorted(rows or [], key=lambda item: int(item.get("sort_index") or 0))
    for row in rows_for_export(ordered, "tata_mechanical"):
        if _is_section(row):
            label = _section_label(row)
            if label:
                items.append({"sec": label})
            continue
        remark = remark_for_row(row) or _text(row, "sheet_result")
        items.append(
            {
                "sl": _text(row, "balloon_no"),
                "p": _param(row),
                "s": _text(row, "nominal"),
                "z": _text(row, "unit"),
                "t": _text(row, "tol_text"),
                "i": _text(row, "instrument"),
                "id": _text(row, "instrument_id"),
                "v": [_text(row, f"m{n}") for n in range(1, 6)],
                "rmk": remark,
            }
        )
    return items


def _pages(items: list[dict]) -> list[list[dict]]:
    pages: list[list[dict]] = []
    rest = list(items)
    pages.append(rest[:12])
    rest = rest[12:]
    while rest:
        pages.append(rest[:23])
        rest = rest[23:]
    if len(pages) == 1:
        pages.append([])
    return pages


def _header(job: dict, page_no: int, total: int) -> dict:
    date = _sheet(job, "report_date")
    if date and " " in date and "/" in date.split(" ", 1)[0]:
        date = date.split(" ", 1)[0]
    irn = _sheet(job, "doc_number")
    if irn.upper().startswith("HQA-TMP"):
        irn = ""
    loc = _sheet(job, "company_name")
    if not loc or loc.upper().startswith("TATA"):
        loc = "ECity/Vemagal"
    qty = _sheet(job, "mass")
    return {
        "loc": loc,
        "supplier": _sheet(job, "supplier_name") or "INGENIOUS ENGINEERING PVT LTD",
        "qty": qty,
        "lot": _sheet(job, "lot_size"),
        "irn": irn,
        "date": date,
        "drg": _sheet(job, "part_number"),
        "issue": _sheet(job, "revision"),
        "sample": _sheet(job, "sample_size"),
        "prev": _sheet(job, "previous_fai"),
        "desc": _sheet(job, "part_name"),
        "po": _sheet(job, "po_number"),
        "proj": _sheet(job, "project_no"),
        "wo": _sheet(job, "work_order"),
        "raw": _sheet(job, "material"),
        "heat": _sheet(job, "heat_no"),
        "route": _sheet(job, "grn_number"),
        "fin": _sheet(job, "finish_treatment"),
        "test": _sheet(job, "test_reports"),
        "part": _sheet(job, "serial_number"),
        "dcr": _sheet(job, "dcr_no"),
        "concession": _sheet(job, "concession_no"),
        "visual": _sheet(job, "visual_inspection"),
        "inspected_qty": qty or "01",
        "accepted": _sheet(job, "accepted"),
        "rejected": _sheet(job, "rejected"),
        "sheet": f"{page_no} OF {total}",
        "sheet_word": f"Sheet:{page_no:02d} Of {total:02d}",
    }


def _set_cell(xml: str, addr: str, value: str) -> str:
    pattern = re.compile(rf'<c r="{re.escape(addr)}"([^>]*?)(?:/>|>(.*?)</c>)', re.DOTALL)
    match = pattern.search(xml)
    if not match:
        raise ValueError(f"Master Excel cell {addr} is missing.")
    attrs = re.sub(r'\s+t="[^"]*"', "", match.group(1))
    if value == "":
        replacement = f'<c r="{addr}"{attrs}/>'
    else:
        text = escape(value)
        replacement = f'<c r="{addr}"{attrs} t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'
    return xml[: match.start()] + replacement + xml[match.end() :]


def build_tata_xlsx(job, rows: list[dict]) -> bytes:
    if not MASTER_XLSX.is_file():
        raise FileNotFoundError(f"Missing master Excel {MASTER_XLSX.name}")
    meta = _job(job)
    pages = _pages(_items(rows))
    if len(pages) > len(_XLSX_PAGES):
        raise ValueError("This TATA report has more rows than the master Excel sheets.")
    total = len(pages)
    with zipfile.ZipFile(MASTER_XLSX) as src:
        sheet = src.read("xl/worksheets/sheet2.xml").decode("utf-8")
        book = src.read("xl/workbook.xml").decode("utf-8")
        rels = src.read("xl/_rels/workbook.xml.rels").decode("utf-8")
        types = src.read("[Content_Types].xml").decode("utf-8")
        entries = [(info, src.read(info.filename)) for info in src.infolist()]

    head = _header(meta, 1, total)
    sheet = _set_cell(sheet, "A1", f"Location : {head['loc']}")
    for addr, key in (
        ("C2", "supplier"), ("G2", "qty"), ("J2", "lot"), ("M2", "irn"), ("M3", "date"),
        ("C4", "drg"), ("G4", "issue"), ("J4", "sample"), ("M4", "prev"),
        ("C5", "desc"), ("G5", "po"), ("J5", "proj"), ("M5", "wo"),
        ("C6", "raw"), ("G6", "heat"), ("M6", "route"),
        ("C7", "fin"), ("G7", "test"), ("M7", "sheet"), ("M8", "part"),
        ("C9", "dcr"), ("G9", "concession"),
    ):
        sheet = _set_cell(sheet, addr, head[key])
    visual = "Visual Inspection :"
    if head["visual"]:
        visual = f"Visual Inspection : {head['visual']}"
    sheet = _set_cell(sheet, "A26", visual)
    sheet = _set_cell(sheet, "A27", f"Inspected Quantity: {head['inspected_qty']} No.")
    sheet = _set_cell(sheet, "F27", f"Accepted: {head['accepted']}".rstrip())
    sheet = _set_cell(sheet, "I27", f"Rejected: {head['rejected']}".rstrip())

    for index, page_rows in enumerate(pages):
        block = _XLSX_PAGES[index]
        if block["header"]:
            info = _header(meta, index + 1, total)
            header_row = block["header"]
            sheet = _set_cell(sheet, f"C{header_row}", info["drg"])
            sheet = _set_cell(sheet, f"G{header_row}", info["desc"])
            sheet = _set_cell(sheet, f"K{header_row}", info["irn"])
            sheet = _set_cell(sheet, f"M{header_row}", info["sheet_word"])
        for offset in range(block["count"]):
            excel_row = block["data"] + offset
            item = page_rows[offset] if offset < len(page_rows) else None
            values = [""] * 13
            if item and item.get("sec"):
                values[1] = item["sec"]
            elif item:
                values = [item["sl"], item["p"], item["s"], item["z"], item["t"], item["i"], item["id"], *item["v"], item["rmk"]]
            for col, value in enumerate(values, start=1):
                sheet = _set_cell(sheet, f"{chr(64 + col)}{excel_row}", value)

    last_row = 60 if total <= 2 else _XLSX_PAGES[total - 1]["end"]
    book = re.sub(
        r"Inspection_report!\$A\$1:\$M\$\d+",
        f"Inspection_report!$A$1:$M${last_row}",
        book,
        count=1,
    )
    # Formula cells such as C33 are replaced with values. Drop the calc chain so Excel can open the file.
    rels = re.sub(r'<Relationship [^>]*calcChain\.xml"/>', "", rels)
    types = re.sub(r'<Override [^>]*calcChain\.xml"/>', "", types)
    replacements = {
        "xl/worksheets/sheet2.xml": sheet.encode("utf-8"),
        "xl/workbook.xml": book.encode("utf-8"),
        "xl/_rels/workbook.xml.rels": rels.encode("utf-8"),
        "[Content_Types].xml": types.encode("utf-8"),
    }
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as dest:
        for info, data in entries:
            if info.filename == "xl/calcChain.xml":
                continue
            dest.writestr(info, replacements.get(info.filename, data))
    return out.getvalue()


def _cover(page, rect):
    page.draw_rect(fitz.Rect(rect), color=(1, 1, 1), fill=(1, 1, 1), width=0)


def _write(page, rect, text, *, size=7.5, align=1, bold=False):
    value = str(text or "").strip()
    if not value:
        return
    font = "hebo" if bold else "helv"
    box = fitz.Rect(rect)
    width = max(4.0, box.width - 1.0)
    fontsize = float(size)
    while fontsize > 3.5 and fitz.get_text_length(value, fontname=font, fontsize=fontsize) > width:
        fontsize -= 0.25
    text_width = fitz.get_text_length(value, fontname=font, fontsize=fontsize)
    if text_width > width:
        fontsize = max(3.0, fontsize * width / text_width)
        text_width = fitz.get_text_length(value, fontname=font, fontsize=fontsize)
    if align == 0:
        x = box.x0
    elif align == 2:
        x = box.x1 - text_width
    else:
        x = box.x0 + max(0.0, (box.width - text_width) / 2)
    baseline = box.y0 + (box.height + fontsize * 0.72) / 2
    page.insert_text((x, baseline), value, fontsize=fontsize, fontname=font, color=(0, 0, 0))


def _fill_header_page1(page, head: dict):
    if head["loc"] != "ECity/Vemagal":
        _cover(page, (84.5, 75.6, 200, 84.4))
        _write(page, (84.5, 75.6, 220, 84.8), head["loc"], size=8, align=0, bold=True)
    _cover(page, (140, 96.5, 288, 109))
    _write(page, (138, 91.5, 288, 116), head["supplier"], size=8, align=0, bold=True)
    fields = (
        ((369, 91, 477, 116), head["qty"]),
        ((537, 91, 588, 116), head["lot"]),
        ((704, 90.5, 790, 102.5), head["irn"]),
        ((704, 104.5, 790, 116.5), head["date"]),
        ((98, 119, 288, 131), head["drg"]),
        ((369, 119, 477, 131), head["issue"]),
        ((537, 119, 588, 131), head["sample"]),
        ((704, 119, 790, 131), head["prev"]),
        ((98, 134, 288, 146), head["desc"]),
        ((369, 134, 477, 146), head["po"]),
        ((537, 134, 588, 146), head["proj"]),
        ((704, 134, 790, 146), head["wo"]),
        ((98, 148.5, 288, 160.5), head["raw"]),
        ((369, 148.5, 588, 160.5), head["heat"]),
        ((704, 148.5, 790, 160.5), head["route"]),
        ((98, 163.5, 288, 189), head["fin"]),
        ((369, 163.5, 588, 189), head["test"]),
        ((704, 163, 790, 175), head["sheet"]),
        ((704, 177, 790, 189), head["part"]),
        ((98, 191.5, 288, 203), head["dcr"]),
        ((346, 191.5, 588, 203), head["concession"]),
    )
    for rect, value in fields:
        _write(page, rect, value, size=7.5)
    if head["visual"]:
        _write(page, (114, 399.5, 788, 425), head["visual"], size=7.5, align=0)
    if head["inspected_qty"] and head["inspected_qty"] != "01":
        _cover(page, (113.2, 428.4, 142, 438.2))
        _write(page, (115.5, 428.6, 168, 438.4), f"{head['inspected_qty']} No.", size=7.5, align=0)
    if head["accepted"]:
        _write(page, (328, 428.6, 470, 438.2), head["accepted"], size=7.5, align=0)
    if head["rejected"]:
        _write(page, (514, 428.6, 700, 438.2), head["rejected"], size=7.5, align=0)


def _fill_header_page2(page, head: dict):
    _cover(page, (138, 91.5, 289, 107))
    _write(page, (138, 92, 289, 107), head["drg"], size=7.5)
    _write(page, (370, 92, 533, 107), head["desc"], size=7.5)
    _write(page, (593, 92, 700, 107), head["irn"], size=7)
    _cover(page, (703.5, 92, 790, 106.5))
    _write(page, (703, 92.5, 790, 106.5), head["sheet_word"], size=7)


def _fill_rows(page, rows: list[dict], bounds: tuple[float, ...]):
    for index, item in enumerate(rows):
        y0, y1 = bounds[index] + 0.6, bounds[index + 1] - 0.4
        if item.get("sec"):
            _write(page, (_COLS[1] + 1, y0, _COLS[7] - 1, y1), item["sec"], size=7, bold=True)
            continue
        values = [item["sl"], item["p"], item["s"], item["z"], item["t"], item["i"], item["id"], *item["v"], item["rmk"]]
        for col, value in enumerate(values):
            align = 0 if col == 1 else 1
            _write(page, (_COLS[col] + 1.0, y0, _COLS[col + 1] - 1.0, y1), value, size=6.4, align=align)


def _stamp_footer(page, page_no: int, total: int):
    _cover(page, (778, 562.5, 802, 573))
    _write(page, (760, 563.2, 800, 573.2), f"{page_no} of {total}", size=8, align=2)


def build_tata_pdf(job, rows: list[dict]) -> bytes:
    if not MASTER_PDF.is_file():
        raise FileNotFoundError(f"Missing master PDF {MASTER_PDF.name}")
    meta = _job(job)
    pages = _pages(_items(rows))
    total = len(pages)
    master = fitz.open(MASTER_PDF)
    out = fitz.open()
    try:
        for index, page_rows in enumerate(pages):
            src = 0 if index == 0 else 1
            out.insert_pdf(master, from_page=src, to_page=src)
            page = out[-1]
            head = _header(meta, index + 1, total)
            if index == 0:
                _fill_header_page1(page, head)
                _fill_rows(page, page_rows, _P1_ROWS)
            else:
                _fill_header_page2(page, head)
                _fill_rows(page, page_rows, _P2_ROWS)
            _stamp_footer(page, index + 1, total)
        return out.tobytes()
    finally:
        out.close()
        master.close()


def build_tata_preview_html(job, rows: list[dict]) -> bytes:
    """Show the filled master PDF pages. The report file itself stays the master format."""
    pdf = build_tata_pdf(job, rows)
    doc = fitz.open(stream=pdf, filetype="pdf")
    parts = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>TATA Advance System</title>",
        "<style>html,body{margin:0;background:#e8eaed} img{display:block;width:1100px;max-width:none;height:auto;margin:0 auto 12px;background:#fff}</style>",
        "</head><body>",
    ]
    try:
        for page in doc:
            pix = page.get_pixmap(matrix=fitz.Matrix(1.8, 1.8), alpha=False)
            encoded = base64.b64encode(pix.tobytes("png")).decode("ascii")
            parts.append(f"<img alt='TATA inspection sheet' src='data:image/png;base64,{encoded}'>")
    finally:
        doc.close()
    parts.append("</body></html>")
    return "".join(parts).encode("utf-8")
