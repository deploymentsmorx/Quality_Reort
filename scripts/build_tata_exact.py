"""Build Tata HTML template from the official Word form (HQA-TMP12-v3.1)."""
from __future__ import annotations

import base64
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "frontend" / "report-templates" / "assets"
OUT = ROOT / "frontend" / "report-templates" / "Tata_Advanced_Systems_Inspection_R1.html"

BANNER = base64.b64encode((ASSETS / "tata_word_banner.jpeg").read_bytes()).decode("ascii")

HTML = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>TATA Advance System - Inspection Report Mechanical</title><style>
:root{{--bg:#eef0f3;--paper:#fff;--ink:#111;--hd:#d8d8d8;box-sizing:border-box}}
*,*:before,*:after{{box-sizing:inherit}}
body{{margin:0;background:var(--bg);font:6pt/1.15 Arial,Helvetica,sans-serif;color:var(--ink)}}
.bar{{padding:10px 16px;font-size:13px;font-family:Arial,Helvetica,sans-serif;display:flex;gap:10px;align-items:center;color:#ccc;background:#2a2d33}}.bar button{{padding:6px 12px;cursor:pointer}}
.sheet{{background:var(--paper);color:var(--ink);margin:8px auto;padding:8px 12px 6px;width:1056px;max-width:none;min-width:1056px;overflow:visible;border:none}}
.brand{{width:100%;border-collapse:collapse;margin:0 0 2px;table-layout:fixed}}
.brand td{{border:0 !important;padding:0;vertical-align:middle;background:transparent}}
.brand .banner{{width:100%;height:auto;display:block}}
table.data{{border-collapse:collapse;width:100%;min-width:1028px;table-layout:fixed;border:1.25pt solid #000}}
table.data col.sr{{width:4.045%}}table.data col.p{{width:7.691%}}table.data col.s{{width:10.592%}}
table.data col.z{{width:5.311%}}table.data col.t{{width:4.963%}}table.data col.i{{width:10.274%}}
table.data col.id{{width:7.496%}}table.data col.act{{width:7.496%}}table.data col.rmk{{width:12.149%}}
table.data td,table.data th{{border:0.75pt solid #000;padding:1px 3px;vertical-align:middle;word-wrap:break-word;overflow-wrap:anywhere;white-space:normal;writing-mode:horizontal-tb;text-orientation:mixed;font-size:6pt;font-family:Arial,Helvetica,sans-serif;color:#111;background:#fff}}
.c{{text-align:center}}.lab{{background:#fff;font-weight:700;font-size:6pt;font-family:Arial,Helvetica,sans-serif}}
.hd{{background:var(--hd);font-weight:700}}.hd td{{background:var(--hd);font-weight:700;font-size:7.5pt;text-align:center;font-family:Arial,Helvetica,sans-serif}}
.hd td.srhd{{font-size:6pt;font-family:Arial,Helvetica,sans-serif}}
.fill{{color:#111;font-family:"Times New Roman",Times,serif;font-weight:400;font-size:6pt;text-align:center}}
.fill.supplier{{font-family:Cambria,"Times New Roman",serif;font-weight:700;font-size:7.5pt}}
td.act,td.rmk,table.data tr.data td{{font-family:"Times New Roman",Times,serif;font-size:6pt;text-align:center;color:#111;background:#fff;font-weight:400}}
td.act-h{{font-family:Cambria,"Times New Roman",serif;font-size:6pt;background:var(--hd);font-weight:700}}
.sheet.addl td.act-h{{font-size:7.5pt}}
.sheet.addl table.data td{{font-size:7pt}}
.sheet.addl .hd td{{font-size:7.5pt}}
.sheet.addl .fill{{font-family:Cambria,"Times New Roman",serif;font-size:7.5pt}}
.sig{{min-height:52px;height:52px;padding:3px 5px;display:block;box-sizing:border-box;font-size:7.5pt;font-weight:700;font-family:"Times New Roman",Times,serif;line-height:1.15}}
.ft td{{height:58px;vertical-align:top;padding:3px 4px;background:#fff}}
.ttl{{text-align:center;font-weight:700;font-size:10.5pt;background:var(--hd);letter-spacing:0;font-family:Arial,Helvetica,sans-serif}}
.loc{{background:var(--hd);font-weight:700;font-size:6pt;font-family:Arial,Helvetica,sans-serif}}
.gap td{{height:8px;font-size:1pt;padding:0;background:#fff}}
.gap2 td{{height:3px;font-size:1pt;padding:0;background:#fff}}
table.data tr.data td{{height:16px}}
table.data tr.hdr{{height:18px}}
table.data tr.hdr td{{height:18px}}
.note{{font-family:Arial,Helvetica,sans-serif;font-size:6pt;font-weight:700;text-align:left}}
td.ok,td.ok[contenteditable],td.rmk.ok,td.act.ok{{background:#cfeedd !important;background-color:#cfeedd !important;color:#166534 !important;font-weight:700 !important}}
td.nok,td.nok[contenteditable],td.rmk.nok,td.act.nok{{background:#ffc5c0 !important;background-color:#ffc5c0 !important;color:#b91c1c !important;font-weight:700 !important}}
.foot{{width:100%;border-collapse:collapse;margin-top:3px;font-size:6pt;font-family:Arial,Helvetica,sans-serif}}
.foot td{{border:0 !important;padding:2px 0;background:transparent}}
.foot .mid{{font-style:italic;text-align:center;font-size:4.5pt}}
.foot .right{{text-align:right}}
#root{{overflow-x:auto;-webkit-overflow-scrolling:touch}}
@media print{{
body{{background:#fff}}.bar{{display:none}}
.sheet{{margin:0 auto;border:none;outline:none;max-width:9.9in;width:9.9in;min-width:0;padding:0;page-break-after:always}}
.brand{{width:9.188in;margin:0.02in auto 0.20in}}
.brand .banner{{width:9.188in;height:0.398in;object-fit:fill}}
table.data{{width:9.598in;min-width:0;margin:0 auto;table-layout:fixed}}
.sheet:not(.addl) table.data tr.data td{{height:26px}}
.sheet.addl table.data tr.data td{{height:20.5px}}
.sheet:not(.addl) td.note{{height:30px}}
.sheet.addl td.note{{height:24px}}
.sig{{min-height:60px;height:60px}}
.ft td{{height:68px}}
td,th,.fill,.lab,.hd td{{color:#111 !important}}
td.lab,td.lab[contenteditable]{{background:#fff !important;background-color:#fff !important}}
td.ok,td.nok,td.ok[contenteditable],td.nok[contenteditable],td.rmk.ok,td.rmk.nok,td.act.ok,td.act.nok{{background:#fff !important;background-color:#fff !important;color:#111 !important;font-weight:400 !important}}
@page{{size:letter landscape;margin:0.31in 0.52in 0.30in 0.52in}}
}}
</style></head><body><div class="bar"><b>TATA Advance System – Inspection Report Mechanical</b><span>Exact Word / HQA-TMP12-v3.1</span><button onclick="window.print()">Print / Save PDF</button></div><div id="root" spellcheck="false"></div>
<script>
const BANNER="data:image/jpeg;base64,{BANNER}";
// Exact blank Word form (Tata advance system format.docx / HQA-TMP12-v3.1).
const blankRow=(sl)=>({{"sl":String(sl),"p":"","s":"","z":"","t":"","i":"","id":"","v":["","","","",""],"rmk":""}});
const H={{loc:"ECity/Vemagal",supplier:"",drg:"",desc:"",raw:"",fin:"",qty:"",lot:"",issue:"",sample:"",po:"",proj:"",heat:"",test:"",stage:"",irn:"",date:"",prev:"",wo:"",route:"",part:"",visual:"",sheet:"",dcr:"",concession:""}};
let SHEETS=[
{{rows:Array.from({{length:12}},(_,i)=>blankRow(i+1))}},
{{rows:Array.from({{length:24}},(_,i)=>blankRow(i+13))}}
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
 return `<td class="rmk c" contenteditable>${{txt}}</td>`;
}};
const rowActs=(tr)=>[...tr.children].filter(td=>td.classList.contains("act"));
const actualClass=(spec,tol,raw)=>{{
 const v=String(raw??"").trim();
 if(!v) return "";
 const token=v.replace(/\\s/g,"").toUpperCase();
 if(["OK","PASS","P","GOOD","ACCEPT","ACCEPTED","YES"].includes(token)) return "ok";
 if(["NG","NOK","FAIL","F","REJECT","REJECTED","BAD","NO"].includes(token)) return "nok";
 const lim=parseTol(spec,tol);
 const n=num(v);
 if(n==null||!lim) return "";
 return n<lim.lo-1e-9||n>lim.hi+1e-9?"nok":"ok";
}};
const paintRowActuals=(tr)=>{{
 const cells=[...tr.children];
 const acts=rowActs(tr);
 if(!acts.length) return;
 const spec=(cells.find(c=>c.classList.contains("spec"))||cells[2]||{{}}).innerText||"";
 const tol=(cells.find(c=>c.classList.contains("tol"))||cells[4]||{{}}).innerText||"";
 acts.forEach(td=>{{
  td.classList.remove("ok","nok");
  const tone=actualClass(spec,tol,td.innerText);
  if(tone) td.classList.add(tone);
 }});
 const rmk=cells.find(c=>c.classList.contains("rmk"));
 if(!rmk) return;
 rmk.classList.remove("ok","nok");
 const txt=(rmk.innerText||"").trim();
 if(/not\\s*ok/i.test(txt)) rmk.classList.add("nok");
 else if(/^ok$/i.test(txt)) rmk.classList.add("ok");
}};
const samples=(r)=>{{
 const a=Array.isArray(r.v)?r.v.slice():[r.v??"","","","",""];
 while(a.length<5)a.push("");
 return a.slice(0,5).map((x)=>`<td class="act c" contenteditable>${{x??""}}</td>`).join("");
}};
const brand=()=>`<table class="brand"><tr><td><img class="banner" alt="TATA ADVANCED SYSTEMS" src="${{BANNER}}"></td></tr></table>`;
const pad2=(n)=>String(n).padStart(2,"0");
function build(){{
 const total=SHEETS.length;
 return SHEETS.map((s,k)=>{{
  const sheetNo=`${{k+1}} OF ${{total}}`;
  const sheetWord=`Sheet:${{pad2(k+1)}} Of ${{pad2(total)}}`;
  let h=`<div class="sheet${{k? " addl":""}}">${{brand()}}<table class="data"><colgroup><col class="sr"><col class="p"><col class="s"><col class="z"><col class="t"><col class="i"><col class="id"><col class="act"><col class="act"><col class="act"><col class="act"><col class="act"><col class="rmk"></colgroup>`;
  if(k===0){{
   h+=`<tr><td class="loc" colspan="2">Location : <span contenteditable>${{H.loc}}</span></td><td class="ttl" colspan="11">INSPECTION REPORT - Mechanical</td></tr>`;
   h+=`<tr class="hdr"><td class="lab" colspan="2" rowspan="2">Supplier Name &amp; Code:</td><td colspan="3" rowspan="2" class="fill supplier" contenteditable>${{H.supplier}}</td><td class="lab" rowspan="2">Qty. Offered:</td><td colspan="2" rowspan="2" class="c fill" contenteditable>${{H.qty}}</td><td class="lab" rowspan="2">Lot size:</td><td rowspan="2" class="c fill" contenteditable>${{H.lot}}</td><td class="lab" colspan="2">Inspection Report No.:</td><td class="fill" contenteditable>${{H.irn}}</td></tr>`;
   h+=`<tr class="hdr"><td class="lab" colspan="2">Date :</td><td class="fill" contenteditable>${{H.date}}</td></tr>`;
   h+=`<tr class="hdr"><td class="lab" colspan="2">Part/Drg. No :</td><td colspan="3" class="fill" contenteditable>${{H.drg}}</td><td class="lab">Issue No.:</td><td colspan="2" class="fill" contenteditable>${{H.issue}}</td><td class="lab">Sample size:</td><td class="fill" contenteditable>${{H.sample}}</td><td class="lab" colspan="2">Previous FAI No &amp; Date</td><td class="fill" contenteditable>${{H.prev}}</td></tr>`;
   h+=`<tr class="hdr"><td class="lab" colspan="2">Description :</td><td colspan="3" class="fill" contenteditable>${{H.desc}}</td><td class="lab">PO No:</td><td colspan="2" class="fill" contenteditable>${{H.po}}</td><td class="lab">Project No.</td><td class="fill" contenteditable>${{H.proj}}</td><td class="lab" colspan="2">W.O/ Receipt No.:</td><td class="fill" contenteditable>${{H.wo}}</td></tr>`;
   h+=`<tr class="hdr"><td class="lab" colspan="2">Raw Material:</td><td colspan="3" class="fill" contenteditable>${{H.raw}}</td><td class="lab">Heat No.:</td><td colspan="4" class="fill" contenteditable>${{H.heat}}</td><td class="lab" colspan="2">Route Card No:</td><td class="fill" contenteditable>${{H.route}}</td></tr>`;
   h+=`<tr class="hdr"><td class="lab" colspan="2" rowspan="2">Finishing</td><td colspan="3" rowspan="2" class="fill" contenteditable>${{H.fin}}</td><td class="lab" rowspan="2">Test Reports</td><td colspan="4" rowspan="2" class="fill" contenteditable>${{H.test}}</td><td class="lab" colspan="2">Sheet No.:</td><td class="fill" contenteditable>${{sheetNo}}</td></tr>`;
   h+=`<tr class="hdr"><td class="lab" colspan="2" rowspan="2">Part Serial No.:</td><td class="fill" rowspan="2" contenteditable>${{H.part}}</td></tr>`;
   h+=`<tr class="hdr"><td class="lab" colspan="2">DCR No</td><td colspan="3" class="fill" contenteditable>${{H.dcr||""}}</td><td class="lab">Concession No</td><td colspan="4" class="fill" contenteditable>${{H.concession||""}}</td></tr>`;
   h+=`<tr class="gap"><td colspan="13"></td></tr>`;
   h+=`<tr class="gap2"><td colspan="13"></td></tr>`;
  }}else{{
   h+=`<tr><td class="ttl" colspan="13">INSPECTION REPORT - Additional Sheet</td></tr>`;
   h+=`<tr><td class="lab" colspan="2">Part/Drg. No :</td><td colspan="3" class="fill" contenteditable>${{H.drg}}</td><td class="lab">Description :</td><td colspan="3" class="fill" contenteditable>${{H.desc}}</td><td class="lab">Inspection Report No.</td><td colspan="2" class="fill" contenteditable>${{H.irn}}</td><td contenteditable>${{sheetWord}}</td></tr>`;
  }}
  h+=`<tr class="hd c"><td class="srhd" rowspan="2">SR / CH. NO.</td><td rowspan="2">Parameters</td><td rowspan="2">Specification</td><td rowspan="2">Zone</td><td rowspan="2">Tol.</td><td rowspan="2">Instrument/ Jig/Fixture</td><td rowspan="2">Inst. ID No</td><td colspan="5" class="act-h">Part SL. No. &amp; Actual Dimensions</td><td rowspan="2">Remarks</td></tr>`;
  h+=`<tr class="hd c"><td class="fill">${{H.part||""}}</td><td></td><td></td><td></td><td></td></tr>`;
  const body=s.rows.filter(r=>!(r.sec!==undefined&&r.sec!==null&&String(r.sec).trim()===""&&!r.p&&!r.s));
  body.forEach((r)=>{{
   if(r.sec!==undefined&&r.sec!==null&&String(r.sec).trim()!==""){{
    h+=`<tr class="data"><td></td><td colspan="2" class="c" style="font-weight:700" contenteditable>${{String(r.sec)}}</td><td colspan="10"></td></tr>`;
    return;
   }}
   h+=`<tr class="data">${{E(r.sl,"c")}}${{E(r.p,"c")}}${{E(r.s,"c spec")}}${{E(r.z,"c")}}${{E(r.t,"c tol")}}${{E(r.i,"c")}}${{E(r.id,"c")}}${{samples(r)}}${{rmkCell(r)}}</tr>`;
  }});
  if(k===0){{
   h+=`<tr><td class="note" colspan="13" contenteditable>Visual Inspection : ${{H.visual||""}}</td></tr>`;
   h+=`<tr><td class="note" colspan="5" contenteditable>Inspected Quantity: ${{H.qty? H.qty+" No." : "01 No."}}</td><td class="note" colspan="3" contenteditable>Accepted:</td><td class="note" colspan="5" contenteditable>Rejected:</td></tr>`;
   h+=`<tr><td class="note" colspan="13" contenteditable>Remarks:<br><br><br>Note :Please capture all Notes from the drawing</td></tr>`;
  }}else{{
   h+=`<tr><td class="note" colspan="13" contenteditable>Remarks:</td></tr>`;
  }}
  h+=`<tr class="ft"><td colspan="4"><div class="sig">Inspected By:<br>(Signature &amp; Date):</div></td><td colspan="5"><div class="sig">Witnessed/Approved By:<br>(Signature &amp; Date):</div></td><td colspan="4"><div class="sig">Customer (if Applicable):<br>(Signature &amp; Date):</div></td></tr>`;
  return h+`</table><table class="foot"><tr><td>HQA-TMP12-v3.1</td><td class="mid">Internal use only</td><td class="right">${{k+1}} of ${{total}}</td></tr></table></div>`;
 }}).join("");
}}
function bindActuals(root){{
 const onEdit=(ev)=>{{
  const td=ev.target&&ev.target.closest?ev.target.closest("td"):null;
  if(!td) return;
  const tr=td.parentElement;
  if(!tr) return;
  const cells=[...tr.children];
  const acts=rowActs(tr);
  if(!acts.length) return;
  if(!(td.classList.contains("act")||td.classList.contains("spec")||td.classList.contains("tol")||td.classList.contains("rmk"))) return;
  const spec=(cells.find(c=>c.classList.contains("spec"))||cells[2]).innerText;
  const tol=(cells.find(c=>c.classList.contains("tol"))||cells[4]).innerText;
  const r={{s:spec,t:tol,v:acts.map(c=>c.innerText.trim())}};
  const txt=autoRmk(r);
  const rmk=cells.find(c=>c.classList.contains("rmk"));
  if(rmk){{
   const cur=(rmk.innerText||"").trim();
   if(cur===""||cur==="OK"||cur==="Not OK") rmk.textContent=txt;
  }}
  paintRowActuals(tr);
 }};
 root.querySelectorAll("table.data").forEach(tbl=>{{
  tbl.addEventListener("input",onEdit);
  tbl.addEventListener("keyup",onEdit);
  tbl.addEventListener("paste",(ev)=>setTimeout(()=>onEdit(ev),0));
 }});
 root.querySelectorAll("table.data tr").forEach(tr=>{{ if(rowActs(tr).length) paintRowActuals(tr); }});
}}
document.getElementById("root").innerHTML=build();
bindActuals(document.getElementById("root"));
</script></body></html>
"""

OUT.write_text(HTML, encoding="utf-8")
print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
