const RESULT_LABEL = {
  pass: "In range",
  boundary: "On limit",
  fail: "Out of range",
  review: "Check",
  incomplete: "Missed",
  missed: "Missed",
  empty: "Empty",
  na: "-",
};

/** Row keys for the grid — never call randomUUID on HTTP (not a secure context). */
function newRowKey() {
  if (typeof window !== "undefined" && window.isSecureContext && typeof crypto?.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2, 11)}`;
}

const state = {
  jobs: [],
  job: null,
  rows: [],
  instruments: [],
  status: null,
  dirty: false,
  uploadPurpose: "report",
  uploadTarget: "current",
  device: null,
  downloadExport: null,
  formatSpec: null,
  pendingUpload: null,
  previewUrl: null,
  previewDirty: false,
  uploads: [],
  forcePassword: false,
};

class ApiError extends Error {
  constructor(message, status, detail) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

const $ = (id) => document.getElementById(id);

/** Old cached index.html used blankBtn; keep exports working until the tablet reloads. */
function pdfExportBtn() {
  return $("pdfBtn") || $("blankBtn");
}

function reloadApp() {
  const stamp = Date.now();
  const next = new URL(window.location.href);
  next.searchParams.set("_r", String(stamp));
  next.hash = "";
  window.location.replace(next.pathname + next.search);
}

function toast(message) {
  const node = $("toast");
  node.textContent = message;
  node.classList.add("show");
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => node.classList.remove("show"), 4200);
}

async function api(path, options = {}) {
  const response = await fetch(path, { credentials: "include", ...options });
  if (!response.ok) {
    let message = response.statusText;
    let detail = null;
    try {
      const body = await response.json();
      detail = body.detail;
      message =
        typeof body.detail === "string"
          ? body.detail
          : body.detail?.message || JSON.stringify(body.detail);
    } catch (_error) {
      /* keep status text */
    }
    if (response.status === 401 && path !== "/api/login" && path !== "/api/me") showLogin();
    throw new ApiError(message, response.status, detail);
  }
  const type = response.headers.get("content-type") || "";
  if (type.includes("application/json")) return response.json();
  return response;
}

function parseNumber(value) {
  if (value == null) return null;
  const text = String(value).trim().replace(/\s/g, "").replace(/,/g, ".").replace("±", "").replace(/[°º˚]/g, "");
  if (!text) return null;
  const number = Number(text);
  return Number.isFinite(number) ? number : null;
}

function parseTol(value) {
  if (value == null || String(value).trim() === "") return null;
  const number = parseNumber(String(value).replace("+", "").replace("−", "-").replace("–", "-"));
  return number == null ? null : Math.abs(number);
}

function splitNominal(nominal, tolPlus, tolMinus) {
  let plus = parseTol(tolPlus);
  let minus = parseTol(tolMinus);
  const text = nominal == null ? "" : String(nominal).trim();
  if (plus == null && minus == null && text) {
    const bilateral = text.match(/^([+-]?\d+(?:[.,]\d+)?)\s*(?:±|\+\/-|\+\/?-)\s*(\d+(?:[.,]\d+)?)$/);
    if (bilateral) {
      return [bilateral[1].replace(",", "."), Number(bilateral[2].replace(",", ".")), Number(bilateral[2].replace(",", "."))];
    }
  }
  return [text, plus, minus];
}

function band(row) {
  let [nominalText, plus, minus] = splitNominal(row.nominal, row.tol_plus, row.tol_minus);
  const tolText = String(row.tol_text || row.t || "").trim();
  if (plus == null && minus == null && tolText) {
    const combined = `${String(row.nominal || "").trim()} ${tolText}`.trim();
    [nominalText, plus, minus] = splitNominal(combined, null, null);
    if (plus == null && minus == null) {
      const bilateral = tolText.match(/^(?:±|\+\/-|\+\/?-)\s*(\d+(?:[.,]\d+)?)$/);
      if (bilateral) {
        const amount = Number(bilateral[1].replace(",", "."));
        plus = amount;
        minus = amount;
        nominalText = String(row.nominal || "").trim();
      }
    }
  }
  return { nominal: parseNumber(nominalText), plus, minus };
}

function measurementStatus(raw, nominal, plus, minus) {
  const text = raw == null ? "" : String(raw).trim();
  if (["-", "—", "–", "NA", "N/A", "NIL", "/"].includes(text.toUpperCase())) return ["na", null];
  const specified = nominal != null && (plus != null || minus != null);
  const plusValue = plus == null ? 0 : plus;
  const minusValue = minus == null ? 0 : minus;
  if (!text) return specified ? ["missed", "missed"] : ["empty", null];
  const token = text.replace(/\s/g, "").toUpperCase();
  const passWords = new Set(["OK", "PASS", "P", "GOOD", "ACCEPT", "ACCEPTED", "YES"]);
  const failWords = new Set(["NG", "NOK", "FAIL", "F", "REJECT", "REJECTED", "BAD", "NO"]);
  if (passWords.has(token)) return ["pass", null];
  if (failWords.has(token)) return ["fail", `${raw} is a reject entry`];
  const number = parseNumber(raw);
  if (number == null) return ["review", "Could not read this as a dimension"];
  if (!specified) return ["review", "No Dim ± Tol on this row"];
  const lsl = nominal - minusValue;
  const usl = nominal + plusValue;
  if (number < lsl - 1e-9 || number > usl + 1e-9) {
    return number > usl
      ? ["fail", `${trimNum(number)} is above ${trimNum(usl)}`]
      : ["fail", `${trimNum(number)} is below ${trimNum(lsl)}`];
  }
  const onLimit = (plusValue > 0 && Math.abs(number - (nominal + plusValue)) <= 0.0001)
    || (minusValue > 0 && Math.abs(number - (nominal - minusValue)) <= 0.0001);
  if (onLimit) return ["boundary", `${trimNum(number)} is on Dim ± Tol`];
  return ["pass", null];
}

function trimNum(number) {
  return String(Number(number.toFixed(4)));
}

function evaluate(row) {
  const { nominal, plus, minus } = band(row);
  const [m1Status, m1Reason] = measurementStatus(row.m1, nominal, plus, minus);
  const [m2Status, m2Reason] = measurementStatus(row.m2, nominal, plus, minus);
  const reasons = [];
  if (m1Reason) reasons.push(`T/W: ${m1Reason}`);
  if (m2Reason) reasons.push(`F/W: ${m2Reason}`);
  const statuses = [m1Status, m2Status];
  let result = "empty";
  if (statuses.includes("fail")) result = "fail";
  else if (statuses.includes("boundary")) result = "boundary";
  else if (statuses.includes("review")) result = "review";
  else if (statuses.includes("pass") && statuses.includes("missed")) result = "incomplete";
  else if (statuses.includes("pass")) result = "pass";
  else if (statuses.includes("missed")) result = "missed";
  else if (statuses.length && statuses.every((status) => status === "na")) result = "na";
  if (row.ocr_note && ["review", "incomplete", "missed", "empty"].includes(result) && !reasons.includes(row.ocr_note)) {
    reasons.push(row.ocr_note);
  }
  if (result === "pass") reasons.unshift("Inside Dim ± Tol");
  else if (result === "incomplete") {
    const missing = [["T/W", m1Status], ["F/W", m2Status]].filter(([, status]) => status === "missed").map(([label]) => label);
    if (missing.length) reasons.push(`${missing.join(" and ")} missed`);
  } else if (result === "missed" && reasons.length === 0) reasons.push("Actual dimension missed");
  else if (result === "empty" && reasons.length === 0) reasons.push("Empty");
  row.result = result;
  row.m1_status = m1Status;
  row.m2_status = m2Status;
  row.range_warning = false;
  row.reasons = reasons;
  applyAutoRemark(row);
  return row;
}

function remarkForRow(row) {
  const values = [];
  for (let i = 1; i <= 10; i += 1) {
    const raw = row[`m${i}`];
    if (raw != null && String(raw).trim()) values.push(raw);
  }
  if (!values.length) return "";
  const { nominal, plus, minus } = band(row);
  let ok = true;
  let any = false;
  values.forEach((raw) => {
    const [status] = measurementStatus(raw, nominal, plus, minus);
    if (status === "fail") {
      ok = false;
      any = true;
    } else if (status === "pass" || status === "boundary") {
      any = true;
    } else if (status === "review") {
      any = false;
    }
  });
  if (!any) return "";
  return ok ? "OK" : "Not OK";
}

function applyAutoRemark(row) {
  const auto = remarkForRow(row);
  const current = String(row.sheet_result || "").trim();
  const wasAuto = current === "" || current === "OK" || current === "Not OK";
  if (auto && wasAuto) row.sheet_result = auto;
  else if (!auto && wasAuto) row.sheet_result = "";
}

function paintRow(tr, row) {
  evaluate(row);
  tr.className = `result-${row.result}`;
  const result = tr.querySelector(".status");
  if (result) {
    result.replaceChildren();
    const pill = document.createElement("span");
    pill.className = "pill-result";
    pill.textContent = RESULT_LABEL[row.result] || row.result;
    const why = document.createElement("span");
    why.className = "why";
    why.textContent = (row.reasons || []).join(" · ");
    result.append(pill, why);
  }
  tr.querySelectorAll("td[data-measure]").forEach((cell) => {
    cell.classList.remove("cell-pass", "cell-boundary", "cell-fail", "cell-missed", "cell-review", "cell-na");
    const key = cell.dataset.measure;
    const status = key === "m1" ? row.m1_status : key === "m2" ? row.m2_status : measurementStatus(row[key], band(row).nominal, band(row).plus, band(row).minus)[0];
    if (status && status !== "empty") cell.classList.add(`cell-${status}`);
  });
  const remarkCell = tr.querySelector("td.sheet-result");
  if (remarkCell) {
    const input = remarkCell.querySelector("input");
    if (input && input.value !== (row.sheet_result || "")) input.value = row.sheet_result || "";
    const remark = String(row.sheet_result || "").toLowerCase();
    remarkCell.classList.toggle("nok", remark === "not ok");
    remarkCell.classList.toggle("ok", remark === "ok");
  }
  updateCounts();
}

function updateCounts() {
  const counts = { pass: 0, fail: 0, review: 0, incomplete: 0, empty: 0, range: 0 };
  state.rows.forEach((row) => {
    evaluate(row);
    counts[row.result] = (counts[row.result] || 0) + 1;
    if (row.range_warning) counts.range += 1;
  });
  const missed = (counts.missed || 0) + (counts.incomplete || 0);
  $("counts").textContent = `${counts.pass || 0} in range · ${counts.boundary || 0} on limit · ${counts.fail || 0} out of range · ${missed} missed`;
}

function visibleRows() {
  const page = $("pageFilter").value;
  const area = $("areaFilter").value;
  return state.rows.filter((row) => {
    if (page !== "all" && String(row.page_no) !== page) return false;
    if (area !== "all" && (row.work_area || "") !== area) return false;
    return true;
  });
}

function field(row, name, className, listId) {
  const td = document.createElement("td");
  td.className = className;
  const input = document.createElement("input");
  input.value = name === "tol" ? formatTol(row) : (row[name] ?? "");
  input.dataset.field = name;
  input.autocomplete = "off";
  if (listId) input.setAttribute("list", listId);
  if (["m1", "m2", "nominal", "tol_plus", "tol_minus"].includes(name) || /^m\d+$/.test(name)) input.inputMode = "decimal";
  input.addEventListener("input", () => onEdit(row, name, input.value, input.closest("tr")));
  td.append(input);
  if (name === "m1" || name === "m2" || className === "measure" || /^m\d+$/.test(name)) td.dataset.measure = name;
  return td;
}

function renderGrid() {
  const body = $("gridBody");
  body.replaceChildren();
  let lastSection = "";
  const span = $("grid").tHead.rows[0].cells.length || 10;
  visibleRows().forEach((row) => {
    if (isNamedFormat() && row.work_area && row.work_area !== lastSection) {
      lastSection = row.work_area;
      const banner = document.createElement("tr");
      const title = document.createElement("td");
      title.colSpan = span;
      title.textContent = row.work_area;
      title.style.fontWeight = "600";
      title.style.background = "#e7f2f1";
      banner.append(title);
      body.append(banner);
    }
    if (!row._key) row._key = row.id ? `id-${row.id}` : `new-${newRowKey()}`;
    evaluate(row);
    const tr = document.createElement("tr");
    tr.dataset.key = row._key;
    tr.className = `result-${row.result}`;
    const family = state.formatSpec?.family || (isIncoming() ? "incoming" : "");
    const tata = state.job?.report_format === "tata_mechanical";
    const pooja = state.job?.report_format === "pooja_mechanical";
    const ieMech = state.job?.report_format === "ie_mechanical";
    const annexure = state.job?.report_format === "annexure_ir" || family === "annexure";
    const ctq = state.job?.report_format === "ie_ctq" || family === "ctq";
    const tldMini = state.job?.report_format === "tld_mini_gse2" || family === "tld_mini";
    let cells;
    if (annexure) {
      cells = [
        field(row, "balloon_no", "balloon"),
        field(row, "instrument_id", "instrument"),
        field(row, "nominal", "nominal"),
        field(row, "instrument", "char"),
      ];
      observationFields().forEach((name) => cells.push(field(row, name, "measure")));
    } else if (ctq) {
      cells = [
        field(row, "balloon_no", "balloon"),
        field(row, "characteristic", "char"),
        field(row, "nominal", "nominal"),
        field(row, "tol", "tol"),
        field(row, "instrument", "instrument", "instrumentNames"),
      ];
      observationFields().forEach((name) => cells.push(field(row, name, "measure")));
      cells.push(field(row, "sheet_result", "sheet-result"));
    } else if (tldMini) {
      cells = [
        field(row, "balloon_no", "balloon"),
        field(row, "characteristic", "char"),
        field(row, "unit", "zone"),
        field(row, "tol_text", "tol"),
        field(row, "instrument", "instrument", "instrumentNames"),
      ];
      observationFields().forEach((name) => cells.push(field(row, name, "measure")));
      cells.push(field(row, "sheet_result", "sheet-result"));
    } else {
      cells = [
        field(row, "balloon_no", "balloon"),
        field(row, "characteristic", "char"),
        field(row, "nominal", "nominal"),
      ];
      if (family === "mechanical") {
        cells.push(field(row, "unit", "zone"));
      }
      cells.push(field(row, "tol", "tol"), field(row, "instrument", "instrument", "instrumentNames"));
      if (tata || pooja || ieMech) {
        cells.push(field(row, "instrument_id", "instrument"));
      }
      observationFields().forEach((name) => cells.push(field(row, name, "measure")));
      if (tata || pooja || ieMech) {
        cells.push(field(row, "sheet_result", "sheet-result"));
      }
    }
    tr.append(...cells);
    const actions = document.createElement("td");
    actions.className = "row-actions";
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "×";
    remove.title = "Remove row";
    remove.addEventListener("click", () => {
      state.rows = state.rows.filter((item) => item !== row);
      state.dirty = true;
      refreshFilters();
      renderGrid();
    });
    actions.append(remove);
    tr.append(actions);
    body.append(tr);
    paintRow(tr, row);
  });
  updateCounts();
}

function formatTol(row) {
  if (row.tol_text) return row.tol_text;
  const plus = parseTol(row.tol_plus);
  const minus = parseTol(row.tol_minus);
  if (plus == null && minus == null) return "-";
  if (plus != null && minus != null && Math.abs(plus - minus) < 1e-9) return `±${trimNum(plus)}`;
  return `+${trimNum(plus || 0)}/-${trimNum(minus || 0)}`;
}

function applyTol(row, value) {
  const text = value.trim();
  row.tol_text = text && text !== "-" ? text : "";
  if (!text || text === "-" || text === "—" || text === "–") {
    row.tol_plus = null;
    row.tol_minus = null;
    return;
  }
  const bilateral = text.match(/^(?:±|\+\/-|\+\/?-)\s*(\d+(?:[.,]\d+)?)/);
  const amount = parseTol(bilateral ? bilateral[1] : text);
  row.tol_plus = amount;
  row.tol_minus = amount;
}

function onEdit(row, name, value, tr) {
  if (name === "tol") applyTol(row, value);
  else row[name] = value;
  if (name === "m1" || name === "m2") {
    row[`${name}_source`] = "manual";
    row[`${name}_confident`] = true;
  }
  state.dirty = true;
  if (name === "page_no" || name === "work_area") refreshFilters(false);
  paintRow(tr, row);
}

function refreshFilters(rebuild = true) {
  const page = $("pageFilter");
  const area = $("areaFilter");
  const pageValue = page.value || "all";
  const areaValue = area.value || "all";
  const pages = [...new Set(state.rows.map((row) => String(row.page_no || 1)))].sort((a, b) => Number(a) - Number(b));
  const areas = [...new Set(state.rows.map((row) => row.work_area || "").filter(Boolean))];
  page.replaceChildren(new Option("All pages", "all"));
  pages.forEach((item) => page.append(new Option(`Page ${item}`, item)));
  area.replaceChildren(new Option("All work areas", "all"));
  areas.forEach((item) => area.append(new Option(item, item)));
  page.value = [...page.options].some((option) => option.value === pageValue) ? pageValue : "all";
  area.value = [...area.options].some((option) => option.value === areaValue) ? areaValue : "all";
  if (rebuild) renderGrid();
}

function fillJobForm() {
  const form = $("jobForm");
  Object.entries(state.job).forEach(([key, value]) => {
    if (form.elements[key]) form.elements[key].value = value || "";
  });
}

function readJobForm() {
  const form = $("jobForm");
  const job = { ...state.job };
  ["job_number", "part_name", "drawing_number", "customer", "report_date", "company_name", "serial_number", "doc_number", "po_number", "grn_number", "sample_size", "lot_size", "inspection_result", "prepared_by", "approved_by"].forEach((key) => {
    if (form.elements[key]) job[key] = form.elements[key].value.trim();
  });
  job.report_format = $("reportFormat").value;
  return job;
}

function isIncoming() {
  return String(state.job?.report_format || "").startsWith("inc");
}

function isNamedFormat() {
  return Boolean(state.job?.report_format);
}

const HTML_FORMAT_IDS = new Set(["inc520", "inc935738", "inc710639", "tmx150", "tld_mini_gse2", "tata_mechanical", "pooja_mechanical", "ie_mechanical", "ie_ctq", "annexure_ir", "ie_master"]);

function usesHtmlTemplate() {
  const id = state.job?.report_format;
  return Boolean(state.formatSpec?.html_template || (id && HTML_FORMAT_IDS.has(id)));
}

function observationFields() {
  const keys = state.formatSpec?.observation_keys;
  if (keys?.length) return keys;
  if (isNamedFormat()) return ["m1", "m2", "m3", "m4", "m5"];
  return ["m1", "m2"];
}

async function refreshFormatSpec() {
  const id = state.job?.report_format;
  if (!id) {
    state.formatSpec = null;
    return;
  }
  const formats = await api("/api/report-formats");
  state.formatSpec = formats.find((item) => item.id === id) || null;
}

function applyFormatChrome() {
  const incoming = isIncoming();
  const named = isNamedFormat();
  const htmlMode = usesHtmlTemplate();
  const hasJob = Boolean(state.job);
  const pdfBtn = pdfExportBtn();
  if (pdfBtn) {
    pdfBtn.hidden = !hasJob;
    pdfBtn.textContent = htmlMode ? "Open filled format" : "Download PDF";
  }
  $("work")?.classList.toggle("no-ctq-header", named || htmlMode);
  $("work")?.classList.toggle("html-format-mode", htmlMode && hasJob);
  const editor = $("readingsEditor");
  const tata = state.job?.report_format === "tata_mechanical";
  if (editor) editor.open = !htmlMode || tata;
  if ($("formatPreviewHint")) {
    $("formatPreviewHint").textContent = tata
      ? "This preview is the original TATA master. Edit readings below, then Refresh. Save PDF / Excel uses the master file."
      : "Tap any cell to edit — Save PDF / Excel uses your edits";
  }
  const family = state.formatSpec?.family || (incoming ? "incoming" : "");
  $("incomingHead").hidden = !incoming;
  $("reportFormat").value = state.job?.report_format || "";
  const fixed = document.querySelector(".ctq-fixed");
  const pooja = state.job?.report_format === "pooja_mechanical";
  const ieMech = state.job?.report_format === "ie_mechanical";
  const annexure = state.job?.report_format === "annexure_ir" || family === "annexure";
  const ctq = state.job?.report_format === "ie_ctq" || family === "ctq";
  const tldMini = state.job?.report_format === "tld_mini_gse2" || family === "tld_mini";
  if (fixed) {
    if (tata) {
      fixed.textContent = "INSPECTION REPORT - Mechanical";
    } else if (pooja) {
      fixed.textContent = state.formatSpec?.company || "POOJA ENGINEERING WORKS";
    } else if (ieMech) {
      fixed.textContent = state.formatSpec?.company || "INGENIOUS ENGINEERING PVT LTD";
    } else if (annexure) {
      fixed.textContent = "Annexure to Inspection Report";
    } else if (ctq) {
      fixed.textContent = "CTQ Inspection report";
    } else if (tldMini) {
      fixed.textContent = "TLD Mini GSE -2";
    } else {
      const reportTitle = state.formatSpec?.title;
      fixed.textContent =
        named && reportTitle
          ? reportTitle
          : named
            ? $("reportFormat").selectedOptions[0]?.textContent || "Inspection report"
            : "Inspection report";
    }
  }
  const labels = state.formatSpec?.observation_labels || [];
  // Keep all sample columns from the format — do not collapse to one serial label.
  let heads;
  if (annexure) {
    heads = ["Sl. No.", "BOM Item No.", "Part No.", "Desription", "Part Serial No.", "IR No.", ""];
  } else if (ctq) {
    heads = ["Sl No", "Characteristics", "Value", "Tol", "Instrument", ...labels, "Result", ""];
  } else if (tldMini) {
    heads = ["Item No.", "Description / Parameter", "Min", "Max", "Instrument Used", ...labels, "Status", ""];
  } else if (family === "tmx") {
    heads = ["Sl no", "Parameter Description", "Dim", "Tol", "Instrument Used", ...labels, ""];
  } else if (tata || pooja || ieMech) {
    heads = ["Sr", "Parameters", "Specification", "Zone", "Tol.", "Instrument", "Inst. ID", ...labels, "Remarks", ""];
  } else if (family === "mechanical") {
    heads = ["Sr", "Parameters", "Specification", "Zone", "Tol.", "Instrument", ...labels, ""];
  } else if (named && labels.length) {
    heads = ["Sl", "Parameter", "Specification", "Tolerance", "Tool", ...labels, ""];
  } else {
    heads = ["Sl no", "Parameter Description", "Dim", "Tol", "Instrument Used", "Actual (T/W)", "Actual (F/W)", ""];
  }
  const row = $("grid").tHead.rows[0];
  row.replaceChildren();
  heads.forEach((text) => {
    const cell = document.createElement("th");
    cell.textContent = text;
    row.append(cell);
  });
  refreshFormatPreview().catch((error) => toast(error.message));
}

function clearFormatPreview() {
  const wrap = $("formatPreviewWrap");
  const frame = $("formatPreview");
  if (wrap) wrap.hidden = true;
  if (frame) {
    frame.onload = null;
    frame.src = "about:blank";
  }
  if (state.previewUrl) {
    URL.revokeObjectURL(state.previewUrl);
    state.previewUrl = null;
  }
  state.previewDirty = false;
  $("work")?.classList.remove("html-format-mode");
  document.querySelector(".shell")?.classList.remove("format-wide");
}

function isTataReportHtml(html) {
  const text = String(html || "");
  return /HQA-TMP12-v3\.1/i.test(text) || /brand .banner|\.brand \.banner/i.test(text);
}

function augmentPreviewHtmlForEditing(html) {
  const toneCss = `td.nok, td.nok[contenteditable], td.act.nok, td.rmk.nok { color:#b91c1c !important; font-weight:700; background:#ffc5c0 !important; }
td.ok, td.ok[contenteditable], td.act.ok, td.rmk.ok { color:#166534 !important; font-weight:700; background:#cfeedd !important; }
@media print {
  td.nok, td.nok[contenteditable], td.ok, td.ok[contenteditable], td.act.ok, td.act.nok, td.rmk.ok, td.rmk.nok {
    color:#111 !important; font-weight:400 !important; background:#fff !important; background-color:#fff !important;
  }
}`;
  const editCss = `
<style id="ie-apk-edit">
html, body { -webkit-user-select: text !important; user-select: text !important; }
/* Cell-level edit only — whole #root contenteditable breaks live remark updates on APK. */
#root { -webkit-user-modify: read-only !important; }
[contenteditable], [contenteditable="true"], td[contenteditable], span[contenteditable] {
  -webkit-user-select: text !important;
  user-select: text !important;
  -webkit-user-modify: read-write !important;
  cursor: text;
}
${toneCss}
.bar button { -webkit-user-select: none; user-select: none; -webkit-user-modify: read-only; cursor: pointer; }
</style>`;
  if (/<\/head>/i.test(html)) return html.replace(/<\/head>/i, `${editCss}</head>`);
  return editCss + html;
}

function collectPreviewHtml() {
  const frame = $("formatPreview");
  const doc = frame?.contentDocument;
  if (!doc?.documentElement) return null;
  const html = doc.documentElement.outerHTML || "";
  if (html.length < 40) return null;
  return `<!DOCTYPE html>${html}`;
}

async function persistPreviewHtml() {
  if (!state.job?.id || !usesHtmlTemplate()) return false;
  const html = collectPreviewHtml();
  if (!html) return false;
  await api(`/api/jobs/${state.job.id}/preview-html`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ html }),
  });
  state.previewDirty = false;
  return true;
}

function wireLiveTolerancePaint(doc) {
  const num = (v) => {
    const n = parseFloat(String(v ?? "").replace(",", ".").replace(/[°º˚]/g, ""));
    return Number.isFinite(n) ? n : null;
  };
  const parseTol = (spec, tol) => {
    const s = String(spec ?? "").trim();
    const t = String(tol ?? "").trim();
    const both = `${s} ${t}`.trim();
    const bi = both.match(/^([+-]?\d+(?:[.,]\d+)?)\s*(?:±|\+\/-|\+\/?-)\s*(\d+(?:[.,]\d+)?)$/);
    if (bi) {
      const n = num(bi[1]);
      const a = Math.abs(num(bi[2]));
      return { lo: n - a, hi: n + a };
    }
    const un = both.match(/^([+-]?\d+(?:[.,]\d+)?)\s*\+\s*(\d+(?:[.,]\d+)?)\s*\/\s*-\s*(\d+(?:[.,]\d+)?)$/);
    if (un) {
      const n = num(un[1]);
      return { lo: n - Math.abs(num(un[3])), hi: n + Math.abs(num(un[2])) };
    }
    const n = num(s);
    if (n == null) return null;
    const tb = t.match(/^(?:±|\+\/-|\+\/?-)\s*(\d+(?:[.,]\d+)?)$/);
    if (tb) {
      const a = Math.abs(num(tb[1]));
      return { lo: n - a, hi: n + a };
    }
    const a = num(t);
    if (a == null) return null;
    return { lo: n - Math.abs(a), hi: n + Math.abs(a) };
  };
  const actualClass = (spec, tol, raw) => {
    const v = String(raw ?? "").trim();
    if (!v) return "";
    const token = v.replace(/\s/g, "").toUpperCase();
    if (["OK", "PASS", "P", "GOOD", "ACCEPT", "ACCEPTED", "YES"].includes(token)) return "ok";
    if (["NG", "NOK", "FAIL", "F", "REJECT", "REJECTED", "BAD", "NO"].includes(token)) return "nok";
    const lim = parseTol(spec, tol);
    const n = num(v);
    if (n == null || !lim) return "";
    return n < lim.lo - 1e-9 || n > lim.hi + 1e-9 ? "nok" : "ok";
  };
  const autoRmk = (spec, tol, vals) => {
    const filled = vals.map((x) => String(x ?? "").trim()).filter(Boolean);
    if (!filled.length) return "";
    const lim = parseTol(spec, tol);
    let any = false;
    let ok = true;
    for (const v of filled) {
      const token = v.replace(/\s/g, "").toUpperCase();
      if (["OK", "PASS", "P", "GOOD", "ACCEPT", "ACCEPTED", "YES"].includes(token)) {
        any = true;
        continue;
      }
      if (["NG", "NOK", "FAIL", "F", "REJECT", "REJECTED", "BAD", "NO"].includes(token)) return "Not OK";
      const n = num(v);
      if (n == null || !lim) continue;
      any = true;
      if (n < lim.lo - 1e-9 || n > lim.hi + 1e-9) ok = false;
    }
    if (!any) return "";
    return ok ? "OK" : "Not OK";
  };
  const paintRow = (tr) => {
    const cells = [...tr.children];
    const acts = cells.filter((c) => c.classList.contains("act"));
    if (!acts.length) return;
    const spec = (cells.find((c) => c.classList.contains("spec")) || cells[2] || {}).innerText || "";
    const tol = (cells.find((c) => c.classList.contains("tol")) || cells[4] || {}).innerText || "";
    const vals = acts.map((c) => c.innerText.trim());
    acts.forEach((td) => {
      td.classList.remove("ok", "nok");
      const tone = actualClass(spec, tol, td.innerText);
      if (tone) td.classList.add(tone);
    });
    const rmk = cells.find((c) => c.classList.contains("rmk")) || cells[cells.length - 1];
    if (!rmk) return;
    const cur = (rmk.innerText || "").trim();
    if (cur === "" || cur === "OK" || cur === "Not OK") {
      rmk.textContent = autoRmk(spec, tol, vals);
    }
    rmk.classList.remove("ok", "nok");
    const txt = (rmk.innerText || "").trim();
    rmk.classList.toggle("nok", /not\s*ok/i.test(txt));
    rmk.classList.toggle("ok", /^ok$/i.test(txt));
  };
  const onEdit = (ev) => {
    const td = ev.target?.closest?.("td");
    if (!td) return;
    const tr = td.parentElement;
    if (!tr) return;
    const acts = [...tr.children].filter((c) => c.classList.contains("act"));
    if (!acts.length) return;
    // Data rows: paint when Spec, Tol, Actual, or Remarks change.
    if (!td.classList.contains("act") && !td.classList.contains("spec") && !td.classList.contains("tol") && !td.classList.contains("rmk")) {
      return;
    }
    paintRow(tr);
  };
  doc.addEventListener("input", onEdit, true);
  doc.addEventListener("keyup", onEdit, true);
  doc.addEventListener("paste", (ev) => setTimeout(() => onEdit(ev), 0), true);
  doc.querySelectorAll("table.data tr").forEach((tr) => {
    if ([...tr.children].some((c) => c.classList.contains("act"))) paintRow(tr);
  });
}

function enablePreviewEditing(frame) {
  try {
    const doc = frame.contentDocument;
    const win = frame.contentWindow;
    if (!doc || !win) return;
    const root = doc.getElementById("root") || doc.body;
    // Prefer cell-level editing so Spec/Tol/Actual input events fire (needed for live green/red).
    if (root) root.removeAttribute("contenteditable");
    doc.querySelectorAll("table.data td").forEach((el) => {
      if (el.closest(".bar")) return;
      el.setAttribute("contenteditable", "true");
    });
    doc.querySelectorAll("table.data span, .sheet span[contenteditable], td span").forEach((el) => {
      el.setAttribute("contenteditable", "true");
    });
    wireLiveTolerancePaint(doc);
    const mark = () => {
      state.previewDirty = true;
      state.dirty = true;
    };
    doc.addEventListener("input", mark, true);
    doc.addEventListener("keyup", mark, true);
    doc.addEventListener("paste", mark, true);

    const askParent = () => {
      try {
        window.postMessage({ type: "ie-save-pdf" }, "*");
      } catch (_error) {
        /* ignore */
      }
    };
    win.print = askParent;
    doc.querySelectorAll("button").forEach((btn) => {
      const label = String(btn.textContent || "").toLowerCase();
      if (!label.includes("print") && !label.includes("save pdf") && !label.includes("save")) return;
      btn.removeAttribute("onclick");
      btn.setAttribute("contenteditable", "false");
      btn.onclick = (event) => {
        event.preventDefault();
        event.stopPropagation();
        askParent();
      };
    });
  } catch (_error) {
    /* WebView may block access until document.write settles */
  }
}

function loadPreviewIntoFrame(frame, html) {
  const painted = augmentPreviewHtmlForEditing(html);
  return new Promise((resolve, reject) => {
    let settled = false;
    const finish = (error) => {
      if (settled) return;
      settled = true;
      if (error) reject(error);
      else resolve();
    };
    frame.onload = () => {
      try {
        const doc = frame.contentDocument;
        if (!doc) {
          finish(new Error("Preview frame is not editable on this device."));
          return;
        }
        doc.open();
        doc.write(painted);
        doc.close();
        // Same-origin document.write keeps contenteditable working on Android WebView
        // (blob: iframes are often opaque / not editable there).
        enablePreviewEditing(frame);
        state.previewDirty = false;
        finish();
      } catch (error) {
        finish(error);
      }
    };
    frame.src = "about:blank";
  });
}

async function refreshFormatPreview() {
  const wrap = $("formatPreviewWrap");
  const frame = $("formatPreview");
  if (!wrap || !frame) return;
  if (!state.job?.id || !usesHtmlTemplate()) {
    clearFormatPreview();
    return;
  }
  wrap.hidden = false;
  $("work")?.classList.add("html-format-mode");
  document.querySelector(".shell")?.classList.add("format-wide");
  const title = $("reportFormat").selectedOptions[0]?.textContent || state.formatSpec?.name || "Filled report";
  if ($("formatPreviewTitle")) $("formatPreviewTitle").textContent = title;
  const params = exportDownloadParams();
  const response = await fetch(`/api/jobs/${state.job.id}/incoming.html?${params.toString()}`, {
    credentials: "include",
  });
  if (!response.ok) {
    let message = response.statusText;
    try {
      const body = await response.json();
      message = typeof body.detail === "string" ? body.detail : body.detail?.message || message;
    } catch (_error) {
      /* keep status */
    }
    throw new Error(message || "Could not build filled format.");
  }
  const html = await response.text();
  if (state.previewUrl) {
    URL.revokeObjectURL(state.previewUrl);
    state.previewUrl = null;
  }
  await loadPreviewIntoFrame(frame, html);
}

function showWork(hasJob) {
  $("emptyState").hidden = hasJob;
  $("work").hidden = !hasJob;
  if ($("versionAside")) $("versionAside").hidden = !hasJob;
  if (!hasJob) {
    state.uploads = [];
    renderUploadVersions();
  }
}

function newReportJobNumber() {
  const tail = String(Math.floor(Math.random() * 900) + 100);
  const day = new Date().toISOString().slice(2, 10).replace(/-/g, "");
  return `RPT-${day}-${tail}`;
}

async function beginFilledUpload() {
  const id = $("reportFormat").value;
  if (!id) {
    toast("Choose the report format in the sidebar first.");
    $("reportFormat").focus();
    return;
  }
  if (!state.job || state.job.report_format !== id) {
    await chooseFormat(id);
  }
  openUpload("incoming", "current");
}

async function loadJobs(selectId) {
  state.jobs = await api("/api/jobs");
  const query = $("jobSearch").value.trim().toLowerCase();
  const list = $("jobList");
  list.replaceChildren();
  state.jobs
    .filter((job) => {
      const haystack = `${job.job_number} ${job.part_number} ${job.part_name}`.toLowerCase();
      return !query || haystack.includes(query);
    })
    .forEach((job) => {
      const item = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      if (state.job && state.job.id === job.id) button.classList.add("active");
      const title = document.createElement("strong");
      title.textContent = job.job_number;
      const meta = document.createElement("small");
      const when = job.report_date ? ` · ${job.report_date}` : "";
      meta.textContent = `${job.part_number || job.part_name || "No part"} · ${job.row_count} rows${when}`;
      button.append(title, meta);
      button.addEventListener("click", () => openJob(job.id));
      item.append(button);
      list.append(item);
    });
  if (selectId) await openJob(selectId);
}

async function openJob(id) {
  const payload = await api(`/api/jobs/${id}`);
  state.job = payload.job;
  state.rows = payload.rows;
  state.instruments = payload.instruments;
  state.uploads = payload.uploads || [];
  state.dirty = false;
  fillLists();
  fillJobForm();
  showWork(true);
  renderUploadVersions();
  await refreshFormatSpec();
  applyFormatChrome();
  refreshFilters();
  await loadJobs();
  if (usesHtmlTemplate()) await refreshFormatPreview();
}

function fillLists() {
  const names = $("instrumentNames");
  const ids = $("instrumentIds");
  names.replaceChildren();
  ids.replaceChildren();
  const seen = new Set();
  state.instruments.forEach((item) => {
    if (!seen.has(item.name)) {
      seen.add(item.name);
      const option = document.createElement("option");
      option.value = item.name;
      names.append(option);
    }
    if (item.asset_id) {
      const option = document.createElement("option");
      option.value = item.asset_id;
      ids.append(option);
    }
  });
}

async function saveReport() {
  const job = readJobForm();
  const rows = state.rows.map((row, index) => ({ ...row, sort_index: index }));
  const payload = await api(`/api/jobs/${state.job.id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ job, rows }),
  });
  state.job = payload.job;
  state.rows = payload.rows;
  state.dirty = false;
  fillJobForm();
  refreshFilters();
  await loadJobs();
  if (usesHtmlTemplate()) await refreshFormatPreview();
  toast("Report data saved.");
}

