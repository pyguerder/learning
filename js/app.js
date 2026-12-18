// Game UI: home, questions, summary, settings, item cards.

import * as store from "./storage.js";
import { loadCatalog, loadDataset, statKey, valueKey } from "./dataset.js";
import { createSequence, mastery, unlockedTypes, MAX_BOX } from "./engine.js";

const app = document.getElementById("app");
const CATEGORY_LABELS = { new: "nouveau", review: "à revoir", consolidate: "révision" };
let catalog = [];
const datasets = new Map(); // id -> prepared dataset
let keyHandler = null;

// ------------------------------------------------------------------ DOM helpers

function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "dataset") Object.assign(el.dataset, v);
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, v);
  }
  for (const c of children.flat()) {
    if (c == null || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}

function screen(...children) {
  setKeys(null);
  app.replaceChildren(...children.filter((c) => c != null && c !== false));
  window.scrollTo(0, 0);
}

function setKeys(fn) {
  if (keyHandler) document.removeEventListener("keydown", keyHandler);
  keyHandler = fn;
  if (fn) document.addEventListener("keydown", fn);
}

function progressBar(percent, label) {
  return h("div", { class: "bar", role: "progressbar", "aria-valuenow": percent, "aria-valuemin": 0, "aria-valuemax": 100 },
    h("div", { class: "bar-fill", style: `width:${percent}%` }),
    label ? h("span", { class: "bar-label" }, label) : null);
}

/** Renders an attribute value. During a question, images get no revealing text. */
function renderValue(ds, attr, value, { size = "m", hint = false } = {}) {
  const def = ds.attributes[attr];
  if (def.type === "image") {
    return h("img", { class: `val-img size-${size}${def.border ? " img-border" : ""}${def.square ? " img-square" : ""}`, src: value.url, alt: hint ? def.label : "Image", loading: "lazy", draggable: "false" });
  }
  return h("span", { class: `val-text size-${size}` }, value);
}

async function getDataset(id) {
  if (datasets.has(id)) return datasets.get(id);
  const entry = catalog.find((e) => e.id === id);
  if (!entry) throw new Error(`Jeu de données inconnu : ${id}`);
  const ds = await loadDataset(entry);
  datasets.set(id, ds);
  return ds;
}

// ------------------------------------------------------------------ item card

function itemCard(ds, item, { title } = {}) {
  const rows = [];
  for (const [attr, def] of Object.entries(ds.attributes)) {
    if (attr === ds.titleAttr || attr === ds.kindAttr || item[attr] == null || item[attr] === "") continue;
    if (attr === ds.groupAttr && item[attr] === item[ds.titleAttr]) continue; // a group card belongs to itself
    const v = item[attr];
    if (def.role === "info") {
      rows.push(h("p", { class: "card-info" }, h("strong", {}, `${def.label} `), v));
      continue;
    }
    if (def.type === "image") {
      rows.push(h("div", { class: "card-row card-img" },
        h("span", { class: "card-label" }, def.label),
        h("figure", {},
          h("img", { src: v.url, alt: `${def.label} : ${item[ds.titleAttr]}`, loading: "lazy",
            class: [def.border && "img-border", def.square && "img-square"].filter(Boolean).join(" ") || null }),
          v.credit ? h("figcaption", {}, v.source ? h("a", { href: v.source, target: "_blank", rel: "noopener" }, v.credit) : v.credit) : null)));
    } else {
      rows.push(h("div", { class: "card-row" }, h("span", { class: "card-label" }, def.label), h("span", { class: "card-value" }, v)));
    }
  }
  const kind = ds.kindAttr ? item[ds.kindAttr] : null;
  return h("article", { class: "card" },
    title || kind ? h("p", { class: "card-kicker" }, [title, kind].filter(Boolean).join(" · ")) : null,
    h("h3", {}, item[ds.titleAttr]),
    ...rows);
}

// ------------------------------------------------------------------ home

async function home(message) {
  const last = store.getLast();
  let selectedDs = last.dataset && catalog.some((c) => c.id === last.dataset) ? last.dataset : catalog[0]?.id;
  let pseudo = last.player && store.listPlayers().includes(last.player) ? last.player : "";

  const dsList = h("div", { class: "ds-list" });
  const playersList = h("div", { class: "chips" });
  const input = h("input", { type: "text", id: "pseudo", placeholder: "Votre pseudo", maxlength: 30, autocomplete: "off", value: pseudo });
  const status = h("div", { class: "status" });
  const start = h("button", { class: "btn primary big", onclick: () => go() }, "Commencer");

  function renderDs() {
    dsList.replaceChildren(...catalog.map((e) =>
      h("button", {
        class: "ds-card" + (e.id === selectedDs ? " selected" : ""), "aria-pressed": String(e.id === selectedDs),
        onclick: () => { selectedDs = e.id; renderDs(); refresh(); },
      }, h("strong", {}, e.title), h("span", {}, e.description || ""))));
  }

  function renderPlayers() {
    const players = store.listPlayers();
    playersList.replaceChildren(...players.map((p) =>
      h("button", {
        class: "chip" + (p === pseudo ? " selected" : ""),
        onclick: () => { pseudo = p; input.value = p; renderPlayers(); refresh(); },
      }, p)));
    playersList.hidden = !players.length;
  }

  async function refresh() {
    const p = store.normalizePseudo(input.value);
    start.disabled = !p || !selectedDs;
    status.replaceChildren();
    if (!selectedDs) return;
    try {
      const ds = await getDataset(selectedDs);
      const exists = store.listPlayers().includes(p);
      if (p && exists) {
        const stats = store.getStats(p, ds.id);
        const m = mastery(ds, stats);
        const unlocked = unlockedTypes(ds, stats).length;
        const sessions = store.getSessions(p, ds.id).length;
        status.append(h("p", {}, `${p} — ${ds.title}`), ...masteryBar(m),
          h("p", { class: "muted small" },
            `${sessions} séquence(s) jouée(s) · ${unlocked} type(s) de question débloqué(s) sur ${ds.questionTypes.length}`));
      } else {
        status.append(h("p", { class: "muted" }, `${ds.items.length} ${ds.itemLabel || "éléments"} · ${ds.questionTypes.length} types de question`));
      }
    } catch (e) {
      status.append(h("p", { class: "error" }, e.message));
    }
  }

  async function go() {
    const p = store.normalizePseudo(input.value);
    if (!p || !selectedDs) return;
    store.ensurePlayer(p);
    store.setLast(p, selectedDs);
    startGame(await getDataset(selectedDs), p);
  }

  input.addEventListener("input", () => { pseudo = store.normalizePseudo(input.value); renderPlayers(); refresh(); });
  input.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });

  screen(
    h("header", { class: "top" }, h("h1", {}, "Apprendre en jouant")),
    message ? h("p", { class: "error" }, message) : null,
    h("section", { class: "panel" }, h("h2", {}, "Sujet"), dsList),
    h("section", { class: "panel" }, h("h2", {}, "Joueur"), playersList, h("label", { for: "pseudo", class: "sr-only" }, "Pseudo"), input),
    status,
    h("div", { class: "actions" }, start),
    h("nav", { class: "links" },
      h("button", { class: "btn link", onclick: () => settingsScreen() }, "Réglages"),
      h("button", { class: "btn link", onclick: () => cardsScreen(selectedDs) }, "Fiches et crédits")),
  );
  renderDs();
  renderPlayers();
  refresh();
}

