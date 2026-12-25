"""Read a photographed inspection table with Claude vision."""

from __future__ import annotations

import base64
import io
import json
import os
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageOps

from app.checks import balloon_key, blank, norm_measure, parse_tol, split_nominal

ROOT = Path(__file__).resolve().parent.parent
SETTINGS_PATH = ROOT / "data" / "settings.json"
MAX_PAGES = 8
MAX_EDGE = 2200
_IST = ZoneInfo("Asia/Kolkata")


def load_settings() -> dict:
    if not SETTINGS_PATH.exists():
        return {}
    try:
        return json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def save_settings(data: dict) -> None:
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    current = load_settings()
    current.update(data)
    SETTINGS_PATH.write_text(json.dumps(current), encoding="utf-8")


def anthropic_config() -> tuple[str | None, str, str]:
    env_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    stored = load_settings()
    key = env_key or str(stored.get("anthropic_api_key") or "").strip() or None
    source = "env" if env_key else ("settings" if key else "")
    model = (
        os.environ.get("ANTHROPIC_MODEL", "").strip()
        or str(stored.get("anthropic_model") or "").strip()
        or "claude-sonnet-5-5"
    )
    return key, model, source


def load_images(payload: bytes, filename: str) -> list[Image.Image]:
    suffix = Path(filename or "").suffix.lower()
    if suffix == ".pdf" or payload[:4] == b"%PDF":
        import pymupdf

        try:
            document = pymupdf.open(stream=payload, filetype="pdf")
        except Exception as exc:
            raise ValueError("Could not read that PDF. Upload a clear PDF or photo of the filled sheet.") from exc
        images = []
        try:
            for index, page in enumerate(document):
                if index >= MAX_PAGES:
                    break
                pixmap = page.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False)
                image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
                images.append(_prepare(_upright_form_page(image)))
        finally:
            document.close()
        if not images:
            raise ValueError("That PDF has no pages.")
        return images
    image = Image.open(io.BytesIO(payload))
    image = ImageOps.exif_transpose(image)
    if getattr(image, "n_frames", 1) > 1:
        frames = []
        for index in range(min(image.n_frames, MAX_PAGES)):
            image.seek(index)
            frames.append(_prepare(_upright_form_page(image.convert("RGB"))))
        return frames
    return [_prepare(_upright_form_page(image.convert("RGB")))]


def _ink_spread(image: Image.Image) -> float:
    """Higher when the top band has structured ink (title / header), used to pick rotation."""
    gray = image.convert("L")
    top = gray.crop((0, 0, gray.width, max(8, int(gray.height * 0.18))))
    pixels = list(top.getdata())
    if not pixels:
        return 0.0
    mean = sum(pixels) / len(pixels)
    var = sum((p - mean) ** 2 for p in pixels) / len(pixels)
    dark = sum(1 for p in pixels if p < 140) / len(pixels)
    return var * (0.35 + dark)


def _upright_form_page(image: Image.Image) -> Image.Image:
    """Landscape inspection sheets are often scanned as portrait — rotate so text reads upright."""
    image = image.convert("RGB")
    width, height = image.size
    if width >= height * 0.95:
        return image
    cand_90 = image.transpose(Image.Transpose.ROTATE_90)
    cand_270 = image.transpose(Image.Transpose.ROTATE_270)
    return cand_90 if _ink_spread(cand_90) >= _ink_spread(cand_270) else cand_270


def _prepare(image: Image.Image) -> Image.Image:
    image = image.convert("RGB")
    long_edge = max(image.size)
    if long_edge > MAX_EDGE:
        scale = MAX_EDGE / long_edge
        image = image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
    return image


def _jpeg_b64(image: Image.Image) -> str:
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    return base64.standard_b64encode(buffer.getvalue()).decode("ascii")


def claude_read(image: Image.Image, job_rows: list[dict], purpose: str) -> dict:
    key, model, _source = anthropic_config()
    if not key:
        return {"rows": [], "meta": {}, "warning": "Anthropic API key is not set."}
    from anthropic import Anthropic

    prompt = _prompt(job_rows, purpose)
    client = Anthropic(api_key=key)
    content = [
        {
            "type": "image",
            "source": {"type": "base64", "media_type": "image/jpeg", "data": _jpeg_b64(image)},
        },
        {"type": "text", "text": prompt},
    ]
    message = _create(client, model, content)
    text = _message_text(message)
    parsed = _parse_json(text)
    rows = parsed.get("rows") if isinstance(parsed, dict) else None
    if not isinstance(rows, list):
        raise ValueError("Claude did not return a row list.")
    meta_keys = (
        "part_number",
        "part_name",
        "revision",
        "drawing_number",
        "customer",
        "report_date",
        "serial_number",
        "company_name",
        "material",
        "finish_treatment",
        "supplier_name",
        "authorized_signatory",
        "doc_number",
        "mass",
    )
    return {"rows": rows, "meta": {key: parsed.get(key) for key in meta_keys}, "warning": None}


def _create(client, model: str, content: list):
    kwargs = {"model": model, "max_tokens": 16000, "messages": [{"role": "user", "content": content}]}
    try:
        return client.messages.create(**kwargs, output_config={"effort": "medium"})
    except TypeError:
        return client.messages.create(**kwargs)
    except Exception as exc:
        message = str(exc).lower()
        if "output_config" in message or "effort" in message:
            return client.messages.create(**kwargs)
        raise


def _message_text(message) -> str:
    parts = []
    for block in getattr(message, "content", []) or []:
        if getattr(block, "type", None) == "text":
            parts.append(block.text)
    return "\n".join(parts)


def _parse_json(text: str) -> dict:
    fenced = re.search(r"```(?:json)?\s*(.*)```", text, re.S)
    if fenced:
        text = fenced.group(1)
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("No JSON object in the model response.")
    return json.loads(text[start : end + 1])