async function checkEntries() {
  const job = readJobForm();
  const payload = await api(`/api/jobs/${state.job.id}/check`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ job, rows: state.rows }),
  });
  const byKey = new Map(payload.rows.map((row, index) => [state.rows[index]._key, row]));
  state.rows.forEach((row) => {
    const checked = byKey.get(row._key);
    if (!checked) return;
    row.result = checked.result;
    row.reasons = checked.reasons;
    row.range_warning = checked.range_warning;
  });
  renderGrid();
  const counts = payload.counts;
  toast(`${counts.pass} correct, ${counts.fail} incorrect, ${counts.review} to check.`);
}

function scopeParams() {
  const scope = $("scope").value;
  const params = new URLSearchParams({ scope });
  if (scope === "page") {
    if ($("pageFilter").value === "all") throw new Error("Choose a page in the filter, then export.");
    params.set("page", $("pageFilter").value);
  }
  if (scope === "area") {
    if ($("areaFilter").value === "all") throw new Error("Choose a work area in the filter, then export.");
    params.set("work_area", $("areaFilter").value);
  }
  return params;
}

function rowsForExportScope(scope, pageValue, areaValue) {
  if (scope === "page" && pageValue !== "all") {
    const page = Number(pageValue);
    return state.rows.filter((row) => Number(row.page_no || 0) === page);
  }
  if (scope === "area" && areaValue !== "all") {
    const target = String(areaValue).trim().toLowerCase();
    return state.rows.filter((row) => String(row.work_area || "").trim().toLowerCase() === target);
  }
  return state.rows;
}

