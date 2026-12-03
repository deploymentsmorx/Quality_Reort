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


def _tata_rows() -> list[dict]:
    page1 = [
        ("Pitch", "250.0", "±0.2", "VERNIER", "P1"),
        ("Ref", "30.0", "±0.5", "VERNIER", "P1"),
        ("Ref", "30.0", "±0.5", "VERNIER", "P1"),
        ("Pitch", "110", "±0.2", "VERNIER", "P1"),
        ("Pitch", "110", "±0.2", "VERNIER", "P1"),
        ("Dia", "Ø21.0 Thru(X6)", "±0.5", "VERNIER", "P1"),
        ("Dia", "Ø88H7", "+0.035 / 0", "Bore gauge", "P1"),
        ("Tap", "M10(X6)", "6H", "—", "P1"),
        ("PCD", "120.0", "±0.8", "VERNIER", "P1"),
        ("Ref", "148.0", "±0.1", "VERNIER", "P1"),
        ("Ref", "15.0", "±0.5", "VERNIER", "P1"),
        ("Length", "228.0", "±1.2", "VERNIER", "P1"),
    ]
    page2 = [
        ("Ref", "64.0", "±0.8", "VERNIER", "C1"),
        ("Length", "100.0", "±0.8", "VERNIER", "C2"),
        ("Thick", "26.0", "±0.5", "VERNIER", "C2"),
        ("Thick", "22", "±0.5", "VERNIER", "C2"),
        ("Dia", "ø88 H7", "+0.035 / 0", "Bore gauge", "C3"),
        ("Concentricity", "⌀ 0.05A", "0.05 Max", "HG", "C4"),
    ]
    rows = []
    for index, (param, spec, tol, tool, zone) in enumerate(page1, start=1):
        rows.append(_row("Sheet 1", f"{index}  {param}", spec, tol, tool, zone=zone))
    for index, (param, spec, tol, tool, zone) in enumerate(page2, start=13):
        rows.append(_row("Sheet 2", f"{index}  {param}", spec, tol, tool, zone=zone))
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
    "tata_mechanical": {
        "name": "TATA ADVANCED SYSTEMS mechanical report",
        "family": "mechanical",
        "title": "INSPECTION REPORT - Mechanical",
        "company": "TATA ADVANCED SYSTEMS",
        "part_number": "109300009275",
        "part_name": "LOCKING CYL MTG BRACKET WELDED ASSEMBLY",
        "customer": "",
        "form_no": "HQA-TMP12",
        "form_rev": "v3.0",
        "obs_groups": [("Actual", 1)],
        "rows": _tata_rows(),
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
}