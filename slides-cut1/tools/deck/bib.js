// The sources of the slides come from the bibliography of the thesis (thesis/refs.bib), so that a slide and the
// thesis name a source in the same way. cite("key") gives the short form that stands on a slide, "Kokolis et al.
// (2025)", and full("key") the entry of the list of references at the end of the deck.
const fs = require("fs");
const path = require("path");

const FILE = path.join(__dirname, "..", "..", "..", "thesis", "refs.bib");
// Short forms that the fields of an entry do not give: the year of the original where the entry is a reprint, and
// names with a particle.
const SHORT = {
  moore1965: "Moore (1965)",
  vonneumann1945: "von Neumann (1945)",
  pontryagin2018: "Pontryagin (1962)",
  mpi1995: "MPI Forum (1995)",
  mpiforum: "MPI Forum (n.d.)",
  kernel_numa: "Linux kernel documentation, What is NUMA?",
  kernel_mempolicy: "Linux kernel documentation, NUMA Memory Policy",
  kernel_pin: "Linux kernel documentation, pin_user_pages()",
  kernel_ib: "Linux kernel documentation, InfiniBand",
  libfabric_man: "libfabric manual",
  gpudirect: "NVIDIA, GPUDirect RDMA",
  nixl: "NVIDIA, NIXL (2026)",
  dynamo: "NVIDIA, Dynamo (2026)",
  nccl: "NVIDIA, NCCL (2026)",
  vllm_disagg: "vLLM Project, Disaggregated Prefilling",
  llmd: "llm-d Project",
  chm_ramac: "Computer History Museum, RAMAC",
  ibm_system360: "IBM, System/360",
  ibm_tabulator: "IBM, The Punched Card Tabulator",
  nvidia_cx4_tuning: "NVIDIA, tuning notes for ConnectX-4 (2024)",
  uecspec: "Ultra Ethernet Consortium (2025)",
  desensi2020slingshot: "De Sensi et al. (2020)",
  nvidia_quantum2: "NVIDIA, Quantum-2 InfiniBand",
  rdmacore: "rdma-core (2026)",
  eweek2002infiniband: "eWeek (2002)",
};

function clean(v) {
  return String(v || "")
    .replace(/\\textmu\{\}/g, "µ").replace(/\\&/g, "&").replace(/\\_/g, "_").replace(/\\%/g, "%").replace(/\\#/g, "#")
    .replace(/``|''/g, "\"").replace(/~/g, " ").replace(/---|--|[\u2013\u2014]/g, "-").replace(/\\[a-zA-Z]+\s*/g, "")
    .replace(/\$([^$]*)\$/g, "$1").replace(/[{}]/g, "").replace(/\s+/g, " ").trim();
}
function parse(text) {
  const out = {};
  for (const chunk of text.split(/\n(?=@)/)) {
    const head = chunk.match(/^@(\w+)\{([^,\s]+),/);
    if (!head) continue;
    const fields = {};
    // a field is "name = {value}," on one or more lines; the value ends at the closing brace of its first level
    const re = /^\s*(\w+)\s*=\s*\{/gm;
    let m;
    while ((m = re.exec(chunk))) {
      let depth = 1, i = re.lastIndex;
      for (; i < chunk.length && depth; i++) { if (chunk[i] === "{") depth++; else if (chunk[i] === "}") depth--; }
      fields[m[1].toLowerCase()] = chunk.slice(re.lastIndex, i - 1);
      re.lastIndex = i;
    }
    out[head[2]] = { type: head[1].toLowerCase(), fields };
  }
  return out;
}
// thesis/refs.bib is generated (thesis/tools/make_bib.py); the entries added by hand on December 7, 2026 are in
// thesis-cut1/refs-added.bib until they are verified and moved into the generated file.
const ADDED = path.join(__dirname, "..", "..", "..", "thesis-cut1", "refs-added.bib");
const BIB = Object.assign(parse(fs.readFileSync(FILE, "utf8")), fs.existsSync(ADDED) ? parse(fs.readFileSync(ADDED, "utf8")) : {});

// "First Last", "Last, First" or "{An Organization}" -> the name that is cited
function lastName(a) {
  a = a.trim();
  if (/^\{.*\}$/.test(a)) return clean(a);
  if (a.includes(",")) return clean(a.split(",")[0]);
  const parts = clean(a).split(" ");
  return parts[parts.length - 1];
}
function names(key) {
  const e = BIB[key]; if (!e) throw new Error("no entry " + key + " in thesis/refs.bib");
  const raw = (e.fields.author || e.fields.editor || "").split(/\s+and\s+/).filter(Boolean);
  return raw;
}
function year(key) {
  const y = clean(BIB[key].fields.year || "");
  return /^n\.?d\.?$/i.test(y) || !y ? "n.d." : y;
}
function cite(key) {
  if (SHORT[key]) return SHORT[key];
  const a = names(key);
  let who;
  if (!a.length) who = clean(BIB[key].fields.title);
  else if (a.length === 1) who = lastName(a[0]);
  else if (a.length === 2 && lastName(a[1]) !== "others") who = lastName(a[0]) + " and " + lastName(a[1]);
  else who = lastName(a[0]) + " et al.";
  return who + " (" + year(key) + ")";
}
// the entry of the list of references: who, year, title, and where it appeared
function full(key) {
  const e = BIB[key], f = e.fields;
  const a = names(key).map((n) => (lastName(n) === "others" ? "others" : (/^\{.*\}$/.test(n.trim()) ? clean(n) : clean(n.includes(",") ? n.split(",").reverse().join(" ") : n))));
  const who = !a.length ? "" : a.length <= 3 ? a.join(", ").replace(/, others$/, " and others") : a[0] + " and others";
  const where = clean(f.journal || f.booktitle || f.howpublished || f.publisher || f.institution || "");
  const id = f.eprint ? "arXiv:" + clean(f.eprint) : (f.doi ? "doi:" + clean(f.doi) : "");
  const stop = (t) => (/[.?!]$/.test(t) ? t : t + ".");
  return [who, "(" + year(key) + ").", stop(clean(f.title)), where ? stop(where) : "", id ? id + "." : ""].filter(Boolean).join(" ");
}
const sortKey = (key) => (names(key).length ? lastName(names(key)[0]) : clean(BIB[key].fields.title)).toLowerCase() + " " + year(key);

module.exports = { BIB, cite, full, sortKey, has: (k) => !!BIB[k] };
