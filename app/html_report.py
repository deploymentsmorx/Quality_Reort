"""Filled inspection report HTML matching the editable template files."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from app.html_export_trim import rows_for_export
from app.html_format_loader import _pack, template_path
from app.incoming_formats import FORMATS, observation_keys

_ROOT = Path(__file__).resolve().parent.parent
_RENDER = _ROOT / "scripts" / "render_filled_report.mjs"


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
        "work_order": getattr(job, "work_order", "") or "",
        "heat_no": getattr(job, "heat_no", "") or "",
        "project_no": getattr(job, "project_no", "") or "",
        "stage": getattr(job, "stage", "") or "",
        "test_reports": getattr(job, "test_reports", "") or "",
        "previous_fai": getattr(job, "previous_fai", "") or "",
        "visual_inspection": getattr(job, "visual_inspection", "") or "",
        "lot_size": getattr(job, "lot_size", "") or "",
        "sample_size": getattr(job, "sample_size", "") or "",
        "po_number": getattr(job, "po_number", "") or "",
        "grn_number": getattr(job, "grn_number", "") or "",
        "supplier_name": getattr(job, "supplier_name", "") or "",
        "serial_number": getattr(job, "serial_number", "") or "",
    }


def _ordered(rows: list[dict]) -> list[dict]:
    return sorted(rows, key=lambda row: int(row.get("sort_index") or 0))


def _text(row: dict, key: str) -> str:
    return str(row.get(key) or "").strip()


def _strip_metso_pen_samples(data: dict) -> None:
    """Remove template demo pen values so export shows job data only."""
    n = int(data.get("n") or 5)
    if data.get("spec"):
        width = len(data["spec"])
        data["S"] = [[""] * width for _ in range(n)]
    if data.get("rows"):
        for item in data["rows"]:
            if not isinstance(item, list):
                continue
            if len(item) > 4 and isinstance(item[4], list):
                item[4] = [""] * len(item[4])
            elif len(item) > 3 and isinstance(item[3], list):
                item[3] = [""] * len(item[3])


def _fill_metso_record(record: dict, job: dict, rows: list[dict], kind: str) -> dict:
    import copy

    data = copy.deepcopy(record)
    _strip_metso_pen_samples(data)
    data["date"] = job.get("report_date") or data.get("date") or ""
    data["lot"] = job.get("lot_size") or data.get("lot") or ""
    if job.get("revision"):
        data["rev"] = job["revision"]
    n_serial = int(data.get("n") or 5)
    if not data.get("serials"):
        data["serials"] = [f"IE-{index:02d}" for index in range(1, n_serial + 1)]
    if not data.get("serialRange"):
        data["serialRange"] = (
            job.get("serial_number")
            or record.get("serialRange")
            or f"IE-01 to IE-{n_serial:02d}"
        )
    _KEYS = observation_keys(kind)
    dim_rows = [row for row in rows if str(row.get("work_area") or "").startswith("2.")]
    vis_rows = [row for row in rows if str(row.get("work_area") or "").startswith("1.")]
    index = 0

    if data.get("spec"):
        n = len(_KEYS)
        samples: list[list[str]] = [[] for _ in range(n)]
        for row in dim_rows:
            for sample_i in range(n):
                samples[sample_i].append(_text(row, f"m{sample_i + 1}"))
        spec = list(data.get("spec") or [])
        if len(dim_rows) < len(spec):
            spec = spec[: len(dim_rows)]
        while len(spec) < len(dim_rows):
            row = dim_rows[len(spec)]
            spec.append(
                [
                    _text(row, "characteristic").split("  ", 1)[-1] if row.get("characteristic") else "Dimension",
                    str(row.get("nominal") or ""),
                    str(row.get("tol_text") or ""),
                    str(row.get("instrument") or ""),
                ]
            )
        data["spec"] = spec
        samples = [col[: len(dim_rows)] for col in samples]
        data["S"] = samples
        if job.get("serial_number"):
            data["serialRange"] = job["serial_number"]
        elif not data.get("serialRange"):
            data["serialRange"] = record.get("serialRange") or f"IE-01 to IE-{n_serial:02d}"
    elif str(data.get("part")) == "935738":
        out = []
        ncol = len(_KEYS)
        for row in dim_rows:
            vals = [_text(row, f"m{i}") for i in range(1, ncol + 1)]
            if index < len(record.get("rows") or []):
                base = record["rows"][index]
                out.append([base[0], base[1], base[2], vals])
            else:
                out.append(
                    [
                        _text(row, "characteristic").split("  ", 1)[-1] if row.get("characteristic") else "Dimension",
                        row.get("nominal") or "",
                        row.get("tol_text") or "",
                        row.get("instrument") or "",
                        vals,
                    ]
                )
            index += 1
        data["rows"] = out
    else:
        out = []
        ncol = len(_KEYS)
        for row in dim_rows:
            combined = [_text(row, f"m{i}") for i in range(1, ncol + 1)]
            out.append(
                [
                    _text(row, "characteristic").split("  ", 1)[-1] if row.get("characteristic") else "",
                    row.get("nominal") or "",
                    row.get("tol_text") or "",
                    row.get("instrument") or "",
                    combined,
                ]
            )
        if out:
            data["rows"] = out
    if vis_rows:
        pass  # visual cells remain blank in export unless explicitly captured later
    if job.get("serial_number"):
        data["serials"] = [part.strip() for part in job["serial_number"].split(",") if part.strip()]
    return data


def _fill_tmx(pack: dict, job: dict, rows: list[dict]) -> dict:
    import copy

    header = copy.deepcopy(pack["header"])
    header["supplier"] = job.get("supplier_name") or header.get("supplier") or ""
    header["date"] = job.get("report_date") or header.get("date") or ""
    header["sl"] = job.get("serial_number") or header.get("sl") or ""
    pages = copy.deepcopy(pack["pages"])
    for page in pages:
        for item in page:
            if item.get("sec") is None:
                item["a"] = ""
                item["b"] = ""
                item["r"] = ""
    by_sl: dict[str, dict] = {}
    for row in rows:
        token = str(row.get("characteristic") or "").strip()
        if token.startswith("SEC "):
            continue
        sl = token.split()[0] if token else ""
        if sl:
            by_sl[sl] = row
    for page in pages:
        for item in page:
            if item.get("sec") is not None:
                continue
            sl = str(item.get("sl") or "")
            hit = by_sl.get(sl)
            if not hit:
                continue
            item["a"] = _text(hit, "m1") or item.get("a", "")
            item["b"] = _text(hit, "m2") or item.get("b", "")
            item["r"] = _text(hit, "sheet_result") or item.get("r", "")
    pages = _prune_tmx_pages(pages)
    return {"header": header, "pages": pages}


def _prune_tmx_pages(pages: list[list[dict]]) -> list[list[dict]]:
    cleaned: list[list[dict]] = []
    for page in pages:
        kept: list[dict] = []
        for item in page:
            if item.get("sec") is not None:
                kept.append(item)
                continue
            if any(str(item.get(key) or "").strip() for key in ("a", "b", "r")):
                kept.append(item)
        while kept and kept[-1].get("sec") is not None:
            kept.pop()
        if any(item.get("sec") is None for item in kept):
            cleaned.append(kept)
    return cleaned or pages


def _fill_tata(pack: dict, job: dict, rows: list[dict]) -> dict:
    import copy

    header = copy.deepcopy(pack["header"])
    # Prefer values from the latest uploaded sheet (job), else template defaults.
    loc = str(job.get("company_name") or "").strip()
    if not loc or loc.upper().startswith("TATA"):
        loc = header.get("loc") or "ECity/Vemagal"
    header["loc"] = loc
    header["supplier"] = job.get("supplier_name") or header.get("supplier") or "INGENIOUS ENGINEERING PVT LTD"
    header["drg"] = job.get("part_number") or header.get("drg") or ""
    header["desc"] = job.get("part_name") or header.get("desc") or ""
    header["raw"] = job.get("material") or header.get("raw") or ""
    header["fin"] = job.get("finish_treatment") or header.get("fin") or ""
    header["qty"] = job.get("mass") or header.get("qty") or ""
    header["lot"] = job.get("lot_size") or header.get("lot") or ""
    header["sample"] = job.get("sample_size") or header.get("sample") or ""
    header["po"] = job.get("po_number") or header.get("po") or ""
    doc = str(job.get("doc_number") or "").strip()
    if doc and not doc.upper().startswith("HQA-TMP"):
        header["irn"] = doc
    else:
        header["irn"] = header.get("irn") or "IE-R-02"
    header["date"] = job.get("report_date") or header.get("date") or ""
    header["wo"] = job.get("work_order") or header.get("wo") or ""
    header["part"] = job.get("serial_number") or header.get("part") or ""
    header["issue"] = job.get("revision") or header.get("issue") or ""
    header["route"] = job.get("grn_number") or header.get("route") or ""
    header["heat"] = job.get("heat_no") or header.get("heat") or ""
    header["proj"] = job.get("project_no") or header.get("proj") or ""
    header["stage"] = job.get("stage") or header.get("stage") or ""
    header["test"] = job.get("test_reports") or header.get("test") or ""
    header["prev"] = job.get("previous_fai") or header.get("prev") or ""
    header["visual"] = job.get("visual_inspection") or header.get("visual") or ""

    sheets = copy.deepcopy(pack["sheets"])
    for sheet in sheets:
        for item in sheet.get("rows") or []:
            item["v"] = ["", "", "", "", "", ""]
            item["rmk"] = ""
    row_map = {int(row.get("sort_index") or 0): row for row in rows}
    cursor = 0
    for sheet in sheets:
        for item in sheet.get("rows") or []:
            hit = row_map.get(cursor)
            cursor += 1
            if not hit:
                continue
            # Word has 6 sample columns under Part SR / Actual Dimensions.
            vals = [_text(hit, key) for key in ("m1", "m2", "m3", "m4", "m5", "m6")]
            while len(vals) < 6:
                vals.append("")
            item["v"] = vals[:6]
            item["rmk"] = _text(hit, "sheet_result") or _text(hit, "ocr_note")
            if hit.get("instrument_id"):
                item["id"] = hit["instrument_id"]
    sheets = _prune_tata_sheets(sheets)
    return {"header": header, "sheets": sheets}


def _fill_ie(pack: dict, job: dict, rows: list[dict]) -> dict:
    import copy

    header = copy.deepcopy(pack["header"])
    header["loc"] = job.get("company_name") or header.get("loc") or "ECity/Vemagal"
    header["supplier"] = job.get("supplier_name") or header.get("supplier") or "INGENIOUS ENGINEERING PVT LTD"
    header["drg"] = job.get("part_number") or header.get("drg") or ""
    header["desc"] = job.get("part_name") or header.get("desc") or ""
    header["raw"] = job.get("material") or header.get("raw") or ""
    header["fin"] = job.get("finish_treatment") or header.get("fin") or ""
    header["qty"] = job.get("mass") or header.get("qty") or "01"
    header["lot"] = job.get("lot_size") or header.get("lot") or ""
    header["sample"] = job.get("sample_size") or header.get("sample") or ""
    header["po"] = job.get("po_number") or header.get("po") or ""
    header["irn"] = job.get("doc_number") or header.get("irn") or ""
    header["date"] = job.get("report_date") or header.get("date") or ""
    header["issue"] = job.get("revision") or header.get("issue") or ""
    header["mr"] = job.get("grn_number") or header.get("mr") or ""
    header["route"] = job.get("work_order") or header.get("route") or ""
    header["part"] = job.get("serial_number") or header.get("part") or "10-01"
    header["heat"] = job.get("drawing_number") or header.get("heat") or ""
    header["proj"] = job.get("customer") or header.get("proj") or ""

    sheets = copy.deepcopy(pack["sheets"])
    for sheet in sheets:
        for item in sheet.get("rows") or []:
            item["v"] = ""
            item["rmk"] = ""
    row_map = {int(row.get("sort_index") or 0): row for row in rows}
    cursor = 0
    for sheet in sheets:
        for item in sheet.get("rows") or []:
            hit = row_map.get(cursor)
            cursor += 1
            if not hit:
                continue
            item["sl"] = _text(hit, "balloon_no") or item.get("sl", "")
            item["p"] = _text(hit, "characteristic") or item.get("p", "")
            # characteristic may be "1  Linear" — keep as printed
            token = _text(hit, "characteristic")
            if token and "  " in token:
                sl, _, rest = token.partition("  ")
                if sl.strip().isdigit():
                    item["sl"] = sl.strip()
                    item["p"] = rest.strip() or item.get("p", "")
            item["s"] = _text(hit, "nominal") or item.get("s", "")
            item["z"] = _text(hit, "unit") or item.get("z", "")
            item["t"] = _text(hit, "tol_text") or item.get("t", "")
            item["i"] = _text(hit, "instrument") or item.get("i", "")
            item["id"] = _text(hit, "instrument_id") or item.get("id", "")
            item["v"] = _text(hit, "m1")
            item["rmk"] = _text(hit, "sheet_result")
    return {"header": header, "sheets": sheets}


def _fill_tld_mini(pack: dict, job: dict, rows: list[dict]) -> dict:
    import copy

    header = copy.deepcopy(pack.get("header") or {})
    header["client"] = job.get("customer") or header.get("client") or "TLD (India) Pvt Ltd"
    header["model"] = job.get("part_name") or header.get("model") or ""
    header["pn"] = job.get("part_number") or header.get("pn") or ""
    header["chassis"] = job.get("job_number") or header.get("chassis") or ""
    header["date"] = job.get("report_date") or header.get("date") or ""
    header["sno"] = job.get("serial_number") or header.get("sno") or ""
    header["unit"] = job.get("mass") or header.get("unit") or ""

    items = copy.deepcopy(pack.get("rows") or [])
    data_rows = [item for item in items if item.get("sec") is None]
    for item in data_rows:
        item["a"] = ""
        item["b"] = ""
        item["r"] = ""
        item["rmk"] = ""
    measurable = [row for row in rows if not str(row.get("characteristic") or "").startswith("SEC ")]
    row_map = {int(row.get("sort_index") or 0): row for row in measurable}
    # Also map by sequential data index
    for index, item in enumerate(data_rows):
        hit = row_map.get(index)
        if hit is None and index < len(measurable):
            hit = measurable[index]
        if not hit:
            continue
        item["sl"] = _text(hit, "balloon_no") or item.get("sl", "")
        token = _text(hit, "characteristic")
        if token and "  " in token:
            sl, _, rest = token.partition("  ")
            if sl.strip().isdigit():
                item["sl"] = sl.strip()
                item["p"] = rest.strip()
            else:
                item["p"] = token
        else:
            item["p"] = token
        item["min"] = _text(hit, "unit")
        item["max"] = _text(hit, "tol_text")
        item["i"] = _text(hit, "instrument")
        item["a"] = _text(hit, "m1")
        item["b"] = _text(hit, "m2")
        item["r"] = _text(hit, "sheet_result")
        item["rmk"] = _text(hit, "ocr_note")
    return {"header": header, "rows": items}


def _fill_ctq(pack: dict, job: dict, rows: list[dict]) -> dict:
    import copy

    header = copy.deepcopy(pack.get("header") or {})
    header["company"] = job.get("company_name") or header.get("company") or "Ingenious engineering Pvt Ltd"
    header["doc"] = job.get("doc_number") or header.get("doc") or "IEPL/F/CTQ/03"
    header["customer"] = job.get("customer") or header.get("customer") or ""
    header["drg"] = job.get("drawing_number") or job.get("part_number") or header.get("drg") or ""
    header["part"] = job.get("part_name") or header.get("part") or ""
    header["date"] = job.get("report_date") or header.get("date") or ""
    header["shift"] = job.get("work_order") or header.get("shift") or ""
    header["inspected"] = job.get("prepared_by") or header.get("inspected") or ""
    header["approved"] = job.get("approved_by") or header.get("approved") or ""

    pages = copy.deepcopy(pack.get("pages") or [])
    for page in pages:
        for item in page:
            item["a"] = ""
            item["b"] = ""
            item["r"] = ""
            item["rmk"] = ""
    row_map = {int(row.get("sort_index") or 0): row for row in rows}
    cursor = 0
    for page in pages:
        for item in page:
            hit = row_map.get(cursor)
            cursor += 1
            if not hit:
                continue
            item["sl"] = _text(hit, "balloon_no") or item.get("sl", "")
            token = _text(hit, "characteristic")
            if token and "  " in token:
                sl, _, rest = token.partition("  ")
                if sl.strip().isdigit():
                    item["sl"] = sl.strip()
                    item["p"] = rest.strip()
                else:
                    item["p"] = token
            else:
                item["p"] = token
            item["s"] = _text(hit, "nominal")
            item["t"] = _text(hit, "tol_text")
            item["i"] = _text(hit, "instrument")
            item["a"] = _text(hit, "m1")
            item["b"] = _text(hit, "m2")
            item["r"] = _text(hit, "sheet_result")
            item["rmk"] = _text(hit, "ocr_note")
    return {"header": header, "pages": pages}


def _fill_annexure(pack: dict, job: dict, rows: list[dict]) -> dict:
    import copy

    header = copy.deepcopy(pack.get("header") or {})
    header["assembly_ir"] = job.get("doc_number") or header.get("assembly_ir") or ""

    items = copy.deepcopy(pack.get("rows") or [])
    for item in items:
        item["bom"] = ""
        item["part"] = ""
        item["desc"] = ""
        item["psn"] = ""
        item["ir"] = ""
    row_map = {int(row.get("sort_index") or 0): row for row in rows}
    for index, item in enumerate(items):
        hit = row_map.get(index)
        if not hit:
            continue
        item["sl"] = _text(hit, "balloon_no") or item.get("sl", "")
        item["bom"] = _text(hit, "instrument_id")
        item["part"] = _text(hit, "nominal")
        item["desc"] = _text(hit, "instrument")
        item["psn"] = _text(hit, "m1")
        item["ir"] = _text(hit, "m2")
    return {"header": header, "rows": items}


def _fill_pooja(pack: dict, job: dict, rows: list[dict]) -> dict:
    import copy

    header = copy.deepcopy(pack["header"])
    header["supplier"] = job.get("supplier_name") or job.get("company_name") or header.get("supplier") or "POOJA ENGINEERING WORKS"
    header["drg"] = job.get("part_number") or header.get("drg") or ""
    header["desc"] = job.get("part_name") or header.get("desc") or ""
    header["qty"] = job.get("sample_size") or job.get("mass") or header.get("qty") or ""
    header["sample"] = job.get("sample_size") or header.get("sample") or ""
    header["lot"] = job.get("lot_size") or header.get("lot") or ""
    header["irn"] = job.get("doc_number") or header.get("irn") or ""
    header["date"] = job.get("report_date") or header.get("date") or ""
    header["issue"] = job.get("revision") or header.get("issue") or ""
    header["alt"] = job.get("drawing_number") or header.get("alt") or ""
    header["stage"] = job.get("work_order") or header.get("stage") or ""

    sheets = copy.deepcopy(pack["sheets"])
    for sheet in sheets:
        for item in sheet.get("rows") or []:
            for key in ("v1", "v2", "v3", "v4", "v5"):
                item[key] = ""
    row_map = {int(row.get("sort_index") or 0): row for row in rows}
    cursor = 0
    for sheet in sheets:
        for item in sheet.get("rows") or []:
            hit = row_map.get(cursor)
            cursor += 1
            if not hit:
                continue
            item["v1"] = _text(hit, "m1")
            item["v2"] = _text(hit, "m2")
            item["v3"] = _text(hit, "m3")
            item["v4"] = _text(hit, "m4")
            item["v5"] = _text(hit, "m5")
            if hit.get("instrument_id"):
                item["id"] = hit["instrument_id"]
    return {"header": header, "sheets": sheets}


def _prune_tata_sheets(sheets: list[dict]) -> list[dict]:
    """Keep every printed row; only pen values change."""
    return sheets


def _payload(kind: str, job: dict, rows: list[dict]) -> dict:
    pack = _pack()
    spec = FORMATS[kind]
    ordered = rows_for_export(_ordered(rows), kind)
    if spec.get("html_kind") == "metso":
        record = pack[kind]["record"]
        return {
            "kind": "metso",
            "index": spec.get("html_index", 0),
            "record": _fill_metso_record(record, job, ordered, kind),
        }
    if spec.get("html_kind") == "tmx":
        return {"kind": "tmx", **_fill_tmx(pack["tmx150"], job, ordered)}
    if spec.get("html_kind") == "tata":
        return {"kind": "tata", **_fill_tata(pack["tata_mechanical"], job, ordered)}
    if spec.get("html_kind") == "pooja":
        return {"kind": "pooja", **_fill_pooja(pack["pooja_mechanical"], job, ordered)}
    if spec.get("html_kind") == "ie":
        return {"kind": "ie", **_fill_ie(pack["ie_mechanical"], job, ordered)}
    if spec.get("html_kind") == "annexure":
        return {"kind": "annexure", **_fill_annexure(pack["annexure_ir"], job, ordered)}
    if spec.get("html_kind") == "ctq":
        return {"kind": "ctq", **_fill_ctq(pack["ie_ctq"], job, ordered)}
    if spec.get("html_kind") == "tld_mini":
        return {"kind": "tld_mini", **_fill_tld_mini(pack["tld_mini_gse2"], job, ordered)}
    raise ValueError(f"Format {kind} is not backed by an HTML template.")


def _inject_pdf_styles(html: str, kind: str) -> str:
    """Do not override template colours/fonts — only hide the edit bar for PDF."""
    landscape = kind in {"tata_mechanical", "pooja_mechanical", "ie_mechanical", "tld_mini_gse2"}
    page = "A4 landscape" if landscape else "A4"
    sheet = ".sheet { max-width: none !important; width: 100% !important; margin: 0 auto !important; }" if landscape else ""
    brand = ""
    if kind == "tata_mechanical":
        brand = """