// ------------------------------------------------------------------ game

/** Starts a sequence, or resumes the saved one (`saved`) after a page reload. */
function startGame(ds, player, saved = null) {
  const settings = saved?.settings || store.getSettings();
  const stats = store.getStats(player, ds.id);
  const game = {
    ds, player, settings, stats,
    next: createSequence(ds, stats, settings, saved?.sequence),
    index: saved?.index ?? 0,
    score: saved?.score ?? 0,
    max: saved?.max ?? 0,
    log: saved?.log || [],
    masteryBefore: saved?.masteryBefore || mastery(ds, stats),
    questionsOk: saved?.questionsOk ?? 0,
    questions: saved?.questions ?? 0,
    unlockedBefore: new Set(saved?.unlockedBefore || unlockedTypes(ds, stats).map((q) => q.id)),
  };
  if (!saved) persistGame(game);
  nextQuestion(game);
}

/** Saves the current sequence: a reload (F5) resumes it at the next question. */
function persistGame(game) {
  store.saveCurrentGame({
    player: game.player,
    dataset: game.ds.id,
    settings: game.settings,
    sequence: game.next.getState(),
    index: game.questions,
    score: game.score,
    max: game.max,
    log: game.log,
    masteryBefore: game.masteryBefore,
    questionsOk: game.questionsOk,
    questions: game.questions,
    unlockedBefore: [...game.unlockedBefore],
  });
}

