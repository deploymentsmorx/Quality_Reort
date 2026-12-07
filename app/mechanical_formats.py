"""IE mechanical inspection sheets (HQA-TMP12) and TLD Maini chassis report."""

from __future__ import annotations

import json
from pathlib import Path

from app.incoming_formats import _row


_STORE = Path(__file__).resolve().parent


def _ie_master_rows() -> list[dict]:
    path = _STORE / "ie_master_rows.json"
    if not path.is_file():
        return []
    items = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for item in items:
        spec = str(item.get("spec") or "")
        tol = str(item.get("tol") or "")
        if not tol and "±" in spec:
            left, right = spec.rsplit("±", 1)
            spec, tol = left.strip(), f"±{right.strip()}"
        rows.append(
            _row(
                f"Page {item.get('page_no', 1)}",
                f"{item.get('sr', '')}  {item.get('param', '')}".strip(),
                spec,
                tol,
                item.get("inst") or "",
                zone=item.get("zone") or "",
            )
        )
    return rows


def _tata_dim(
    sheet: str, index: int, param: str, spec: str, zone: str, tol: str, tool: str, inst_id: str
) -> dict:
    row = _row(sheet, f"{index}  {param}", spec, tol, tool, zone=zone)
    row["inst_id"] = inst_id
    return row


def _tata_rows() -> list[dict]:
    page1 = [
        (1, "Pitch", "250.0", "A1", "±0.2", "VERNIER", "IE-DVC-02"),
        (2, "Ref", "30.0", "A1", "±0.5", "VERNIER", "IE-DVC-02"),
        (3, "Ref", "30.0", "A1", "±0.5", "VERNIER", "IE-DVC-02"),
        (4, "Pitch", "110", "A1", "±0.2", "VERNIER", "IE-DVC-02"),
        (5, "Pitch", "110", "A2", "±0.2", "VERNIER", "IE-DVC-02"),
        (6, "Dia", "Ø21.0 Thru(X6)", "A3", "±0.5", "VERNIER", "IE-DVC-02"),
        (7, "Dia", "Ø88H7", "A3", "+0.035 / 0", "Bore gauge", "IE-BG-06"),
        (8, "Tap", "M10(X6)", "A3", "6H", "TPG", "IE-TPG-01"),
        (9, "PCD", "120.0", "A3", "±0.8", "VERNIER", "IE-DVC-02"),
        (10, "Ref", "148.0", "A4", "±0.1", "VERNIER", "IE-DVC-02"),
        (11, "Ref", "15.0", "C1", "±0.5", "VERNIER", "IE-DVC-02"),
        (12, "Length", "228.0", "C1", "±1.2", "VERNIER", "IE-DVC-02"),
    ]
    page2 = [
        (13, "Ref", "64.0", "C1", "±0.8", "VERNIER", "IE-DVC-02"),
        (14, "Length", "100.0", "C2", "±0.8", "VERNIER", "IE-DVC-02"),
        (15, "Thick", "26.0", "C2", "±0.5", "VERNIER", "IE-DVC-02"),
        (16, "Thick", "22", "C2", "±0.5", "VERNIER", "IE-DVC-02"),
        (17, "Dia", "Ø88H7", "C3", "+0.035 / 0", "Bore gauge", "IE-BG-06"),
        (18, "Concentricity", "◎ 0.05 A", "C4", "0.05 Max", "HG", "IE-HG-02"),
    ]
    rows = []
    for index, param, spec, zone, tol, tool, inst_id in page1:
        rows.append(_tata_dim("Sheet 1", index, param, spec, zone, tol, tool, inst_id))
    for index, param, spec, zone, tol, tool, inst_id in page2:
        rows.append(_tata_dim("Sheet 2", index, param, spec, zone, tol, tool, inst_id))
    return rows


def _tmx_rows() -> list[dict]:
    path = _STORE / "tmx150_rows.json"
    if not path.is_file():
        return []
    items = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    section = ""
    for item in items:
        if item.get("section"):
            section = str(item["section"])
            continue
        sl = item.get("sl")
        param = item.get("parameter") or "Reference"
        rows.append(
            _row(
                section or f"Page {item.get('page_no', 1)}",
                f"{sl}  {param}",
                str(item.get("dim") or ""),
                str(item.get("tol") or ""),
                str(item.get("instrument") or "Tape"),
            )
        )
    return rows


