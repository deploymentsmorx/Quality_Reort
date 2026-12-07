"""Metco India incoming inspection sheets. Printed lines are the format; pen readings are filled later."""

from __future__ import annotations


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


def _dims(start: int, specs: list[tuple[str, str, str]]) -> list[dict]:
    rows = []
    for offset, (spec, tol, tool) in enumerate(specs):
        rows.append(_row("Item Dimensions", f"{start + offset}  Dimension", spec, tol, tool))
    return rows


FORMATS: dict[str, dict] = {
    "inc935738": {
        "name": "935738 SUPPORT DECK",
        "family": "incoming",
        "title": "INCOMING INSPECTION REPORT",
        "company": "Metco India Pvt. Ltd. Alwar",
        "part_number": "935738",
        "part_name": "SUPPORT DECK",
        "customer": "Metco India Pvt Ltd",
        "obs_groups": [("Observation", 5)],
        "note": "General tolerances taken from N11477752 & Assembly Requirement",
        "rows": [
            _row("1. Visual appearance", "A  Surface Finish", "Grinding Marks, Material handling Defects etc."),
            _row("1. Visual appearance", "B  Welding Quality", "Free from Porosity, blow holes, Undercuts, Weld Spatters, slag and other welding defects"),
            _row("1. Visual appearance", "C  Weld Dimensions", "Uniformity, Throat/Leg Length"),
            _row("1. Visual appearance", "D  Surface Preparation", "Verify in process if item offered at primer/painted condition"),
            _row("1. Visual appearance", "E  (Primer) DFT", ""),
            _row("1. Visual appearance", "F  Colour Appearance Finishing", "Strip Coating, Uniformity of DFT, Paint/Primer flow etc."),
            _row("1. Visual appearance", "G  Anti Rust on Machined Surface", ""),
            _row("1. Visual appearance", "H  Fitup of all child parts check", ""),
            *_dims(1, [
                ("751", "±3", "MT"), ("268", "±2", "MT"), ("303", "±2", "MT"), ("274", "±1", "VC"),
                ("258", "±1", "VC"), ("40", "±2", "MT"), ("42", "±2", "MT"), ("42", "±2", "MT"),
                ("42", "±2", "MT"), ("40", "±2", "MT"), ("38", "±1", "VC"), ("719", "±3", "MT"),
                ("882", "±0.50", "VC"), ("156", "±2", "MT"), ("144", "±2", "MT"), ("151", "±1", "VC"),
                ("151", "±1", "VC"), ("151", "±1", "VC"), ("69", "±1", "MT"), ("2", "±1", "VC"),
                ("13", "±1", "VC"),
            ]),
            *_dims(22, [
                ("306", "±2", "MT"), ("264", "±2", "MT"), ("80", "±2", "VC"), ("52", "±2", "VC"),
                ("4", "±1", "VC"), ("32", "±1", "MT"), ("78", "±2", "MT"), ("161", "±2", "MT"),
                ("929", "±2", "MT"), ("12", "±1", "VC"), ("253", "±2", "MT"), ("109", "±2", "MT"),
                ("89", "±2", "MT"), ("66", "±2", "MT"), ("131", "±2", "MT"), ("265", "±2", "MT"),
                ("399", "±2", "MT"), ("428", "±2", "MT"), ("628", "±3", "MT"), ("1318", "±4", "MT"),
                ("1092", "±4", "MT"), ("129", "±2", "MT"), ("76", "±2", "MT"), ("2", "±1", "MT"),
                ("10", "±1", "VC"), ("99", "±2", "MT"), ("35", "±2", "MT"), ("6", "±1", "VC"),
                ("6", "±1", "VC"),
            ]),
            _row("3. Raw Material", "1", "Status after self verification of TC's as per STD./ N Doc"),
            _row("3. Raw Material", "2", "Status after self verification of TC's as per STD./ N Doc"),
            _row("3. Raw Material", "3", "Status after self verification of TC's as per STD./ N Doc"),
        ],
    },
    "inc520": {
        "name": "520-004-110 SPREADER PLATES SCREEN BOX",
        "family": "incoming",
        "title": "INCOMING INSPECTION REPORT",
        "company": "Metco India Pvt. Ltd., Alwar",
        "part_number": "520-004-110",
        "part_name": "SPREADER PLATES SCREEN BOX",
        "customer": "Metco india pvt ltd",
        "obs_groups": [("Observation", 5)],
        "note": "General tolerances taken from N11477752 & Assembly Requirement (VC Vernier Calliper, BP Bevel protector, TG Thread gauge, MT Measuring Tape, WG Weld gauge, RG Radius Gauge)",
        "form_no": "IMP-STR-FRM-04",
        "form_rev": "REV/02",
        "form_date": "19 NOV 2019",
        "rows": [
            _row("1. Visual appearance", "A  Surface Finish", "Grinding Marks, Material handling Defects etc."),
            _row("1. Visual appearance", "B  Welding Quality", "Free from Porosity, blow holes, Undercuts, Weld Spatters, slag and other welding defects"),
            _row("1. Visual appearance", "C  Weld Dimensions", "Uniformity, Throat/Leg Length"),
            _row("1. Visual appearance", "D  Surface Preparation", "Verify in process if item offered at primer/painted condition"),
            _row("1. Visual appearance", "E  (Primer) DFT", ""),
            _row("1. Visual appearance", "F  Colour Appearance Finishing", "Strip Coating, Uniformity of DFT, Paint/Primer flow etc."),
            _row("1. Visual appearance", "G  Anti Rust on Machined Surface", ""),
            _row("1. Visual appearance", "H  Fitup of all child parts check", ""),
            _row("1. Visual appearance", "I  Hard Punching", ""),
            _row("2. Item Dimensions", "1  DISTANCE", "508", "±1", "MT"),
            _row("2. Item Dimensions", "2  CSK HOLE", "5 X 45°", "±1°", "DP"),
            _row("2. Item Dimensions", "3  DISTANCE", "131", "±2", "MT"),
            _row("2. Item Dimensions", "4  DISTANCE", "5", "±0.20", "VC"),
            _row("2. Item Dimensions", "5  THICKNESS", "8", "(+12.5%, -5%)", "VC"),
            _row("2. Item Dimensions", "6  ANGLE", "45°", "±1°", "DP"),
            _row("3. Raw Material", "1", "Status after self verification of TC's as per STD./ N Doc"),
            _row("3. Raw Material", "2", "Status after self verification of TC's as per STD./ N Doc"),
            _row("3. Raw Material", "3", "Status after self verification of TC's as per STD./ N Doc"),
        ],
    },
    "inc710639": {
        "name": "71063917032 BOWL ADAPTER RING",
        "family": "incoming",
        "title": "INCOMING INSPECTION REPORT",
        "company": "Metco India Pvt. Ltd., Alwar",
        "part_number": "71063917032",
        "part_name": "BOWL ADAPTER RING",
        "customer": "IE IZQ INDIA PVT LTD",
        "obs_groups": [("Observation", 5)],
        "form_no": "IMP-STR-FRM-04",
        "form_rev": "REV/02",
        "form_date": "19 NOV. 2019",
        "rows": [
            _row("1. Visual appearance", "A  Surface Finish", "Grinding Marks, Material handling Defects etc."),
            _row("1. Visual appearance", "B  Welding Quality", "Free from Porosity, blow holes, Undercuts, Weld Spatters, slag and other welding defects"),
            _row("1. Visual appearance", "C  Weld Dimensions", "Uniformity, Throat/Leg Length"),
            _row("1. Visual appearance", "D  Surface Preparation", "Verify in process if item offered at primer/painted condition"),
            _row("1. Visual appearance", "E  (Primer) DFT", ""),
            _row("1. Visual appearance", "F  Colour Appearance Finishing", "Strip Coating, Uniformity of DFT, Paint/Primer flow etc."),
            _row("1. Visual appearance", "G  Anti Rust on Machined Surface", ""),
            _row("1. Visual appearance", "H  Fitup of all child parts check", ""),
            _row("1. Visual appearance", "I  Hard Punching", ""),
            _row("1. Visual appearance", "J  Colour / DFT checks", ""),
            _row("1. Visual appearance", "K  Workmanship", ""),
            _row("2. Item Dimensions", "1  Thickness", "40", "(+5%, -5%)", "VC"),
            _row("2. Item Dimensions", "2  Chamfer", "3 X 45°", "±1", "VC"),
            _row("2. Item Dimensions", "3  Diameter", "Ø820", "±1", "VC"),
            _row("2. Item Dimensions", "4  dimension", "40", "±2", "MT"),
            _row("2. Item Dimensions", "5  flatness", "—", "—", "straight beam"),
            _row("2. Item Dimensions", "6  outer diameter", "Ø930", "±1", "VC"),
            _row("2. Item Dimensions", "7  hole pcd", "Ø890", "±0.80", "VC"),
            _row("2. Item Dimensions", "8  dimension", "64-66", "—", "MT"),
            _row("2. Item Dimensions", "9  dimension", "40", "±2", "MT"),
            _row("2. Item Dimensions", "10  dimension", "25", "±1", "MT"),
            _row("2. Item Dimensions", "11  Angle", "2 x 180°", "±1", "HT"),
            _row("2. Item Dimensions", "12  Angle", "45°", "±1", "BG"),
            _row("2. Item Dimensions", "13  dimension", "120°", "±1", "HT"),
            _row("2. Item Dimensions", "14  Diameter", "Ø30", "±0.2", "VC"),
            _row("2. Item Dimensions", "15  Angle", "30°", "±1", "BG"),
            _row("2. Item Dimensions", "16  Angle", "45°", "±1", "BG"),
            _row("2. Item Dimensions", "17  hole pcd", "Ø890", "±0.80", "VC"),
            _row("3. Raw Material", "1", "Status after self verification of TC's as per STD./ N Doc"),
            _row("3. Raw Material", "2", "Status after self verification of TC's as per STD./ N Doc"),
            _row("3. Raw Material", "3", "Status after self verification of TC's as per STD./ N Doc"),
        ],
    },
}

