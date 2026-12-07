"""Sidebar / dropdown labels — exact strings, nothing appended."""

from __future__ import annotations

# Order shown in the Quality app format list
REPORT_FORMAT_IDS: tuple[str, ...] = (
    "ie_master",
    "ie_mechanical",
    "ie_ctq",
    "annexure_ir",
    "inc520",
    "inc935738",
    "inc710639",
    "tata_mechanical",
    "pooja_mechanical",
    "tmx150",
    "tld_mini_gse2",
)

FORMAT_DISPLAY_NAMES: dict[str, str] = {
    "ie_master": "IE_MasterSheet_Inspection_report_format",
    "ie_mechanical": "INGENIOUS ENGINEERING PVT LTD",
    "ie_ctq": "Ingenious engineering Pvt Ltd - CTQ Inspection report",
    "annexure_ir": "Annexure to Inspection Report",
    "inc520": "Metso India Pvt Ltd",
    "inc935738": "Metso India Pvt Ltd-R2",
    "inc710639": "Metso India Pvt Ltd-R3",
    "tata_mechanical": "TATA Advance System",
    "pooja_mechanical": "POOJA ENGINEERING WORKS",
    "tmx150": "TMX150 COMMON CAB - IE-Standrd Format",
    "tld_mini_gse2": "TLD Mini GSE -2",
}


def apply_format_display_names(formats: dict[str, dict]) -> None:
    for key, label in FORMAT_DISPLAY_NAMES.items():
        if key in formats:
            formats[key]["name"] = label