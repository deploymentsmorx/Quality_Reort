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
.sheet{{background:var(--paper);color:var(--ink);margin:8px auto;padding:8px 10px 6px;width:1280px;max-width:none;min-width:1280px;overflow:visible;border:none}}
/* Table brand (not flex) so Android WebView + PDF keep logo on the RIGHT */
.brand{{width:100%;border-collapse:collapse;margin:0 0 6px;table-layout:fixed}}
.brand td{{border:0 !important;padding:2px 4px;vertical-align:middle;background:transparent}}
.brand td.left{{width:70%;text-align:left}}
.brand td.right{{width:30%;text-align:right}}
.brand .wordmark{{height:28px;width:auto;max-width:100%;display:inline-block}}
.brand .logo{{height:52px;width:auto;display:inline-block}}
table.data{{border-collapse:collapse;width:100%;min-width:1260px;table-layout:fixed;outline:3px solid #111;outline-offset:0}}
table.data col.sr{{width:5.5%}}table.data col.p{{width:9.5%}}table.data col.s{{width:11%}}
table.data col.z{{width:5.5%}}table.data col.t{{width:7%}}table.data col.i{{width:11%}}
table.data col.id{{width:8%}}table.data col.act{{width:6.8%}}table.data col.rmk{{width:8.2%}}
table.data td,table.data th{{border:1px solid #111;padding:2px 4px;vertical-align:middle;word-wrap:break-word;overflow-wrap:anywhere;white-space:normal;writing-mode:horizontal-tb;text-orientation:mixed}}
.c{{text-align:center}}.lab{{background:var(--lab);font-weight:600}}.hd{{background:var(--hd);font-weight:700}}.fill{{color:#0a2a9c;font-family:"Comic Sans MS","Segoe Print",cursive;text-align:center}}
td.act-h{{border:2.5px solid #111 !important}}
td.act-l{{border-left:2.5px solid #111 !important}}
td.act-r{{border-right:2.5px solid #111 !important}}
td.act-t{{border-top:2.5px solid #111 !important}}
td.act-b{{border-bottom:2.5px solid #111 !important}}
td.nok{{color:#b91c1c !important;font-weight:700;background:#ffc5c0}}
td.ok{{color:#166534 !important;font-weight:700;background:#cfeedd}}
.sig{{border:2px solid #111;min-height:72px;height:72px;padding:6px 8px;display:block;box-sizing:border-box}}
.ft td{{height:84px;vertical-align:top;padding:4px}}
.ttl{{text-align:center;font-weight:700;font-size:16px;background:var(--hd);letter-spacing:0.2px}}
.foot{{width:100%;border-collapse:collapse;margin-top:5px;font-size:10px}}
.foot td{{border:0 !important;padding:2px 0;background:transparent}}
.foot .mid{{font-style:italic;text-align:center}}
.foot .right{{text-align:right}}
#root{{overflow-x:auto;-webkit-overflow-scrolling:touch}}
@media print{{body{{background:#fff}}.bar{{display:none}}.sheet{{margin:0;border:none;outline:none;max-width:none;width:100%;min-width:0;padding:4px;page-break-after:always}}table.data{{width:100%;min-width:0;table-layout:fixed;outline:3px solid #000}}@page{{size:A4 landscape;margin:6mm}}}}
</style></head><body><div class="bar"><b>TATA Advance System – Inspection Report Mechanical</b><span>Exact Word / HQA-TMP12-v3.0 · edit Actual vs Spec±Tol for live green/red</span><button onclick="window.print()">Print / Save PDF</button></div><div id="root" spellcheck="false"></div>
<script>
const WM="data:image/png;base64,{WM}";
const LG="data:image/png;base64,{LG}";
// Exact blank Word form (Inspection Report Template.docx / HQA-TMP12-v3.0).
// Location is printed on the blank form; every fillable value starts empty until a scan is uploaded.
const blankRow=(sl)=>({{"sl":String(sl),"p":"","s":"","z":"","t":"","i":"","id":"","v":["","","","","",""],"rmk":""}});
const H={{loc:"ECity/Vemagal",supplier:"",drg:"",desc:"",raw:"",fin:"",qty:"",lot:"",issue:"",sample:"",po:"",proj:"",heat:"",test:"",stage:"",irn:"",date:"",prev:"",wo:"",route:"",part:"",visual:"",sheet:""}};
let SHEETS=[
{{rows:Array.from({{length:12}},(_,i)=>blankRow(i+1))}},
{{rows:Array.from({{length:18}},(_,i)=>blankRow(i+13))}}
];
const E=(t,c="")=>`<td class="${{c}}" contenteditable>${{t??""}}</td>`;
const num=(v)=>{{const n=parseFloat(String(v??"").replace(",",".").replace(/[°º˚]/g,""));return Number.isFinite(n)?n:null;}};
const parseTol=(spec,tol)=>{{
 const s=String(spec??"").trim(), t=String(tol??"").trim();
 const both=`${{s}} ${{t}}`.trim();
 const bi=both.match(/^([+-]?\\d+(?:[.,]\\d+)?)\\s*(?:±|\\+\\/-|\\+\\/?-)\\s*(\\d+(?:[.,]\\d+)?)$/);
 if(bi){{const n=num(bi[1]), a=Math.abs(num(bi[2])); return {{n,lo:n-a,hi:n+a}};}}
 const un=both.match(/^([+-]?\\d+(?:[.,]\\d+)?)\\s*\\+\\s*(\\d+(?:[.,]\\d+)?)\\s*\\/\\s*-\\s*(\\d+(?:[.,]\\d+)?)$/);
 if(un){{const n=num(un[1]); return {{n,lo:n-Math.abs(num(un[3])),hi:n+Math.abs(num(un[2]))}};}}
 const n=num(s); if(n==null) return null;
 const tb=t.match(/^(?:±|\\+\\/-|\\+\\/?-)\\s*(\\d+(?:[.,]\\d+)?)$/);
 if(tb){{const a=Math.abs(num(tb[1])); return {{n,lo:n-a,hi:n+a}};}}
 const a=num(t); if(a==null) return null;
 return {{n,lo:n-Math.abs(a),hi:n+Math.abs(a)}};
}};
const autoRmk=(r)=>{{
 const vals=(Array.isArray(r.v)?r.v:[r.v]).map(x=>String(x??"").trim()).filter(Boolean);
 if(!vals.length) return "";
 const lim=parseTol(r.s,r.t);
 let any=false, ok=true;
 for(const v of vals){{
  const token=v.replace(/\\s/g,"").toUpperCase();
  if(["OK","PASS","P","GOOD","ACCEPT","ACCEPTED","YES"].includes(token)){{any=true; continue;}}
  if(["NG","NOK","FAIL","F","REJECT","REJECTED","BAD","NO"].includes(token)) return "Not OK";
  const n=num(v); if(n==null||!lim) continue;
  any=true;
  if(n<lim.lo-1e-9||n>lim.hi+1e-9) ok=false;
 }}
 if(!any) return "";
 return ok?"OK":"Not OK";
}};
const rmkCell=(r)=>{{
 const txt=autoRmk(r)||r.rmk||"";
 const cls=/not\\s*ok/i.test(txt)?" nok":(/^ok$/i.test(txt)?" ok":"");
 return `<td class="rmk${{cls}}" contenteditable>${{txt}}</td>`;
}};
const actualClass=(spec,tol,raw)=>{{
 const v=String(raw??"").trim();
 if(!v) return "";
 const token=v.replace(/\\s/g,"").toUpperCase();
 if(["OK","PASS","P","GOOD","ACCEPT","ACCEPTED","YES"].includes(token)) return " ok";
 if(["NG","NOK","FAIL","F","REJECT","REJECTED","BAD","NO"].includes(token)) return " nok";
 const lim=parseTol(spec,tol); const n=num(v);
 if(n==null||!lim) return "";
 return (n<lim.lo-1e-9||n>lim.hi+1e-9)?" nok":" ok";
}};
const paintRowActuals=(tr)=>{{
 const cells=[...tr.children];
 if(cells.length<14) return;
 const spec=cells[2].innerText, tol=cells[4].innerText;
 cells.slice(7,13).forEach(td=>{{
  td.classList.remove("ok","nok");
  const extra=actualClass(spec,tol,td.innerText);
  if(extra) td.classList.add(extra.trim());
 }});
 const rmk=cells[13];
 const txt=(rmk.innerText||"").trim();
 rmk.classList.toggle("nok",/not\\s*ok/i.test(txt));
 rmk.classList.toggle("ok",/^ok$/i.test(txt));
}};
const samples=(r,last)=>{{
 const a=Array.isArray(r.v)?r.v.slice():[r.v??"","","","","",""];
 while(a.length<6)a.push("");
 return a.slice(0,6).map((x,i)=>{{
  const edge=`act${{i===0?" act-l":""}}${{i===5?" act-r":""}}${{last?" act-b":""}}`;
  const tone=actualClass(r.s,r.t,x);
  return `<td class="${{i===0?"fill ":""}}${{edge}}${{tone}}" contenteditable>${{x??""}}</td>`;
 }}).join("");
}};
const brand=()=>`<table class="brand"><tr><td class="left"><img class="wordmark" alt="TATA ADVANCED SYSTEMS" src="${{WM}}"></td><td class="right"><img class="logo" alt="TATA" src="${{LG}}"></td></tr></table>`;
function build(){{
 const total=SHEETS.length;
 return SHEETS.map((s,k)=>{{
  const sheetNo=`${{k+1}} OF ${{total}}`;
  let h=`<div class="sheet">${{brand()}}<table class="data"><colgroup><col class="sr"><col class="p"><col class="s"><col class="z"><col class="t"><col class="i"><col class="id"><col class="act"><col class="act"><col class="act"><col class="act"><col class="act"><col class="act"><col class="rmk"></colgroup>`;
  if(k===0){{
   h+=`<tr><td class="lab" colspan="2">Location : <span contenteditable>${{H.loc}}</span></td><td class="ttl" colspan="12">INSPECTION REPORT - Mechanical</td></tr>`;
   h+=`<tr><td class="lab" colspan="2" rowspan="2">Supplier Name &amp; Code:</td><td colspan="3" rowspan="2" contenteditable>${{H.supplier}}</td><td class="lab" rowspan="2">Qty. Offered:</td><td rowspan="2" contenteditable>${{H.qty}}</td><td class="lab" colspan="2" rowspan="2">Lot size:</td><td rowspan="2" contenteditable>${{H.lot}}</td><td class="lab" colspan="3">Inspection Report No.:</td><td class="fill" contenteditable>${{H.irn}}</td></tr>`;
   h+=`<tr><td class="lab" colspan="3">Date :</td><td class="fill" contenteditable>${{H.date}}</td></tr>`;
   h+=`<tr><td class="lab" colspan="2">Part/Drg. No :</td><td colspan="3" contenteditable>${{H.drg}}</td><td class="lab">Issue No.:</td><td contenteditable>${{H.issue}}</td><td class="lab" colspan="2">Sample size:</td><td contenteditable>${{H.sample}}</td><td class="lab" colspan="3">Previous FAI No &amp; Date</td><td contenteditable>${{H.prev}}</td></tr>`;
   h+=`<tr><td class="lab" colspan="2">Description :</td><td colspan="3" contenteditable>${{H.desc}}</td><td class="lab">PO No:</td><td contenteditable>${{H.po}}</td><td class="lab" colspan="2">Project No.</td><td contenteditable>${{H.proj}}</td><td class="lab" colspan="3">W.O/ Receipt No.:</td><td contenteditable>${{H.wo}}</td></tr>`;
   h+=`<tr><td class="lab" colspan="2">Raw Material:</td><td colspan="3" contenteditable>${{H.raw}}</td><td class="lab">Heat No.:</td><td colspan="4" contenteditable>${{H.heat}}</td><td class="lab" colspan="3">Route Card No:</td><td contenteditable>${{H.route}}</td></tr>`;
   h+=`<tr><td class="lab" colspan="2" rowspan="2">Finishing</td><td colspan="3" rowspan="2" contenteditable>${{H.fin}}</td><td class="lab">Test Reports</td><td colspan="4" contenteditable>${{H.test}}</td><td class="lab" colspan="3">Sheet No.:</td><td contenteditable>${{sheetNo}}</td></tr>`;
   h+=`<tr><td class="lab">Stage</td><td colspan="4" contenteditable>${{H.stage}}</td><td class="lab" colspan="3">Part Serial No.:</td><td class="fill" contenteditable>${{H.part}}</td></tr>`;
  }}else{{
   h+=`<tr><td class="ttl" colspan="14">INSPECTION REPORT - Additional Sheet</td></tr>`;
   h+=`<tr><td class="lab" colspan="2">Part/Drg. No :</td><td colspan="3" contenteditable>${{H.drg}}</td><td class="lab">Description :</td><td colspan="3" contenteditable>${{H.desc}}</td><td class="lab" colspan="2">Inspection Report No.</td><td colspan="2" class="fill" contenteditable>${{H.irn}}</td><td contenteditable>Sheet: ${{sheetNo}}</td></tr>`;
  }}
  h+=`<tr class="hd c"><td rowspan="2">SR / CH. NO.</td><td rowspan="2">Parameters</td><td rowspan="2">Specification</td><td rowspan="2">Zone</td><td rowspan="2">Tol.</td><td rowspan="2">Instrument/ Jig/Fixture</td><td rowspan="2">Inst. ID No</td><td colspan="6" class="act-h">Part SR. No.  &amp;  Actual Dimensions</td><td rowspan="2">Remarks</td></tr>`;
  h+=`<tr class="hd c"><td class="fill act-l act-t">${{H.part||""}}</td><td class="act-t"></td><td class="act-t"></td><td class="act-t"></td><td class="act-t"></td><td class="act-t act-r"></td></tr>`;
  const body=s.rows.filter(r=>!(r.sec!==undefined&&r.sec!==null&&String(r.sec).trim()===""&&!r.p&&!r.s));
  body.forEach((r,ri)=>{{
   const last=ri===body.length-1;
   if(r.sec!==undefined&&r.sec!==null&&String(r.sec).trim()!==""){{
    h+=`<tr><td></td><td colspan="2" class="c" style="font-weight:700;letter-spacing:0.3px" contenteditable>${{String(r.sec)}}</td><td colspan="11"></td></tr>`;
    return;
   }}
   h+=`<tr>${{E(r.sl,"c")}}${{E(r.p,"c")}}${{E(r.s,"c spec")}}${{E(r.z,"c")}}${{E(r.t,"c tol")}}${{E(r.i,"c")}}${{E(r.id,"c")}}${{samples(r,last)}}${{rmkCell(r)}}</tr>`;
  }});
  if(k===0){{
   h+=`<tr><td colspan="14" contenteditable>Visual Inspection : ${{H.visual||""}}</td></tr>`;
   h+=`<tr><td colspan="5" contenteditable>Inspected Quantity:</td><td colspan="4" contenteditable>Accepted:</td><td colspan="5" contenteditable>Rejected:</td></tr>`;
   h+=`<tr><td colspan="14" contenteditable>Remarks:</td></tr>`;
   h+=`<tr><td colspan="14">Note :Please capture all Notes from the drawing</td></tr>`;
  }}else{{
   h+=`<tr><td colspan="14" style="height:10px"></td></tr>`;
   h+=`<tr><td colspan="14" contenteditable>Remarks:</td></tr>`;
  }}
  h+=`<tr class="ft"><td colspan="5"><div class="sig">Inspected By:(Signature &amp; Date):</div></td><td colspan="5"><div class="sig">Witnessed/Approved By:(Signature &amp; Date):</div></td><td colspan="4"><div class="sig">Customer (If Applicable):(Signature &amp; Date):</div></td></tr>`;
  return h+`</table><table class="foot"><tr><td>HQA-TMP12-v3.0</td><td class="mid">Internal use only</td><td class="right">${{k+1}} of ${{total}}</td></tr></table></div>`;
 }}).join("");
}}
function bindActuals(root){{
 const onEdit=(ev)=>{{
  const td=ev.target&&ev.target.closest?ev.target.closest("td"):null;
  if(!td) return;
  const tr=td.parentElement;
  if(!tr) return;
  const cells=[...tr.children];
  if(cells.length<14) return;
  const idx=cells.indexOf(td);
  if(!(td.classList.contains("act")||td.classList.contains("spec")||td.classList.contains("tol")||td.classList.contains("rmk")||[2,4,7,8,9,10,11,12,13].includes(idx))) return;
  const r={{s:cells[2].innerText,t:cells[4].innerText,v:cells.slice(7,13).map(c=>c.innerText.trim())}};
  const txt=autoRmk(r);
  const rmk=cells[13];
  const cur=(rmk.innerText||"").trim();
  if(cur===""||cur==="OK"||cur==="Not OK") rmk.textContent=txt;
  paintRowActuals(tr);
 }};
 root.querySelectorAll("table.data").forEach(tbl=>{{
  tbl.addEventListener("input",onEdit);
  tbl.addEventListener("keyup",onEdit);
  tbl.addEventListener("paste",(ev)=>setTimeout(()=>onEdit(ev),0));
 }});
 root.querySelectorAll("table.data tr").forEach(tr=>{{ if(tr.children.length>=14) paintRowActuals(tr); }});
}}
document.getElementById("root").innerHTML=build();
bindActuals(document.getElementById("root"));
</script></body></html>
"""

OUT.write_text(HTML, encoding="utf-8")
print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