def _prompt(job_rows: list[dict], purpose: str) -> str:
    known = [
        {
            "balloon_no": row.get("balloon_no"),
            "page": row.get("page_no"),
            "characteristic": row.get("characteristic"),
            "nominal": row.get("nominal"),
        }
        for row in job_rows
    ]
    return f"""You read one page of a CTQ inspection report. Computer-printed text is the standard. Blue or black pen is what must be copied.

Printed columns: Sl no, Parameter Description, Design Spec Dim, Design Spec Tol, Instrument Used.
Pen columns: Actual Dimension (T/W), Actual Dimension (F/W), and Result.
Put T/W in m1, F/W in m2, and the Result column in result. Copy each pen cell exactly as written, such as OK or -.

Purpose: {purpose}
- report: read the printed standard and the pen measurements
- filled: read only the pen measurements and match them to Sl no
- plan: read the printed standard and leave m1 and m2 null

Known rows already on the job. Match these Sl numbers when the print agrees:
{json.dumps(known, ensure_ascii=False)}

Return only JSON:
{{
  "part_number": null,
  "part_name": null,
  "revision": null,
  "drawing_number": null,
  "customer": null,
  "report_date": null,
  "serial_number": null,
  "company_name": null,
  "material": null,
  "finish_treatment": null,
  "supplier_name": null,
  "authorized_signatory": null,
  "doc_number": null,
  "mass": null,
  "rows": [
    {{
      "balloon_no": "52",
      "characteristic": "Dimension",
      "nominal": "189",
      "tol_plus": 2,
      "tol_minus": 2,
      "instrument": "MT",
      "m1": "190",
      "m2": "189",
      "result": "OK",
      "m1_confident": true,
      "m2_confident": true
    }}
  ]
}}

Header, copied from the top of the sheet:
- company_name is the company in the top band.
- doc_number is the Doc No, such as F-8.6-02/R0.
- customer, report_date, and drawing_number are the printed or pen values in that header.
- serial_number is the header Sl no written by pen, such as DE-33. It is not a row number in the table.
- part_name is the Part name, such as TMX 150 T3 Chassis.

Rules:
- Copy the pen exactly as written. Do not change it. OK stays OK, not ok. A written number stays that number. Do not correct it toward Dim.
- Copy a hyphen exactly as "-". Do not turn "-" into null or blank. This applies to T/W, F/W, Tol, and Result.
- Tol "±2" means tol_plus 2 and tol_minus 2. Tol "-" means both tolerances null, and the cell still displays "-".
- Degrees such as 30° stay numeric 30, with the degree sign removed.
- Fill every pen cell that can be read, including OK and a hyphen. Leave a cell blank only when the pen cannot be read at all.
"""


def _incoming_measurable(row: dict) -> bool:
    text = str(row.get("characteristic") or "")
    return not text.startswith("SEC ")


def _param_label(text: str) -> str:
    raw = str(text or "").strip()
    if not raw:
        return ""
    # Template rows often store "1  Pitch" — strip leading Sl for key match.
    parts = raw.split(None, 1)
    if parts and parts[0].rstrip(".").isdigit() and len(parts) > 1:
        return parts[1].strip().upper()
    return raw.upper()


def _row_match_codes(row: dict) -> list[str]:
    """Match uploaded values to template keys: Sr first, then Parameter+Spec(+Zone)."""
    codes: list[str] = []
    balloon = str(row.get("balloon_no") or "").strip().upper()
    if balloon and balloon != "SEC":
        codes.append(balloon)
        if balloon.isdigit():
            codes.append(str(int(balloon)))
    text = str(row.get("characteristic") or "").strip()
    if text:
        head = text.split()[0].upper().rstrip(".")
        if head != "SEC":
            codes.append(head)
            if head.isdigit():
                codes.append(str(int(head)))
    param = _param_label(text)
    spec = str(row.get("nominal") or "").strip().upper()
    zone = str(row.get("unit") or "").strip().upper()
    if param and spec:
        codes.append(f"{param}|{spec}")
        if zone:
            codes.append(f"{param}|{spec}|{zone}")
    seen: set[str] = set()
    merged: list[str] = []
    for code in codes:
        if code and code not in seen:
            seen.add(code)
            merged.append(code)
    return merged


def _observation_hint(family: str, kind: str) -> str:
    if family == "tmx":
        return "Tack welding then Full welding, then Result if visible"
    if kind == "inc520":
        return "Vendor columns left to right, then Metco columns left to right"
    if kind == "inc710639":
        return "all vendor sample columns left to right (one row per printed dimension)"
    return "the printed pen observation columns left to right"


def _incoming_page_cap(kind: str, family: str) -> int:
    if family == "tmx":
        return 12
    if kind == "tata_mechanical":
        return 8
    if kind == "pooja_mechanical":
        return 6
    if kind == "ie_mechanical":
        return 6


    if kind == "annexure_ir":
        return 1
    if kind == "ie_ctq":
        return 3
    if kind == "tld_mini_gse2":
        return 4
    if kind == "inc935738":
        return 8
    if kind == "inc710639":
        return 4
    if kind == "inc520":
        return 3
    if kind == "ie_master":
        return 11
    return 4


def _normalize_banner(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "").strip())


def _is_section_banner(text: str) -> bool:
    """True for any grey/shaded table heading from the scan (FRONT VIEW, DETAIL CF, SECTION CG-CG, …)."""
    label = _normalize_banner(text)
    upper = label.upper()
    if not label or len(label) > 80:
        return False
    # DETAIL CF / DETAIL CK-CK / SECTION CJ / SECTION CG-CG / SECTION CI - CI
    if re.match(r"^(DETAIL|SECTION)\b", upper):
        return True
    if upper.endswith(" VIEW") or re.search(r"\bVIEW\b", upper):
        return True
    if upper.startswith("ZONE ") or upper.startswith("NOTE"):
        return True
    if upper in {"FRONT VIEW", "SIDE VIEW", "TOP VIEW", "REAR VIEW", "BOTTOM VIEW", "END VIEW", "DETAIL"}:
        return True
    # Short all-caps banner with no digits (e.g. ASSEMBLY, WELD CHECK) — still a heading.
    if len(label) <= 40 and label == label.upper() and not re.search(r"\d", label) and " " in label:
        if not any(word in upper for word in ("DIMENSION", "FILLET", "ANGLE", "PITCH", "THICK", "DIA", "LENGTH")):
            return True
    return False