function exportDownloadParams() {
  const scope = $("scope").value;
  const pageValue = $("pageFilter").value;
  const areaValue = $("areaFilter").value;
  try {
    if (scope === "page" && pageValue === "all") throw new Error("Choose a page in the filter, then export.");
    if (scope === "area" && areaValue === "all") throw new Error("Choose a work area in the filter, then export.");
    if (rowsForExportScope(scope, pageValue, areaValue).length) {
      return scopeParams();
    }
    toast("No rows in that page or work area — exporting the full job.");
  } catch (error) {
    if (scope === "job") throw error;
  }
  return new URLSearchParams({ scope: "job" });
}

function deviceBridge() {
  return window.IEDevice || window.Android || window.IEAndroid || window.SmorxDevice || null;
}

function downloadNeedsDirectOpen() {
  const ua = navigator.userAgent || "";
  return /Android/i.test(ua) || /iPhone|iPad|iPod/i.test(ua) || /\bwv\b/i.test(ua);
}

function exportFileUrl(path, params) {
  return new URL(`/api/jobs/${state.job.id}/${path}?${params.toString()}`, window.location.href).href;
}

function exportLinkPayload(kind, params) {
  const body = { kind, scope: params.get("scope") || "job" };
  const page = params.get("page");
  const area = params.get("work_area");
  if (page) body.page = Number(page);
  if (area) body.work_area = area;
  return body;
}

