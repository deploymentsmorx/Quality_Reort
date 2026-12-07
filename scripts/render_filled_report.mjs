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
  const pad = (n) => Array.from({ length: n }, () => `<tr>${"<td contenteditable>&nbsp;</td>".repeat(8)}</tr>`).join("");
  inner = SHEETS.map((s, k) => {
    let h = `<div class="sheet"><table><tr><td class="ttl" colspan="9">TATA ADVANCED SYSTEMS — INSPECTION REPORT ${k ? "- Additional Sheet" : "- Mechanical"}</td></tr>`;
    h +=
      k === 0
        ? `<tr><td>Location:</td><td colspan="2" contenteditable>${H.loc}</td><td>Inspection Report No.:</td><td colspan="2" class="fill" contenteditable>${H.irn}</td><td>Date:</td><td colspan="2" class="fill" contenteditable>${H.date}</td></tr>
 <tr><td>Supplier Name &amp; Code</td><td colspan="2" contenteditable>${H.supplier}</td><td>Qty. Offered</td><td contenteditable>${H.qty}</td><td>Lot size</td><td contenteditable>${H.lot}</td><td>Previous FAI No &amp; Date</td><td contenteditable>${H.prev}</td></tr>
 <tr><td>Part/Drg. No</td><td colspan="2" contenteditable>${H.drg}</td><td>Issue No.</td><td contenteditable>${H.issue}</td><td>Sample size</td><td contenteditable>${H.sample}</td><td>W.O/ Receipt No.</td><td contenteditable>${H.wo}</td></tr>
 <tr><td>Description</td><td colspan="2" contenteditable>${H.desc}</td><td>PO No</td><td contenteditable>${H.po}</td><td>Project No.</td><td contenteditable>${H.proj}</td><td>Route Card No</td><td contenteditable>${H.route}</td></tr>
 <tr><td>Raw Material</td><td colspan="2" contenteditable>${H.raw}</td><td>Heat No.</td><td colspan="3" contenteditable>${H.heat}</td><td>Sheet No.</td><td contenteditable>1 OF 2</td></tr>
 <tr><td>Finishing</td><td colspan="2" contenteditable>${H.fin}</td><td>Test Reports</td><td colspan="3" contenteditable>${H.test}</td><td>Part Serial No.</td><td class="fill" contenteditable>${H.part}</td></tr>
 <tr><td colspan="3"></td><td>Stage</td><td colspan="3" contenteditable>${H.stage}</td><td colspan="2"></td></tr>`
        : `<tr><td>Part/Drg. No :</td><td colspan="2" contenteditable>${H.drg}</td><td>Description :</td><td colspan="3" contenteditable>${H.desc}</td><td>Inspection Report No.</td><td class="fill" contenteditable>${H.irn}</td></tr>`;
    h += `<tr class="hd c"><td rowspan="2">SR / CH. NO.</td><td rowspan="2">Parameters</td><td rowspan="2">Specification</td><td rowspan="2">Zone</td><td rowspan="2">Tol.</td><td rowspan="2">Instrument / Jig/Fixture</td><td rowspan="2">Inst. ID No</td><td colspan="2">Part SR. No. &amp; Actual Dimensions</td></tr><tr class="hd c"><td>${H.part}</td><td>Remarks</td></tr>`;
    s.rows.forEach((r) => {
      h += `<tr>${E(r.sl, "c")}${E(r.p, "c")}${E(r.s || r.d, "c")}${E(r.z, "c")}${E(r.t, "c")}${E(r.i, "c")}${E(r.id, "c")}${E(r.v, "fill")}${E("")}</tr>`;
    });
    h += pad(k ? 8 : 3);
    return (
      h +
      `<tr><td colspan="4" contenteditable>Inspected Quantity:</td><td colspan="3" contenteditable>Accepted:</td><td colspan="2" contenteditable>Rejected:</td></tr><tr><td colspan="9" contenteditable>Remarks:</td></tr>
 <tr class="ft"><td colspan="3">Inspected By: (Signature &amp; Date):</td><td colspan="3">Witnessed/Approved By: (Signature &amp; Date):</td><td colspan="3">Customer (if Applicable): (Signature &amp; Date):</td></tr></table><div style="font-size:10px;margin-top:4px;display:flex;justify-content:space-between"><span>HQA-TMP12-v3.0</span><span>Internal use only</span><span>${k + 1} of 2</span></div></div>`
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
}

const out = html
  .replace(/<div class="bar">[\s\S]*?<\/div>/, "")
  .replace(/<div id="root"[^>]*>[\s\S]*?<\/div>/, `<div id="root">${inner}</div>`)
  .replace(/<script>[\s\S]*?<\/script>/, "");
process.stdout.write(out);