MECHANICAL_FORMATS: dict[str, dict] = {
    "ie_master": {
        "name": "IE Master Sheet inspection report",
        "family": "mechanical",
        "title": "INSPECTION REPORT - Mechanical",
        "company": "Location: ECity/Vemagal",
        "part_number": "109300003660",
        "part_name": "UNPLATED/",
        "customer": "",
        "form_no": "HQA-TMP12",
        "form_rev": "v3.1",
        "obs_groups": [("M1", 1), ("M2", 1)],
        "rows": _ie_master_rows(),
    },
    "ie_mechanical": {
        "name": "INGENIOUS ENGINEERING PVT LTD",
        "family": "mechanical",
        "format": "ie",
        "title": "INSPECTION REPORT - Mechanical",
        "title_continuation": "INSPECTION REPORT - Additional Sheet",
        "company": "INGENIOUS ENGINEERING PVT LTD",
        "part_number": "",
        "part_name": "",
        "customer": "",
        "form_no": "HQA-TMP12",
        "form_rev": "v3.1",
        "obs_groups": [("Actual", 1)],
        "rows": [],
    },
    "annexure_ir": {
        "name": "Annexure to Inspection Report",
        "family": "annexure",
        "format": "annexure",
        "title": "Annexure to Inspection Report",
        "company": "INGENIOUS ENGINEERING PVT LTD",
        "part_number": "",
        "part_name": "",
        "customer": "",
        "form_no": "",
        "form_rev": "",
        "obs_groups": [("Part Serial No.", 1), ("IR No.", 1)],
        "rows": [],
    },
    "ie_ctq": {
        "name": "Ingenious engineering Pvt Ltd - CTQ Inspection report",
        "family": "ctq",
        "format": "ctq",
        "title": "CTQ Inspection report",
        "company": "Ingenious engineering Pvt Ltd",
        "part_number": "",
        "part_name": "",
        "customer": "",
        "form_no": "IEPL/F/CTQ/03",
        "form_rev": "",
        "obs_groups": [("Job 1 Observed", 1), ("Job 2 Observed", 1)],
        "rows": [],
    },
    "tata_mechanical": {
        "name": "TATA Advance System",
        "family": "mechanical",
        "format": "tata",
        "title": "INSPECTION REPORT - Mechanical",
        "title_continuation": "INSPECTION REPORT - Additional Sheet",
        "company": "TATA ADVANCED SYSTEMS",
        "part_number": "109300009275",
        "part_name": "LOCKING CYL MTG BRACKET WELDED ASSEMBLY",
        "customer": "",
        "form_no": "HQA-TMP12",
        "form_rev": "v3.0",
        "obs_groups": [("Actual", 6)],
        "rows": _tata_rows(),
    },
    "pooja_mechanical": {
        "name": "POOJA ENGINEERING WORKS",
        "family": "mechanical",
        "format": "pooja",
        "title": "INSPECTION REPORT",
        "company": "POOJA ENGINEERING WORKS",
        "part_number": "200100014886",
        "part_name": "LEVER",
        "customer": "",
        "form_no": "PEW/MIR",
        "form_rev": "",
        "obs_groups": [("1", 1), ("2", 1), ("3", 1), ("4", 1), ("5", 1)],
        "rows": [],
    },
    "tmx150": {
        "name": "TMX150 COMMON CAB Chassis TMX150 Engine",
        "family": "tmx",
        "title": "Inspection report",
        "company": "TLD Maini GSE Pvt. Ltd.",
        "part_number": "1142614 L1",
        "part_name": "Chassis TMX150 Engine",
        "customer": "",
        "obs_groups": [("Tack welding", 1), ("Full welding", 1)],
        "rows": _tmx_rows(),
    },
    "tld_mini_gse2": {
        "name": "TLD Mini GSE -2",
        "family": "tld_mini",
        "format": "tld_mini",
        "title": "TLD Mini GSE -2",
        "company": "TLD (India) Pvt Ltd",
        "part_number": "",
        "part_name": "",
        "customer": "TLD (India) Pvt Ltd",
        "form_no": "",
        "form_rev": "",
        "obs_groups": [("Actual Observation (LHS)", 1), ("Actual Observation (RHS)", 1)],
        "rows": [],
    },
}