function offerTabletDownload(tokenUrl, filename) {
  const bridge = deviceBridge();
  if (bridge && typeof bridge.downloadUrl === "function") {
    bridge.downloadUrl(tokenUrl);
    toast("Download started…");
    return;
  }
  state.downloadExport = { tokenUrl, filename, path: null, fullUrl: tokenUrl };
  $("downloadSave").textContent = `Save ${filename}`;
  $("downloadSave").disabled = false;
  $("downloadSave").hidden = false;
  $("downloadHelp").textContent =
    "Tap Save. The file opens or Samsung shows a download. Use ⋮ → Download or Save if it opens on screen, then press Back to return here. Check My Files → Download.";
  $("downloadDialog").showModal();
}

function showPdfSaveHelp(filename) {
  $("downloadHelp").innerHTML =
    "<strong>PDF is on screen</strong> (not saved yet). On that screen tap <strong>⋮</strong> (menu) → <strong>Download</strong> or <strong>Save</strong>. " +
    "Find it in <strong>My Files → Download</strong> or <strong>Documents</strong>.";
  $("downloadSave").hidden = true;
  toast(`Open My Files → Download to see ${filename}`);
}

function filenameFromDisposition(header, fallback) {
  const match = String(header || "").match(/filename="([^"]+)"/);
  return match ? match[1] : fallback;
}