def _hits_from_parsed(parsed: dict, measure_keys: list[str]) -> tuple[dict, list[dict]]:
    by_code: dict[str, dict] = {}
    ordered: list[dict] = []
    for item in parsed.get("rows") or []:
        if not isinstance(item, dict):
            continue
        section = _normalize_banner(
            item.get("section") or item.get("sec") or item.get("banner") or item.get("heading")
        )
        parameter = _clean_cell(item.get("parameter") or item.get("characteristic"))
        code = _clean_cell(item.get("code") or item.get("sno") or item.get("balloon_no") or item.get("sl")).upper()
        spec_probe = _clean_cell(item.get("specification") or item.get("nominal"))
        # Banner text sometimes lands in specification when Parameters cell is empty.
        if not section and _is_section_banner(spec_probe) and (not parameter or _is_section_banner(parameter)):
            section = spec_probe if _is_section_banner(spec_probe) else parameter
        # DETAIL CF / SECTION CJ etc. are never measurement rows — even if Sr was guessed.
        banner_text = section or (parameter if _is_section_banner(parameter) else "")
        if banner_text and _is_section_banner(banner_text) and (
            section
            or not spec_probe
            or _is_section_banner(spec_probe)
            or not re.search(r"\d", spec_probe)
        ):
            ordered.append(
                {
                    "code": "",
                    "section": _normalize_banner(banner_text),
                    "observations": [""] * len(measure_keys),
                    "remark": "",
                    "parameter": "",
                    "specification": "",
                    "zone": "",
                    "tolerance": "",
                    "instrument": "",
                    "instrument_id": "",
                }
            )
            continue
        if code and not code.startswith("RM") and code.split()[0].isdigit():
            code = str(int(code.split()[0]))
        direct = [item.get(key) for key in measure_keys]
        obs = item.get("observations") or item.get("measured") or direct
        if not isinstance(obs, list):
            obs = [obs]
        obs = [_clean_cell(value) for value in obs[: len(measure_keys)]]
        while len(obs) < len(measure_keys):
            obs.append("")
        spec = spec_probe
        zone = _clean_cell(item.get("zone") or item.get("class"))
        hit = {
            "code": code,
            "section": "",
            "observations": obs,
            "remark": _clean_cell(item.get("remark") or item.get("remarks") or item.get("result")),
            "parameter": parameter,
            "specification": spec,
            "zone": zone,
            "tolerance": _clean_cell(item.get("tolerance") or item.get("tol")),
            "instrument": _clean_cell(item.get("instrument") or item.get("tool")),
            "instrument_id": _clean_cell(item.get("instrument_id") or item.get("inst_id")),
        }
        ordered.append(hit)
        if code:
            by_code[code] = hit
        param_key = _param_label(parameter)
        spec_key = spec.upper()
        zone_key = zone.upper()
        if param_key and spec_key:
            by_code[f"{param_key}|{spec_key}"] = hit
            if zone_key:
                by_code[f"{param_key}|{spec_key}|{zone_key}"] = hit
        if param_key:
            # Only use bare parameter when unique later rows won't overwrite wrongly;
            # still useful when Sr is unreadable and there is one Pitch/Thick line.
            by_code.setdefault(param_key, hit)
            head = param_key.split()[0]
            if head.isdigit():
                by_code[str(int(head))] = hit
    return by_code, ordered


def _apply_incoming_hit(row: dict, hit: dict, measure_keys: list[str]) -> bool:
    """Replace Actual values and update KEY columns when the sheet shows them."""
    touched = False
    # Always clear then set observations so a re-upload drops old values.
    for index, key_name in enumerate(measure_keys):
        value = hit["observations"][index] if index < len(hit["observations"]) else ""
        row[key_name] = value
        if value:
            row[f"{key_name}_source"] = "ocr"
            if key_name in {"m1", "m2"}:
                row[f"{key_name}_confident"] = True
            touched = True
        else:
            row[f"{key_name}_source"] = "ocr"
    remark = hit.get("remark") or ""
    row["sheet_result"] = remark
    if remark:
        touched = True
    # Keys (parameter / spec / zone / tol / instrument) — update from sheet when present.
    param = str(hit.get("parameter") or "").strip()
    if param:
        balloon = str(row.get("balloon_no") or "").strip()
        label = _param_label(param)
        row["characteristic"] = f"{balloon}  {label}".strip() if balloon and not label.startswith(balloon) else param
        touched = True
    if str(hit.get("specification") or "").strip():
        row["nominal"] = str(hit["specification"]).strip()
        touched = True
    if str(hit.get("zone") or "").strip():
        row["unit"] = str(hit["zone"]).strip()
        touched = True
    if str(hit.get("tolerance") or "").strip():
        row["tol_text"] = str(hit["tolerance"]).strip()
        touched = True
    if str(hit.get("instrument") or "").strip():
        row["instrument"] = str(hit["instrument"]).strip()
        touched = True
    if str(hit.get("instrument_id") or "").strip():
        row["instrument_id"] = str(hit["instrument_id"]).strip()
        touched = True
    return touched


def _row_from_ocr_hit(hit: dict, page_no: int, sort_index: int, measure_keys: list[str], sheet_no: str = "") -> dict:
    """Build a job row entirely from THIS upload page — no static template keys."""
    section = _normalize_banner(hit.get("section") or "")
    if section:
        row = {
            "page_no": page_no,
            "work_area": section,
            "balloon_no": "SEC",
            "characteristic": f"SEC  {section}",
            "nominal": "",
            "tol_text": "",
            "tol_plus": None,
            "tol_minus": None,
            "unit": "",
            "instrument": "",
            "instrument_id": "",
            "sheet_result": "",
            "ocr_note": sheet_no or "",
            "sort_index": sort_index,
            "m1_confident": True,
            "m2_confident": True,
            "m1_source": "ocr",
            "m2_source": "ocr",
        }
        for index in range(10):
            row[f"m{index + 1}"] = ""
        return row
    code = str(hit.get("code") or "").strip()
    param = str(hit.get("parameter") or "").strip()
    label = _param_label(param) if param else ""
    if label and label.isdigit():
        label = ""
    characteristic = f"{code}  {label}".strip() if code and label else (param or code)
    row = {
        "page_no": page_no,
        "work_area": f"Sheet {page_no}",
        "balloon_no": code or str(sort_index + 1),
        "characteristic": characteristic,
        "nominal": str(hit.get("specification") or "").strip(),
        "tol_text": str(hit.get("tolerance") or "").strip(),
        "tol_plus": None,
        "tol_minus": None,
        "unit": str(hit.get("zone") or "").strip(),
        "instrument": str(hit.get("instrument") or "").strip(),
        "instrument_id": str(hit.get("instrument_id") or "").strip(),
        "sheet_result": str(hit.get("remark") or "").strip(),
        "ocr_note": sheet_no or "",
        "sort_index": sort_index,
        "m1_confident": True,
        "m2_confident": True,
        "m1_source": "ocr",
        "m2_source": "ocr",
    }
    for index, key_name in enumerate(measure_keys):
        value = ""
        if index < len(hit.get("observations") or []):
            value = str(hit["observations"][index] or "").strip()
        row[key_name] = value
    for index in range(len(measure_keys), 10):
        row[f"m{index + 1}"] = ""
    return row


