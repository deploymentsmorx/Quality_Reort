"""One-off: read printed rows from the TMX150 blank/filled PDF into app/data/tmx150_rows.json."""

from __future__ import annotations

import base64
import io
import json
import sys
from pathlib import Path

import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ocr_pipeline import _create, _message_text, _parse_json, anthropic_config


PDF = Path(r"C:\Users\ADMIN\Downloads\TMX150 COMMON CAB - IE-23.pdf")
if len(sys.argv) > 1:
    PDF = Path(sys.argv[1])
OUT = ROOT / "app" / "tmx150_rows.json"


def page_jpeg(page) -> bytes:
    pix = page.get_pixmap(matrix=pymupdf.Matrix(1.6, 1.6))
    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=88)
    return buffer.getvalue()


def main() -> None:
    key, model, _source = anthropic_config()
    if not key:
        raise SystemExit("Set ANTHROPIC_API_KEY or add anthropic_api_key in data/settings.json")
    if not PDF.is_file():
        raise SystemExit(f"PDF not found: {PDF}")

    doc = pymupdf.open(PDF)
    collected: list[dict] = []
    client = __import__("anthropic").Anthropic(api_key=key)
    for page_index in range(len(doc)):
        image_b64 = base64.standard_b64encode(page_jpeg(doc[page_index])).decode("ascii")
        prompt = (
            "This is one page of a TLD Maini GSE chassis inspection table (TMX150). "
            "List ONLY the printed template lines — not pen readings. "
            "Return JSON {\"rows\": [...]} where each item is either "
            '{\"section\": \"DETAIL F\"} for a grey section banner, or '
            '{\"page_no\": N, \"sl\": number, \"parameter\": text, \"dim\": text, \"tol\": text, \"instrument\": text}. '
            "Copy Dim, Tol, and Instrument exactly as printed. Skip Inspected By / Approved By."
        )
        message = _create(
            client,
            model,
            [
                {"type": "text", "text": prompt},
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": "image/jpeg", "data": image_b64},
                },
            ],
        )
        parsed = _parse_json(_message_text(message))
        for row in parsed.get("rows") or []:
            if isinstance(row, dict):
                if row.get("section"):
                    collected.append({"section": row["section"], "page_no": page_index + 1})
                elif row.get("sl") is not None:
                    row.setdefault("page_no", page_index + 1)
                    collected.append(row)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(collected, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(collected)} lines to {OUT}")


if __name__ == "__main__":
    main()