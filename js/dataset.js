// Dataset loading and preparation (subject-agnostic).

const CATALOG_URL = "data/datasets.json";

export async function loadCatalog() {
  const r = await fetch(CATALOG_URL, { cache: "no-cache" });
  if (!r.ok) throw new Error(`Catalogue introuvable (${r.status})`);
  return r.json();
}

export async function loadDataset(entry) {
  const r = await fetch(`data/${entry.file}`, { cache: "no-cache" });
  if (!r.ok) throw new Error(`Jeu de données introuvable : ${entry.file} (${r.status})`);
  return prepare(await r.json());
}

/** Comparison key of an attribute value (text or image). */
export function valueKey(ds, attr, value) {
  if (value == null) return null;
  return ds.attributes[attr]?.type === "image" ? value.url : String(value);
}

export function hasValue(item, attr) {
  const v = item[attr];
  if (v == null || v === "") return false;
  if (typeof v === "object" && !v.url) return false;
  return true;
}

function defaultPrompt(ds, qt) {
  const g = ds.attributes[qt.given].label;
  const f = ds.attributes[qt.find].label;
  return qt.mode === "match" ? `Associez : ${g} ↔ ${f}` : `${g} → ${f} ?`;
}

/** Generates single-choice question types for each pair of attributes. */
function generateQuestionTypes(ds) {
  const attrs = Object.keys(ds.attributes).filter((a) => !["group", "info", "kind"].includes(ds.attributes[a].role));
  const out = [];
  for (const g of attrs) for (const f of attrs) if (g !== f) out.push({ id: `${g}>${f}`, given: g, find: f, mode: "single" });
  return out;
}

export function prepare(ds) {
  ds.groupAttr = Object.keys(ds.attributes).find((a) => ds.attributes[a].role === "group") || null;
  ds.kindAttr = Object.keys(ds.attributes).find((a) => ds.attributes[a].role === "kind") || null;
  ds.titleAttr =
    Object.keys(ds.attributes).find((a) => ds.attributes[a].role === "title") ||
    Object.keys(ds.attributes).find((a) => ds.attributes[a].type === "text");
  ds.itemById = new Map(ds.items.map((it) => [it.id, it]));

  const types = ds.questionTypes?.length ? ds.questionTypes : generateQuestionTypes(ds);
  ds.questionTypes = [];
  for (const qt of types) {
    if (!ds.attributes[qt.given] || !ds.attributes[qt.find]) {
      console.warn("Question type skipped (unknown attribute)", qt);
      continue;
    }
    if (ds.attributes[qt.given].role === "info" || ds.attributes[qt.find].role === "info") {
      console.warn("Question type skipped (info attribute)", qt);
      continue;
    }
    const mode = qt.mode === "match" ? "match" : "single";
    const q = { ...qt, mode, prompt: qt.prompt || "" };
    if (!q.prompt) q.prompt = defaultPrompt(ds, q);
    // Optional filter: `where: {attribute: [allowed values]}` restricts the type to some items.
    const where = Object.entries(q.where || {}).map(([a, vals]) => [a, new Set([].concat(vals))]);
    q.eligible = ds.items.filter((it) => hasValue(it, q.given) && hasValue(it, q.find)
      && where.every(([a, vals]) => vals.has(it[a])));
    // Several correct answers are possible when one given value maps to several distinct answers.
    const answersByGiven = new Map();
    for (const it of q.eligible) {
      const gk = valueKey(ds, q.given, it[q.given]);
      if (!answersByGiven.has(gk)) answersByGiven.set(gk, new Set());
      answersByGiven.get(gk).add(valueKey(ds, q.find, it[q.find]));
    }
    q.answersByGiven = answersByGiven;
    q.multi = mode === "single" && [...answersByGiven.values()].some((s) => s.size > 1);
    const distinctFind = new Set(q.eligible.map((it) => valueKey(ds, q.find, it[q.find]))).size;
    if (q.eligible.length < 2 || distinctFind < 2) continue;
    // A match needs at least two distinct given values (the draw then guarantees uniqueness).
    if (mode === "match" && answersByGiven.size < 2) continue;
    ds.questionTypes.push(q);
  }
  // Unlock conditions: references to nonexistent types are ignored.
  const ids = new Set(ds.questionTypes.map((q) => q.id));
  for (const q of ds.questionTypes) {
    if (!q.unlock) continue;
    if (q.unlock.after) {
      const unknown = q.unlock.after.filter((id) => !ids.has(id));
      if (unknown.length) console.warn(`Unlock of ${q.id}: unknown types ignored`, unknown);
      q.unlock = { ...q.unlock, after: q.unlock.after.filter((id) => ids.has(id)) };
    }
  }
  return ds;
}

/** All tracked (question type, item) pairs: the basis of the mastery %. */
export function trackedKeys(ds) {
  const keys = [];
  for (const qt of ds.questionTypes) for (const it of qt.eligible) keys.push(statKey(qt, it));
  return keys;
}

export function statKey(qt, item) {
  return `${qt.id}|${item.id}`;
}
