"""Master PDFs from sagar_report — same layout, colours, and columns as the printed forms."""

from __future__ import annotations

from pathlib import Path

from app.format_menu import REPORT_FORMAT_IDS

_ROOT = Path(__file__).resolve().parent.parent
_REF_DIR = _ROOT / "frontend" / "report-templates" / "reference"

# Exact file names from sagar_report folder
REFERENCE_FILES: dict[str, str] = {
    "ie_master": "IE_MasterSheet_Inspection_report_format.pdf",
    "inc520": "Metso India Pvt Ltd.pdf",
    "inc935738": "Metso India Pvt Ltd-R2.pdf",
    "inc710639": "Metso India Pvt Ltd-R3.pdf",
    "tata_mechanical": "TATA Advance System.pdf",
    "tmx150": "TMX150 COMMON CAB - IE-Standrd Format.pdf",
}


def reference_pdf_path(kind: str) -> Path | None:
    name = REFERENCE_FILES.get(kind)
    if not name:
        return None
    path = _REF_DIR / name
    return path if path.is_file() else None


def reference_pdf_bytes(kind: str) -> bytes | None:
    path = reference_pdf_path(kind)
    if not path:
        return None
    return path.read_bytes()


def has_reference_master(kind: str) -> bool:
    return reference_pdf_path(kind) is not None


def menu_kinds_with_reference() -> tuple[str, ...]:
    return tuple(key for key in REPORT_FORMAT_IDS if has_reference_master(key))