function closeDownloadDialogSafe() {
  const dialog = $("downloadDialog");
  if (!dialog) return;
  try {
    if (typeof dialog.open === "boolean" ? dialog.open : dialog.hasAttribute("open")) dialog.close();
  } catch (_error) {
    /* already closed */
  }
}

async function deliverExportBlob(blob, filename) {
  const bridge = deviceBridge();
  const type =
    blob.type ||
    (filename.endsWith(".pdf")
      ? "application/pdf"
      : filename.endsWith(".xlsx")
        ? "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        : "application/octet-stream");
  // Skip base64 saveFile for large PDFs — Android binder drops big JavascriptInterface args.
  const tooBigForBridge = blob.size > 350000;
  if (bridge && typeof bridge.saveFile === "function" && !tooBigForBridge) {
    const base64 = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result).split(",")[1] || "");
      reader.onerror = () => reject(reader.error);
      reader.readAsDataURL(blob);
    });
    bridge.saveFile(base64, filename, type);
    closeDownloadDialogSafe();
    toast(`Saved ${filename}`);
    return;
  }
  const file = new File([blob], filename, { type });
  if (navigator.share) {
    try {
      if (!navigator.canShare || navigator.canShare({ files: [file] })) {
        await navigator.share({ files: [file], title: filename });
        $("downloadHelp").textContent =
          "If you picked My Files or Downloads, open the My Files app and check the Download folder.";
        $("downloadSave").hidden = false;
        toast("Saved — open My Files → Download");
        return;
      }
    } catch (shareError) {
      if (shareError?.name === "AbortError") return;
    }
  }
  const blobUrl = URL.createObjectURL(blob);
  const isPdf = filename.endsWith(".pdf");
  if (isPdf) {
    window.open(blobUrl, "_blank", "noopener");
    showPdfSaveHelp(filename);
    setTimeout(() => URL.revokeObjectURL(blobUrl), 300000);
    return;
  }
  const link = document.createElement("a");
  link.href = blobUrl;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(blobUrl), 120000);
  $("downloadDialog").close();
  toast(`Saved ${filename} — check My Files → Download`);
}

function saveExportFromTap() {
  const job = state.downloadExport;
  const url = job?.tokenUrl || job?.fullUrl || job?.path;
  if (!url) return;
  const bridge = deviceBridge();
  if (bridge && typeof bridge.downloadUrl === "function") {
    bridge.downloadUrl(url);
    toast("Download started…");
    $("downloadDialog").close();
    return;
  }
  // Navigate in the same tap. Waiting for fetch first makes Samsung ignore Share and downloads.
  window.location.assign(url);
}

async function saveFilledPdf() {
  if (!state.job?.id) throw new Error("Open a job first.");
  // HTML formats can still export from filled template even if grid rows were cleared.
  if (!state.rows.length && !usesHtmlTemplate()) {
    throw new Error("This job has no rows to export.");
  }
  const label = $("reportFormat").selectedOptions[0]?.textContent || state.job.part_number || "report";
  const filename = `${String(label).replace(/[\\/:*?"<>|]+/g, "_")}.pdf`;
  if (state.dirty) {
    try {
      await saveReport();
    } catch (_error) {
      /* still try export with last saved data */
    }
  }
  // Always push the visible edited sheet so downloads match what the user typed on APK/web.
  if (usesHtmlTemplate() && state.job?.report_format !== "tata_mechanical") {
    try {
      await persistPreviewHtml();
    } catch (error) {
      throw new Error(error.message || "Could not save your edits before PDF.");
    }
  }
  const params = exportDownloadParams();
  const bridge = deviceBridge();

  // APK path: DownloadManager + signed URL (works for large PDFs). Web keeps blob download.
  if (bridge && typeof bridge.downloadUrl === "function") {
    const linkPayload = await api(`/api/jobs/${state.job.id}/export-link`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(exportLinkPayload("incoming.pdf", params)),
    });
    const safeName = filename.replace(/[^\w.\-]+/g, "_") || "report.pdf";
    const tokenPath = String(linkPayload.path || "").replace(/\/[^/]+$/, `/${encodeURIComponent(safeName)}`);
    const tokenUrl = new URL(tokenPath, window.location.href).href;
    bridge.downloadUrl(tokenUrl);
    closeDownloadDialogSafe();
    toast("Saving to Downloads…");
    return;
  }

  const url = `/api/jobs/${state.job.id}/incoming.pdf?${params.toString()}`;
  const response = await fetch(url, { credentials: "include" });
  if (!response.ok) {
    let message = response.statusText;
    try {
      const body = await response.json();
      message = typeof body.detail === "string" ? body.detail : body.detail?.message || message;
    } catch (_error) {
      /* keep status */
    }
    throw new Error(message || "PDF build failed.");
  }
  const blob = await response.blob();
  await deliverExportBlob(blob, filename);
}

async function download(path, fallback) {
  if (!state.job?.id) throw new Error("Open a job first.");
  if (!state.rows.length) throw new Error("This job has no rows to export.");
  const formatId = $("reportFormat").value;
  if (formatId && state.job.report_format !== formatId) {
    await chooseFormat(formatId);
  }
  if (state.dirty) await saveReport();
  if (usesHtmlTemplate() && state.job?.report_format !== "tata_mechanical" && (path === "incoming.pdf" || path === "incoming.xlsx")) {
    try {
      await persistPreviewHtml();
    } catch (error) {
      throw new Error(error.message || "Could not save your edits before download.");
    }
  }
  const params = exportDownloadParams();
  const url = `/api/jobs/${state.job.id}/${path}?${params.toString()}`;

  if (downloadNeedsDirectOpen()) {
    const bridge = deviceBridge();
    // Prefer DownloadManager on APK — base64 saveFile fails on large filled PDFs.
    if (bridge && typeof bridge.downloadUrl === "function") {
      const linkPayload = await api(`/api/jobs/${state.job.id}/export-link`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(exportLinkPayload(path, params)),
      });
      const safeName = String(fallback || path).replace(/[^\w.\-]+/g, "_");
      const tokenPath = String(linkPayload.path || "").replace(/\/[^/]+$/, `/${encodeURIComponent(safeName)}`);
      const tokenUrl = new URL(tokenPath, window.location.href).href;
      bridge.downloadUrl(tokenUrl);
      toast("Saving to Downloads…");
      return;
    }
    const linkPayload = await api(`/api/jobs/${state.job.id}/export-link`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(exportLinkPayload(path, params)),
    });
    const tokenUrl = new URL(linkPayload.path, window.location.href).href;
    offerTabletDownload(tokenUrl, fallback);
    return;
  }

  const response = await fetch(url, { credentials: "include" });
  if (!response.ok) {
    let message = response.statusText;
    try {
      const body = await response.json();
      message = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch (_error) {
      /* keep status text */
    }
    throw new Error(message);
  }
  const blob = await response.blob();
  const header = response.headers.get("content-disposition") || "";
  const match = header.match(/filename="([^"]+)"/);
  const blobUrl = URL.createObjectURL(blob);
  const fileName = match ? match[1] : fallback;
  if (path === "incoming.html" || fileName.endsWith(".html")) {
    window.open(blobUrl, "_blank", "noopener");
    toast("Report opened — use Print in the browser to save as PDF.");
    setTimeout(() => URL.revokeObjectURL(blobUrl), 300000);
    return;
  }
  const link = document.createElement("a");
  link.href = blobUrl;
  link.download = fileName;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(link.href);
}

function openUpload(purpose, target) {
  state.uploadPurpose = purpose;
  state.uploadTarget = target;
  $("uploadTitle").textContent = purpose === "incoming" ? "Upload filled incoming sheet" : purpose === "filled" ? "Upload filled report" : "Upload inspection report";
  $("uploadHint").textContent = purpose === "incoming"
    ? "Upload a photo or PDF of the same report format. This fill replaces the previous one — header, keys, and Actual values (pen or computerized). Older uploads stay as versions on the right."
    : purpose === "plan"
    ? "Read the printed Sl no, Dim, Tol, and Instrument. Leave Actual (T/W) and Actual (F/W) blank."
    : "Photograph the filled table. Printed Sl numbers usually read. Neat block digits often read. Cursive pen stays blank for you to type.";
  $("uploadFile").value = "";
  $("dropLabel").textContent = "Drop a PDF or photo here, or click to choose";
  $("uploadDialog").showModal();
}

async function submitUpload(event) {
  event.preventDefault();
  const file = $("uploadFile").files[0];
  if (!file) {
    toast("Choose a PDF or image first.");
    return;
  }
  $("uploadSubmit").disabled = true;
  $("uploadSubmit").textContent = "Reading…";
  try {
    await runIncomingUpload(file, $("reportFormat").value, false);
  } catch (error) {
    if (error instanceof ApiError && error.status === 409 && error.detail?.code === "format_mismatch") {
      $("uploadDialog").close();
      openFormatMismatch(error.detail, file);
      return;
    }
    toast(error.message);
  } finally {
    $("uploadSubmit").disabled = false;
    $("uploadSubmit").textContent = "Read and fill";
  }
}

