// Engine tests (Node >= 18): node tests/engine.test.mjs [dataset file]
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { prepare, valueKey, statKey } from "../js/dataset.js";
import { createSequence, mastery, unlockedTypes, isUnlocked, typesMastery, MAX_BOX, MASTERED_BOX } from "../js/engine.js";

const file = process.argv[2] || new URL("../data/pays-du-monde.fr.json", import.meta.url);
const ds = prepare(JSON.parse(readFileSync(file, "utf8")));
console.log(`${ds.title}: ${ds.items.length} items, ${ds.questionTypes.length} question types`);

// ---- progressive unlocking
{
  const empty = {};
  const locked = ds.questionTypes.filter((q) => q.unlock).map((q) => q.id);
  assert.ok(locked.length > 0, "some types must be locked at start");
  for (let s = 0; s < 50; s++) {
    const next = createSequence(ds, empty, { choices: 5, sequenceLength: 10 });
    for (let i = 0; i < 10; i++) assert.ok(!locked.includes(next().type.id), "locked type offered to a beginner");
  }
  const qt = ds.questionTypes.find((q) => q.unlock?.after?.length);
  const fake = {};
  for (const dep of qt.unlock.after) {
    const t = ds.questionTypes.find((q) => q.id === dep);
    t.eligible.slice(0, Math.floor(t.eligible.length * 0.34)).forEach((it) => { fake[statKey(t, it)] = { box: MASTERED_BOX, ok: 3, ko: 0, last: Date.now() }; });
  }
  assert.ok(!isUnlocked(ds, qt, fake), `locked at ${typesMastery(ds, fake, qt.unlock.after)} %`);
  for (const dep of qt.unlock.after) {
    const t = ds.questionTypes.find((q) => q.id === dep);
    t.eligible.forEach((it) => { fake[statKey(t, it)] = { box: MASTERED_BOX, ok: 3, ko: 0, last: Date.now() }; });
  }
  assert.ok(isUnlocked(ds, qt, fake), "unlocked at 100 %");
  console.log(`Unlocking: ${locked.length} types locked at start, ${unlockedTypes(ds, {}).length} available`);
}

const stats = {};
const settings = { choices: 5, sequenceLength: 10 };
const typeCount = {};
let groupChecks = 0, groupOk = 0;

function answer(key, ok) {
  const s = stats[key] || { box: 0, ok: 0, ko: 0, last: 0 };
  if (ok) { s.ok++; s.box = Math.min(MAX_BOX, s.box + 1); } else { s.ko++; s.box = 0; }
  s.last = Date.now();
  stats[key] = s;
}

for (let seq = 0; seq < 300; seq++) {
  const next = createSequence(ds, stats, settings);
  const used = new Set();
  for (let i = 0; i < settings.sequenceLength; i++) {
    const q = next();
    assert.ok(q, "a question must be produced");
    const qt = q.type;
    typeCount[qt.id] = (typeCount[qt.id] || 0) + 1;
    for (const it of q.items) {
      const k = statKey(qt, it);
      assert.ok(!used.has(k), `pair repeated within the sequence: ${k}`);
      used.add(k);
    }
    if (q.mode === "single") {
      const keys = q.options.map((o) => valueKey(ds, qt.find, o.value));
      assert.equal(new Set(keys).size, keys.length, `duplicate options (${qt.id})`);
      const n = qt.choices || settings.choices;
      const distinct = new Set(qt.eligible.map((it) => valueKey(ds, qt.find, it[qt.find]))).size;
      const correct = q.options.filter((o) => o.correct);
      // With several correct answers, the wrong options can only come from the values that are not
      // correct for this question: a small dataset may not have enough of them to fill all the choices.
      const correctKeys = qt.answersByGiven.get(valueKey(ds, qt.given, q.given));
      const wrongDistinct = new Set(qt.eligible.map((it) => valueKey(ds, qt.find, it[qt.find]))
        .filter((k) => !correctKeys.has(k))).size;
      const expected = qt.multi ? Math.min(n, correct.length + wrongDistinct) : Math.min(n, distinct);
      assert.equal(q.options.length, expected, `number of options (${qt.id})`);
      if (!qt.multi) assert.equal(correct.length, 1, "exactly one correct answer");
      for (const o of q.options) {
        const really = qt.answersByGiven.get(valueKey(ds, qt.given, q.given)).has(valueKey(ds, qt.find, o.value));
        assert.equal(o.correct, really, "correct answers flagged properly");
      }
      if (ds.groupAttr && qt.find !== ds.groupAttr && qt.given !== ds.groupAttr) {
        groupChecks++;
        const same = q.options.filter((o) => o.item[ds.groupAttr] === q.target[ds.groupAttr]).length;
        // N-2 from the same group + 1 from another; with 2 choices, the trap is from the same group.
        if (same === (n === 2 ? 2 : n - 1)) groupOk++;
      }
      // Simulated player: knows 70 % of the answers.
      answer(statKey(qt, q.target), Math.random() < 0.7);
    } else {
      assert.equal(new Set(q.items.map((it) => valueKey(ds, qt.given, it[qt.given]))).size, q.items.length);
      assert.equal(new Set(q.items.map((it) => valueKey(ds, qt.find, it[qt.find]))).size, q.items.length);
      // Pairs are not repeated within a sequence: a type with few items may run short of companions.
      if (qt.eligible.length >= settings.sequenceLength * settings.choices) {
        assert.equal(q.items.length, settings.choices, `number of pairs (${qt.id})`);
      } else {
        assert.ok(q.items.length >= 2 && q.items.length <= settings.choices, `number of pairs (${qt.id})`);
      }
      for (const it of q.items) answer(statKey(qt, it), Math.random() < 0.7);
    }
  }
}
console.log("Questions per type:", typeCount);
console.log(`Group rule respected: ${groupOk}/${groupChecks}`);
const m = mastery(ds, stats);
console.log(`After 300 simulated sequences: ${m.percent} % mastered, ${m.seen}/${m.total} pairs seen`);
console.log("OK");

// ---- synthetic dataset: several possible correct answers (family → animals)
const multi = prepare(JSON.parse(readFileSync(new URL("./fixture-multi.json", import.meta.url), "utf8")));
const fam = multi.questionTypes.find((q) => q.id === "family>name");
assert.ok(fam && fam.multi, "family>name must have multiple answers");
assert.ok(!multi.questionTypes.find((q) => q.id === "name>family").multi);
const counts = {};
for (let s = 0; s < 500; s++) {
  const next = createSequence(multi, {}, { choices: 4, sequenceLength: 5 });
  for (let i = 0; i < 5; i++) {
    const q = next();
    if (!q) break;
    if (q.type.id === "family>name") {
      const c = q.options.filter((o) => o.correct).length;
      assert.ok(c >= 1 && c <= 3, "between 1 and N-1 correct answers");
      counts[c] = (counts[c] || 0) + 1;
    }
    if (q.mode === "match") {
      assert.equal(new Set(q.items.map((it) => it.family)).size, q.items.length, "distinct families in the match");
    }
  }
}
console.log("family>name — number of correct answers offered:", counts);
console.log("OK (multi)");