function gameHeader(game) {
  const n = game.settings.sequenceLength;
  return h("header", { class: "game-top" },
    h("button", { class: "btn link", onclick: () => { if (confirm("Abandonner la séquence en cours ?")) { store.clearCurrentGame(); home(); } } }, "✕ Quitter"),
    h("div", { class: "game-progress" },
      h("span", {}, `Question ${game.index} / ${n}`),
      progressBar(Math.round((100 * (game.index - 1)) / n))),
    h("span", { class: "score" }, `Réussies : ${game.questionsOk}`));
}

function nextQuestion(game) {
  if (game.index >= game.settings.sequenceLength) return summary(game);
  const q = game.next();
  if (!q) return summary(game);
  game.index++;
  if (q.mode === "match") matchQuestion(game, q);
  else singleQuestion(game, q);
}

function record(game, qt, item, correct) {
  store.recordAnswer(game.player, game.ds.id, statKey(qt, item), correct, MAX_BOX);
}

// Delay before moving on by itself after a right answer: long enough to click "Fiche".
const AUTO_NEXT_MS = 1800;

/**
 * Feedback after an answer. `cards` are shown at once (wrong answer); `cardsOnDemand` (right
 * answer) are behind a "Fiche" button, whose click also cancels the automatic move on.
 */
function feedbackArea(game, ok, cards, cardsOnDemand) {
  const next = h("button", { class: "btn primary big", onclick: () => nextQuestion(game) }, game.index >= game.settings.sequenceLength ? "Voir le bilan" : "Suivant");
  const cardsBox = (list) => h("div", { class: "cards" + (list.length > 1 ? " cards-pair" : "") }, ...list);
  let timer = null;
  const showCards = ok && cardsOnDemand?.length
    ? h("button", {
      class: "btn big", onclick: () => {
        clearTimeout(timer);
        showCards.remove();
        area.prepend(cardsBox(cardsOnDemand));
        next.focus({ preventScroll: true });
      },
    }, cardsOnDemand.length > 1 ? "Fiches" : "Fiche")
    : null;
  // The message and the buttons sit in a bar that sticks to the bottom of the screen,
  // so the player never has to scroll past the cards to continue.
  const area = h("div", { class: "feedback " + (ok ? "ok" : "ko") },
    cards?.length ? cardsBox(cards) : null,
    h("div", { class: "feedback-bar" },
      h("p", { class: "feedback-msg" }, ok ? "Bravo !" : "Raté…"),
      showCards,
      next));
  setKeys((e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); nextQuestion(game); } });
  next.focus({ preventScroll: true });
  if (ok) {
    timer = setTimeout(() => { if (area.isConnected) nextQuestion(game); }, AUTO_NEXT_MS);
    next.addEventListener("click", () => clearTimeout(timer));
  }
  return area;
}