from app.mechanical_formats import MECHANICAL_FORMATS

FORMATS.update(MECHANICAL_FORMATS)

from app.html_format_loader import apply_html_formats

apply_html_formats(FORMATS)

from app.format_menu import apply_format_display_names

apply_format_display_names(FORMATS)

INCOMING_FIELDS: list[tuple[str, str, str]] = [
    ("inc_rev", "Rev No.", ""),
    ("inc_po_no", "PO No.", ""),
    ("inc_grn_no", "GRN No.", ""),
    ("inc_supplier", "Supplier Name", ""),
    ("inc_customer", "Customer Name", ""),
    ("inc_date", "Date", ""),
    ("inc_serial", "Serial No.", ""),
    ("inc_sample", "Sample size", "100% checked by vendor"),
    ("inc_result", "Result (Accepted / Rejected / Accepted on deviation)", ""),
    ("inc_prepared_by", "Prepared By", ""),
    ("inc_approved_by", "Approved By", ""),
]


def format_ids() -> list[str]:
    return list(FORMATS)


def row_code(item: dict) -> str:
    """Match the printed Sl on the sheet."""
    token = str(item["parameter"]).strip().split()[0].strip(")")
    section = str(item["section"])
    if section.startswith("3"):
        return f"RM{token}"
    if section.startswith("4"):
        return f"N{token}"
    if section.startswith("5"):
        text = str(item["parameter"]).upper()
        if "TEMPORARY" in text:
            return "RTEMP"
        if "DEVIATION" in text:
            return "RDEV"
        if "REJECT" in text:
            return "RREJ"
        return "RACC"
    if section.startswith("6"):
        return "PREP" if token.upper().startswith("PREP") else "APPR"
    return token