async function runIncomingUpload(file, formatId, forceFormat) {
  const body = new FormData();
  body.append("file", file);
  body.append("purpose", state.uploadPurpose);
  body.append("replace", $("replaceValues").checked ? "true" : "false");
  if (state.uploadPurpose === "incoming") body.append("format_id", formatId || "");
  body.append("force_format", forceFormat ? "true" : "false");
  const endpoint = state.uploadTarget === "new" || !state.job ? "/api/upload" : `/api/jobs/${state.job.id}/upload`;
  const payload = await api(endpoint, { method: "POST", body });
  $("uploadDialog").close();
  if ($("formatMismatchDialog").open) $("formatMismatchDialog").close();
  state.pendingUpload = null;
  state.job = payload.job;
  state.rows = payload.rows;
  state.uploads = payload.uploads || [];
  state.dirty = false;
  await refreshFormatSpec();
  if (payload.instruments) state.instruments = payload.instruments;
  else state.instruments = await api("/api/instruments");
  fillLists();
  fillJobForm();
  showWork(true);
  applyFormatChrome();
  refreshFilters();
  renderUploadVersions();
  renderSummary(payload.summary);
  await loadJobs();
  const summary = payload.summary;
  const when = payload.job?.report_date ? ` Date: ${payload.job.report_date}.` : "";
  const ver = summary.version ? ` Version ${summary.version}.` : "";
  toast(`Filled ${summary.filled_cells || 0} cells.${ver}${when} Previous fill replaced.`);
}

function renderUploadVersions() {
  const aside = $("versionAside");
  const list = $("uploadVersionList");
  const shell = document.querySelector(".shell");
  if (!aside || !list) return;
  const uploads = state.uploads || [];
  aside.hidden = !state.job;
  shell?.classList.toggle("show-versions", Boolean(state.job));
  list.replaceChildren();
  if (!uploads.length) {
    const empty = document.createElement("li");
    empty.className = "version-empty";
    empty.textContent = "No uploads yet — upload a filled sheet to create Version 1.";
    list.append(empty);
    return;
  }
  uploads.forEach((item) => {
    const li = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = item.current ? "version-item current" : "version-item";
    const title = document.createElement("strong");
    title.textContent = `Version ${item.version}${item.current ? " · current" : ""}`;
    const meta = document.createElement("small");
    const when = item.created_at ? new Date(item.created_at).toLocaleString() : "";
    const filled = item.filled_cells != null ? `${item.filled_cells} cells` : "";
    meta.textContent = [item.filename, filled, when].filter(Boolean).join(" · ");
    button.append(title, meta);
    button.addEventListener("click", () => {
      window.open(`/api/uploads/${item.id}/file`, "_blank", "noopener");
    });
    li.append(button);
    list.append(li);
  });
}

function openFormatMismatch(detail, file) {
  state.pendingUpload = { file, detail };
  $("formatMismatchMessage").textContent =
    detail.message ||
    `This sheet looks like “${detail.detected_name || detail.detected_id}”, not “${detail.selected_name || detail.selected_id}”.`;
  const select = $("formatMismatchSelect");
  select.replaceChildren();
  const source = $("reportFormat");
  [...source.options]
    .filter((option) => option.value)
    .forEach((option) => select.append(new Option(option.textContent, option.value)));
  const preferred = detail.detected_id || detail.selected_id || "";
  if ([...select.options].some((option) => option.value === preferred)) select.value = preferred;
  $("formatMismatchDialog").showModal();
}

async function continueFormatMismatch() {
  const pending = state.pendingUpload;
  if (!pending?.file) {
    $("formatMismatchDialog").close();
    return;
  }
  const formatId = $("formatMismatchSelect").value;
  if (!formatId) {
    toast("Select the correct format first.");
    return;
  }
  const btn = $("formatMismatchContinue");
  btn.disabled = true;
  btn.textContent = "Reading…";
  try {
    $("reportFormat").value = formatId;
    await chooseFormat(formatId);
    await runIncomingUpload(pending.file, formatId, true);
  } catch (error) {
    toast(error.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Use this format and fill";
  }
}

function renderSummary(summary) {
  const node = $("ocrSummary");
  if (!summary) {
    node.hidden = true;
    return;
  }
  node.hidden = false;
  node.replaceChildren();
  const title = document.createElement("h3");
  title.textContent = "OCR review";
  node.append(title);
  const line = document.createElement("p");
  const counts = summary.counts || {};
  line.textContent = `${summary.pages || 1} page(s). ${summary.matched || 0} rows matched, ${summary.created_rows || 0} added, ${summary.filled_cells || 0} cells filled. ${counts.fail || 0} out of range, ${counts.boundary || 0} on limit, ${(counts.missed || 0) + (counts.incomplete || 0)} missed.`;
  node.append(line);
  const lists = [
    ["Left blank — type these", summary.left_blank],
    ["Incorrect", summary.out_of_tolerance],
    ["Check the reading", summary.needs_review],
    ["Outside instrument range", summary.outside_instrument_range],
    ["Kept what was already typed", summary.conflicts_kept],
    ["Notes", summary.warnings],
  ];
  lists.forEach(([label, items]) => {
    if (!items || !items.length) return;
    const heading = document.createElement("strong");
    heading.textContent = label;
    const list = document.createElement("ul");
    items.slice(0, 12).forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      list.append(li);
    });
    node.append(heading, list);
  });
}

function renderPills() {
  $("pills").replaceChildren();
}

function whoLabel(user) {
  if (user.header_label) return user.header_label;
  if (user.role === "client_admin") return "Admin";
  if (user.role === "super_admin") return user.role_label || "Super admin";
  const u = (user.username || "").toLowerCase();
  const d = (user.display_name || "").toLowerCase();
  if (u === "mordhwaj" || d === "mordhwaj") return "Admin";
  return user.role_label || "Admin";
}

function makePill(text, good) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = `pill ${good ? "good" : "bad"}`;
  button.textContent = text;
  return button;
}

async function loadStatus() {
  state.status = await api("/api/status");
  renderPills();
  $("settingsForm").elements.anthropic_model.value = state.status.anthropic.model || "claude-sonnet-5-5";
}

function renderGages() {
  const list = $("gageList");
  list.replaceChildren();
  state.instruments.forEach((item) => {
    const row = document.createElement("div");
    row.className = "gage-row";
    const name = document.createElement("span");
    name.textContent = item.name;
    const asset = document.createElement("span");
    asset.textContent = item.asset_id || "—";
    const range = document.createElement("span");
    range.textContent = item.range_min == null ? "any range" : `${item.range_min}–${item.range_max} ${item.unit || ""}`;
    range.style.gridColumn = "span 3";
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "Remove";
    remove.addEventListener("click", async () => {
      await api(`/api/instruments/${item.id}`, { method: "DELETE" });
      state.instruments = await api("/api/instruments");
      fillLists();
      renderGages();
      renderGrid();
    });
    row.append(name, asset, range, remove);
    list.append(row);
  });
}

function addBalloon() {
  const page = $("pageFilter").value === "all" ? 1 : Number($("pageFilter").value);
  const area = $("areaFilter").value === "all" ? "" : $("areaFilter").value;
  state.rows.push({
    id: null,
    page_no: page,
    work_area: area,
    balloon_no: String(state.rows.length + 1),
    characteristic: "",
    nominal: "",
    tol_plus: null,
    tol_minus: null,
    unit: "mm",
    instrument: "",
    instrument_id: "",
    m1: "",
    m2: "",
    m3: "",
    m4: "",
    m5: "",
    m6: "",
    m7: "",
    m8: "",
    m9: "",
    m10: "",
    tol_text: "",
    m1_confident: true,
    m2_confident: true,
    m1_source: "manual",
    m2_source: "manual",
    sheet_result: "",
    ocr_note: "",
    _key: `new-${newRowKey()}`,
  });
  state.dirty = true;
  refreshFilters();
}

