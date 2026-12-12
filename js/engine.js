// Game engine: item selection (Leitner-style spaced repetition) and question building.

import { valueKey, statKey, trackedKeys } from "./dataset.js";

export const MAX_BOX = 5;
export const MASTERED_BOX = 3; // a (type, item) pair is "mastered" from this box on

// Draw weight per box: the more reliable an answer, the less often it comes back. No notion of time.
const BOX_WEIGHTS = [16, 8, 4, 2, 1, 0.5];

/**
 * Target composition of a sequence (share of questions):
 * - review      : wrongly answered pairs (last answer wrong, or mistake not yet corrected);
 * - consolidate : correctly answered pairs, asked again now and then (least reliable first);
 * - new         : the rest, pairs never asked.
 * If a category lacks candidates, its share goes to the others.
 */
export const SEQUENCE_MIX = { review: 0.4, consolidate: 0.1 };
const FALLBACK_ORDER = ["review", "new", "consolidate"];

const rand = Math.random;

export function shuffle(arr) {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function weightedPick(entries) {
  const total = entries.reduce((s, e) => s + e.w, 0);
  let r = rand() * total;
  for (const e of entries) {
    r -= e.w;
    if (r <= 0) return e.v;
  }
  return entries[entries.length - 1]?.v;
}

const randomPick = (arr) => arr[Math.floor(rand() * arr.length)];

/** Category of a pair: "new" (never asked), "review" (wrongly answered) or "consolidate" (correctly answered). */
export function categoryOf(stat) {
  if (!stat) return "new";
  if (stat.box === 0 || (stat.ko > 0 && stat.box < 2)) return "review";
  return "consolidate";
}

/** Picks an item from `candidates` (already filtered by category if `category` is given). */
function pickItem(qt, candidates, ctx, category = "any") {
  if (!candidates.length) return null;
  // Group balancing (dataset option `balanceGroups`): each group present among the
  // candidates has the same chance of being drawn, whatever its number of items.
  const g = ctx.balanceGroups ? ctx.groupAttr : null;
  const groupSize = new Map();
  if (g) for (const it of candidates) groupSize.set(it[g], (groupSize.get(it[g]) || 0) + 1);
  const share = (it) => (g ? 1 / groupSize.get(it[g]) : 1);
  if (category === "new") {
    return g ? weightedPick(candidates.map((it) => ({ v: it, w: share(it) }))) : randomPick(candidates);
  }
  return weightedPick(candidates.map((it) => {
    const s = ctx.stats[statKey(qt, it)];
    let w;
    if (!s) w = 4;
    else if (categoryOf(s) === "review") w = BOX_WEIGHTS[s.box] * (1 + s.ko / (s.ok + s.ko));
    else w = BOX_WEIGHTS[s.box];
    return { v: it, w: w * share(it) };
  }));
}

/**
 * Selects "companion" items according to the grouping rule:
 * N-2 in the same group as the target, 1 in another group, topped up at random if needed.
 * `accept(it)` filters candidates; `onTake(it)` updates the uniqueness constraints.
 */
function pickCompanions(ds, target, pool, count, accept, onTake, pick) {
  const out = [];
  const take = (cands, n) => {
    for (let i = 0; i < n; i++) {
      const ok = cands.filter((it) => !out.includes(it) && it !== target && accept(it));
      if (!ok.length) return;
      const it = pick(ok);
      out.push(it);
      onTake(it);
    }
  };
  const g = ds.groupAttr;
  if (g && target[g] != null) {
    const same = pool.filter((it) => it[g] === target[g]);
    const other = pool.filter((it) => it[g] !== target[g]);
    // With a single companion (2 choices), it comes from the same group: it is the closest trap.
    take(same, count >= 2 ? count - 1 : count);
    take(other, count - out.length);
  }
  take(pool, count - out.length);
  return out;
}


/** Prepares a sequence: returns a function that produces the next question. */
export function createSequence(ds, stats, settings, saved = null) {
  const usedInSequence = new Set(saved?.used || []); // avoids asking the same pair twice in a sequence
  let lastType = saved?.lastType ?? null;
  let index = saved?.index ?? 0;

  // Sequence plan: number of questions per category, based on available candidates.
  const avail = { review: 0, consolidate: 0, new: 0 };
  for (const qt of unlockedTypes(ds, stats)) {
    for (const it of qt.eligible) {
      const c = categoryOf(stats[statKey(qt, it)]);
      if (c in avail) avail[c]++;
    }
  }
  const L = settings.sequenceLength;
  const nReview = Math.min(Math.round(L * SEQUENCE_MIX.review), avail.review);
  const nCons = Math.min(Math.round(L * SEQUENCE_MIX.consolidate), avail.consolidate);
  const plan = saved?.plan || shuffle([
    ...Array(nReview).fill("review"),
    ...Array(nCons).fill("consolidate"),
    ...Array(Math.max(0, L - nReview - nCons)).fill("new"),
  ]);

  function nextQuestion() {
    const ctx = { stats, balanceGroups: !!ds.balanceGroups, groupAttr: ds.groupAttr };
    const unlocked = unlockedTypes(ds, stats);
    const types = unlocked.filter((q) => q.id !== lastType || unlocked.length === 1);
    const wanted = plan[index] || "new";
    for (const category of [wanted, ...FALLBACK_ORDER.filter((c) => c !== wanted)]) {
      for (const qt of shuffle(types)) {
        const all = qt.eligible.filter((it) => !usedInSequence.has(statKey(qt, it)));
        const targets = all.filter((it) => categoryOf(stats[statKey(qt, it)]) === category);
        if (!targets.length) continue;
        const q = qt.mode === "match"
          ? buildMatch(ds, qt, targets, all, ctx, settings, category)
          : buildSingle(ds, qt, targets, ctx, settings, category);
        if (q) {
          index++;
          lastType = qt.id;
          q.category = category;
          for (const it of q.items) usedInSequence.add(statKey(qt, it));
          return q;
        }
      }
    }
    return null;
  }
  nextQuestion.plan = plan;
  /** Serializable sequence state, to resume it after a page reload. */
  nextQuestion.getState = () => ({ plan, index, used: [...usedInSequence], lastType });
  return nextQuestion;
}

function buildSingle(ds, qt, candidates, ctx, settings, category) {
  const target = pickItem(qt, candidates, ctx, category);
  if (!target) return null;
  const gKey = valueKey(ds, qt.given, target[qt.given]);
  const correctKeys = qt.answersByGiven.get(gKey);
  const tKey = valueKey(ds, qt.find, target[qt.find]);
  const n = qt.choices || settings.choices; // a question type may fix its number of choices

  // Possible additional correct answers (e.g. family → several animals).
  const extraCorrect = [];
  if (qt.multi && correctKeys.size > 1) {
    const others = shuffle(qt.eligible.filter((it) => {
      const k = valueKey(ds, qt.find, it[qt.find]);
      return k !== tKey && correctKeys.has(k);
    }));
    const extra = Math.floor(rand() * (Math.min(correctKeys.size - 1, n - 2) + 1));
    const seenKeys = new Set([tKey]);
    for (const it of others) {
      if (extraCorrect.length >= extra) break;
      const k = valueKey(ds, qt.find, it[qt.find]);
      if (!seenKeys.has(k)) { seenKeys.add(k); extraCorrect.push(it); }
    }
  }

  const usedFind = new Set([tKey, ...extraCorrect.map((it) => valueKey(ds, qt.find, it[qt.find]))]);
  // The grouping rule does not apply when the question is about the group itself.
  const groupedDs = qt.find === ds.groupAttr || qt.given === ds.groupAttr ? { ...ds, groupAttr: null } : ds;
  const distractors = pickCompanions(
    groupedDs, target, qt.eligible, n - 1 - extraCorrect.length,
    (it) => {
      const k = valueKey(ds, qt.find, it[qt.find]);
      return !usedFind.has(k) && !correctKeys.has(k);
    },
    (it) => usedFind.add(valueKey(ds, qt.find, it[qt.find])),
    randomPick,
  );
  const options = shuffle([
    { item: target, correct: true },
    ...extraCorrect.map((item) => ({ item, correct: true })),
    ...distractors.map((item) => ({ item, correct: false })),
  ]).map((o) => ({ ...o, value: o.item[qt.find] }));
  if (options.length < 2) return null;
  return { type: qt, mode: "single", multi: qt.multi, target, given: target[qt.given], options, items: [target] };
}

function buildMatch(ds, qt, targets, candidates, ctx, settings, category) {
  const target = pickItem(qt, targets, ctx, category);
  if (!target) return null;
  const usedGiven = new Set([valueKey(ds, qt.given, target[qt.given])]);
  const usedFind = new Set([valueKey(ds, qt.find, target[qt.find])]);
  const others = pickCompanions(
    ds, target, candidates, (qt.choices || settings.choices) - 1,
    (it) => !usedGiven.has(valueKey(ds, qt.given, it[qt.given])) && !usedFind.has(valueKey(ds, qt.find, it[qt.find])),
    (it) => {
      usedGiven.add(valueKey(ds, qt.given, it[qt.given]));
      usedFind.add(valueKey(ds, qt.find, it[qt.find]));
    },
    (arr) => pickItem(qt, arr, ctx),
  );
  const items = shuffle([target, ...others]);
  if (items.length < 2) return null;
  return { type: qt, mode: "match", items, right: shuffle(items) };
}

/** Percentage of mastered (type, item) pairs for a dataset. */
export function mastery(ds, stats) {
  const keys = trackedKeys(ds);
  if (!keys.length) return { percent: 0, mastered: 0, seen: 0, total: 0 };
  let mastered = 0;
  let seen = 0;
  for (const k of keys) {
    const s = stats[k];
    if (!s) continue;
    seen++;
    if (s.box >= MASTERED_BOX) mastered++;
  }
  return { percent: Math.floor((100 * mastered) / keys.length), mastered, seen, total: keys.length };
}

/** Mastery per question type. */
export function masteryByType(ds, stats) {
  return ds.questionTypes.map((qt) => {
    let mastered = 0;
    for (const it of qt.eligible) if ((stats[statKey(qt, it)]?.box ?? 0) >= MASTERED_BOX) mastered++;
    return { type: qt, mastered, total: qt.eligible.length, percent: Math.floor((100 * mastered) / qt.eligible.length) };
  });
}

/** Mastery (in %) of a set of question types. */
export function typesMastery(ds, stats, typeIds) {
  let mastered = 0;
  let total = 0;
  for (const qt of ds.questionTypes) {
    if (!typeIds.includes(qt.id)) continue;
    for (const it of qt.eligible) {
      total++;
      if ((stats[statKey(qt, it)]?.box ?? 0) >= MASTERED_BOX) mastered++;
    }
  }
  return total ? Math.floor((100 * mastered) / total) : 0;
}

/**
 * A question type with `unlock: {after: [ids], mastery: 50}` is only offered once the
 * mastery of the `after` types (or of the whole dataset if `after` is missing) is reached.
 */
export function isUnlocked(ds, qt, stats) {
  const u = qt.unlock;
  if (!u) return true;
  const pct = u.after?.length ? typesMastery(ds, stats, u.after) : mastery(ds, stats).percent;
  return pct >= (u.mastery ?? 0);
}

export function unlockedTypes(ds, stats) {
  const list = ds.questionTypes.filter((qt) => isUnlocked(ds, qt, stats));
  return list.length ? list : ds.questionTypes.filter((qt) => !qt.unlock);
}
