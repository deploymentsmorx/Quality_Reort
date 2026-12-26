#!/usr/bin/env bash
# Deploy Quality_Reort main into live ie-ctq (docker cp only — no rebuild / no DB wipe).
set -euo pipefail

BASE="https://raw.githubusercontent.com/deploymentsmorx/Quality_Reort/main"
TMP="/tmp/ie_ctq_deploy_$$"
mkdir -p "$TMP/app" "$TMP/frontend/report-templates" "$TMP/scripts"

echo "== downloading from GitHub main =="
for f in \
  app/main.py \
  app/ocr_pipeline.py \
  app/html_report.py \
  app/html_formats.json \
  app/html_format_loader.py \
  app/format_menu.py \
  app/mechanical_formats.py \
  app/incoming_export.py \
  app/incoming_formats.py \
  app/dynamic_export.py \
  app/tata_master.py \
  app/checks.py \
  app/html_export_trim.py \
  app/preview_store.py \
  app/models.py \
  app/schemas.py \
  frontend/app.js \
  frontend/index.html \
  frontend/styles.css \
  scripts/render_filled_report.mjs \
  scripts/build_html_formats.mjs
do
  echo "  $f"
  curl -fsSL "$BASE/$f" -o "$TMP/$f"
done

for f in \
  Tata_Advanced_Systems_Inspection_R1.html \
  Annexure_to_Inspection_Report.html \
  Ingenious_CTQ_Inspection_Report.html \
  Ingenious_Engineering_Inspection_Mechanical.html \
  TLD_Mini_GSE_2_Inspection.html \
  Pooja_Engineering_Works_Inspection_R1.html
do
  echo "  frontend/report-templates/$f"
  curl -fsSL "$BASE/frontend/report-templates/$f" -o "$TMP/frontend/report-templates/$f" || echo "  (skip missing $f)"
done

mkdir -p "$TMP/frontend/report-templates/reference"
for f in \
  MASTER_INSPECTION_TEMPLATE_with_header-NEW.pdf \
  MASTER_INSPECTION_TEMPLATE_with_header-NEW.xlsx \
  MASTER_INSPECTION_TEMPLATE_with_header-NEW.docx
do
  echo "  frontend/report-templates/reference/$f"
  curl -fsSL "$BASE/frontend/report-templates/reference/$f" -o "$TMP/frontend/report-templates/reference/$f" || echo "  (skip missing $f)"
done

mkdir -p "$TMP/frontend/report-templates/assets"
for f in tata_wordmark.png tata_logo.png tata_word_banner.jpeg
do
  echo "  frontend/report-templates/assets/$f"
  curl -fsSL "$BASE/frontend/report-templates/assets/$f" -o "$TMP/frontend/report-templates/assets/$f" || echo "  (skip missing $f)"
done

echo "== copying into ie-ctq:/srv =="
docker exec ie-ctq mkdir -p /srv/app /srv/frontend/report-templates /srv/scripts
docker cp "$TMP/app/." ie-ctq:/srv/app/
docker cp "$TMP/frontend/app.js" ie-ctq:/srv/frontend/app.js
docker cp "$TMP/frontend/index.html" ie-ctq:/srv/frontend/index.html
docker cp "$TMP/frontend/styles.css" ie-ctq:/srv/frontend/styles.css
docker exec ie-ctq mkdir -p /srv/frontend/report-templates/assets /srv/frontend/report-templates/reference
docker cp "$TMP/frontend/report-templates/." ie-ctq:/srv/frontend/report-templates/
docker cp "$TMP/scripts/." ie-ctq:/srv/scripts/

echo "== restart ie-ctq =="
docker restart ie-ctq
sleep 4

echo "== verify inside container =="
docker exec ie-ctq sh -c '
  set -e
  echo -n "index cache: "; grep -o "app.js?v=[0-9]*" /srv/frontend/index.html
  echo -n "saveFilledPdf: "; grep -c saveFilledPdf /srv/frontend/app.js
  echo -n "Preparing PDF: "; grep -c "Preparing PDF" /srv/frontend/app.js
  echo -n "ie-save-pdf: "; grep -c ie-save-pdf /srv/frontend/app.js
  echo -n "downloadUrl APK: "; grep -c "Saving to Downloads" /srv/frontend/app.js
  echo -n "mismatch dialog: "; grep -c formatMismatchDialog /srv/frontend/index.html
  echo -n "mismatch JS: "; grep -c openFormatMismatch /srv/frontend/app.js
  echo -n "versions UI: "; grep -c versionAside /srv/frontend/index.html
  echo -n "tata master pdf: "; test -f /srv/frontend/report-templates/reference/MASTER_INSPECTION_TEMPLATE_with_header-NEW.pdf && echo yes || echo no
  echo -n "tata master xlsx: "; test -f /srv/frontend/report-templates/reference/MASTER_INSPECTION_TEMPLATE_with_header-NEW.xlsx && echo yes || echo no
  echo -n "tata blankRow: "; grep -c blankRow /srv/frontend/report-templates/Tata_Advanced_Systems_Inspection_R1.html
  echo -n "tata sample part: "; grep -c 109300009275 /srv/frontend/report-templates/Tata_Advanced_Systems_Inspection_R1.html || true
  echo -n "pack empty drg: "; python -c "import json; h=json.load(open(\"/srv/app/html_formats.json\"))[\"tata_mechanical\"][\"header\"]; print(repr(h.get(\"drg\")), repr(h.get(\"supplier\")))"
  echo -n "templates: "; ls /srv/frontend/report-templates | wc -l
  echo -n "formats: "; python -c "from app.incoming_formats import FORMATS; print(sorted(FORMATS))"
'

echo "== HTTP check =="
code=$(curl -s -o /tmp/ie_index.html -w "%{http_code}" "http://127.0.0.1:48080/?_=$(date +%s)")
echo "HTTP $code"
grep -o "app.js?v=[0-9]*" /tmp/ie_index.html || true
grep -c formatMismatchDialog /tmp/ie_index.html || true

rm -rf "$TMP"
echo "DONE. On tablet/browser tap Reload latest version (or hard refresh)."
