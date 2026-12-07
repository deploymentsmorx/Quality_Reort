import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const stdin = fs.readFileSync(0, "utf8");
const { templatePath, payload } = JSON.parse(stdin);
const html = fs.readFileSync(templatePath, "utf8");
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const cut = script.indexOf("// ===== RENDER");
const dataPart =
  cut >= 0 ? script.slice(0, cut) : script.replace(/document\.getElementById\([^)]+\)[\s\S]*$/, "");

function run(kind, body, args) {
  const keys = args.join(",");
  const fn = new Function(body + `\nreturn {${keys}};`);
  return fn();
}

let inner = "";
if (payload.kind === "metso") {
  const ctx = run("metso", dataPart, ["VIS", "NOTES", "R", "build"]);
  const record = { ...payload.record };
  const n = Number(record.n) || 5;
  if (!record.serials?.length) {
    record.serials = Array.from({ length: n }, (_, i) => `IE-${String(i + 1).padStart(2, "0")}`);
  }
  if (!record.serialRange) {
    record.serialRange = `IE-01 to IE-${String(n).padStart(2, "0")}`;
  }
  inner = ctx.build(record);
} else if (payload.kind === "tmx") {
  const HEADER = payload.header;
  const PAGES = payload.pages;
  const E = (t, c = "") => `<td class="${c}" contenteditable>${t ?? ""}</td>`;
  inner = PAGES.map((rows) => {
    let h = `<div class="sheet"><table><tr><td colspan="8" style="font-size:16px">TLD Maini GSE Pvt. Ltd.</td></tr><tr><td colspan="8" class="c"><b>Inspection report</b></td></tr>
 <tr><td colspan="2">Supplier</td><td colspan="2">${HEADER.supplier}</td><td>Date</td><td colspan="3" class="fill">${HEADER.date}</td></tr>
 <tr><td colspan="2">Drawing Number</td><td colspan="2">${HEADER.drg}</td><td>SI no</td><td colspan="3" class="fill">${HEADER.sl}</td></tr>
 <tr><td colspan="2">Title</td><td colspan="6">${HEADER.title}</td></tr>
 <tr class="hd c"><td rowspan="2">SI no</td><td rowspan="2">Parameter Description</td><td colspan="2">Design Spec.</td><td rowspan="2">Instrument Used</td><td>Actual Dimension</td><td>Actual Dimension</td><td rowspan="2">Result</td><td rowspan="2">Remarks</td></tr>
 <tr class="hd c"><td>Dim</td><td>Tol</td><td>(Tack Welding)</td><td>(Full Welding)</td></tr>`;
    rows.forEach((r) => {
      h +=
        r.sec !== undefined
          ? `<tr class="sec"><td colspan="9" contenteditable>${r.sec}</td></tr>`
          : `<tr>${E(r.sl, "c")}${E(r.p)}${E(r.d, "c")}${E(r.t, "c")}${E(r.i, "c")}${E(r.a, "fill")}${E(r.b, "fill")}${E(r.r, "fill")}${E("")}</tr>`;
    });
    return (
      h +
      `<tr><td colspan="9" style="height:26px">Inspected By</td></tr><tr><td colspan="9" style="height:26px">Approved By</td></tr><tr><td colspan="9" style="height:40px;vertical-align:top">Comments-</td></tr></table></div>`
    );
  }).join("");
} else if (payload.kind === "tata") {
  const H = payload.header;
  const SHEETS = payload.sheets;
  const E = (t, c = "") => `<td class="${c}" contenteditable>${t ?? ""}</td>`;
  const blank = (n) => Array.from({ length: n }, () => `<td contenteditable>&nbsp;</td>`).join("");
  const samples = (vals) => {
    const a = Array.isArray(vals) ? vals.slice() : [vals ?? "", "", "", "", "", ""];
    while (a.length < 6) a.push("");
    return a
      .slice(0, 6)
      .map((x, i) => `<td class="${i === 0 ? "fill" : ""}" contenteditable>${x ?? ""}</td>`)
      .join("");
  };
  const total = SHEETS.length;
  inner = SHEETS.map((s, k) => {
    let h = `<div class="sheet"><table>`;
    if (k === 0) {
      h += `<tr><td colspan="2">Location : <span contenteditable>${H.loc || ""}</span></td><td class="ttl" colspan="12">INSPECTION REPORT - Mechanical</td></tr>`;
      h += `<tr><td colspan="2">Supplier Name &amp; Code:</td><td colspan="3" contenteditable>${H.supplier || ""}</td><td>Qty. Offered:</td><td contenteditable>${H.qty || ""}</td><td colspan="2">Lot size:</td><td contenteditable>${H.lot || ""}</td><td colspan="3">Inspection Report No.:</td><td class="fill" contenteditable>${H.irn || ""}</td></tr>`;
      h += `<tr><td colspan="2"></td><td colspan="3"></td><td></td><td></td><td colspan="2"></td><td></td><td colspan="3">Date :</td><td class="fill" contenteditable>${H.date || ""}</td></tr>`;
      h += `<tr><td colspan="2">Part/Drg. No :</td><td colspan="3" contenteditable>${H.drg || ""}</td><td>Issue No.:</td><td contenteditable>${H.issue || ""}</td><td colspan="2">Sample size:</td><td contenteditable>${H.sample || ""}</td><td colspan="3">Previous FAI No &amp; Date</td><td contenteditable>${H.prev || ""}</td></tr>`;
      h += `<tr><td colspan="2">Description :</td><td colspan="3" contenteditable>${H.desc || ""}</td><td>PO No:</td><td colspan="2" contenteditable>${H.po || ""}</td><td colspan="2">Project No.</td><td contenteditable>${H.proj || ""}</td><td colspan="2">W.O/ Receipt No.:</td><td contenteditable>${H.wo || ""}</td></tr>`;
      h += `<tr><td colspan="2">Raw Material:</td><td colspan="3" contenteditable>${H.raw || ""}</td><td>Heat No.:</td><td colspan="4" contenteditable>${H.heat || ""}</td><td colspan="3">Route Card No:</td><td contenteditable>${H.route || ""}</td></tr>`;
      h += `<tr><td colspan="2">Finishing</td><td colspan="3" contenteditable>${H.fin || ""}</td><td>Test Reports</td><td colspan="4" contenteditable>${H.test || ""}</td><td colspan="3">Sheet No.:</td><td contenteditable>${k + 1} OF ${total}</td></tr>`;
      h += `<tr><td colspan="2"></td><td colspan="3"></td><td>Stage</td><td colspan="4" contenteditable>${H.stage || ""}</td><td colspan="3">Part Serial No.:</td><td class="fill" contenteditable>${H.part || ""}</td></tr>`;
      h += `<tr>${blank(14)}</tr>`;
    } else {
      h += `<tr><td class="ttl" colspan="14">INSPECTION REPORT - Additional Sheet</td></tr>`;
      h += `<tr><td colspan="2">Part/Drg. No :</td><td colspan="3" contenteditable>${H.drg || ""}</td><td>Description :</td><td colspan="3" contenteditable>${H.desc || ""}</td><td colspan="2">Inspection Report No.</td><td colspan="2" class="fill" contenteditable>${H.irn || ""}</td><td contenteditable>Sheet:  ${k + 1} of ${total}</td></tr>`;
    }
    h += `<tr class="hd c"><td rowspan="2">SR / CH. NO.</td><td rowspan="2">Parameters</td><td rowspan="2">Specification</td><td rowspan="2">Zone</td><td rowspan="2">Tol.</td><td rowspan="2">Instrument/ Jig/Fixture</td><td rowspan="2">Inst. ID No</td><td colspan="6">Part SR. No.  &amp;  Actual Dimensions</td><td rowspan="2">Remarks</td></tr>`;
    h += `<tr class="hd c"><td class="fill">${H.part || ""}</td>${blank(5)}</tr>`;
    s.rows.forEach((r) => {
      h += `<tr>${E(r.sl, "c")}${E(r.p, "c")}${E(r.s || r.d, "c")}${E(r.z, "c")}${E(r.t, "c")}${E(r.i, "c")}${E(r.id, "c")}${samples(r.v)}${E(r.rmk || "")}</tr>`;
    });
    if (k === 0) {
      h += `<tr><td colspan="14" contenteditable>Visual Inspection : ${H.visual || ""}</td></tr>`;
      h += `<tr><td colspan="5" contenteditable>Inspected Quantity:</td><td colspan="4" contenteditable>Accepted:</td><td colspan="5" contenteditable>Rejected:</td></tr>`;
      h += `<tr><td colspan="14" contenteditable>Remarks:</td></tr>`;
      h += `<tr><td colspan="14">Note :Please capture all Notes from the drawing</td></tr>`;
    } else {
      for (let i = 0; i < 15; i++) h += `<tr>${blank(14)}</tr>`;
      h += `<tr><td colspan="14" contenteditable>Remarks:</td></tr>`;
    }
    return (
      h +
      `<tr class="ft"><td colspan="5">Inspected By:(Signature &amp; Date):</td><td colspan="5">Witnessed/Approved By:(Signature &amp; Date):</td><td colspan="4">Customer (If Applicable):(Signature &amp; Date):</td></tr></table>
 <div style="font-size:10px;margin-top:4px;display:flex;justify-content:space-between"><span>HQA-TMP12</span><span>Internal use only</span><span>${k + 1} of ${total}</span></div></div>`
    );
  }).join("");
} else if (payload.kind === "pooja") {
  const H = payload.header;
  const SHEETS = payload.sheets;
  const E = (t, c = "") => `<td class="${c}" contenteditable>${t ?? ""}</td>`;
  const cols = 12;
  inner = SHEETS.map((s) => {
    let h = `<div class="sheet"><table><tr><td class="ttl" colspan="${cols}">POOJA ENGINEERING WORKS (${H.code || "10290"}) — INSPECTION REPORT</td></tr>`;
    h += `<tr><td>Supplier</td><td colspan="3" contenteditable>${H.supplier || ""}</td><td>Inspection Report No.</td><td colspan="2" class="fill" contenteditable>${H.irn || ""}</td><td>Date</td><td colspan="4" class="fill" contenteditable>${H.date || ""}</td></tr>
 <tr><td>Part/Drg. No</td><td colspan="3" contenteditable>${H.drg || ""}</td><td>Alt / Assy No.</td><td colspan="2" contenteditable>${H.alt || ""}</td><td>Issue No.</td><td colspan="4" contenteditable>${H.issue || ""}</td></tr>
 <tr><td>Description</td><td colspan="3" contenteditable>${H.desc || ""}</td><td>Qty Inspected</td><td contenteditable>${H.qty || ""}</td><td>Sample size</td><td contenteditable>${H.sample || ""}</td><td>Lot size</td><td colspan="3" contenteditable>${H.lot || ""}</td></tr>
 <tr><td>Stage</td><td colspan="11" contenteditable>${H.stage || ""}</td></tr>`;
    h += `<tr class="hd c"><td rowspan="2">SR</td><td rowspan="2">Parameters</td><td rowspan="2">Specification</td><td rowspan="2">Zone</td><td rowspan="2">Tol.</td><td rowspan="2">Instrument / Gauge</td><td rowspan="2">Inst. ID No</td><td colspan="5">Part SL. No. &amp; Actual Dimensions</td></tr>
 <tr class="hd c"><td>${H.part1 || "1"}</td><td>${H.part2 || "2"}</td><td>${H.part3 || "3"}</td><td>${H.part4 || "4"}</td><td>${H.part5 || "5"}</td></tr>`;
    s.rows.forEach((r) => {
      h += `<tr>${E(r.sl, "c")}${E(r.p, "c")}${E(r.s, "c")}${E(r.z, "c")}${E(r.t, "c")}${E(r.i, "c")}${E(r.id, "c")}${E(r.v1, "fill")}${E(r.v2, "fill")}${E(r.v3, "fill")}${E(r.v4, "fill")}${E(r.v5, "fill")}</tr>`;
    });
    return (
      h +
      `<tr><td colspan="4" contenteditable>Inspected Quantity: ${H.qty || ""} Nos</td><td colspan="4" contenteditable>Accepted:</td><td colspan="4" contenteditable>Rejected:</td></tr>
 <tr><td colspan="${cols}" contenteditable>Remarks:</td></tr>
 <tr class="ft"><td colspan="4">Inspected By: (Signature &amp; Date):</td><td colspan="4">Approved By: (Signature &amp; Date):</td><td colspan="4">Customer (if Applicable):</td></tr></table>
 <div style="font-size:10px;margin-top:4px;display:flex;justify-content:space-between"><span>${H.drg || ""}${H.alt ? ` (${H.alt})` : ""}</span><span>${H.desc || ""}</span><span>${H.irn || ""}</span></div></div>`
    );
  }).join("");
} else if (payload.kind === "ie") {
  const H = payload.header;
  const SHEETS = payload.sheets;
  const E = (t, c = "") => `<td class="${c}" contenteditable>${t ?? ""}</td>`;
  const total = SHEETS.length;
  const cols = 9;
  inner = SHEETS.map((s, k) => {
    const sheetNo = String(k + 1).padStart(2, "0");
    let h = `<div class="sheet"><table>`;
    if (k === 0) {
      h += `<tr><td class="ttl" colspan="${cols}">INSPECTION REPORT - Mechanical</td></tr>`;
      h += `<tr><td>Location:</td><td colspan="2" contenteditable>${H.loc || ""}</td><td>Qty. Offered</td><td contenteditable>${H.qty || ""}</td><td>Lot size</td><td contenteditable>${H.lot || ""}</td><td>Sample size</td><td contenteditable>${H.sample || ""}</td></tr>
 <tr><td>Supplier Name &amp; Code</td><td colspan="2" contenteditable>${H.supplier || ""}</td><td>Issue No.</td><td contenteditable>${H.issue || ""}</td><td>Project No.</td><td contenteditable>${H.proj || ""}</td><td>Inspection Report No.</td><td class="fill" contenteditable>${H.irn || ""}</td></tr>
 <tr><td>Part/Drg. No</td><td colspan="2" contenteditable>${H.drg || ""}</td><td>PO No</td><td contenteditable>${H.po || ""}</td><td>Previous FAI No &amp; Date</td><td contenteditable>${H.prev || ""}</td><td>Date</td><td class="fill" contenteditable>${H.date || ""}</td></tr>
 <tr><td>Description</td><td colspan="2" contenteditable>${H.desc || ""}</td><td>Heat No.</td><td contenteditable>${H.heat || ""}</td><td>MR/Receipt No.</td><td contenteditable>${H.mr || ""}</td><td>Route Card No</td><td contenteditable>${H.route || ""}</td></tr>
 <tr><td>Raw Material</td><td colspan="2" contenteditable>${H.raw || ""}</td><td>Test Report No</td><td contenteditable>${H.test || ""}</td><td>Sheet No.</td><td contenteditable>${sheetNo} Of ${String(total).padStart(2, "0")}</td><td>Part Serial No.</td><td class="fill" contenteditable>${H.part || ""}</td></tr>
 <tr><td>Finishing</td><td colspan="2" contenteditable>${H.fin || ""}</td><td>Concession No</td><td contenteditable>${H.concession || ""}</td><td colspan="2"></td><td colspan="2"></td></tr>
 <tr><td>DCR No</td><td colspan="8" contenteditable>${H.dcr || ""}</td></tr>`;
    } else {
      h += `<tr><td class="ttl" colspan="${cols}">INSPECTION REPORT - Additional Sheet</td></tr>`;
      h += `<tr><td>Part/Drg. No :</td><td colspan="2" contenteditable>${H.drg || ""}</td><td>Description :</td><td colspan="3" contenteditable>${H.desc || ""}</td><td>Inspection Report No.</td><td class="fill" contenteditable>${H.irn || ""}</td></tr>
 <tr><td colspan="6"></td><td>Sheet</td><td colspan="2" contenteditable>${sheetNo} Of ${String(total).padStart(2, "0")}</td></tr>`;
    }
    h += `<tr class="hd c"><td rowspan="2">SR./CH. NO.</td><td rowspan="2">Parameters</td><td rowspan="2">Specification</td><td rowspan="2">Zone</td><td rowspan="2">Tol.</td><td rowspan="2">Instrument/Jig/Fixture</td><td rowspan="2">Inst. ID No</td><td colspan="2">Part Sl. No. &amp; Actual Dimensions</td></tr>
 <tr class="hd c"><td>${H.part || ""}</td><td>Remarks</td></tr>`;
    s.rows.forEach((r) => {
      h += `<tr>${E(r.sl, "c")}${E(r.p, "c")}${E(r.s, "c")}${E(r.z, "c")}${E(r.t, "c")}${E(r.i, "c")}${E(r.id, "c")}${E(r.v, "fill")}${E(r.rmk || "")}</tr>`;
    });
    if (k === 0) {
      h += `<tr><td colspan="${cols}" contenteditable>Visual Inspection: ${H.visual || ""}</td></tr>
 <tr><td colspan="3" contenteditable>Inspected Quantity: ${H.qty || "01"} No.</td><td colspan="3" contenteditable>Accepted:</td><td colspan="3" contenteditable>Rejected:</td></tr>
 <tr><td colspan="${cols}" contenteditable>Remarks:</td></tr>
 <tr><td colspan="${cols}" style="font-size:11px">Note: Please capture all Notes from the drawing.</td></tr>`;
    } else {
      h += `<tr><td colspan="${cols}" contenteditable>Remarks:</td></tr>`;
    }
    return (
      h +
      `<tr class="ft"><td colspan="3">Inspected By: (Signature &amp; Date):</td><td colspan="3">Witnessed/Approved By: (Signature &amp; Date):</td><td colspan="3">Customer (If Applicable): (Signature &amp; Date):</td></tr></table>
 <div style="font-size:10px;margin-top:4px;display:flex;justify-content:space-between"><span>HQA-TMP12-v3.1</span><span>Internal use only</span><span>${k + 1} of ${total}</span></div></div>`
    );
  }).join("");
} else if (payload.kind === "annexure") {
  const H = payload.header || {};
  const ROWS = payload.rows || [];
  const E = (t, c = "") => `<td class="${c}" contenteditable>${t ?? ""}</td>`;
  let h = `<div class="sheet"><div class="top"><div class="ttl">Annexure to Inspection Report</div><div class="asm">Assembly IR No. : <span class="fill" contenteditable>${H.assembly_ir || ""}</span></div></div>`;
  h += `<table><tr class="hd c"><td>Sl. No.</td><td>BOM Item No.</td><td>Part No.</td><td>Desription</td><td>Part Serial No.</td><td>IR No.</td></tr>`;
  ROWS.forEach((r) => {
    h += `<tr>${E(r.sl, "c")}${E(r.bom, "c")}${E(r.part, "c")}${E(r.desc)}${E(r.psn, "fill")}${E(r.ir, "fill")}</tr>`;
  });
  inner = h + `</table></div>`;
} else if (payload.kind === "ctq") {
  const H = payload.header || {};
  const PAGES = payload.pages || [];
  const E = (t, c = "") => `<td class="${c}" contenteditable>${t ?? ""}</td>`;
  const total = PAGES.length;
  inner = PAGES.map((rows, k) => {
    let h = `<div class="sheet"><table>
 <tr><td colspan="6" class="brand" contenteditable>${H.company || "Ingenious engineering Pvt Ltd"}</td><td colspan="3" class="doc">Doc No: <span contenteditable>${H.doc || "IEPL/F/CTQ/03"}</span></td></tr>
 <tr><td colspan="9" class="sub">CTQ Inspection report</td></tr>
 <tr><td>Customer</td><td colspan="3" contenteditable>${H.customer || ""}</td><td>Date</td><td colspan="4" class="fill" contenteditable>${H.date || ""}</td></tr>
 <tr><td>Drawing Number</td><td colspan="3" contenteditable>${H.drg || ""}</td><td>Shift</td><td colspan="4" contenteditable>${H.shift || ""}</td></tr>
 <tr><td>Part Name</td><td colspan="8" contenteditable>${H.part || ""}</td></tr>
 <tr class="hd c"><td rowspan="2">Sl No</td><td rowspan="2">Characteristics</td><td colspan="2">Drawing Spec</td><td rowspan="2">Instrument</td><td rowspan="2">Job 1 Observed (mm)</td><td rowspan="2">Job 2 Observed (mm)</td><td rowspan="2">Result</td><td rowspan="2">Remarks</td></tr>
 <tr class="hd c"><td>Value</td><td>Tol</td></tr>`;
    rows.forEach((r) => {
      h += `<tr>${E(r.sl, "c")}${E(r.p)}${E(r.s, "c")}${E(r.t, "c")}${E(r.i, "c")}${E(r.a, "fill")}${E(r.b, "fill")}${E(r.r, "fill")}${E(r.rmk || "")}</tr>`;
    });
    return (
      h +
      `<tr class="ft"><td colspan="4">Inspected by: <span contenteditable>${H.inspected || ""}</span></td><td colspan="5">Approved by: <span contenteditable>${H.approved || ""}</span></td></tr>
 <tr><td colspan="9">Comments: <span contenteditable>${H.comments || ""}</span></td></tr></table>
 <div style="font-size:10px;margin-top:4px;text-align:right">${k + 1} of ${total}</div></div>`
    );
  }).join("");
} else if (payload.kind === "tld_mini") {
  const H = payload.header || {};
  const ROWS = payload.rows || [];
  const E = (t, c = "") => `<td class="${c}" contenteditable>${t ?? ""}</td>`;
  let h = `<div class="sheet"><table>
 <tr><td class="ttl" colspan="5" contenteditable>${H.title || "TLD Mini GSE -2"}</td><td colspan="4">Client: <span contenteditable>${H.client || ""}</span></td></tr>
 <tr><td>Model</td><td colspan="2" contenteditable>${H.model || ""}</td><td>Chassis No / Job No</td><td colspan="2" class="fill" contenteditable>${H.chassis || ""}</td><td>PN</td><td colspan="2" contenteditable>${H.pn || ""}</td></tr>
 <tr><td>Date</td><td colspan="2" class="fill" contenteditable>${H.date || ""}</td><td>S.No</td><td colspan="2" contenteditable>${H.sno || ""}</td><td>Unit</td><td colspan="2" contenteditable>${H.unit || ""}</td></tr>
 <tr class="hd c"><td>Item No.</td><td>Description / Parameter</td><td>Min</td><td>Max</td><td>Instrument Used</td><td>Actual Observation (LHS)</td><td>Actual Observation (RHS)</td><td>Status</td><td>Remarks</td></tr>`;
  ROWS.forEach((r) => {
    if (r.sec !== undefined) {
      h += `<tr class="sec"><td colspan="9" contenteditable>${r.sec}</td></tr>`;
      return;
    }
    h += `<tr>${E(r.sl, "c")}${E(r.p)}${E(r.min, "c")}${E(r.max, "c")}${E(r.i, "c")}${E(r.a, "fill")}${E(r.b, "fill")}${E(r.r, "fill")}${E(r.rmk || "")}</tr>`;
  });
  inner = h + `<tr><td colspan="3">Prepared By:</td><td colspan="3">Approved By:</td><td colspan="3">Customer Sign:</td></tr></table></div>`;
}

const out = html
  .replace(/<div class="bar">[\s\S]*?<\/div>/, "")
  .replace(/<div id="root"[^>]*>[\s\S]*?<\/div>/, `<div id="root">${inner}</div>`)
  .replace(/<script>[\s\S]*?<\/script>/, "");
process.stdout.write(out);