function wire() {
  $("jobSearch").addEventListener("input", () => loadJobs());
  $("newJobBtn").addEventListener("click", () => $("jobDialog").showModal());
  $("jobCancel").addEventListener("click", () => $("jobDialog").close());
  $("jobDialogForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.target;
    try {
      const job = await api("/api/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          job_number: form.job_number.value.trim(),
          part_number: form.part_number.value.trim(),
          part_name: form.part_name.value.trim(),
          revision: form.revision.value.trim(),
        }),
      });
      form.reset();
      $("jobDialog").close();
      await loadJobs(job.id);
    } catch (error) {
      toast(error.message);
    }
  });
  $("saveBtn").addEventListener("click", () => saveReport().catch((error) => toast(error.message)));
  $("checkBtn").addEventListener("click", () => checkEntries().catch((error) => toast(error.message)));
  $("addRowBtn").addEventListener("click", addBalloon);
  $("pageFilter").addEventListener("change", () => renderGrid());
  $("areaFilter").addEventListener("change", () => renderGrid());
  const runSavePdf = () => {
    toast("Preparing PDF…");
    saveFilledPdf().catch((error) => toast(error.message || "Could not save PDF."));
  };
  pdfExportBtn()?.addEventListener("click", (event) => {
    event.preventDefault();
    const named = isNamedFormat();
    const label = $("reportFormat").selectedOptions[0]?.textContent || "report";
    if (usesHtmlTemplate()) {
      runSavePdf();
      return;
    }
    const name = named ? `${label}.pdf` : "report.pdf";
    download(named ? "incoming.pdf" : "blank.pdf", name).catch((error) => toast(error.message));
  });
  $("formatPreviewRefresh")?.addEventListener("click", () => {
    refreshFormatPreview().catch((error) => toast(error.message));
  });
  $("formatPreviewPrint")?.addEventListener("click", (event) => {
    event.preventDefault();
    runSavePdf();
  });
  window.addEventListener("message", (event) => {
    if (event?.data?.type !== "ie-save-pdf") return;
    runSavePdf();
  });
  $("xlsxBtn").addEventListener("click", () => {
    const named = isNamedFormat();
    const name = named ? `${$("reportFormat").selectedOptions[0].textContent}.xlsx` : "inspection.xlsx";
    download(named ? "incoming.xlsx" : "export.xlsx", name).catch((error) => toast(error.message));
  });
  $("formatUploadBtn").addEventListener("click", () => beginFilledUpload().catch((error) => toast(error.message)));
  $("sidebarUploadBtn").addEventListener("click", () => beginFilledUpload().catch((error) => toast(error.message)));
  $("reportFormat").addEventListener("change", () => chooseFormat($("reportFormat").value).catch((error) => toast(error.message)));
  loadFormatOptions().catch(() => {});
  $("uploadCancel").addEventListener("click", () => $("uploadDialog").close());
  $("downloadClose").addEventListener("click", () => $("downloadDialog").close());
  $("downloadSave").addEventListener("click", () => saveExportFromTap().catch((error) => toast(error.message)));
  $("uploadForm").addEventListener("submit", submitUpload);
  $("formatMismatchCancel").addEventListener("click", () => {
    state.pendingUpload = null;
    $("formatMismatchDialog").close();
  });
  $("formatMismatchContinue").addEventListener("click", () => {
    continueFormatMismatch().catch((error) => toast(error.message));
  });
  $("uploadFile").addEventListener("change", () => {
    const file = $("uploadFile").files[0];
    $("dropLabel").textContent = file ? file.name : "Drop a PDF or photo here, or click to choose";
  });
  $("dropZone").addEventListener("dragover", (event) => event.preventDefault());
  $("dropZone").addEventListener("drop", (event) => {
    event.preventDefault();
    if (event.dataTransfer.files[0]) {
      $("uploadFile").files = event.dataTransfer.files;
      $("dropLabel").textContent = event.dataTransfer.files[0].name;
    }
  });
  $("settingsBtn").addEventListener("click", () => $("settingsDialog").showModal());
  $("settingsClose").addEventListener("click", () => $("settingsDialog").close());
  $("settingsForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.target;
    await api("/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        anthropic_api_key: form.anthropic_api_key.value.trim(),
        anthropic_model: form.anthropic_model.value.trim(),
      }),
    });
    form.anthropic_api_key.value = "";
    $("settingsDialog").close();
    await loadStatus();
    toast("API key saved on this server.");
  });
  $("gagesBtn").addEventListener("click", async () => {
    state.instruments = await api("/api/instruments");
    fillLists();
    renderGages();
    $("gageDialog").showModal();
  });
  $("gageClose").addEventListener("click", () => $("gageDialog").close());
  $("gageForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.target;
    try {
      await api("/api/instruments", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: form.name.value.trim(),
          asset_id: form.asset_id.value.trim(),
          range_min: form.range_min.value.trim(),
          range_max: form.range_max.value.trim(),
          unit: form.unit.value.trim(),
        }),
      });
      form.name.value = "";
      form.asset_id.value = "";
      form.range_min.value = "";
      form.range_max.value = "";
      state.instruments = await api("/api/instruments");
      fillLists();
      renderGages();
      renderGrid();
    } catch (error) {
      toast(error.message);
    }
  });
  $("deleteJobBtn").addEventListener("click", async () => {
    if (!state.job) return;
    if (!confirm(`Delete ${state.job.job_number}?`)) return;
    await api(`/api/jobs/${state.job.id}`, { method: "DELETE" });
    state.job = null;
    state.rows = [];
    state.uploads = [];
    state.formatSpec = null;
    state.dirty = false;
    clearFormatPreview();
    $("reportFormat").value = "";
    showWork(false);
    await loadJobs();
    toast("Job deleted. Choose a format again to start fresh.");
  });
  $("jobForm").addEventListener("input", () => {
    state.dirty = true;
  });
  window.addEventListener("beforeunload", (event) => {
    if (!state.dirty) return;
    event.preventDefault();
    event.returnValue = "";
  });
}

function nativeDeviceFromApk() {
  try {
    const bridge = deviceBridge();
    if (!bridge) return null;
    const infoFn = bridge.getDeviceInfo || bridge.info || bridge.getDevice;
    if (typeof infoFn === "function") {
      const raw = infoFn.call(bridge);
      return typeof raw === "string" ? JSON.parse(raw) : raw;
    }
    const serial = typeof bridge.getSerial === "function" ? bridge.getSerial() : "";
    const model = typeof bridge.getModel === "function" ? bridge.getModel() : "";
    if (!serial && !model) return null;
    return {
      device_id: serial || model,
      serial,
      device_name: typeof bridge.getDeviceName === "function" ? bridge.getDeviceName() : "Tablet",
      model,
      platform: "Android",
    };
  } catch (_error) {
    return null;
  }
}

async function detectDevice() {
  try {
    const device = nativeDeviceFromApk() || (await api("/api/device"));
    state.device = device;
    $("deviceLine").textContent = `This device: ${device.device_name} · ${device.device_id}`;
    const check = await api("/api/license/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(device),
    });
    $("licenseNote").textContent = check.message;
    $("loginFields").hidden = check.matched && check.status === "pending";
  } catch (error) {
    $("licenseNote").textContent = error.message;
  }
}

function showLogin() {
  state.user = null;
  state.forcePassword = false;
  const dialog = $("passwordDialog");
  if (dialog?.open) dialog.close();
  $("loginScreen").hidden = false;
  $("app").hidden = true;
  $("loginError").hidden = true;
  detectDevice();
}

function openPasswordChange(user, forced) {
  state.user = user;
  state.forcePassword = Boolean(forced);
  $("loginScreen").hidden = true;
  $("app").hidden = Boolean(forced);
  const form = $("passwordForm");
  form.reset();
  $("passwordError").hidden = true;
  $("passwordHint").textContent = forced
    ? "Your administrator provided a temporary password. Set a new password before continuing."
    : "Enter your current password, then set a new password.";
  $("passwordCancel").hidden = Boolean(forced);
  $("passwordSignOut").hidden = !forced;
  const dialog = $("passwordDialog");
  if (!dialog.open) dialog.showModal();
}

async function loadFormatOptions() {
  const formats = await api("/api/report-formats");
  const select = $("reportFormat");
  const current = state.job?.report_format || select.value;
  select.replaceChildren();
  const placeholder = new Option("Choose report format…", "");
  placeholder.disabled = true;
  placeholder.selected = !current;
  select.append(placeholder);
  formats.forEach((item) => {
    select.append(new Option(item.name, item.id));
  });
  select.value = [...select.options].some((option) => option.value === current) ? current : "";
}

