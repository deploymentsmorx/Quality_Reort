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
};

const dest = path.join(root, "app", "html_formats.json");
fs.writeFileSync(dest, JSON.stringify(pack));
console.log("Wrote", dest);