def _mechanical_open_prompt(spec: dict, kind: str, family: str, measure_keys: list[str], page_no: int, total_pages: int) -> str:
    title = spec.get("title") or "INSPECTION REPORT"
    return (
        f"This is page {page_no} of {total_pages} of a photographed {title}. It may be rotated. "
        "Do NOT use any remembered part numbers or sample rows. Read ONLY what is printed or written on THIS page. "
        "Header fields may be computerized or pen — copy every filled header cell. "
        "CRITICAL header cells (often single digits or short text — still copy them): "
        "Issue No. → issue_no (e.g. 1 or 01), Sample size → sample_size (e.g. 1 or 10), "
        "Sheet No. → sheet_no exactly as printed (e.g. '1 OF 5' or '2 OF 5'), "
        "Lot size → lot_size, Qty. Offered → qty_offered. "
        "Do not leave issue_no / sample_size / sheet_no empty when the cell shows a value. "
        "Also extract EVERY grey/shaded heading row that sits across Parameters / Specification "
        "(between numbered dimension rows) exactly as printed. Examples from real sheets: "
        "FRONT VIEW, SIDE VIEW, SECTION CI - CI, SECTION CJ, SECTION CG-CG, DETAIL CF, DETAIL CK-CK. "
        "These rows have NO Sr / CH. NO.; keep them in the same order as on the page with "
        "\"section\": \"<exact printed heading text>\" and empty code/parameter/spec/observations. "
        "Do not invent headings that are not on THIS page; do not drop headings that are on THIS page. "
        "Extract EVERY numbered Sr / CH. NO. row (DIMENSION, FILLET WELD, ANGLE, etc.). "
        "For each numbered row copy: code (Sr), parameter, specification, zone, tolerance, instrument, instrument_id, "
        f"observations (exactly {len(measure_keys)} strings left-to-right for Actual Dimensions; empty if blank), "
        "and remark. Actual values may be handwritten pen or typed. "
        "Return ONLY JSON with keys: part_number, part_name, part_drawing_no, description, rev_no, issue_no, "
        "po_no, grn_no, route_card_no, supplier_name, customer_name, location, report_date, date, "
        "serial_number, part_serial_no, sample_size, lot_size, qty_offered, inspection_report_no, "
        "previous_fai, previous_fai_no_and_date, project_no, work_order, work_order_receipt_no, heat_no, "
        "raw_material, finishing, test_reports, stage, visual_inspection, sheet_no, result, prepared_by, "
        "approved_by, rows. "
        f"Format: {spec['name']}. Page {page_no} of {total_pages}."
    )


