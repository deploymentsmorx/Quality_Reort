"""Template rows and metadata derived from the shipped HTML report templates."""

from __future__ import annotations

import json
from pathlib import Path

_STORE = Path(__file__).resolve().parent
_JSON = _STORE / "html_formats.json"
_TEMPLATES = _STORE.parent / "frontend" / "report-templates"

def _row(
    section: str,
    parameter: str,
    specification: str = "",
    tolerance: str = "",
    tool: str = "",
    zone: str = "",
) -> dict:
    return {
        "section": section,
        "parameter": parameter,
        "specification": specification,
        "tolerance": tolerance,
        "tool": tool,
        "zone": zone,
    }


METSO_VIS: list[tuple[str, str]] = [
    ("A", "Surface Finish (Grinding Marks, Material handling Defects etc.)"),
    ("B", "Welding Quality (Should be free from Porosity, blow holes, Undercuts, Weld Spatters, slag & Other welding defects)"),
    ("C", "Weld Dimensions (Uniformity, Throat/Leg Length)"),
    ("D", "Surface Preparation (Verify in process if item offered at primer/painted condition)"),
    ("E", "(Primer) DFT"),
    ("F", "Colour Appearance, Finishing (Strip Coating), Uniformity of DFT (Paint/Primer flow etc."),
    ("G", "Anti Rust on Machined Surface"),
    ("H", "Fitup of all child parts check"),
    ("I", "Hard Punching"),
]


def _pack() -> dict:
    if not _JSON.is_file():
        return {}
    return json.loads(_JSON.read_text(encoding="utf-8"))


def _metso_obs_groups(part: str, n: int) -> list[tuple[str, int]]:
    """Same column count as sagar_report Metso masters (five observation columns)."""
    _ = part, n  # n in sample JSON is lot/serial count, not table width
    return [("Observation", 5)]


def _metso_rows(record: dict) -> list[dict]:
    rows: list[dict] = []
    for letter, text in METSO_VIS:
        short = text.split("(")[0].strip()
        rows.append(_row("1. Visual appearance", f"{letter}  {short}", text, "", ""))
    if record.get("spec"):
        for index, item in enumerate(record["spec"], start=1):
            rows.append(
                _row(
                    "2. Item Dimensions",
                    f"{index}  {item[0]}",
                    str(item[1]),
                    str(item[2]),
                    str(item[3]),
                )
            )
    elif str(record.get("part")) == "935738":
        for index, item in enumerate(record.get("rows") or [], start=1):
            tol = item[1] if str(item[1]).startswith("±") else f"±{item[1]}"
            rows.append(_row("2. Item Dimensions", f"{index}  Dimension", str(item[0]), tol, str(item[2])))
    else:
        for index, item in enumerate(record.get("rows") or [], start=1):
            rows.append(
                _row(
                    "2. Item Dimensions",
                    f"{index}  {item[0]}",
                    str(item[1]),
                    str(item[2]),
                    str(item[3]),
                )
            )
    for index in range(1, 4):
        rows.append(_row("3. Raw Material", str(index), "Status after self verification of TC's as per STD / N Doc", "", ""))
    return rows


def _tmx_rows(pages: list[list[dict]]) -> list[dict]:
    rows: list[dict] = []
    for page_no, page in enumerate(pages, start=1):
        section = ""
        for item in page:
            if item.get("sec") is not None:
                section = str(item.get("sec") or "").strip() or section
                if section:
                    rows.append(_row(section or f"Page {page_no}", f"SEC  {section}", section, "", ""))
                continue
            sl = item.get("sl", "")
            param = item.get("p") or "Reference"
            rows.append(
                _row(
                    section or f"Page {page_no}",
                    f"{sl}  {param}",
                    str(item.get("d") or ""),
                    str(item.get("t") or ""),
                    str(item.get("i") or ""),
                )
            )
    return rows


