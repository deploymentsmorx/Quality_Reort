"""Build Tata HTML template with Word logos + HQA-TMP12-v3.0 layout."""
from __future__ import annotations

import base64
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "frontend" / "report-templates" / "assets"
OUT = ROOT / "frontend" / "report-templates" / "Tata_Advanced_Systems_Inspection_R1.html"

WM = base64.b64encode((ASSETS / "tata_wordmark.png").read_bytes()).decode("ascii")
LG = base64.b64encode((ASSETS / "tata_logo.png").read_bytes()).decode("ascii")

HTML = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>TATA Advance System - Inspection Report Mechanical</title><style>
:root{{--bg:#eef0f3;--paper:#fff;--ink:#111;--hd:#d9d9d9;--lab:#ececec;box-sizing:border-box}}
*,*:before,*:after{{box-sizing:inherit}}
body{{margin:0;background:var(--bg);font:10.5px/1.2 Arial,Helvetica,sans-serif;color:var(--ink)}}
.bar{{padding:10px 16px;font-size:13px;display:flex;gap:10px;align-items:center;color:#ccc;background:#2a2d33}}.bar button{{padding:6px 12px;cursor:pointer}}
.sheet{{background:var(--paper);color:var(--ink);margin:8px auto;padding:8px 10px 6px;max-width:1280px;overflow-x:auto;border:1px solid #999}}
/* Table brand (not flex) so Android WebView + PDF keep logo on the RIGHT */
.brand{{width:100%;border-collapse:collapse;margin:0 0 6px;table-layout:fixed}}
.brand td{{border:0 !important;padding:2px 4px;vertical-align:middle;background:transparent}}
.brand td.left{{width:70%;text-align:left}}
.brand td.right{{width:30%;text-align:right}}
.brand .wordmark{{height:28px;width:auto;max-width:100%;display:inline-block}}
.brand .logo{{height:52px;width:auto;display:inline-block}}
table.data{{border-collapse:collapse;width:100%;table-layout:fixed}}
table.data td,table.data th{{border:1px solid #111;padding:2px 4px;vertical-align:middle;word-wrap:break-word}}
.c{{text-align:center}}.lab{{background:var(--lab);font-weight:600}}.hd{{background:var(--hd);font-weight:700}}.fill{{color:#0a2a9c;font-family:"Comic Sans MS","Segoe Print",cursive;text-align:center}}
.ft td{{height:38px;vertical-align:top}}.ttl{{text-align:center;font-weight:700;font-size:16px;background:var(--hd);letter-spacing:0.2px}}
.foot{{width:100%;border-collapse:collapse;margin-top:5px;font-size:10px}}
.foot td{{border:0 !important;padding:2px 0;background:transparent}}
.foot .mid{{font-style:italic;text-align:center}}
.foot .right{{text-align:right}}
@media print{{body{{background:#fff}}.bar{{display:none}}.sheet{{margin:0;border:0;max-width:none;padding:0;page-break-after:always}}@page{{size:A4 landscape;margin:6mm}}}}
</style></head><body><div class="bar"><b>TATA Advance System – Inspection Report Mechanical</b><span>Exact Word / HQA-TMP12-v3.0</span><button onclick="window.print()">Print / Save PDF</button></div><div id="root" contenteditable="true" spellcheck="false"></div>
<script>
const WM="data:image/png;base64,{WM}";
const LG="data:image/png;base64,{LG}";
const H={{loc:"ECity/Vemagal",supplier:"INGENIOUS ENGINEERING PVT LTD",drg:"109300009275",desc:"LOCKING CYL MTG BRACKET WELDED ASSEMBLY",raw:"S690QL",fin:"Painted with PU paint olive green shade NO.220 as per IS:5-2004 for process ref Doc SP-A9102-7000-001(Air drying)",qty:"1",lot:"2",issue:"01",sample:"1",po:"5100069913",proj:"--",heat:"R30662 / R31943",test:"3-26-21 / 3-26-22",stage:"Machining",irn:"IE-R-02",date:"14/11/2026",prev:"NA",wo:"NA",route:"NA",part:"IE-02",visual:""}};
let SHEETS=[
{{rows:[
 {{"sl":"1","p":"Pitch","s":"250.0","z":"A1","t":"±0.2","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}},
 {{"sl":"2","p":"Ref","s":"30.0","z":"A1","t":"±0.5","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}},
 {{"sl":"3","p":"Ref","s":"30.0","z":"A1","t":"±0.5","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}},
 {{"sl":"4","p":"Pitch","s":"110","z":"A1","t":"±0.2","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}},
 {{"sl":"5","p":"Pitch","s":"110","z":"A2","t":"±0.2","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}},
 {{"sl":"6","p":"Dia","s":"Ø21.0 Thru(X6)","z":"A3","t":"±0.5","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}},
 {{"sl":"7","p":"Dia","s":"Ø88H7","z":"A3","t":"+0.035 / 0","i":"Bore gauge","id":"IE-BG-06","v":["","","","","",""],"rmk":""}},
 {{"sl":"8","p":"Tap","s":"M10(X6)","z":"A3","t":"6H","i":"TPG","id":"IE-TPG-01","v":["","","","","",""],"rmk":""}},
 {{"sl":"9","p":"PCD","s":"120.0","z":"A3","t":"±0.8","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}},
 {{"sl":"10","p":"Ref","s":"148.0","z":"A4","t":"±0.1","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}},
 {{"sl":"11","p":"Ref","s":"15.0","z":"C1","t":"±0.5","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}},
 {{"sl":"12","p":"Length","s":"228.0","z":"C1","t":"±1.2","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}}
]}},
{{rows:[
 {{"sl":"13","p":"Ref","s":"64.0","z":"C1","t":"±0.8","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}},
 {{"sl":"14","p":"Length","s":"100.0","z":"C2","t":"±0.8","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}},
 {{"sl":"15","p":"Thick","s":"26.0","z":"C2","t":"±0.5","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}},
 {{"sl":"16","p":"Thick","s":"22","z":"C2","t":"±0.5","i":"VERNIER","id":"IE-DVC-02","v":["","","","","",""],"rmk":""}},
 {{"sl":"17","p":"Dia","s":"Ø88H7","z":"C3","t":"+0.035 / 0","i":"Bore gauge","id":"IE-BG-06","v":["","","","","",""],"rmk":""}},
 {{"sl":"18","p":"Concentricity","s":"◎ 0.05 A","z":"C4","t":"0.05 Max","i":"HG","id":"IE-HG-02","v":["","","","","",""],"rmk":""}}
]}}
];
const E=(t,c="")=>`<td class="${{c}}" contenteditable>${{t??""}}</td>`;
const blank=(n)=>Array.from({{length:n}},()=>`<td contenteditable>&nbsp;</td>`).join("");
const samples=(vals)=>{{const a=Array.isArray(vals)?vals.slice():[vals??"","","","","",""];while(a.length<6)a.push("");return a.slice(0,6).map((x,i)=>`<td class="${{i===0?"fill":""}}" contenteditable>${{x??""}}</td>`).join("");}};
const brand=()=>`<table class="brand"><tr><td class="left"><img class="wordmark" alt="TATA ADVANCED SYSTEMS" src="${{WM}}"></td><td class="right"><img class="logo" alt="TATA" src="${{LG}}"></td></tr></table>`;
function build(){{
 const total=SHEETS.length;
 return SHEETS.map((s,k)=>{{
  let h=`<div class="sheet">${{brand()}}<table class="data">`;
  if(k===0){{
   h+=`<tr><td class="lab" colspan="2">Location : <span contenteditable>${{H.loc}}</span></td><td class="ttl" colspan="12">INSPECTION REPORT - Mechanical</td></tr>`;
   h+=`<tr><td class="lab" colspan="2">Supplier Name &amp; Code:</td><td colspan="3" contenteditable>${{H.supplier}}</td><td class="lab">Qty. Offered:</td><td contenteditable>${{H.qty}}</td><td class="lab" colspan="2">Lot size:</td><td contenteditable>${{H.lot}}</td><td class="lab" colspan="3">Inspection Report No.:</td><td class="fill" contenteditable>${{H.irn}}</td></tr>`;
   h+=`<tr><td colspan="2"></td><td colspan="3"></td><td></td><td></td><td colspan="2"></td><td></td><td class="lab" colspan="3">Date :</td><td class="fill" contenteditable>${{H.date}}</td></tr>`;
   h+=`<tr><td class="lab" colspan="2">Part/Drg. No :</td><td colspan="3" contenteditable>${{H.drg}}</td><td class="lab">Issue No.:</td><td contenteditable>${{H.issue}}</td><td class="lab" colspan="2">Sample size:</td><td contenteditable>${{H.sample}}</td><td class="lab" colspan="3">Previous FAI No &amp; Date</td><td contenteditable>${{H.prev}}</td></tr>`;
   // Align Project No. under Sample size / Lot size (cols 8-10); W.O under Previous FAI / Date (cols 11-14).
   h+=`<tr><td class="lab" colspan="2">Description :</td><td colspan="3" contenteditable>${{H.desc}}</td><td class="lab">PO No:</td><td contenteditable>${{H.po}}</td><td class="lab" colspan="2">Project No.</td><td contenteditable>${{H.proj}}</td><td class="lab" colspan="3">W.O/ Receipt No.:</td><td contenteditable>${{H.wo}}</td></tr>`;
   h+=`<tr><td class="lab" colspan="2">Raw Material:</td><td colspan="3" contenteditable>${{H.raw}}</td><td class="lab">Heat No.:</td><td colspan="4" contenteditable>${{H.heat}}</td><td class="lab" colspan="3">Route Card No:</td><td contenteditable>${{H.route}}</td></tr>`;
   h+=`<tr><td class="lab" colspan="2">Finishing</td><td colspan="3" contenteditable>${{H.fin}}</td><td class="lab">Test Reports</td><td colspan="4" contenteditable>${{H.test}}</td><td class="lab" colspan="3">Sheet No.:</td><td contenteditable>${{k+1}} OF ${{total}}</td></tr>`;
   h+=`<tr><td colspan="2"></td><td colspan="3"></td><td class="lab">Stage</td><td colspan="4" contenteditable>${{H.stage}}</td><td class="lab" colspan="3">Part Serial No.:</td><td class="fill" contenteditable>${{H.part}}</td></tr>`;
   h+=`<tr>${{blank(14)}}</tr>`;
  }}else{{
   h+=`<tr><td class="ttl" colspan="14">INSPECTION REPORT - Additional Sheet</td></tr>`;
   h+=`<tr><td class="lab" colspan="2">Part/Drg. No :</td><td colspan="3" contenteditable>${{H.drg}}</td><td class="lab">Description :</td><td colspan="3" contenteditable>${{H.desc}}</td><td class="lab" colspan="2">Inspection Report No.</td><td colspan="2" class="fill" contenteditable>${{H.irn}}</td><td contenteditable>Sheet:  ${{k+1}} of ${{total}}</td></tr>`;
  }}
  h+=`<tr class="hd c"><td rowspan="2">SR / CH. NO.</td><td rowspan="2">Parameters</td><td rowspan="2">Specification</td><td rowspan="2">Zone</td><td rowspan="2">Tol.</td><td rowspan="2">Instrument/ Jig/Fixture</td><td rowspan="2">Inst. ID No</td><td colspan="6">Part SR. No.  &amp;  Actual Dimensions</td><td rowspan="2">Remarks</td></tr>`;
  h+=`<tr class="hd c"><td class="fill">${{H.part||""}}</td>${{blank(5)}}</tr>`;
  s.rows.forEach(r=>{{h+=`<tr>${{E(r.sl,"c")}}${{E(r.p,"c")}}${{E(r.s,"c")}}${{E(r.z,"c")}}${{E(r.t,"c")}}${{E(r.i,"c")}}${{E(r.id,"c")}}${{samples(r.v)}}${{E(r.rmk||"")}}</tr>`;}});
  if(k===0){{
   h+=`<tr><td colspan="14" contenteditable>Visual Inspection : ${{H.visual||""}}</td></tr>`;
   h+=`<tr><td colspan="5" contenteditable>Inspected Quantity:</td><td colspan="4" contenteditable>Accepted:</td><td colspan="5" contenteditable>Rejected:</td></tr>`;
   h+=`<tr><td colspan="14" contenteditable>Remarks:</td></tr>`;
   h+=`<tr><td colspan="14">Note :Please capture all Notes from the drawing</td></tr>`;
  }}else{{
   for(let i=0;i<15;i++) h+=`<tr>${{blank(14)}}</tr>`;
   h+=`<tr><td colspan="14" contenteditable>Remarks:</td></tr>`;
  }}
  h+=`<tr class="ft"><td colspan="5">Inspected By:(Signature &amp; Date):</td><td colspan="5">Witnessed/Approved By:(Signature &amp; Date):</td><td colspan="4">Customer (If Applicable):(Signature &amp; Date):</td></tr>`;
  return h+`</table><table class="foot"><tr><td>HQA-TMP12-v3.0</td><td class="mid">Internal use only</td><td class="right">${{k+1}} of ${{total}}</td></tr></table></div>`;
 }}).join("");
}}
document.getElementById("root").innerHTML=build();
</script></body></html>
"""

OUT.write_text(HTML, encoding="utf-8")
print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