def observation_keys(kind: str) -> list[str]:
    spec = FORMATS[kind]
    count = sum(amount for _, amount in spec.get("obs_groups") or [("Reading", 5)])
    return [f"m{index}" for index in range(1, count + 1)]


def observation_labels(kind: str) -> list[str]:
    spec = FORMATS[kind]
    groups = spec.get("obs_groups") or [("Reading", 5)]
    labels = []
    for name, amount in groups:
        for index in range(1, amount + 1):
            if amount == 1 and name != "Reading":
                labels.append(name)
            else:
                labels.append(f"{name} {index}" if name != "Reading" else str(index))
    return labels


def _sheet_page(section: str) -> int:
    text = (section or "").strip().lower()
    if text.startswith("sheet ") and len(text.split()) >= 2:
        tail = text.split()[1]
        if tail.isdigit():
            return int(tail)
    if text.startswith("page ") and len(text.split()) >= 2:
        tail = text.split()[1]
        if tail.isdigit():
            return int(tail)
    return 1


def template_rows(kind: str) -> list[dict]:
    spec = FORMATS[kind]
    rows = []
    for index, item in enumerate(spec["rows"]):
        rows.append(
            {
                "page_no": _sheet_page(item["section"]),
                "work_area": item["section"],
                "balloon_no": row_code(item),
                "characteristic": item["parameter"],
                "nominal": item["specification"],
                "tol_text": item["tolerance"],
                "tol_plus": _tol_number(item["tolerance"]),
                "tol_minus": _tol_number(item["tolerance"]),
                "unit": item.get("zone") or ("mm" if spec.get("family") != "mechanical" else ""),
                "instrument": item["tool"],
                "instrument_id": item.get("inst_id") or "",
                "m1": "",
                "m2": "",
                "m3": "",
                "m4": "",
                "m5": "",
                "m6": "",
                "m7": "",
                "m8": "",
                "m9": "",
                "m10": "",
                "m1_confident": True,
                "m2_confident": True,
                "m1_source": "manual",
                "m2_source": "manual",
                "sheet_result": "",
                "ocr_note": "",
                "sort_index": index,
            }
        )
    return rows


def _tol_number(text: str):
    raw = str(text or "").strip().replace("±", "").replace("+", "").replace("°", "")
    if not raw or raw in {"-", "—", "–"}:
        return None
    try:
        return abs(float(raw))
    except ValueError:
        return None