async function chooseFormat(id) {
  if (!id) {
    if (state.job) {
      state.job.report_format = "";
      state.dirty = true;
    }
    applyFormatChrome();
    renderGrid();
    return;
  }
  if (!state.job) {
    const created = await api("/api/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job_number: newReportJobNumber(), report_format: id }),
    });
    await openJob(created.id);
  }
  state.job.report_format = id;
  state.dirty = true;
  const formats = await api("/api/report-formats");
  const spec = formats.find((item) => item.id === id);
  if (!spec) {
    throw new Error(
      `Format "${id}" is not on the server. Deploy app/html_formats.json and incoming_formats on ie-ctq, then refresh.`,
    );
  }
  state.formatSpec = spec;
  state.rows = spec.rows.map((row) => ({ ...row, id: null, _key: `new-${newRowKey()}` }));
  state.job.part_number = spec.part_number;
  state.job.part_name = spec.part_name;
  state.job.company_name = spec.company || state.job.company_name;
  if (id === "tata_mechanical") {
    // Keep Word Location (ECity/Vemagal); brand is the format name, not the Location cell.
    state.job.company_name = state.job.company_name || "ECity/Vemagal";
    // Inspection Report No stays IE-R-02 from template — not HQA-TMP12.
    state.job.doc_number = state.job.doc_number && !String(state.job.doc_number).toUpperCase().startsWith("HQA-TMP")
      ? state.job.doc_number
      : "IE-R-02";
  }
  state.job.customer = spec.customer || state.job.customer;
  if (spec.form_no && id !== "tata_mechanical") {
    state.job.doc_number = `${spec.form_no} ${spec.form_rev || ""} ${spec.form_date || ""}`.trim();
  }
  fillJobForm();
  applyFormatChrome();
  refreshFilters();
  const rows = state.rows.map((row, index) => ({ ...row, sort_index: index }));
  const saved = await api(`/api/jobs/${state.job.id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ job: state.job, rows }),
  });
  state.job = saved.job;
  state.rows = saved.rows;
  state.dirty = false;
  await loadJobs(state.job.id);
  toast(`${spec.name} ready. Upload a filled sheet — values replace the previous fill; logs stay on the right.`);
}

function showApp(user) {
  state.user = user;
  $("loginScreen").hidden = true;
  $("app").hidden = false;
  $("who").textContent = whoLabel(user);
  $("clientsBtn").hidden = user.role !== "super_admin";
  $("settingsBtn").hidden = user.role !== "super_admin";
  $("usersBtn").hidden = user.role !== "client_admin";
  loadFormatOptions().catch(() => {});
}

async function boot() {
  detectDevice();
  try {
    const user = await api("/api/me");
    if (user.must_change_password) {
      openPasswordChange(user, true);
      return;
    }
    showApp(user);
  } catch (_error) {
    showLogin();
    return;
  }
  try {
    await loadStatus();
    await loadJobs();
    if (state.user.role === "super_admin") {
      const sample = state.jobs.find((job) => job.job_number === "SAMPLE-2407");
      if (sample) return openJob(sample.id);
    }
    if (state.jobs[0]) return openJob(state.jobs[0].id);
  } catch (error) {
    toast(error.message);
  }
}

function accessRow(title, meta, onRemove) {
  const row = document.createElement("div");
  row.className = "access-row";
  const text = document.createElement("div");
  const strong = document.createElement("strong");
  strong.textContent = title;
  const small = document.createElement("small");
  small.textContent = meta;
  text.append(strong, document.createElement("br"), small);
  const remove = document.createElement("button");
  remove.type = "button";
  remove.textContent = "Remove";
  remove.addEventListener("click", onRemove);
  row.append(text, remove);
  return row;
}

async function renderClients() {
  const [clients, tablets] = await Promise.all([api("/api/clients"), api("/api/tablets")]);
  const list = $("clientList");
  list.replaceChildren();
  if (!clients.length) {
    list.textContent = "No clients yet.";
    return;
  }
  clients.forEach((client) => {
    const card = document.createElement("section");
    card.className = "client-card";
    const head = document.createElement("div");
    head.className = "client-head access-row";
    const title = document.createElement("strong");
    title.textContent = client.name;
    const removeClient = document.createElement("button");
    removeClient.type = "button";
    removeClient.textContent = "Remove";
    removeClient.addEventListener("click", async () => {
      if (!confirm(`Remove ${client.name} and that client's reports?`)) return;
      await api(`/api/clients/${client.id}`, { method: "DELETE" });
      await renderClients();
    });
    head.append(title, removeClient);
    card.append(head);

    const admins = Array.isArray(client.admins) && client.admins.length
      ? client.admins
      : (client.admin_username ? [{ id: 0, username: client.admin_username, display_name: client.admin_name || "" }] : []);
    if (!admins.length) {
      const user = document.createElement("div");
      user.className = "bind-row";
      const userLabel = document.createElement("span");
      userLabel.className = "bind-label";
      userLabel.textContent = "Admin";
      const userFields = document.createElement("div");
      userFields.className = "bind-fields user-only";
      const userValue = document.createElement("span");
      userValue.textContent = "No admin";
      userFields.append(userValue);
      user.append(userLabel, userFields);
      card.append(user);
    }
    admins.forEach((admin) => {
      const row = document.createElement("div");
      row.className = "bind-row";
      const label = document.createElement("span");
      label.className = "bind-label";
      label.textContent = "Admin";
      const fields = document.createElement("div");
      fields.className = "bind-fields user-only";
      const value = document.createElement("span");
      const name = admin.display_name && admin.display_name !== admin.username ? `${admin.display_name} · ` : "";
      value.textContent = `${name}${admin.username} · Admin`;
      fields.append(value);
      if (admin.id && admins.length > 1) {
        const remove = document.createElement("button");
        remove.type = "button";
        remove.textContent = "Remove";
        remove.addEventListener("click", async () => {
          try {
            await api(`/api/clients/${client.id}/admins/${admin.id}`, { method: "DELETE" });
            await renderClients();
          } catch (error) {
            toast(error.message);
          }
        });
        fields.append(remove);
      }
      row.append(label, fields);
      card.append(row);
    });

    const addAdmin = document.createElement("div");
    addAdmin.className = "bind-row";
    const addAdminLabel = document.createElement("span");
    addAdminLabel.className = "bind-label";
    addAdminLabel.textContent = "Admin";
    const addAdminFields = document.createElement("div");
    addAdminFields.className = "admin-add";
    const adminName = document.createElement("input");
    adminName.placeholder = "Admin name";
    const adminUsername = document.createElement("input");
    adminUsername.placeholder = "Username";
    const adminPassword = document.createElement("input");
    adminPassword.type = "password";
    adminPassword.placeholder = "Password";
    const saveAdmin = document.createElement("button");
    saveAdmin.type = "button";
    saveAdmin.className = "solid";
    saveAdmin.textContent = "Add admin";
    saveAdmin.addEventListener("click", async () => {
      try {
        await api(`/api/clients/${client.id}/admins`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            display_name: adminName.value.trim(),
            username: adminUsername.value.trim(),
            password: adminPassword.value,
          }),
        });
        await renderClients();
        toast("Admin added.");
      } catch (error) {
        toast(error.message);
      }
    });
    addAdminFields.append(adminName, adminUsername, adminPassword, saveAdmin);
    addAdmin.append(addAdminLabel, addAdminFields);
    card.append(addAdmin);

    const devices = tablets.filter((item) => item.client_id === client.id);
    devices.forEach((tablet) => {
      const row = document.createElement("div");
      row.className = "bind-row";
      const label = document.createElement("span");
      label.className = "bind-label";
      label.textContent = "Device";
      const fields = document.createElement("div");
      fields.className = "bind-fields";
      const detail = [tablet.name, tablet.model, tablet.device_id.startsWith("MODEL") ? "" : tablet.device_id]
        .filter(Boolean)
        .join(" · ");
      const value = document.createElement("span");
      value.textContent = `${detail} · ${TABLET_STATUS[tablet.status] || tablet.status}`;
      value.style.gridColumn = "1 / span 3";
      const actions = document.createElement("div");
      actions.className = "access-actions";
      if (tablet.status === "registered" || tablet.status === "pending") {
        const approve = document.createElement("button");
        approve.type = "button";
        approve.className = "solid";
        approve.textContent = "Approve";
        approve.addEventListener("click", async () => {
          await api(`/api/tablets/${tablet.id}/approve`, { method: "POST" });
          await renderClients();
        });
        actions.append(approve);
      }
      const remove = document.createElement("button");
      remove.type = "button";
      remove.textContent = "Remove";
      remove.addEventListener("click", async () => {
        await api(`/api/tablets/${tablet.id}`, { method: "DELETE" });
        await renderClients();
      });
      actions.append(remove);
      fields.append(value, actions);
      row.append(label, fields);
      card.append(row);
    });

    const extra = document.createElement("div");
    extra.className = "bind-row";
    const extraLabel = document.createElement("span");
    extraLabel.className = "bind-label";
    extraLabel.textContent = devices.length ? "" : "Device";
    const extraButton = document.createElement("button");
    extraButton.type = "button";
    extraButton.className = "text-action";
    extraButton.textContent = devices.length ? "Add another device for this user" : "Add device";
    extraButton.addEventListener("click", () => {
      extra.replaceWith(deviceFields(client));
    });
    extra.append(extraLabel, extraButton);
    card.append(extra);
    list.append(card);
  });
}

function deviceFields(client) {
  const add = document.createElement("div");
  add.className = "bind-row";
  const addLabel = document.createElement("span");
  addLabel.className = "bind-label";
  addLabel.textContent = "Device";
  const addFields = document.createElement("div");
  addFields.className = "device-add";
  const name = document.createElement("input");
  name.placeholder = `Another device for ${client.name}`;
  const model = document.createElement("input");
  model.placeholder = "Model";
  const serial = document.createElement("input");
  serial.placeholder = "Serial number";
  const save = document.createElement("button");
  save.type = "button";
  save.className = "solid";
  save.textContent = "Add device";
  save.addEventListener("click", async () => {
    try {
      await api("/api/tablets", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          client_id: client.id,
          name: name.value.trim(),
          model: model.value.trim(),
          device_id: serial.value.trim(),
        }),
      });
      await renderClients();
    } catch (error) {
      toast(error.message);
    }
  });
  addFields.append(name, model, serial, save);
  add.append(addLabel, addFields);
  return add;
}

async function renderUsers() {
  const users = await api("/api/users");
  const list = $("userList");
  list.replaceChildren();
  if (!users.length) {
    list.textContent = "No users yet.";
    return;
  }
  users.forEach((user) => {
    list.append(accessRow(user.display_name || user.username, `${user.username} · ${user.role_label}`, async () => {
      await api(`/api/users/${user.id}`, { method: "DELETE" });
      await renderUsers();
    }));
  });
}

wire();
$("reloadAppBtn").addEventListener("click", reloadApp);
$("reloadAppTopBtn").addEventListener("click", reloadApp);
$("loginForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  $("loginError").hidden = true;
  try {
    await api("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: form.username.value.trim(),
        password: form.password.value,
        device_id: state.device ? state.device.device_id : "",
        model: state.device ? state.device.model : "",
        serial: state.device ? state.device.serial : "",
      }),
    });
    form.password.value = "";
    await boot();
  } catch (error) {
    $("loginError").hidden = false;
    $("loginError").textContent = error.message;
  }
});
async function signOut() {
  await api("/api/logout", { method: "POST" });
  state.job = null;
  state.rows = [];
  state.jobs = [];
  showLogin();
}
$("signOutBtn").addEventListener("click", () => {
  signOut().catch((error) => toast(error.message));
});
$("changePasswordBtn").addEventListener("click", () => {
  if (state.user) openPasswordChange(state.user, false);
});
$("passwordCancel").addEventListener("click", () => {
  if (state.forcePassword) return;
  $("passwordDialog").close();
});
$("passwordSignOut").addEventListener("click", () => {
  signOut().catch((error) => toast(error.message));
});
$("passwordDialog").addEventListener("cancel", (event) => {
  if (state.forcePassword) event.preventDefault();
});
$("passwordForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  $("passwordError").hidden = true;
  const current = form.current_password.value;
  const next = form.new_password.value;
  const confirm = form.confirm_password.value;
  if (next.length < 8) {
    $("passwordError").hidden = false;
    $("passwordError").textContent = "New password must be at least 8 characters.";
    return;
  }
  if (next !== confirm) {
    $("passwordError").hidden = false;
    $("passwordError").textContent = "New passwords do not match.";
    return;
  }
  try {
    const user = await api("/api/change-password", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        current_password: current,
        new_password: next,
        confirm_password: confirm,
      }),
    });
    form.reset();
    $("passwordDialog").close();
    state.forcePassword = false;
    toast("Password changed.");
    if (!state.user || $("app").hidden) {
      await boot();
      return;
    }
    state.user = user;
  } catch (error) {
    $("passwordError").hidden = false;
    $("passwordError").textContent = error.message;
  }
});
const TABLET_STATUS = {
  registered: "Not approved yet",
  pending: "Tablet checked in — approve",
  approved: "Approved",
};

$("clientsBtn").addEventListener("click", () => {
  renderClients().then(() => $("clientsDialog").showModal()).catch((error) => toast(error.message));
});
$("clientsClose").addEventListener("click", () => $("clientsDialog").close());
$("clientForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  try {
    await api("/api/clients", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: form.name.value.trim(),
        admin_name: form.admin_name.value.trim(),
        admin_username: form.admin_username.value.trim(),
        admin_password: form.admin_password.value,
        device_name: form.device_name.value.trim(),
        device_model: form.device_model.value.trim(),
        device_serial: form.device_serial.value.trim(),
      }),
    });
    form.reset();
    await renderClients();
  } catch (error) {
    toast(error.message);
  }
});
$("usersBtn").addEventListener("click", () => {
  renderUsers().then(() => $("usersDialog").showModal()).catch((error) => toast(error.message));
});
$("usersClose").addEventListener("click", () => $("usersDialog").close());
$("roleSelect").addEventListener("change", () => {
  $("customRole").hidden = $("roleSelect").value !== "other";
});
$("userForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const role = form.role.value === "other" ? form.custom_role.value.trim() : form.role.value;
  try {
    await api("/api/users", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        display_name: form.display_name.value.trim(),
        username: form.username.value.trim(),
        password: form.password.value,
        role,
      }),
    });
    form.reset();
    $("customRole").hidden = true;
    await renderUsers();
  } catch (error) {
    toast(error.message);
  }
});
boot();
