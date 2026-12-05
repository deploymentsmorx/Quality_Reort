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
        if len(dim_rows) < len(data.get("spec") or []):
            data["spec"] = data["spec"][: len(dim_rows)]
        samples = [col[: len(dim_rows)] for col in samples]
        data["S"] = samples
        if job.get("serial_number"):
            data["serialRange"] = job["serial_number"]
        elif not data.get("serialRange"):
            data["serialRange"] = record.get("serialRange") or f"IE-01 to IE-{n_serial:02d}"
    elif str(data.get("part")) == "935738":
        out = []
        for row in dim_rows:
            n = int(data["n"])
            vals = [_text(row, f"m{i}") for i in range(1, n + 1)]
            base = record["rows"][index] if index < len(record["rows"]) else [row.get("nominal"), "", row.get("instrument"), []]
            out.append([base[0], base[1], base[2], vals])
            index += 1
        data["rows"] = out
    else:
        out = []
        for row in dim_rows:
            n = int(data["n"])
            vendor = [_text(row, f"m{i}") for i in range(1, min(n, len(_KEYS)) + 1)]
            metso = []
            if len(_KEYS) > n:
                metso = [_text(row, f"m{i}") for i in range(n + 1, n + 1 + n)]
            combined = vendor + metso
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
    header["loc"] = job.get("company_name") or header.get("loc") or ""
    header["supplier"] = job.get("supplier_name") or header.get("supplier") or ""
    header["drg"] = job.get("part_number") or header.get("drg") or ""
    header["desc"] = job.get("part_name") or header.get("desc") or ""
    header["raw"] = job.get("material") or header.get("raw") or ""
    header["fin"] = job.get("finish_treatment") or header.get("fin") or ""
    header["qty"] = job.get("mass") or header.get("qty") or ""
    header["lot"] = job.get("lot_size") or header.get("lot") or ""
    header["sample"] = job.get("sample_size") or header.get("sample") or ""
    header["po"] = job.get("po_number") or header.get("po") or ""
    header["irn"] = job.get("doc_number") or header.get("irn") or ""
    header["date"] = job.get("report_date") or header.get("date") or ""
    header["wo"] = job.get("work_order") or header.get("wo") or ""
    header["part"] = job.get("serial_number") or header.get("part") or ""

    sheets = copy.deepcopy(pack["sheets"])
    for sheet in sheets:
        for item in sheet.get("rows") or []:
            item["v"] = ""
    row_map = {int(row.get("sort_index") or 0): row for row in rows}
    cursor = 0
    for sheet in sheets:
        for item in sheet.get("rows") or []:
            hit = row_map.get(cursor)
            cursor += 1
            if not hit:
                item["v"] = ""
                continue
            item["v"] = _text(hit, "m1")
            if hit.get("instrument_id"):
                item["id"] = hit["instrument_id"]
    sheets = _prune_tata_sheets(sheets)
    return {"header": header, "sheets": sheets}


def _prune_tata_sheets(sheets: list[dict]) -> list[dict]:
    out: list[dict] = []
    for sheet in sheets:
        rows = [item for item in sheet.get("rows") or [] if str(item.get("v") or "").strip()]
        if rows:
            out.append({"rows": rows})
    return out or sheets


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
    raise ValueError(f"Format {kind} is not backed by an HTML template.")


def _inject_pdf_styles(html: str, kind: str) -> str:
    family = FORMATS.get(kind, {}).get("family") or ""
    profiles = {
        "inc710639": ("A3 landscape", "5.5pt"),
        "inc935738": ("A3 landscape", "6pt"),
        "inc520": ("A3 landscape", "5.5pt"),
        "tmx150": ("A4 landscape", "7.5pt"),
        "tata_mechanical": ("A4 portrait", "8pt"),
    }
    page, table_font = profiles.get(kind, ("A3 landscape" if family == "incoming" else "A4", "8pt"))
    patch = f"""
<style id="ie-pdf-fit">
@page {{ size: {page}; margin: 4mm; }}
html, body {{ margin: 0; padding: 0; background: #fff !important; width: 100%; }}
.bar {{ display: none !important; }}
.sheet {{ max-width: none !important; width: 100% !important; margin: 0 !important; padding: 2mm !important;
  border: none !important; overflow: visible !important; page-break-after: auto; }}
table {{ width: 100% !important; max-width: 100% !important; border-collapse: collapse; table-layout: fixed;
  font-size: {table_font} !important; }}
td, th {{ padding: 1pt 1.5pt !important; overflow: visible; word-wrap: break-word; word-break: break-word;
  vertical-align: middle !important; }}
.fill {{ font-size: {table_font} !important; }}
h1, .ttl {{ font-size: 11pt !important; }}
.notes {{ font-size: 6.5pt !important; line-height: 1.2 !important; }}
</style>
"""
    if "</head>" in html:
        return html.replace("</head>", f"{patch}</head>", 1)
    return patch + html


def _pdf_page_rect(kind: str):
    """Full page and inner content box (points)."""
    import pymupdf as fitz

    family = FORMATS.get(kind, {}).get("family") or ""
    if family == "incoming":
        full = fitz.paper_rect("a3-l")
    elif family == "tmx":
        full = fitz.paper_rect("a4-l")
    else:
        full = fitz.paper_rect("a4")
    inset = 10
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
    """PDF from the same filled HTML as the template."""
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
}}
"""
    text = re.sub(r"document\.getElementById\([^)]+\)[^;]*;", "", template)
    text = text.replace("</script>", f"{inject}\n</script>")
    text = re.sub(r'<div class="bar">[\s\S]*?</div>', "", text, count=1)
    return text.encode("utf-8")