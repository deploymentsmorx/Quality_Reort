"""Filled inspection report HTML matching the editable template files."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from app.checks import remark_for_row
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
        "sheet_no": getattr(job, "sheet_no", "") or "",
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


def _sheet(job: dict, key: str) -> str:
    """Latest upload value only — never reuse template sample computerized data."""
    return str(job.get(key) or "").strip()


def _fill_tmx(pack: dict, job: dict, rows: list[dict]) -> dict:
    import copy

    header = copy.deepcopy(pack["header"])
    header["supplier"] = _sheet(job, "supplier_name")
    header["date"] = _sheet(job, "report_date")
    header["sl"] = _sheet(job, "serial_number")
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
            item["r"] = remark_for_row(hit) or _text(hit, "sheet_result") or item.get("r", "")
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
    # Brand constants may stay; every sheet-specific field comes from THIS upload.
    loc = _sheet(job, "company_name")
    if not loc or loc.upper().startswith("TATA"):
        loc = "ECity/Vemagal"
    header["loc"] = loc
    # Exact blank Word form: no sample supplier/part until THIS upload fills them.
    header["supplier"] = _sheet(job, "supplier_name")
    header["drg"] = _sheet(job, "part_number")
    header["desc"] = _sheet(job, "part_name")
    header["raw"] = _sheet(job, "material")
    header["fin"] = _sheet(job, "finish_treatment")
    header["qty"] = _sheet(job, "mass")
    header["lot"] = _sheet(job, "lot_size")
    header["sample"] = _sheet(job, "sample_size")
    header["po"] = _sheet(job, "po_number")
    doc = _sheet(job, "doc_number")
    header["irn"] = doc if doc and not doc.upper().startswith("HQA-TMP") else ""
    date = _sheet(job, "report_date")
    # Keep Date cell horizontal on tablet — drop clock time when present.
    if date and " " in date and "/" in date.split(" ", 1)[0]:
        date = date.split(" ", 1)[0]
    header["date"] = date
    header["wo"] = _sheet(job, "work_order")
    header["part"] = _sheet(job, "serial_number")
    header["issue"] = _sheet(job, "revision")
    header["route"] = _sheet(job, "grn_number")
    header["heat"] = _sheet(job, "heat_no")
    header["proj"] = _sheet(job, "project_no")
    header["stage"] = _sheet(job, "stage")
    header["test"] = _sheet(job, "test_reports")
    header["prev"] = _sheet(job, "previous_fai")
    header["visual"] = _sheet(job, "visual_inspection")
    header["dcr"] = _sheet(job, "dcr_no")
    header["concession"] = _sheet(job, "concession_no")
    header["sheet"] = ""

    # Build one output sheet per uploaded page from THIS scan only (no static Pitch/part rows).
    by_page: dict[int, list[dict]] = {}
    for row in rows:
        page = int(row.get("page_no") or 1)
        by_page.setdefault(page, []).append(row)
    sheets: list[dict] = []
    if not by_page:
        # Blank Word form until an upload arrives.
        sheets = copy.deepcopy(pack.get("sheets") or [{"rows": []}])
        for sheet in sheets:
            for item in sheet.get("rows") or []:
                item["p"] = item["s"] = item["z"] = item["t"] = item["i"] = item["id"] = ""
                item["v"] = ["", "", "", "", ""]
                item["rmk"] = ""
                item.pop("sec", None)
    else:
        for page in sorted(by_page):
            sheet_rows = []
            for hit in by_page[page]:
                balloon = _text(hit, "balloon_no").upper()
                param = _text(hit, "characteristic")
                area = _text(hit, "work_area")
                # Section banners from the upload (FRONT VIEW, DETAIL CF, SECTION CG-CG, …).
                label = param.split("  ", 1)[-1].strip() if "  " in param else param
                if balloon == "SEC" or param.upper().startswith("SEC  "):
                    banner = label if param.upper().startswith("SEC  ") else (area or param)
                    if banner.upper().startswith("SEC ") or banner.upper() == "SEC":
                        banner = banner.split(None, 1)[-1] if " " in banner else ""
                    banner = re.sub(r"\s+", " ", str(banner or "").strip())
                    if banner:
                        sheet_rows.append({"sec": banner})
                    continue
                # Also promote rows whose only key text is a DETAIL/SECTION/VIEW heading.
                candidate = re.sub(r"\s+", " ", (label or area or "").strip())
                if candidate and re.match(
                    r"^(DETAIL|SECTION)\b|^(FRONT|SIDE|TOP|REAR|BOTTOM|END)\s+VIEW\b",
                    candidate.upper(),
                ):
                    has_measure = any(_text(hit, key) for key in ("m1", "m2", "m3", "m4", "m5", "m6"))
                    has_spec = bool(_text(hit, "nominal"))
                    if not has_measure and (not has_spec or re.match(r"^(DETAIL|SECTION)\b", _text(hit, "nominal").upper())):
                        sheet_rows.append({"sec": candidate})
                        continue
                if label.isdigit():
                    label = ""
                vals = [_text(hit, key) for key in ("m1", "m2", "m3", "m4", "m5")]
                while len(vals) < 5:
                    vals.append("")
                auto = remark_for_row(hit)
                sheet_rows.append(
                    {
                        "sl": balloon if balloon != "SEC" else "",
                        "p": label,
                        "s": _text(hit, "nominal"),
                        "z": _text(hit, "unit"),
                        "t": _text(hit, "tol_text"),
                        "i": _text(hit, "instrument"),
                        "id": _text(hit, "instrument_id"),
                        "v": vals[:5],
                        "rmk": auto or _text(hit, "sheet_result"),
                    }
                )
            sheets.append({"rows": sheet_rows, "sheet_no": ""})
    sheets = _number_tata_sheets(_prune_tata_sheets(sheets))
    if sheets:
        header["sheet"] = sheets[0]["sheet_no"]
    else:
        header["sheet"] = "1 OF 1"
    return {"header": header, "sheets": sheets}


def _fill_ie(pack: dict, job: dict, rows: list[dict]) -> dict:
    import copy

    header = copy.deepcopy(pack["header"])
    header["loc"] = _sheet(job, "company_name") or "ECity/Vemagal"
    header["supplier"] = _sheet(job, "supplier_name") or "INGENIOUS ENGINEERING PVT LTD"
    header["drg"] = _sheet(job, "part_number")
    header["desc"] = _sheet(job, "part_name")
    header["raw"] = _sheet(job, "material")
    header["fin"] = _sheet(job, "finish_treatment")
    header["qty"] = _sheet(job, "mass")
    header["lot"] = _sheet(job, "lot_size")
    header["sample"] = _sheet(job, "sample_size")
    header["po"] = _sheet(job, "po_number")
    header["irn"] = _sheet(job, "doc_number")
    header["date"] = _sheet(job, "report_date")
    header["issue"] = _sheet(job, "revision")
    header["mr"] = _sheet(job, "grn_number")
    header["route"] = _sheet(job, "work_order")
    header["part"] = _sheet(job, "serial_number")
    header["heat"] = _sheet(job, "heat_no") or _sheet(job, "drawing_number")
    header["proj"] = _sheet(job, "project_no") or _sheet(job, "customer")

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
            item["rmk"] = remark_for_row(hit) or _text(hit, "sheet_result")
    return {"header": header, "sheets": sheets}


def _fill_tld_mini(pack: dict, job: dict, rows: list[dict]) -> dict:
    import copy

    header = copy.deepcopy(pack.get("header") or {})
    header["client"] = _sheet(job, "customer") or "TLD (India) Pvt Ltd"
    header["model"] = _sheet(job, "part_name")
    header["pn"] = _sheet(job, "part_number")
    header["chassis"] = _sheet(job, "job_number")
    header["date"] = _sheet(job, "report_date")
    header["sno"] = _sheet(job, "serial_number")
    header["unit"] = _sheet(job, "mass")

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
        item["r"] = remark_for_row(hit) or _text(hit, "sheet_result")
        item["rmk"] = _text(hit, "ocr_note")
    return {"header": header, "rows": items}


def _fill_ctq(pack: dict, job: dict, rows: list[dict]) -> dict:
    import copy

    header = copy.deepcopy(pack.get("header") or {})
    header["company"] = _sheet(job, "company_name") or "Ingenious engineering Pvt Ltd"
    header["doc"] = _sheet(job, "doc_number") or "IEPL/F/CTQ/03"
    header["customer"] = _sheet(job, "customer")
    header["drg"] = _sheet(job, "drawing_number") or _sheet(job, "part_number")
    header["part"] = _sheet(job, "part_name")
    header["date"] = _sheet(job, "report_date")
    header["shift"] = _sheet(job, "work_order")
    header["inspected"] = _sheet(job, "prepared_by")
    header["approved"] = _sheet(job, "approved_by")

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
            item["r"] = remark_for_row(hit) or _text(hit, "sheet_result")
            item["rmk"] = _text(hit, "ocr_note")
    return {"header": header, "pages": pages}


def _fill_annexure(pack: dict, job: dict, rows: list[dict]) -> dict:
    import copy

    header = copy.deepcopy(pack.get("header") or {})
    header["assembly_ir"] = _sheet(job, "doc_number")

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
    header["supplier"] = _sheet(job, "supplier_name") or _sheet(job, "company_name") or "POOJA ENGINEERING WORKS"
    header["drg"] = _sheet(job, "part_number")
    header["desc"] = _sheet(job, "part_name")
    header["qty"] = _sheet(job, "sample_size") or _sheet(job, "mass")
    header["sample"] = _sheet(job, "sample_size")
    header["lot"] = _sheet(job, "lot_size")
    header["irn"] = _sheet(job, "doc_number")
    header["date"] = _sheet(job, "report_date")
    header["issue"] = _sheet(job, "revision")
    header["alt"] = _sheet(job, "drawing_number")
    header["stage"] = _sheet(job, "work_order") or _sheet(job, "stage")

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


def _blank_tata_row(sl: int) -> dict:
    return {"sl": str(sl), "p": "", "s": "", "z": "", "t": "", "i": "", "id": "", "v": ["", "", "", "", ""], "rmk": ""}


def _pad_tata_sheets(sheets: list[dict]) -> list[dict]:
    """Keep the Word blank-form row counts so each printed sheet fills the page."""
    padded: list[dict] = []
    next_sl = 1
    for index, sheet in enumerate(sheets):
        rows = list(sheet.get("rows") or [])
        need = 12 if index == 0 else 24
        numeric = [int(str(item.get("sl") or "").strip()) for item in rows if str(item.get("sl") or "").strip().isdigit()]
        if numeric:
            next_sl = max(next_sl, max(numeric) + 1)
        while len(rows) < need:
            rows.append(_blank_tata_row(next_sl))
            next_sl += 1
        padded.append({**sheet, "rows": rows})
    return padded


def _prune_tata_sheets(sheets: list[dict]) -> list[dict]:
    """Keep every printed row; only pen values change."""
    return _pad_tata_sheets(sheets)


def _number_tata_sheets(sheets: list[dict]) -> list[dict]:
    """Header and footer use the generated sheet count, not OCR '1 OF 5' text."""
    total = len(sheets) or 1
    for index, sheet in enumerate(sheets, start=1):
        sheet["sheet_no"] = f"{index} OF {total}"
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


_PRINT_PLAIN = """
td.ok, td.nok, td.ok[contenteditable], td.nok[contenteditable],
td.rmk.ok, td.rmk.nok, td.act.ok, td.act.nok {
  background: #fff !important;
  background-color: #fff !important;
  color: #111 !important;
  font-weight: 400 !important;
}
td.lab, td.lab[contenteditable] {
  background: #fff !important;
  background-color: #fff !important;
  color: #111 !important;
}
.fill { color: #111 !important; font-family: "Times New Roman", Times, serif !important; }
"""


def _inject_pdf_styles(html: str, kind: str) -> str:
    """Hide the edit bar for PDF. TATA print also drops live green/red fills."""
    landscape = kind in {"tata_mechanical", "pooja_mechanical", "ie_mechanical", "tld_mini_gse2"}
    page = "A4 landscape" if landscape else "A4"
    # TATA print uses the Word Letter landscape form, not a stretched A4 sheet.
    if kind == "tata_mechanical":
        page = "letter landscape"
        sheet = ".sheet { page-break-after: always !important; page-break-inside: avoid !important; }"
        page_margin = "0.31in 0.52in 0.30in 0.52in"
    elif landscape:
        sheet = (
            ".sheet { max-width: none !important; width: 100% !important; min-width: 0 !important; "
            "margin: 0 auto !important; page-break-after: always !important; page-break-inside: avoid !important; "
            "break-after: page !important; break-inside: avoid !important; }"
        )
        page_margin = "6mm"
    else:
        sheet = ".sheet { page-break-after: always !important; page-break-inside: avoid !important; }"
        page_margin = "6mm"
    brand = ""
    plain = _PRINT_PLAIN
    if kind == "tata_mechanical":
        brand = """
.brand { width: 9.188in !important; margin: 0.02in auto 0.20in !important; table-layout: fixed !important; }
.brand td { border: 0 !important; padding: 0 !important; }
.brand .banner { width: 9.188in !important; height: 0.398in !important; display: block !important; object-fit: fill !important; }
table.data { width: 9.598in !important; min-width: 0 !important; margin: 0 auto !important; table-layout: fixed !important; }
@media print {
  .sheet { width: 9.9in !important; min-width: 0 !important; max-width: 9.9in !important; border: none !important; margin: 0 auto !important; padding: 0 !important; }
  table.data { width: 9.598in !important; min-width: 0 !important; }
}
@media screen {
  .sheet { width: 1056px !important; min-width: 1056px !important; max-width: 1056px !important; border: none !important; }
  table.data { width: 1028px !important; min-width: 1028px !important; }
}
"""
    patch = f"""
<style id="ie-pdf-fit">
.bar {{ display: none !important; }}
body {{ background: #fff !important; }}
{sheet}
{brand}
{plain}
@page {{ size: {page}; margin: {page_margin}; }}
</style>
"""
    if "</head>" in html:
        html = html.replace("</head>", f"{patch}</head>", 1)
    else:
        html = patch + html
    # Saved preview HTML can still carry live green/red edit styles.
    tail = f'<style id="ie-print-plain">{plain}</style>'
    if "</body>" in html:
        return html.replace("</body>", f"{tail}</body>", 1)
    return html + tail


def _pdf_page_rect(kind: str):
    """Metso and TMX stay portrait. TATA and IE Master are landscape."""
    import pymupdf as fitz

    if kind == "tata_mechanical":
        full = fitz.paper_rect("letter-l")
    elif kind in {"ie_master", "pooja_mechanical", "ie_mechanical", "tld_mini_gse2"}:
        full = fitz.paper_rect("a4-l")
    else:
        full = fitz.paper_rect("a4")
    inset = 8
    content = full + (inset, inset, -inset, -inset)
    return full, content


def _extract_sheet_blocks(html: str) -> list[str]:
    """Each filled .sheet div is one logical page (same split as Excel tabs).

    Sheets may contain nested divs (e.g. .brand), so match by depth, not first </div>.
    """
    blocks: list[str] = []
    lower = html.lower()
    start_tag = 'class="sheet"'
    pos = 0
    while True:
        idx = lower.find(start_tag, pos)
        if idx < 0:
            break
        open_lt = html.rfind("<", 0, idx)
        if open_lt < 0 or not html[open_lt : idx + 1].lower().startswith("<div"):
            pos = idx + len(start_tag)
            continue
        i = open_lt
        depth = 0
        while i < len(html):
            if html[i] != "<":
                i += 1
                continue
            chunk = html[i : i + 6].lower()
            if chunk.startswith("<div") and (len(html) == i + 4 or html[i + 4] in " \t\n\r/>"):
                depth += 1
                gt = html.find(">", i)
                i = len(html) if gt < 0 else gt + 1
                continue
            if chunk.startswith("</div"):
                depth -= 1
                gt = html.find(">", i)
                end = len(html) if gt < 0 else gt + 1
                if depth == 0:
                    blocks.append(html[open_lt:end])
                    pos = end
                    break
                i = end
                continue
            gt = html.find(">", i)
            i = len(html) if gt < 0 else gt + 1
        else:
            break
    return [block for block in blocks if block.strip()]


def _pdf_css_from_html(html: str) -> str:
    chunks = re.findall(r"<style[^>]*>([\s\S]*?)</style>", html, flags=re.I)
    return "\n".join(chunks)


def _pdf_fit_css(css: str) -> str:
    plain = _PRINT_PLAIN if ".brand .banner" in css else ""
    return (
        css
        + """
.bar { display: none !important; }
.sheet { margin: 0 !important; border: 0 !important; padding: 2px !important;
  page-break-after: avoid !important; page-break-inside: avoid !important;
  break-after: avoid !important; break-inside: avoid !important; }
body { margin: 0 !important; background: #fff !important; }
"""
        + plain
    )


def _sheet_content_clip(tpage, page_w: float, page_h: float):
    import pymupdf as fitz

    box = None

    def include(rect) -> None:
        nonlocal box
        if rect is None:
            return
        item = fitz.Rect(rect)
        if item.is_empty or item.width <= 0 or item.height <= 0:
            return
        # Ignore a full-page background wash.
        if item.width >= page_w * 0.98 and item.height >= page_h * 0.90:
            return
        box = item if box is None else (box | item)

    for block in tpage.get_text("blocks") or []:
        include(block[:4])
    try:
        for image in tpage.get_image_info() or []:
            include(image.get("bbox"))
    except Exception:
        pass
    for drawing in tpage.get_drawings() or []:
        include(drawing.get("rect"))
    if box is None:
        return fitz.Rect(0, 0, page_w, min(page_h, 900))
    pad = 10
    return fitz.Rect(
        max(0, box.x0 - pad),
        max(0, box.y0 - pad),
        min(page_w, box.x1 + pad),
        min(page_h, box.y1 + pad),
    )


def _pdf_place_sheet_on_page(page, content_rect, block: str, fit_css: str) -> None:
    """Render the sheet at web size, then scale the whole bitmap onto A4 so nothing is cropped."""
    import pymupdf as fitz

    tmp = fitz.open()
    try:
        # Wider/taller than the 1280px template so outlines and logos are not clipped.
        width = 1600
        height = 2600
        tpage = tmp.new_page(width=width, height=height)
        tpage.insert_htmlbox(tpage.rect, block, css=fit_css, scale_low=0)
        clip = _sheet_content_clip(tpage, width, height)
        pix = tpage.get_pixmap(matrix=fitz.Matrix(1.4, 1.4), clip=clip, alpha=False)
        if pix.width < 8 or pix.height < 8:
            page.show_pdf_page(content_rect, tmp, 0, clip=clip, keep_proportion=True)
            return
        scale = min(content_rect.width / pix.width, content_rect.height / pix.height)
        dest_w = pix.width * scale
        dest_h = pix.height * scale
        left = content_rect.x0 + (content_rect.width - dest_w) / 2
        top = content_rect.y0 + (content_rect.height - dest_h) / 2
        dest = fitz.Rect(left, top, left + dest_w, top + dest_h)
        page.insert_image(dest, stream=pix.tobytes("jpeg", jpg_quality=82))
    finally:
        tmp.close()


def _pdf_one_sheet_per_page(html: str, kind: str) -> bytes:
    """One PDF page per report sheet — never split a sheet across two pages."""
    import pymupdf as fitz

    sheets = _extract_sheet_blocks(html)
    if not sheets:
        raise ValueError("No .sheet blocks found for page-wise PDF.")
    fit_css = _pdf_fit_css(_pdf_css_from_html(html))
    page_rect, content_rect = _pdf_page_rect(kind)
    doc = fitz.open()
    try:
        for block in sheets:
            page = doc.new_page(width=page_rect.width, height=page_rect.height)
            _pdf_place_sheet_on_page(page, content_rect, block, fit_css)
        return doc.tobytes()
    finally:
        doc.close()


def _story_pdf_sheet_by_sheet(html: str, kind: str) -> bytes:
    """Fallback: still one Story document per .sheet (never continuous multi-page split)."""
    import io

    import pymupdf as fitz

    sheets = _extract_sheet_blocks(html)
    if not sheets:
        raise ValueError("No .sheet blocks for Story sheet-by-sheet PDF.")
    fit_css = _pdf_fit_css(_pdf_css_from_html(html))
    page_rect, content_rect = _pdf_page_rect(kind)
    doc = fitz.open()
    try:
        for block in sheets:
            wrapped = (
                "<!DOCTYPE html><html><head><meta charset='utf-8'>"
                f"<style>{fit_css}</style></head><body>{block}</body></html>"
            )
            # Prefer force-fit box first so overflow cannot spill to page 2.
            page = doc.new_page(width=page_rect.width, height=page_rect.height)
            try:
                _pdf_place_sheet_on_page(page, content_rect, block, fit_css)
                continue
            except Exception:
                doc.delete_page(page.number)

            buffer = io.BytesIO()
            writer = fitz.DocumentWriter(buffer)
            story = fitz.Story(html=wrapped)
            device = writer.begin_page(page_rect)
            more, _ = story.place(content_rect)
            story.draw(device)
            writer.end_page()
            # If Story wants another page, abandon it and force-fit with insert_htmlbox.
            writer.close()
            piece = fitz.open(stream=buffer.getvalue(), filetype="pdf")
            try:
                if more or piece.page_count != 1:
                    page = doc.new_page(width=page_rect.width, height=page_rect.height)
                    _pdf_place_sheet_on_page(page, content_rect, block, fit_css)
                else:
                    doc.insert_pdf(piece)
            finally:
                piece.close()
        return doc.tobytes()
    finally:
        doc.close()


def _story_pdf_from_html(html: str, kind: str) -> bytes:
    """Last-resort continuous Story — only when there are no .sheet blocks."""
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


def _chrome_binary() -> str | None:
    env = os.environ.get("CHROME_BIN") or os.environ.get("CHROMIUM_BIN")
    candidates = [
        env,
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("msedge"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
    ]
    for path in candidates:
        if path and Path(path).is_file():
            return path
    return None


def _chrome_print_pdf(html: str) -> bytes | None:
    """Print the same HTML the browser shows — keeps TATA rowspans and column boxes."""
    chrome = _chrome_binary()
    if not chrome:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "report.html"
        pdf_path = Path(tmp) / "report.pdf"
        html_path.write_text(html, encoding="utf-8")
        cmd = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--allow-file-access-from-files",
            "--no-first-run",
            "--no-default-browser-check",
            "--hide-scrollbars",
            "--no-pdf-header-footer",
            "--virtual-time-budget=8000",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, timeout=90, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return None
        if proc.returncode != 0 or not pdf_path.is_file() or pdf_path.stat().st_size < 200:
            return None
        return pdf_path.read_bytes()


def build_pdf_from_preview_html(html: str, kind: str) -> bytes:
    """PDF from the on-screen edited HTML (APK/web preview)."""
    import logging

    import pymupdf as fitz

    log = logging.getLogger(__name__)
    html_str = _inject_pdf_styles(html, kind or "")
    sheets = _extract_sheet_blocks(html_str)

    chrome_pdf = _chrome_print_pdf(html_str)
    if chrome_pdf and len(chrome_pdf) > 200:
        return chrome_pdf

    if sheets:
        try:
            pdf = _pdf_one_sheet_per_page(html_str, kind)
            if pdf and len(pdf) > 200:
                return pdf
        except Exception as exc:
            log.warning("PDF one-sheet-per-page failed (%s): %s", kind, exc)
        try:
            pdf = _story_pdf_sheet_by_sheet(html_str, kind)
            if pdf and len(pdf) > 200:
                return pdf
        except Exception as exc:
            log.warning("PDF sheet-by-sheet Story failed (%s): %s", kind, exc)
        raise RuntimeError(f"PDF render failed ({kind}): could not keep one sheet per page.")

    try:
        pdf = _story_pdf_from_html(html_str, kind)
        if pdf and len(pdf) > 200:
            return pdf
    except Exception as exc:
        log.warning("PDF Story render failed (%s): %s", kind, exc)

    try:
        with fitz.open(stream=html_str.encode("utf-8"), filetype="html") as doc:
            pdf = doc.convert_to_pdf()
        if pdf and len(pdf) > 200:
            return pdf
    except Exception as exc:
        log.warning("HTML→PDF via convert_to_pdf failed (%s): %s", kind, exc)

    raise RuntimeError(f"PDF render failed ({kind}).")


def build_incoming_pdf(job, rows: list[dict]) -> bytes:
    """PDF from the same filled HTML as the template — one PDF page per sheet/tab."""
    meta = _job(job)
    kind = meta.get("report_format") or ""
    html_str = build_incoming_html(job, rows).decode("utf-8")
    return build_pdf_from_preview_html(html_str, kind)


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
  Object.assign(H, __PAYLOAD__.header || {{}});
  SHEETS.length = 0;
  (__PAYLOAD__.sheets || []).forEach((s) => SHEETS.push(s));
  if (typeof document !== 'undefined' && typeof build !== 'undefined') {{
    document.getElementById('root').innerHTML = build();
    if (typeof bindActuals === 'function') bindActuals(document.getElementById('root'));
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