function singleQuestion(game, q) {
  const { ds } = game;
  const qt = q.type;
  const findType = ds.attributes[qt.find].type;
  const selected = new Set();
  let answered = false;

  const buttons = q.options.map((o, i) =>
    h("button", { class: "opt", dataset: { i }, onclick: () => choose(i) },
      h("span", { class: "opt-key" }, i + 1),
      renderValue(ds, qt.find, o.value, { size: findType === "image" ? "s" : "m" })));
  const validate = q.multi ? h("button", { class: "btn primary", onclick: () => submit() }, "Valider") : null;
  const footer = h("div", { class: "q-footer" },
    q.multi ? h("p", { class: "muted" }, "Une ou plusieurs bonnes réponses : sélectionnez-les puis validez.") : null,
    validate);

  function choose(i) {
    if (answered) return;
    if (!q.multi) { selected.add(i); return submit(); }
    selected.has(i) ? selected.delete(i) : selected.add(i);
    buttons[i].classList.toggle("selected", selected.has(i));
    buttons[i].setAttribute("aria-pressed", String(selected.has(i)));
  }

  function submit() {
    if (answered || !selected.size) return;
    answered = true;
    const ok = q.options.every((o, i) => o.correct === selected.has(i));
    q.options.forEach((o, i) => {
      buttons[i].disabled = true;
      if (o.correct) buttons[i].classList.add("good");
      else if (selected.has(i)) buttons[i].classList.add("bad");
    });
    if (validate) validate.hidden = true;
    record(game, qt, q.target, ok);
    game.max += 1;
    game.questions += 1;
    if (ok) { game.score += 1; game.questionsOk += 1; }
    game.log.push({ prompt: qt.prompt, label: q.target[ds.titleAttr], ok, category: q.category });
    persistGame(game);
    const cards = [];
    if (!ok) {
      cards.push(itemCard(ds, q.target, { title: "La bonne réponse" }));
      for (const i of selected) {
        const o = q.options[i];
        // Card of the chosen item, only if the answer identifies it unambiguously (not for a group, a family…).
        const k = valueKey(ds, qt.find, o.value);
        const owners = qt.eligible.filter((it) => valueKey(ds, qt.find, it[qt.find]) === k);
        if (!o.correct && owners.length === 1) cards.push(itemCard(ds, owners[0], { title: "Votre réponse" }));
      }
    }
    const onDemand = ok ? [itemCard(ds, q.target)] : null;
    footer.replaceChildren(feedbackArea(game, ok, cards, onDemand));
    footer.querySelector(".feedback").scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  screen(
    gameHeader(game),
    h("main", { class: "question" },
      h("h2", { class: "prompt" }, qt.prompt),
      h("div", { class: "given" }, renderValue(ds, qt.given, q.given, { size: "l" })),
      h("div", { class: `opts opts-${findType}` }, ...buttons),
      footer));
  setKeys((e) => {
    const n = Number(e.key);
    if (n >= 1 && n <= q.options.length) choose(n - 1);
    else if (e.key === "Enter" && q.multi) submit();
  });
}

function matchQuestion(game, q) {
  const { ds } = game;
  const qt = q.type;
  const missed = new Set();
  const paired = new Set();
  let selLeft = null;
  let selRight = null;
  let pairNo = 0;

  const left = q.items.map((it) => h("button", { class: "opt match-opt", onclick: () => pick("L", it) }, renderValue(ds, qt.given, it[qt.given], { size: "s" })));
  const right = q.right.map((it) => h("button", { class: "opt match-opt", onclick: () => pick("R", it) }, renderValue(ds, qt.find, it[qt.find], { size: "s" })));
  const btnOf = (side, it) => (side === "L" ? left[q.items.indexOf(it)] : right[q.right.indexOf(it)]);
  const footer = h("div", { class: "q-footer" }, h("p", { class: "muted" }, "Touchez un élément de chaque colonne pour les associer."));

  function pick(side, it) {
    if (paired.has(it) && btnOf(side, it).disabled) return;
    if (side === "L") selLeft = selLeft === it ? null : it;
    else selRight = selRight === it ? null : it;
    left.forEach((b, i) => b.classList.toggle("selected", q.items[i] === selLeft));
    right.forEach((b, i) => b.classList.toggle("selected", q.right[i] === selRight));
    if (selLeft && selRight) check();
  }

  function check() {
    const a = selLeft;
    const b = selRight;
    selLeft = selRight = null;
    const lb = btnOf("L", a);
    const rb = btnOf("R", b);
    lb.classList.remove("selected");
    rb.classList.remove("selected");
    if (valueKey(ds, qt.find, a[qt.find]) === valueKey(ds, qt.find, b[qt.find])) {
      pairNo++;
      paired.add(a);
      for (const btn of [lb, rb]) {
        btn.disabled = true;
        btn.classList.add("paired", `pair-${((pairNo - 1) % 8) + 1}`);
        btn.prepend(h("span", { class: "pair-badge" }, pairNo));
      }
      if (paired.size === q.items.length) finish();
    } else {
      missed.add(a);
      missed.add(b);
      for (const btn of [lb, rb]) {
        btn.classList.add("bad-flash");
        setTimeout(() => btn.classList.remove("bad-flash"), 600);
      }
    }
  }

  function finish() {
    let good = 0;
    for (const it of q.items) {
      const ok = !missed.has(it);
      record(game, qt, it, ok);
      if (ok) good++;
      game.log.push({ prompt: qt.prompt, label: it[ds.titleAttr], ok, category: it === q.target ? q.category : null });
    }
    game.score += good;
    game.max += q.items.length;
    const allOk = good === q.items.length;
    game.questions += 1;
    if (allOk) game.questionsOk += 1;
    persistGame(game);
    const cards = q.items.filter((it) => missed.has(it)).map((it) => itemCard(ds, it));
    const onDemand = allOk ? q.items.map((it) => itemCard(ds, it)) : null;
    footer.replaceChildren(feedbackArea(game, allOk, cards, onDemand));
  }

  screen(
    gameHeader(game),
    h("main", { class: "question" },
      h("h2", { class: "prompt" }, qt.prompt),
      // Two-column grid filled row by row: each left block has the same height as its right counterpart.
      h("div", { class: `match match-${ds.attributes[qt.given].type}-${ds.attributes[qt.find].type}` },
        ...left.flatMap((b, i) => [b, right[i]])),
      footer));
}

/** Readable percentage: one decimal below 10 % (so early progress is visible). */
function fmtPct(x) {
  return x > 0 && x < 10 ? x.toFixed(1).replace(".", ",") : String(Math.floor(x));
}

/** Two-color progress bar (mastered / in progress) with its legend. */
function masteryBar(m) {
  const learning = m.seen - m.mastered;
  const pctMastered = m.total ? (100 * m.mastered) / m.total : 0;
  const pctLearning = m.total ? (100 * learning) / m.total : 0;
  return [
    h("div", { class: "bar stacked", role: "img", "aria-label": `${fmtPct(pctMastered)} % maîtrisé` },
      h("div", { class: "bar-fill", style: `width:${pctMastered}%` }),
      h("div", { class: "bar-fill learning", style: `width:${pctLearning}%` }),
      h("span", { class: "bar-label" }, `${fmtPct(pctMastered)} % maîtrisé`)),
    h("ul", { class: "legend" },
      h("li", {}, h("span", { class: "dot mastered" }), `${m.mastered} maîtrisée(s)`),
      h("li", {}, h("span", { class: "dot learning" }), `${learning} en cours d'apprentissage`),
      h("li", {}, h("span", { class: "dot todo" }), `${m.total - m.seen} à découvrir`)),
  ];
}

function masteryPanel(ds, before, after) {
  const discovered = after.seen - before.seen;
  const newlyMastered = after.mastered - before.mastered;
  return h("section", { class: "panel" },
    h("h2", {}, `Progression — ${ds.title}`),
    ...masteryBar(after),
    discovered > 0 || newlyMastered > 0
      ? h("p", {}, `Cette séquence : ${discovered} nouvelle(s) question(s) découverte(s), ${newlyMastered >= 0 ? "+" : ""}${newlyMastered} maîtrisée(s).`)
      : null,
    h("p", { class: "muted small" },
      `Chaque élément compte une fois par type de question (${after.total} au total). ` +
      "Une réponse est « maîtrisée » après trois bonnes réponses successives."));
}

function summary(game) {
  const { ds } = game;
  const after = mastery(ds, game.stats);
  const pct = game.questions ? Math.round((100 * game.questionsOk) / game.questions) : 0;
  store.clearCurrentGame();
  store.recordSession(game.player, ds.id, { date: Date.now(), score: game.score, max: game.max, questionsOk: game.questionsOk, questions: game.questions, mastery: after.percent });
  const newlyUnlocked = unlockedTypes(ds, game.stats).filter((q) => !game.unlockedBefore.has(q.id));
  const message = pct === 100 ? "Parfait !" : pct >= 80 ? "Excellent !" : pct >= 50 ? "Bien joué !" : "Continuez, ça va venir !";
  const hasMatch = game.max !== game.questions;
  screen(
    h("header", { class: "top" }, h("h1", {}, "Bilan")),
    h("section", { class: "panel center" },
      h("p", { class: "big-score" }, `${game.questionsOk} / ${game.questions}`),
      h("p", { class: "lead" }, `${message} ${game.questionsOk} question(s) réussie(s) sur ${game.questions}.`),
      hasMatch
        ? h("p", { class: "muted small" }, `En détail : ${game.score} bonnes réponses sur ${game.max} — chaque paire d'une association compte pour une réponse ; une association n'est réussie que si toutes ses paires sont trouvées du premier coup.`)
        : null),
    newlyUnlocked.length ? h("section", { class: "panel unlocked" },
      h("h2", {}, "🔓 Nouveau type de question débloqué !"),
      h("ul", {}, ...newlyUnlocked.map((q) => h("li", {}, q.prompt)))) : null,
    masteryPanel(ds, game.masteryBefore, after),
    h("section", { class: "panel" },
      h("h2", {}, "Détail"),
      h("ul", { class: "log" }, ...game.log.map((l) =>
        h("li", { class: l.ok ? "ok" : "ko" }, h("span", { class: "mark" }, l.ok ? "✓" : "✗"), h("span", {}, l.label),
          l.category && CATEGORY_LABELS[l.category] ? h("span", { class: `tag tag-${l.category}` }, CATEGORY_LABELS[l.category]) : null,
          h("span", { class: "muted" }, l.prompt))))),
    h("div", { class: "actions" },
      h("button", { class: "btn primary big", onclick: () => startGame(ds, game.player) }, "Nouvelle séquence"),
      h("button", { class: "btn", onclick: () => home() }, "Accueil")));
}

// ------------------------------------------------------------------ settings

async function settingsScreen() {
  const s = store.getSettings();
  const field = (key, label, help) => {
    const [min, max] = store.LIMITS[key];
    const input = h("input", { type: "number", id: key, min, max, value: s[key], inputmode: "numeric" });
    const set = (v) => { input.value = Math.min(max, Math.max(min, v)); store.setSettings({ [key]: input.value }); };
    input.addEventListener("change", () => set(Number(input.value)));
    return h("div", { class: "field" },
      h("label", { for: key }, label),
      h("div", { class: "stepper" },
        h("button", { class: "btn", "aria-label": "Moins", onclick: () => set(Number(input.value) - 1) }, "−"),
        input,
        h("button", { class: "btn", "aria-label": "Plus", onclick: () => set(Number(input.value) + 1) }, "+")),
      h("p", { class: "muted" }, help));
  };

  const playersBox = h("div", { class: "players" });
  async function renderPlayers() {
    const players = store.listPlayers();
    if (!players.length) return playersBox.replaceChildren(h("p", { class: "muted" }, "Aucun joueur pour l'instant."));
    const rows = [];
    for (const p of players) {
      const lines = [];
      for (const id of store.playerDatasetIds(p)) {
        const entry = catalog.find((c) => c.id === id);
        const stats = store.getStats(p, id);
        const sessions = store.getSessions(p, id);
        if (!Object.keys(stats).length && !sessions.length) continue;
        let pct = "";
        if (entry) {
          try {
            const m = mastery(await getDataset(id), stats);
            pct = `${fmtPct((100 * m.mastered) / m.total)} % maîtrisé · ${m.seen - m.mastered} en cours · `;
          } catch { /* ignore */ }
        }
        lines.push(h("li", {},
          h("span", {}, `${entry?.title || id} — ${pct}${sessions.length} séquence(s)`),
          h("button", { class: "btn small", onclick: () => {
            if (confirm(`Réinitialiser la progression de ${p} sur « ${entry?.title || id} » ?`)) { store.resetPlayer(p, id); renderPlayers(); }
          } }, "Réinitialiser")));
      }
      rows.push(h("div", { class: "player" },
        h("div", { class: "player-head" },
          h("strong", {}, p),
          h("div", {},
            h("button", { class: "btn small", onclick: () => {
              if (confirm(`Réinitialiser toutes les données de ${p} ?`)) { store.resetPlayer(p); renderPlayers(); }
            } }, "Tout réinitialiser"),
            h("button", { class: "btn small danger", onclick: () => {
              if (confirm(`Supprimer le joueur ${p} et toutes ses données ?`)) { store.deletePlayer(p); renderPlayers(); }
            } }, "Supprimer"))),
        lines.length ? h("ul", { class: "player-ds" }, ...lines) : h("p", { class: "muted" }, "Pas encore de partie.")));
    }
    playersBox.replaceChildren(...rows);
  }

  screen(
    h("header", { class: "top" }, h("button", { class: "btn link", onclick: () => home() }, "← Accueil"), h("h1", {}, "Réglages")),
    h("section", { class: "panel" },
      h("h2", {}, "Partie"),
      field("choices", "Nombre de choix (N)", "Nombre de réponses proposées, ou de paires dans les questions d'association."),
      field("sequenceLength", "Questions par séquence", "Nombre de questions avant le bilan.")),
    h("section", { class: "panel" }, h("h2", {}, "Joueurs"), playersBox));
  renderPlayers();
}

// ------------------------------------------------------------------ item cards and credits

async function cardsScreen(dsId) {
  let ds;
  try {
    ds = await getDataset(dsId || catalog[0].id);
  } catch (e) {
    return home(e.message);
  }
  const search = h("input", { type: "search", placeholder: "Rechercher…", "aria-label": "Rechercher" });
  const groups = ds.groupAttr ? [...new Set(ds.items.map((i) => i[ds.groupAttr]).filter(Boolean))].sort((a, b) => a.localeCompare(b, "fr")) : [];
  const groupSel = ds.groupAttr
    ? h("select", { "aria-label": ds.attributes[ds.groupAttr].label },
      h("option", { value: "" }, `${ds.attributes[ds.groupAttr].label} : tout afficher`),
      ...groups.map((g) => h("option", { value: g }, g)))
    : null;
  const kinds = ds.kindAttr ? [...new Set(ds.items.map((i) => i[ds.kindAttr]).filter(Boolean))] : [];
  const kindSel = kinds.length > 1
    ? h("select", { "aria-label": ds.attributes[ds.kindAttr].label },
      h("option", { value: "" }, `${ds.attributes[ds.kindAttr].label} : tout afficher`),
      ...kinds.map((k) => h("option", { value: k }, k)))
    : null;
  const list = h("div", { class: "cards grid" });
  const count = h("p", { class: "muted" });
  const norm = (s) => String(s).normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();

  function render() {
    const q = norm(search.value.trim());
    const g = groupSel?.value;
    const k = kindSel?.value;
    const items = ds.items.filter((it) =>
      (!g || it[ds.groupAttr] === g) &&
      (!k || it[ds.kindAttr] === k) &&
      (!q || Object.entries(ds.attributes).some(([a, d]) => d.type === "text" && it[a] && norm(it[a]).includes(q))));
    count.textContent = `${items.length} ${ds.itemLabel || "éléments"}`;
    list.replaceChildren(...items.map((it) => itemCard(ds, it)));
  }
  search.addEventListener("input", render);
  groupSel?.addEventListener("change", render);
  kindSel?.addEventListener("change", render);

  const otherDs = catalog.length > 1
    ? h("select", { "aria-label": "Jeu de données", onchange: (e) => cardsScreen(e.target.value) },
      ...catalog.map((c) => h("option", { value: c.id, selected: c.id === ds.id }, c.title)))
    : null;

  screen(
    h("header", { class: "top" }, h("button", { class: "btn link", onclick: () => home() }, "← Accueil"), h("h1", {}, `Fiches — ${ds.title}`)),
    h("div", { class: "filters" }, otherDs, search, kindSel, groupSel),
    count,
    list,
    h("p", { class: "muted small" }, "Images : Wikimedia Commons, sous licences libres (crédits sous chaque image). Données : Wikidata (CC0)."));
  render();
}

// ------------------------------------------------------------------ startup

(async function init() {
  try {
    catalog = await loadCatalog();
    const saved = store.getCurrentGame();
    if (saved && store.listPlayers().includes(saved.player) && catalog.some((c) => c.id === saved.dataset)) {
      try {
        return startGame(await getDataset(saved.dataset), saved.player, saved);
      } catch (e) {
        console.warn("Could not resume the saved sequence", e);
        store.clearCurrentGame();
      }
    }
    home();
  } catch (e) {
    screen(h("p", { class: "error" }, `Impossible de charger les jeux de données : ${e.message}. ` +
      "Si vous avez ouvert index.html directement, lancez un petit serveur local (voir README)."));
  }
})();