def _merge_incoming(base: list[dict], by_code: dict[str, dict], ordered: list[dict], measure_keys: list[str]) -> int:
    measurable = [row for row in base if _incoming_measurable(row)]
    coded = sum(1 for row in measurable if any(code in by_code for code in _row_match_codes(row)))
    use_order = coded < max(3, len(measurable) // 8) and len(ordered) >= max(3, len(measurable) // 4)
    filled = 0
    order_idx = 0
    for row in measurable:
        hit = None
        for code in _row_match_codes(row):
            if code in by_code:
                hit = by_code[code]
                break
        if hit is None and use_order and order_idx < len(ordered):
            hit = ordered[order_idx]
        order_idx += 1
        if not hit:
            continue
        if _apply_incoming_hit(row, hit, measure_keys):
            filled += 1
    return filled


def _incoming_prompt(spec: dict, kind: str, family: str, measure_keys: list[str], catalog: list[dict], page_no: int | None) -> str:
    title = spec.get("title") or "INSPECTION REPORT"
    if page_no and int(page_no) > 1:
        page_line = (
            f" This photo is page {page_no} (Additional Sheet). "
            "Read EVERY dimension row visible on THIS page — do not skip any Sr. "
            "Additional sheets may have a short header; still copy Part/Drg, Description, IRN if shown."
        )
    elif page_no:
        page_line = f" This photo is page {page_no} of the report. Read every row on THIS page."
    else:
        page_line = ""
    return (
        f"This is a photographed {title}.{page_line} It may be rotated. "
        "This upload replaces the previous report of the same format — read the HEADER from THIS sheet. "
        "Header fields may be printed (computerized) or handwritten; copy whatever appears on this page. "
        "Do not keep values from memory of another sheet. "
        "Template layout is fixed, but THIS upload fully replaces the previous fill. "
        "Read every header and table field that appears on THIS sheet — computerized typed text OR pen. "
        "CRITICAL: copy Issue No. → issue_no, Sample size → sample_size, Sheet No. → sheet_no (e.g. '1 OF 5') "
        "even when the value is a single digit. "
        "Also return EVERY grey heading across Parameters/Specification exactly as printed "
        "(FRONT VIEW, SIDE VIEW, SECTION CI - CI, SECTION CJ, SECTION CG-CG, DETAIL CF, DETAIL CK-CK, …) "
        "as rows with \"section\": \"<exact text>\". "
        "KEY columns (Parameter, Specification, Zone/Class, Tol, Instrument, Inst ID) and VALUE columns "
        "(Actual Dimension / observations / remarks) must both be copied when present on the sheet. "
        "Match each row to the catalog by code (Sr) first; if Sr is unclear, match Parameter + Specification. "
        "Return one rows[] entry for each catalog line that appears on this page. "
        "Return ONLY JSON with keys: part_number, part_name, part_drawing_no, description, rev_no, issue_no, "
        "po_no, grn_no, route_card_no, supplier_name, customer_name, location, report_date, date, "
        "serial_number, part_serial_no, sample_size, lot_size, qty_offered, inspection_report_no, "
        "previous_fai, previous_fai_no_and_date, project_no, work_order, work_order_receipt_no, heat_no, "
        "raw_material, finishing, test_reports, stage, visual_inspection, sheet_no, result, prepared_by, "
        "approved_by, rows. "
        "report_date/date is the DATE in the report header (often top-right), exactly as written — DD/MM/YYYY; "
        "include time after the date only if pen shows time (e.g. 23/11/2026 14:30). "
        "inspection_report_no is the Inspection Report No. (e.g. IE-R-02), not the form code HQA-TMP12. "
        "rows is a list. Each row has code (the printed Sl / SR), "
        "parameter, specification, zone, tolerance, instrument, instrument_id, "
        f"observations (exactly {len(measure_keys)} strings, left to right across {_observation_hint(family, kind)}, empty string if blank), "
        "and remark. Empty string when the cell is blank. Copy digits exactly, including decimals, OK, and a hyphen. "
        f"Format: {spec['name']}. Expected measurable KEY rows on this page:\n{json.dumps(catalog, ensure_ascii=False)}"
    )


# Distinctive printed phrases per format (scored against OCR / PDF text).
_FORMAT_FINGERPRINTS: dict[str, tuple[str, ...]] = {
    "ie_master": (
        "ie_mastersheet",
        "master sheet",
        "mastersheet",
        "ctq inspection report",
    ),
    "ie_mechanical": (
        "ingenious engineering",
        "inspection report - mechanical",
        "locking cyl mtg",
    ),
    "ie_ctq": (
        "ctq inspection report",
        "ingenious engineering pvt ltd - ctq",
        "critical to quality",
    ),
    "annexure_ir": (
        "annexure to inspection report",
        "annexure",
    ),
    "inc520": (
        "metso",
        "spreader plates",
        "520-004-110",
        "incoming inspection",
    ),
    "inc935738": (
        "metso",
        "935738",
        "incoming inspection",
    ),
    "inc710639": (
        "metso",
        "710639",
        "bowl adapter",
        "incoming inspection",
    ),
    "tata_mechanical": (
        "hqa-tmp12",
        "tata advanced systems",
        "tata advance",
        "inspection report - mechanical",
        "location :",
        "previous fai",
        "route card no",
        "109300009275",
    ),
    "pooja_mechanical": (
        "pooja engineering",
        "lever",
    ),
    "tmx150": (
        "tld maini",
        "tmx150",
        "common cab",
        "tack welding",
        "full welding",
    ),
    "tld_mini_gse2": (
        "tld mini gse",
        "mini gse -2",
        "mini gse-2",
    ),
}


def extract_document_text(payload: bytes, filename: str, max_pages: int = 2) -> str:
    """Pull printable text from a PDF when available (empty for pure photo scans)."""
    suffix = Path(filename or "").suffix.lower()
    if not (suffix == ".pdf" or payload[:4] == b"%PDF"):
        return ""
    import pymupdf

    try:
        document = pymupdf.open(stream=payload, filetype="pdf")
    except Exception as exc:
        raise ValueError("Could not read that PDF. Upload a clear PDF or photo of the filled sheet.") from exc
    chunks: list[str] = []
    try:
        for index, page in enumerate(document):
            if index >= max_pages:
                break
            chunks.append(page.get_text("text") or "")
    finally:
        document.close()
    return "\n".join(chunks)


def _score_format_text(text: str) -> list[tuple[str, int, list[str]]]:
    hay = re.sub(r"\s+", " ", (text or "").lower())
    ranked: list[tuple[str, int, list[str]]] = []
    for format_id, phrases in _FORMAT_FINGERPRINTS.items():
        hits = [phrase for phrase in phrases if phrase in hay]
        if hits:
            ranked.append((format_id, len(hits), hits))
    ranked.sort(key=lambda item: (-item[1], item[0]))
    return ranked


def _classify_format_with_vision(payload: bytes, filename: str) -> dict | None:
    """Ask Claude which report template the first page matches."""
    from app.format_menu import FORMAT_DISPLAY_NAMES, REPORT_FORMAT_IDS

    key, model, _source = anthropic_config()
    if not key:
        return None
    try:
        images = load_images(payload, filename)[:1]
    except Exception:
        return None
    if not images:
        return None
    from anthropic import Anthropic

    catalog = [{"id": item, "name": FORMAT_DISPLAY_NAMES.get(item, item)} for item in REPORT_FORMAT_IDS]
    prompt = (
        "You identify which inspection-report template this scanned page belongs to. "
        "Look at company name, form title, form number, and layout only — ignore handwritten pen values. "
        f"Choose exactly one id from this list:\n{json.dumps(catalog, ensure_ascii=False)}\n"
        'Return JSON only: {"format_id":"<id or null>","confidence":0.0-1.0,"reason":"short"}'
    )
    client = Anthropic(api_key=key)
    content = [
        {"type": "text", "text": prompt},
        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": _jpeg_b64(images[0])}},
    ]
    try:
        message = _create(client, model, content)
        parsed = _parse_json(_message_text(message))
    except Exception:
        return None
    format_id = _clean_cell(parsed.get("format_id"))
    if format_id not in REPORT_FORMAT_IDS:
        return None
    try:
        confidence = float(parsed.get("confidence") or 0.7)
    except (TypeError, ValueError):
        confidence = 0.7
    return {
        "detected_id": format_id,
        "confidence": max(0.0, min(confidence, 1.0)),
        "reason": _clean_cell(parsed.get("reason")),
        "method": "vision",
    }


def guess_report_format(payload: bytes, filename: str, selected_id: str = "") -> dict:
    """
    Guess which incoming format an upload matches.
    Prefer PDF text fingerprints; fall back to a one-page vision classify for scans.
    """
    from app.format_menu import FORMAT_DISPLAY_NAMES

    text = extract_document_text(payload, filename)
    ranked = _score_format_text(text)
    method = "text"
    detected_id = ranked[0][0] if ranked else ""
    confidence = 0.0
    evidence: list[str] = []
    if ranked:
        best = ranked[0][1]
        second = ranked[1][1] if len(ranked) > 1 else 0
        confidence = min(0.95, 0.35 + 0.2 * best + (0.15 if best > second else 0))
        evidence = ranked[0][2]
        # Ambiguous Metso variants: keep top score but lower confidence if close.
        if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
            confidence = min(confidence, 0.55)

    needs_vision = (not detected_id) or confidence < 0.6 or (not text.strip())
    if needs_vision:
        vision = _classify_format_with_vision(payload, filename)
        if vision and (
            not detected_id
            or vision["confidence"] >= confidence
            or vision["detected_id"] == selected_id
        ):
            detected_id = vision["detected_id"]
            confidence = vision["confidence"]
            evidence = [vision.get("reason") or "vision match"]
            method = "vision"

    candidates = []
    seen = set()
    for format_id, score, hits in ranked[:5]:
        seen.add(format_id)
        candidates.append(
            {
                "id": format_id,
                "name": FORMAT_DISPLAY_NAMES.get(format_id, format_id),
                "score": score,
                "hits": hits,
            }
        )
    if detected_id and detected_id not in seen:
        candidates.insert(
            0,
            {
                "id": detected_id,
                "name": FORMAT_DISPLAY_NAMES.get(detected_id, detected_id),
                "score": round(confidence * 10),
                "hits": evidence,
            },
        )

    return {
        "detected_id": detected_id or None,
        "detected_name": FORMAT_DISPLAY_NAMES.get(detected_id, detected_id) if detected_id else None,
        "confidence": round(confidence, 2),
        "method": method,
        "evidence": evidence,
        "candidates": candidates,
        "selected_id": selected_id or None,
        "matches_selected": bool(detected_id and selected_id and detected_id == selected_id),
    }


def read_incoming(payload: bytes, filename: str, kind: str) -> dict:
    """Read pen cells on a Metco incoming sheet into that format's rows."""
    from app.incoming_formats import FORMATS, observation_keys, template_rows

    spec = FORMATS[kind]
    base = template_rows(kind)
    measure_keys = observation_keys(kind)
    key, model, _source = anthropic_config()
    if not key:
        raise ValueError("Anthropic API key is not set. Super admin can add it in Settings.")
    from anthropic import Anthropic

    family = spec.get("family") or "incoming"
    page_cap = _incoming_page_cap(kind, family)
    images = load_images(payload, filename)[:page_cap]
    client = Anthropic(api_key=key)
    by_code: dict[str, dict] = {}
    ordered: list[dict] = []
    parsed_meta: dict = {}

    # TATA/mechanical: every uploaded page is OCR'd openly; rows come from the scan (no static Pitch/etc).
    if family == "mechanical" or kind in {"tata_mechanical", "pooja_mechanical", "ie_mechanical"}:
        built: list[dict] = []
        for page_no, image in enumerate(images, start=1):
            prompt = _mechanical_open_prompt(spec, kind, family, measure_keys, page_no, len(images))
            content: list[dict] = [{"type": "text", "text": prompt}]
            content.append(
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": _jpeg_b64(image)}}
            )
            message = _create(client, model, content)
            parsed = _parse_json(_message_text(message))
            if page_no == 1 or not parsed_meta:
                parsed_meta = parsed
            else:
                # Fill header gaps from later pages only when page 1 left them blank.
                for key, value in (parsed or {}).items():
                    if key == "rows":
                        continue
                    if value and not parsed_meta.get(key):
                        parsed_meta[key] = value
            page_sheet = _clean_cell(parsed.get("sheet_no") or parsed.get("sheet") or "")
            _page_by_code, page_ordered = _hits_from_parsed(parsed, measure_keys)
            for hit in page_ordered:
                is_section = bool(str(hit.get("section") or "").strip())
                has_key = any(
                    str(hit.get(field) or "").strip()
                    for field in ("parameter", "specification", "zone", "tolerance", "instrument", "instrument_id")
                )
                has_val = any(str(v or "").strip() for v in (hit.get("observations") or []))
                has_code = str(hit.get("code") or "").strip()
                if not (is_section or has_key or has_val or has_code):
                    continue
                built.append(_row_from_ocr_hit(hit, page_no, len(built), measure_keys, page_sheet))
        base = built
        filled = sum(1 for row in base if any(str(row.get(k) or "").strip() for k in measure_keys))
        parsed = parsed_meta or {}
    elif family == "tmx" or len(images) > 1:
        for page_no, image in enumerate(images, start=1):
            page_rows = [
                row for row in base if int(row.get("page_no") or 1) == page_no and _incoming_measurable(row)
            ]
            if not page_rows and page_no > 1:
                page_rows = [
                    row
                    for row in base
                    if _incoming_measurable(row)
                    and not any(code in by_code for code in _row_match_codes(row))
                ]
            if not page_rows and page_no == 1:
                page_rows = [row for row in base if _incoming_measurable(row)]
            if not page_rows:
                continue
            catalog = [
                {"code": row["balloon_no"], "parameter": row["characteristic"], "specification": row["nominal"]}
                for row in page_rows
            ]
            prompt = _incoming_prompt(spec, kind, family, measure_keys, catalog, page_no)
            content = [{"type": "text", "text": prompt}]
            content.append(
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": _jpeg_b64(image)}}
            )
            message = _create(client, model, content)
            parsed = _parse_json(_message_text(message))
            if page_no == 1 or not parsed_meta:
                parsed_meta = parsed
            page_by_code, page_ordered = _hits_from_parsed(parsed, measure_keys)
            by_code.update(page_by_code)
            ordered.extend(page_ordered)
        for row in base:
            if not _incoming_measurable(row):
                continue
            for key_name in measure_keys:
                row[key_name] = ""
            row["sheet_result"] = ""
            row["ocr_note"] = ""
        filled = _merge_incoming(base, by_code, ordered, measure_keys)
        parsed = parsed_meta
    else:
        measurable = [row for row in base if _incoming_measurable(row)]
        catalog = [
            {"code": row["balloon_no"], "parameter": row["characteristic"], "specification": row["nominal"]}
            for row in measurable
        ]
        prompt = _incoming_prompt(spec, kind, family, measure_keys, catalog, None)
        content = [{"type": "text", "text": prompt}]
        for image in images:
            content.append(
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": _jpeg_b64(image)}}
            )
        message = _create(client, model, content)
        parsed_meta = _parse_json(_message_text(message))
        by_code, ordered = _hits_from_parsed(parsed_meta, measure_keys)
        for row in base:
            if not _incoming_measurable(row):
                continue
            for key_name in measure_keys:
                row[key_name] = ""
            row["sheet_result"] = ""
            row["ocr_note"] = ""
        filled = _merge_incoming(base, by_code, ordered, measure_keys)
        parsed = parsed_meta
    part_number = (
        _clean_cell(parsed.get("part_number") or parsed.get("part_drawing_no")) or spec["part_number"]
    )
    part_name = _clean_cell(parsed.get("part_name") or parsed.get("description")) or spec["part_name"]
    irn = _clean_cell(parsed.get("inspection_report_no") or parsed.get("doc_number"))
    if irn.upper().startswith("HQA-TMP"):
        irn = ""
    issue = _clean_cell(
        parsed.get("issue_no")
        or parsed.get("issue")
        or parsed.get("issue_number")
        or parsed.get("rev_no")
        or parsed.get("revision")
    )
    sample = _clean_cell(
        parsed.get("sample_size") or parsed.get("sample") or parsed.get("sample_qty")
    )
    sheet_no = _clean_cell(parsed.get("sheet_no") or parsed.get("sheet") or parsed.get("sheet_number"))
    meta = {
        # Prefer THIS sheet's header (printed or pen). Fall back to template only if blank.
        "part_number": part_number,
        "part_name": part_name,
        "drawing_number": part_number,
        "lot_size": _clean_cell(parsed.get("lot_size") or parsed.get("lot_no")),
        "revision": issue,
        "customer": _clean_cell(parsed.get("customer_name")),
        "supplier_name": _clean_cell(parsed.get("supplier_name")),
        "company_name": _clean_cell(parsed.get("location")),
        "report_date": resolve_report_date(
            _clean_cell(parsed.get("report_date") or parsed.get("date")), fill_missing=True
        ),
        "serial_number": _clean_cell(parsed.get("serial_number") or parsed.get("part_serial_no")),
        "po_number": _clean_cell(parsed.get("po_no") or parsed.get("po_number")),
        "grn_number": _clean_cell(parsed.get("grn_no") or parsed.get("route_card_no")),
        "sample_size": sample,
        "mass": _clean_cell(parsed.get("qty_offered") or parsed.get("mass") or parsed.get("qty")),
        "doc_number": irn,
        "material": _clean_cell(parsed.get("raw_material") or parsed.get("material")),
        "finish_treatment": _clean_cell(parsed.get("finishing") or parsed.get("finish_treatment")),
        "work_order": _clean_cell(parsed.get("work_order") or parsed.get("work_order_receipt_no")),
        "heat_no": _clean_cell(parsed.get("heat_no")),
        "project_no": _clean_cell(parsed.get("project_no")),
        "stage": _clean_cell(parsed.get("stage")),
        "test_reports": _clean_cell(parsed.get("test_reports")),
        "previous_fai": _clean_cell(
            parsed.get("previous_fai") or parsed.get("previous_fai_no_and_date")
        ),
        "visual_inspection": _clean_cell(parsed.get("visual_inspection")),
        "inspection_result": _clean_cell(parsed.get("result")),
        "prepared_by": _clean_cell(parsed.get("prepared_by")),
        "approved_by": _clean_cell(parsed.get("approved_by")),
        "sheet_no": sheet_no,
        "report_format": kind,
    }
    return {"rows": base, "meta": meta, "filled": filled, "pages": len(images)}

def read_document(payload: bytes, filename: str, job_rows: list[dict], purpose: str) -> dict:
    images = load_images(payload, filename)
    warnings: list[str] = []
    extracted: list[dict] = []
    meta = {}
    key, _model, _source = anthropic_config()
    if not key:
        raise ValueError("Anthropic API key is not set. Super admin can add it in Settings.")
    for page_number, image in enumerate(images, start=1):
        try:
            checked = claude_read(image, job_rows, purpose)
        except Exception as exc:
            warnings.append(f"Page {page_number}: Read failed ({exc}).")
            continue
        if checked.get("warning"):
            warnings.append(checked["warning"])
        for field, value in (checked.get("meta") or {}).items():
            if value and not meta.get(field):
                meta[field] = value
        for raw in checked.get("rows") or []:
            if not isinstance(raw, dict):
                continue
            row = _normalize_claude_row(raw)
            row.setdefault("page", page_number)
            extracted.append(row)
    if not extracted:
        raise ValueError("Nothing could be read. Upload the inspection table, not the ballooned drawing, and keep the photo upright.")
    return {
        "rows": extracted,
        "meta": meta,
        "warnings": _unique(warnings),
        "pages": len(images),
        "ocr_preview": "",
    }


def _unique(items: list[str]) -> list[str]:
    seen = []
    for item in items:
        if item and item not in seen:
            seen.append(item)
    return seen


def _normalize_claude_row(claude_row: dict) -> dict:
    notes = []
    output = {
        "balloon_no": _clean_cell(claude_row.get("balloon_no")),
        "page": claude_row.get("page"),
        "work_area": _clean_cell(claude_row.get("work_area")),
        "characteristic": _clean_cell(claude_row.get("characteristic")),
        "nominal": _clean_cell(claude_row.get("nominal")),
        "tol_plus": claude_row.get("tol_plus"),
        "tol_minus": claude_row.get("tol_minus"),
        "unit": _clean_cell(claude_row.get("unit")),
        "instrument": _clean_cell(claude_row.get("instrument")),
        "instrument_id": _clean_cell(claude_row.get("instrument_id")),
        "reader": "claude",
    }
    for field in ("m1", "m2"):
        value = _clean_cell(claude_row.get(field))
        confident = bool(claude_row.get(f"{field}_confident"))
        if _is_hyphen(value):
            output[field] = "-"
            output[f"{field}_confident"] = True
        elif value:
            output[field] = value
            output[f"{field}_confident"] = confident
            if not confident:
                notes.append(f"{field.upper()} needs a look")
        else:
            output[field] = ""
            output[f"{field}_confident"] = False
    output["sheet_result"] = _as_written(claude_row.get("result"))
    if notes:
        output["ocr_note"] = "; ".join(notes)
    return output


def _is_hyphen(value) -> bool:
    return str(value or "").strip() in {"-", "—", "–"}


def _as_written(value) -> str:
    text = _clean_cell(value)
    if _is_hyphen(text):
        return "-"
    return text


def _clean_cell(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def inspection_now_str() -> str:
    """India local date and time when the sheet has no date or upload runs."""
    return datetime.now(_IST).strftime("%d/%m/%Y %H:%M")


def normalize_report_date(value: str) -> str:
    """Keep pen dates as DD/MM/YYYY; preserve time suffix when present."""
    text = _clean_cell(value)
    if not text:
        return ""
    time_part = ""
    if " " in text:
        text, time_part = text.split(None, 1)
    text = text.replace(".", "/").replace("-", "/")
    for fmt in ("%d/%m/%Y", "%d/%m/%y", "%Y/%m/%d"):
        try:
            parsed = datetime.strptime(text, fmt)
            if parsed.year < 100:
                parsed = parsed.replace(year=parsed.year + 2000)
            date_str = parsed.strftime("%d/%m/%Y")
            return f"{date_str} {time_part.strip()}".strip() if time_part.strip() else date_str
        except ValueError:
            continue
    return _clean_cell(value)


def resolve_report_date(value: str, *, fill_missing: bool) -> str:
    normalized = normalize_report_date(value)
    if normalized:
        return normalized
    return inspection_now_str() if fill_missing else ""


def apply_extraction(
    existing: list[dict],
    extracted: list[dict],
    purpose: str,
    replace: bool,
) -> tuple[list[dict], dict]:
    """Return the full row list and a shop-floor summary. Does not touch the database."""
    rows = [dict(row) for row in existing]
    index_by_key: dict[tuple, list[int]] = {}
    for index, row in enumerate(rows):
        index_by_key.setdefault((balloon_key(row.get("balloon_no")), int(row.get("page_no") or 0)), []).append(index)
        index_by_key.setdefault((balloon_key(row.get("balloon_no")), 0), []).append(index)

    summary = {
        "matched": 0,
        "created_rows": 0,
        "filled_cells": 0,
        "left_blank": [],
        "conflicts_kept": [],
        "warnings": [],
    }
    used = set()

    for item in extracted:
        balloon = balloon_key(item.get("balloon_no"))
        if not balloon:
            continue
        page = item.get("page") or item.get("page_no") or 0
        try:
            page = int(page or 0)
        except (TypeError, ValueError):
            page = 0
        match_index = _pick_match(index_by_key, balloon, page, used)
        if match_index is None:
            created = _new_row(item, len(rows))
            if purpose == "plan":
                created["m1"] = ""
                created["m2"] = ""
                created["sheet_result"] = ""
                created["m1_source"] = "manual"
                created["m2_source"] = "manual"
            rows.append(created)
            match_index = len(rows) - 1
            index_by_key.setdefault((balloon, int(created["page_no"])), []).append(match_index)
            index_by_key.setdefault((balloon, 0), []).append(match_index)
            summary["created_rows"] += 1
        else:
            summary["matched"] += 1
        used.add(match_index)
        _copy_into(rows[match_index], item, purpose, replace, summary)

    summary["matched"] = len(used) - summary["created_rows"]
    return rows, summary


def _pick_match(index_by_key: dict, balloon: str, page: int, used: set[int]) -> int | None:
    candidates = []
    if page:
        candidates.extend(index_by_key.get((balloon, page), []))
    if not candidates:
        candidates.extend(index_by_key.get((balloon, 0), []))
    for index in candidates:
        if index not in used:
            return index
    return None


def _spread_tol(item: dict) -> tuple:
    plus = item.get("tol_plus")
    minus = item.get("tol_minus")
    raw = _clean_cell(item.get("tol"))
    if raw and plus in (None, "") and minus in (None, ""):
        if raw in {"-", "—", "–"}:
            return None, None
        number = parse_tol(str(raw).replace("±", ""))
        if number is not None:
            return number, number
    return plus, minus


def _new_row(item: dict, sort_index: int) -> dict:
    plus0, minus0 = _spread_tol(item)
    nominal, plus, minus = split_nominal(item.get("nominal"), plus0, minus0)
    page = item.get("page") or item.get("page_no") or 1
    try:
        page = int(page)
    except (TypeError, ValueError):
        page = 1
    return {
        "id": None,
        "page_no": page or 1,
        "work_area": _clean_cell(item.get("work_area")),
        "balloon_no": _clean_cell(item.get("balloon_no")),
        "characteristic": _clean_cell(item.get("characteristic")),
        "nominal": nominal,
        "tol_plus": parse_tol(plus) if plus is not None else parse_tol(item.get("tol_plus")),
        "tol_minus": parse_tol(minus) if minus is not None else parse_tol(item.get("tol_minus")),
        "unit": _clean_cell(item.get("unit")) or "mm",
        "instrument": _clean_cell(item.get("instrument")),
        "instrument_id": _clean_cell(item.get("instrument_id")),
        "m1": _as_written(item.get("m1")),
        "m2": _as_written(item.get("m2")),
        "sheet_result": _as_written(item.get("sheet_result") or item.get("result")),
        "m1_confident": bool(item.get("m1_confident")),
        "m2_confident": bool(item.get("m2_confident")),
        "m1_source": "ocr" if _clean_cell(item.get("m1")) else "manual",
        "m2_source": "ocr" if _clean_cell(item.get("m2")) else "manual",
        "ocr_note": _clean_cell(item.get("ocr_note")),
        "sort_index": sort_index,
    }


def _copy_into(target: dict, item: dict, purpose: str, replace: bool, summary: dict) -> None:
    plus0, minus0 = _spread_tol(item)
    if plus0 is not None or minus0 is not None:
        item = {**item, "tol_plus": plus0, "tol_minus": minus0}
    plan_fields = ("characteristic", "nominal", "unit", "work_area")
    if purpose in {"plan", "report"}:
        for field in plan_fields:
            incoming = _clean_cell(item.get(field))
            if incoming and (replace or blank(target.get(field))):
                target[field] = incoming
        nominal, plus, minus = split_nominal(
            target.get("nominal") or item.get("nominal"),
            item.get("tol_plus") if item.get("tol_plus") not in (None, "") else target.get("tol_plus"),
            item.get("tol_minus") if item.get("tol_minus") not in (None, "") else target.get("tol_minus"),
        )
        if nominal and (replace or blank(target.get("nominal")) or target.get("nominal") == item.get("nominal")):
            target["nominal"] = nominal
        for field, value in (("tol_plus", plus if plus is not None else item.get("tol_plus")), ("tol_minus", minus if minus is not None else item.get("tol_minus"))):
            parsed = parse_tol(value)
            if parsed is not None and (replace or target.get(field) is None):
                target[field] = parsed
        page = item.get("page") or item.get("page_no")
        if page and (replace or not target.get("page_no")):
            try:
                target["page_no"] = int(page)
            except (TypeError, ValueError):
                pass

    if purpose == "plan":
        return

    for field in ("instrument", "instrument_id", "m1", "m2", "sheet_result"):
        incoming = _clean_cell(item.get(field))
        current = _clean_cell(target.get(field))
        label = f"{target.get('balloon_no')} {field.upper() if field.startswith('m') else field}"
        if field in {"m1", "m2"} and not incoming:
            if not current:
                summary["left_blank"].append(f"{target.get('balloon_no')} {field.upper()}")
            continue
        if not incoming:
            continue
        if current and not replace and norm_measure(current) != norm_measure(incoming):
            summary["conflicts_kept"].append(f"{label} kept {current} (sheet read {incoming})")
            continue
        if current and not replace and norm_measure(current) == norm_measure(incoming):
            continue
        target[field] = incoming
        summary["filled_cells"] += 1
        if field in {"m1", "m2"}:
            target[f"{field}_source"] = "ocr"
            target[f"{field}_confident"] = bool(item.get(f"{field}_confident"))
    note = _clean_cell(item.get("ocr_note"))
    if note:
        previous = _clean_cell(target.get("ocr_note"))
        if replace or not previous:
            target["ocr_note"] = note
        elif note not in previous:
            target["ocr_note"] = f"{previous}; {note}"