def _tata_rows(sheets: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for sheet_no, sheet in enumerate(sheets, start=1):
        label = "Sheet 1" if sheet_no == 1 else f"Sheet {sheet_no}"
        for item in sheet.get("rows") or []:
            row = _row(
                label,
                f"{item.get('sl', '')}  {item.get('p', '')}".strip(),
                str(item.get("s") or item.get("d") or ""),
                str(item.get("t") or ""),
                str(item.get("i") or ""),
                zone=str(item.get("z") or ""),
            )
            row["inst_id"] = str(item.get("id") or "")
            rows.append(row)
    return rows


def _pooja_rows(sheets: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for sheet_no, sheet in enumerate(sheets, start=1):
        label = "Sheet 1" if sheet_no == 1 else f"Sheet {sheet_no}"
        for item in sheet.get("rows") or []:
            row = _row(
                label,
                f"{item.get('sl', '')}  {item.get('p', '')}".strip(),
                str(item.get("s") or ""),
                str(item.get("t") or "").replace("---", ""),
                str(item.get("i") or ""),
                zone=str(item.get("z") or ""),
            )
            row["inst_id"] = str(item.get("id") or "")
            rows.append(row)
    return rows


def _annexure_rows(items: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for item in items or []:
        row = _row(
            "Annexure",
            str(item.get("sl") or ""),
            str(item.get("part") or ""),
            "",
            str(item.get("desc") or ""),
            zone="",
        )
        row["inst_id"] = str(item.get("bom") or "")
        rows.append(row)
    return rows


def _ctq_rows(pages: list[list[dict]]) -> list[dict]:
    rows: list[dict] = []
    for page_no, page in enumerate(pages or [], start=1):
        for item in page:
            row = _row(
                f"Page {page_no}",
                f"{item.get('sl', '')}  {item.get('p', '')}".strip(),
                str(item.get("s") or ""),
                str(item.get("t") or ""),
                str(item.get("i") or ""),
            )
            rows.append(row)
    return rows


def _tld_mini_rows(items: list[dict]) -> list[dict]:
    rows: list[dict] = []
    section = "Checks"
    for item in items or []:
        if item.get("sec") is not None:
            section = str(item.get("sec") or "Checks")
            continue
        # zone/tolerance reused as Min/Max free-text for this format
        row = _row(
            section,
            f"{item.get('sl', '')}  {item.get('p', '')}".strip(),
            "",
            str(item.get("max") or ""),
            str(item.get("i") or ""),
            zone=str(item.get("min") or ""),
        )
        rows.append(row)
    return rows


def html_format_specs() -> dict[str, dict]:
    pack = _pack()
    if not pack:
        return {}

    specs: dict[str, dict] = {}

    r520 = pack["inc520"]["record"]
    specs["inc520"] = {
        "name": "Metso India — 520-004-110 Spreader Plates Screen Box",
        "family": "incoming",
        "title": "INCOMING INSPECTION REPORT",
        "company": "Metso India Pvt. Ltd., Alwar",
        "part_number": r520["part"],
        "part_name": r520["name"],
        "customer": "Metso India Pvt Ltd",
        "obs_groups": _metso_obs_groups(r520["part"], int(r520["n"])),
        "html_template": "Metso_Inspection_R1.html",
        "html_kind": "metso",
        "html_index": 0,
        "rows": _metso_rows(r520),
    }

    r710 = pack["inc710639"]["record"]
    specs["inc710639"] = {
        "name": "Metso India — 71063917032 Bowl Adapter Ring",
        "family": "incoming",
        "title": "INCOMING INSPECTION REPORT",
        "company": "Metso India Pvt. Ltd., Alwar",
        "part_number": r710["part"],
        "part_name": r710["name"],
        "customer": "Metso India Pvt Ltd",
        "obs_groups": _metso_obs_groups(r710["part"], int(r710["n"])),
        "html_template": "Metso_Inspection_R3.html",
        "html_kind": "metso",
        "html_index": 1,
        "rows": _metso_rows(r710),
    }

    r935 = pack["inc935738"]["record"]
    specs["inc935738"] = {
        "name": "Metso India — 935738 Support Deck",
        "family": "incoming",
        "title": "INCOMING INSPECTION REPORT",
        "company": "Metso India Pvt. Ltd. Alwar",
        "part_number": r935["part"],
        "part_name": r935["name"],
        "customer": "Metco India Pvt Ltd",
        "obs_groups": _metso_obs_groups(r935["part"], int(r935["n"])),
        "note": "General tolerances taken from N11477752 & Assembly Requirement",
        "html_template": "Metso_Inspection_R2.html",
        "html_kind": "metso",
        "html_index": 2,
        "rows": _metso_rows(r935),
    }

    header = pack["tmx150"]["header"]
    specs["tmx150"] = {
        "name": "TLD Maini GSE — TMX150 Chassis (1142614 L1)",
        "family": "tmx",
        "title": "Inspection report",
        "company": "TLD Maini GSE Pvt. Ltd.",
        "part_number": header["drg"],
        "part_name": header["title"],
        "customer": "",
        "obs_groups": [("Tack welding", 1), ("Full welding", 1)],
        "html_template": "TLD_Maini_GSE_Inspection_R2.html",
        "html_kind": "tmx",
        "rows": _tmx_rows(pack["tmx150"]["pages"]),
    }

    header = pack["tata_mechanical"]["header"]
    specs["tata_mechanical"] = {
        "name": "TATA Advance System",
        "family": "mechanical",
        "format": "tata",
        "title": "INSPECTION REPORT - Mechanical",
        "title_continuation": "INSPECTION REPORT - Additional Sheet",
        "company": "TATA ADVANCED SYSTEMS",
        "part_number": header["drg"],
        "part_name": header["desc"],
        "customer": "",
        "form_no": "HQA-TMP12",
        "form_rev": "v3.0",
        "obs_groups": [("Actual", 6)],
        "html_template": "Tata_Advanced_Systems_Inspection_R1.html",
        "html_kind": "tata",
        "rows": _tata_rows(pack["tata_mechanical"]["sheets"]),
    }

    if "pooja_mechanical" in pack:
        header = pack["pooja_mechanical"]["header"]
        specs["pooja_mechanical"] = {
            "name": "POOJA ENGINEERING WORKS",
            "family": "mechanical",
            "format": "pooja",
            "title": "INSPECTION REPORT",
            "company": "POOJA ENGINEERING WORKS",
            "part_number": header.get("drg") or "200100014886",
            "part_name": header.get("desc") or "LEVER",
            "customer": "",
            "form_no": "PEW/MIR",
            "form_rev": "",
            "obs_groups": [("1", 1), ("2", 1), ("3", 1), ("4", 1), ("5", 1)],
            "html_template": "Pooja_Engineering_Works_Inspection_R1.html",
            "html_kind": "pooja",
            "rows": _pooja_rows(pack["pooja_mechanical"]["sheets"]),
        }

    if "ie_mechanical" in pack:
        header = pack["ie_mechanical"]["header"]
        specs["ie_mechanical"] = {
            "name": "INGENIOUS ENGINEERING PVT LTD",
            "family": "mechanical",
            "format": "ie",
            "title": "INSPECTION REPORT - Mechanical",
            "title_continuation": "INSPECTION REPORT - Additional Sheet",
            "company": "INGENIOUS ENGINEERING PVT LTD",
            "part_number": header.get("drg") or "",
            "part_name": header.get("desc") or "",
            "customer": "",
            "form_no": "HQA-TMP12",
            "form_rev": "v3.1",
            "obs_groups": [("Actual", 1)],
            "html_template": "Ingenious_Engineering_Inspection_Mechanical.html",
            "html_kind": "ie",
            "rows": _tata_rows(pack["ie_mechanical"]["sheets"]),
        }

    if "annexure_ir" in pack:
        header = pack["annexure_ir"]["header"]
        specs["annexure_ir"] = {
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
            "html_template": "Annexure_to_Inspection_Report.html",
            "html_kind": "annexure",
            "rows": _annexure_rows(pack["annexure_ir"].get("rows") or []),
        }

    if "ie_ctq" in pack:
        header = pack["ie_ctq"]["header"]
        specs["ie_ctq"] = {
            "name": "Ingenious engineering Pvt Ltd - CTQ Inspection report",
            "family": "ctq",
            "format": "ctq",
            "title": "CTQ Inspection report",
            "company": header.get("company") or "Ingenious engineering Pvt Ltd",
            "part_number": header.get("drg") or "",
            "part_name": header.get("part") or "",
            "customer": header.get("customer") or "",
            "form_no": header.get("doc") or "IEPL/F/CTQ/03",
            "form_rev": "",
            "obs_groups": [("Job 1 Observed", 1), ("Job 2 Observed", 1)],
            "html_template": "Ingenious_CTQ_Inspection_Report.html",
            "html_kind": "ctq",
            "rows": _ctq_rows(pack["ie_ctq"].get("pages") or []),
        }

    if "tld_mini_gse2" in pack:
        header = pack["tld_mini_gse2"]["header"]
        specs["tld_mini_gse2"] = {
            "name": "TLD Mini GSE -2",
            "family": "tld_mini",
            "format": "tld_mini",
            "title": "TLD Mini GSE -2",
            "company": header.get("client") or "TLD (India) Pvt Ltd",
            "part_number": header.get("pn") or "",
            "part_name": header.get("model") or "",
            "customer": header.get("client") or "TLD (India) Pvt Ltd",
            "form_no": "",
            "form_rev": "",
            "obs_groups": [("Actual Observation (LHS)", 1), ("Actual Observation (RHS)", 1)],
            "html_template": "TLD_Mini_GSE_2_Inspection.html",
            "html_kind": "tld_mini",
            "rows": _tld_mini_rows(pack["tld_mini_gse2"].get("rows") or []),
        }

    return specs


def apply_html_formats(formats: dict[str, dict]) -> None:
    """Replace row templates for HTML-backed formats."""
    overlay = html_format_specs()
    for key, spec in overlay.items():
        base = dict(formats.get(key) or {})
        base.update({k: v for k, v in spec.items() if k != "rows"})
        base["rows"] = spec["rows"]
        formats[key] = base


def template_path(name: str) -> Path:
    return _TEMPLATES / name