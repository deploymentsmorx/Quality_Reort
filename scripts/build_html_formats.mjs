import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const downloads = path.dirname(root);

function scriptReturn(html, keys) {
  let script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
  const cut = script.indexOf("// ===== RENDER");
  if (cut >= 0) script = script.slice(0, cut);
  else script = script.replace(/document\.getElementById[\s\S]*$/, "");
  const body = `${script}\nreturn {${keys.join(",")}};`;
  return new Function(body)();
}

const metsoHtml = fs.readFileSync(path.join(downloads, "files (1)", "Metso_Inspection_R1.html"), "utf8");
const { R } = scriptReturn(metsoHtml, ["R"]);

const tldHtml = fs.readFileSync(path.join(downloads, "files", "TLD_Maini_GSE_Inspection_R2.html"), "utf8");
const { HEADER, PAGES } = scriptReturn(tldHtml, ["HEADER", "PAGES"]);

const tataHtml = fs.readFileSync(path.join(downloads, "files", "Tata_Advanced_Systems_Inspection_R1.html"), "utf8");
const { H, SHEETS } = scriptReturn(tataHtml, ["H", "SHEETS"]);

const poojaHtml = fs.readFileSync(
  path.join(root, "frontend", "report-templates", "Pooja_Engineering_Works_Inspection_R1.html"),
  "utf8",
);
const pooja = scriptReturn(poojaHtml, ["H", "SHEETS"]);

const ieHtml = fs.readFileSync(
  path.join(root, "frontend", "report-templates", "Ingenious_Engineering_Inspection_Mechanical.html"),
  "utf8",
);
const ie = scriptReturn(ieHtml, ["H", "SHEETS"]);
let ieN = 1;
for (const sheet of ie.SHEETS) {
  for (const row of sheet.rows) row.sl = String(ieN++);
}

const pack = {
  inc520: { template: "Metso_Inspection_R1.html", record: R[0] },
  inc710639: { template: "Metso_Inspection_R3.html", record: R[1] },
  inc935738: { template: "Metso_Inspection_R2.html", record: R[2] },
  tmx150: { template: "TLD_Maini_GSE_Inspection_R2.html", header: HEADER, pages: PAGES },
  tata_mechanical: { template: "Tata_Advanced_Systems_Inspection_R1.html", header: H, sheets: SHEETS },
  pooja_mechanical: {
    template: "Pooja_Engineering_Works_Inspection_R1.html",
    header: pooja.H,
    sheets: pooja.SHEETS,
  },
  ie_mechanical: {
    template: "Ingenious_Engineering_Inspection_Mechanical.html",
    header: ie.H,
    sheets: ie.SHEETS,
  },
  annexure_ir: (() => {
    const annexHtml = fs.readFileSync(
      path.join(root, "frontend", "report-templates", "Annexure_to_Inspection_Report.html"),
      "utf8",
    );
    const annex = scriptReturn(annexHtml, ["H", "ROWS"]);
    return {
      template: "Annexure_to_Inspection_Report.html",
      header: annex.H,
      rows: annex.ROWS,
    };
  })(),
  ie_ctq: (() => {
    const ctqHtml = fs.readFileSync(
      path.join(root, "frontend", "report-templates", "Ingenious_CTQ_Inspection_Report.html"),
      "utf8",
    );
    const ctq = scriptReturn(ctqHtml, ["H", "PAGES"]);
    return {
      template: "Ingenious_CTQ_Inspection_Report.html",
      header: ctq.H,
      pages: ctq.PAGES,
    };
  })(),
  tld_mini_gse2: (() => {
    const miniHtml = fs.readFileSync(
      path.join(root, "frontend", "report-templates", "TLD_Mini_GSE_2_Inspection.html"),
      "utf8",
    );
    const mini = scriptReturn(miniHtml, ["H", "ROWS"]);
    return {
      template: "TLD_Mini_GSE_2_Inspection.html",
      header: mini.H,
      rows: mini.ROWS,
    };
  })(),
};

const dest = path.join(root, "app", "html_formats.json");
fs.writeFileSync(dest, JSON.stringify(pack));
console.log("Wrote", dest);