.brand { width: 100% !important; table-layout: fixed !important; }
.brand td { border: 0 !important; }
.brand td.left { width: 70% !important; text-align: left !important; }
.brand td.right { width: 30% !important; text-align: right !important; }
.brand .wordmark { height: 26px !important; max-width: 100% !important; }
.brand .logo { height: 48px !important; }
"""
    patch = f"""
<style id="ie-pdf-fit">
.bar {{ display: none !important; }}
body {{ background: #fff !important; }}
{sheet}
{brand}
@page {{ size: {page}; margin: 8mm; }}
</style>
"""
    if "</head>" in html:
        return html.replace("</head>", f"{patch}</head>", 1)
    return patch + html


def _pdf_page_rect(kind: str):
    """Metso and TMX stay portrait. TATA and IE Master are landscape."""
    import pymupdf as fitz

    if kind in {"ie_master", "tata_mechanical", "pooja_mechanical", "ie_mechanical", "tld_mini_gse2"}:
        full = fitz.paper_rect("a4-l")
    else:
        full = fitz.paper_rect("a4")
    inset = 12
    content = full + (inset, inset, -inset, -inset)
    return full, content


def _story_pdf_from_html(html: str, kind: str) -> bytes:
    """Paginated PDF on the correct paper size (convert_to_pdf often clips wide Metso sheets)."""
    import io

    import pymupdf as fitz

    page_rect, content_rect = _pdf_page_rect(kind)
    buffer = io.BytesIO()
    writer = fitz.DocumentWriter(buffer)
    story = fitz.Story(html=html)
    more = True
    pages = 0
    while more:
        pages += 1
        if pages > 80:
            break
        device = writer.begin_page(page_rect)
        more, _ = story.place(content_rect)
        story.draw(device)
        writer.end_page()
    writer.close()
    return buffer.getvalue()


def build_incoming_pdf(job, rows: list[dict]) -> bytes:
    """PDF from the same filled HTML as the template (dynamic pages, fixed columns)."""
    import logging

    import pymupdf as fitz

    meta = _job(job)
    kind = meta.get("report_format") or ""
    html_str = _inject_pdf_styles(build_incoming_html(job, rows).decode("utf-8"), kind)
    try:
        pdf = _story_pdf_from_html(html_str, kind)
        if pdf and len(pdf) > 200:
            return pdf
    except Exception as exc:
        logging.getLogger(__name__).warning("PDF Story render failed (%s): %s", kind, exc)

    try:
        with fitz.open(stream=html_str.encode("utf-8"), filetype="html") as doc:
            pdf = doc.convert_to_pdf()
        if pdf and len(pdf) > 200:
            return pdf
    except Exception as exc:
        logging.getLogger(__name__).warning("HTML→PDF via convert_to_pdf failed (%s): %s", kind, exc)

    raise RuntimeError(f"PDF render failed ({kind}).")


def build_incoming_html(job, rows: list[dict]) -> bytes:
    meta = _job(job)
    kind = meta.get("report_format") or ""
    if kind == "ie_master":
        raise ValueError("IE Master Sheet: use PDF or Excel download (dynamic table export).")
    if kind not in FORMATS or not FORMATS[kind].get("html_template"):
        raise ValueError("Select a report format that uses an HTML template.")
    template = template_path(FORMATS[kind]["html_template"])
    if not template.is_file():
        raise FileNotFoundError(f"Missing template {template.name}")

    payload = {
        "templatePath": str(template.resolve()),
        "payload": _payload(kind, meta, rows),
    }
    node = shutil.which("node") or shutil.which("nodejs")
    if _RENDER.is_file() and node:
        try:
            proc = subprocess.run(
                [node, str(_RENDER)],
                input=json.dumps(payload),
                capture_output=True,
                text=True,
                encoding="utf-8",
                cwd=str(_ROOT),
                timeout=120,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return proc.stdout.encode("utf-8")
            if proc.stderr:
                import logging

                logging.getLogger(__name__).warning("HTML render via Node failed: %s", proc.stderr[:500])
        except OSError as exc:
            import logging

            logging.getLogger(__name__).warning("Could not run Node renderer: %s", exc)
    return _fallback_html(template.read_text(encoding="utf-8"), payload["payload"])


def _fallback_html(template: str, data: dict) -> bytes:
    """Embed data and auto-render when Node is unavailable."""
    blob = json.dumps(data, ensure_ascii=False)
    inject = f"""
const __PAYLOAD__ = {blob};
if (__PAYLOAD__.kind === 'metso') {{
  const idx = __PAYLOAD__.index ?? 0;
  R = [__PAYLOAD__.record];
  document.getElementById('root').innerHTML = build(R[idx]);
}} else if (__PAYLOAD__.kind === 'tmx') {{
  HEADER = __PAYLOAD__.header;
  PAGES = __PAYLOAD__.pages;
  document.getElementById('root').innerHTML = PAGES.map(rows => {{
    let h = `<div class="sheet"><table><tr><td colspan="8" style="font-size:16px">TLD Maini GSE Pvt. Ltd.</td></tr><tr><td colspan="8" class="c"><b>Inspection report</b></td></tr>
 <tr><td colspan="2">Supplier</td><td colspan="2">${{HEADER.supplier}}</td><td>Date</td><td colspan="3" class="fill">${{HEADER.date}}</td></tr>
 <tr><td colspan="2">Drawing Number</td><td colspan="2">${{HEADER.drg}}</td><td>SI no</td><td colspan="3" class="fill">${{HEADER.sl}}</td></tr>
 <tr><td colspan="2">Title</td><td colspan="6">${{HEADER.title}}</td></tr>
 <tr class="hd c"><td rowspan="2">SI no</td><td rowspan="2">Parameter Description</td><td colspan="2">Design Spec.</td><td rowspan="2">Instrument Used</td><td>Actual Dimension</td><td>Actual Dimension</td><td rowspan="2">Result</td><td rowspan="2">Remarks</td></tr>
 <tr class="hd c"><td>Dim</td><td>Tol</td><td>(Tack Welding)</td><td>(Full Welding)</td></tr>`;
    rows.forEach(r => {{ h += r.sec !== undefined ? `<tr class="sec"><td colspan="9">${{r.sec}}</td></tr>` : `<tr><td class="c">${{r.sl??''}}</td><td>${{r.p??''}}</td><td class="c">${{r.d??''}}</td><td class="c">${{r.t??''}}</td><td class="c">${{r.i??''}}</td><td class="fill">${{r.a??''}}</td><td class="fill">${{r.b??''}}</td><td class="fill">${{r.r??''}}</td><td></td></tr>`; }});
    return h + `<tr><td colspan="9" style="height:26px">Inspected By</td></tr><tr><td colspan="9" style="height:26px">Approved By</td></tr><tr><td colspan="9" style="height:40px;vertical-align:top">Comments-</td></tr></table></div>`;
  }}).join('');
}} else if (__PAYLOAD__.kind === 'tata') {{
  H = __PAYLOAD__.header;
  SHEETS = __PAYLOAD__.sheets;
  if (typeof document !== 'undefined' && typeof build !== 'undefined') {{
    document.getElementById('root').innerHTML = build({{}});
  }}
}} else if (__PAYLOAD__.kind === 'pooja' || __PAYLOAD__.kind === 'ie') {{
  H = __PAYLOAD__.header;
  SHEETS = __PAYLOAD__.sheets;
  if (typeof document !== 'undefined' && typeof build !== 'undefined') {{
    document.getElementById('root').innerHTML = build();
  }}
}} else if (__PAYLOAD__.kind === 'annexure') {{
  H = __PAYLOAD__.header;
  ROWS = __PAYLOAD__.rows;
  if (typeof document !== 'undefined' && typeof build !== 'undefined') {{
    document.getElementById('root').innerHTML = build();
  }}
}} else if (__PAYLOAD__.kind === 'ctq') {{
  H = __PAYLOAD__.header;
  PAGES = __PAYLOAD__.pages;
  if (typeof document !== 'undefined' && typeof build !== 'undefined') {{
    document.getElementById('root').innerHTML = build();
  }}
}} else if (__PAYLOAD__.kind === 'tld_mini') {{
  H = __PAYLOAD__.header;
  ROWS = __PAYLOAD__.rows;
  if (typeof document !== 'undefined' && typeof build !== 'undefined') {{
    document.getElementById('root').innerHTML = build();
  }}
}}
"""
    text = re.sub(r"document\.getElementById\([^)]+\)[^;]*;", "", template)
    text = text.replace("</script>", f"{inject}\n</script>")
    text = re.sub(r'<div class="bar">[\s\S]*?</div>', "", text, count=1)
    return text.encode("utf-8")