// Persistence of players, settings and performance in LocalStorage.

const KEY = "apprendre.v1";

export const DEFAULT_SETTINGS = { choices: 5, sequenceLength: 10 };
export const LIMITS = { choices: [2, 8], sequenceLength: [3, 50] };

function emptyState() {
  return { version: 1, settings: { ...DEFAULT_SETTINGS }, lastPlayer: null, lastDataset: null, players: {} };
}

let state = load();

function load() {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return emptyState();
    const parsed = JSON.parse(raw);
    return { ...emptyState(), ...parsed, settings: { ...DEFAULT_SETTINGS, ...(parsed.settings || {}) } };
  } catch (e) {
    console.warn("Unreadable LocalStorage, starting from scratch", e);
    return emptyState();
  }
}

function save() {
  try {
    localStorage.setItem(KEY, JSON.stringify(state));
  } catch (e) {
    console.warn("Could not save to LocalStorage", e);
  }
}

// ---- settings

export function getSettings() {
  return { ...state.settings };
}

export function setSettings(patch) {
  for (const [k, v] of Object.entries(patch)) {
    const [min, max] = LIMITS[k] || [-Infinity, Infinity];
    const n = Math.round(Number(v));
    if (Number.isFinite(n)) state.settings[k] = Math.min(max, Math.max(min, n));
  }
  save();
}

// ---- players

export function listPlayers() {
  return Object.keys(state.players).sort((a, b) => a.localeCompare(b, "fr"));
}

export function normalizePseudo(pseudo) {
  return (pseudo || "").trim().replace(/\s+/g, " ").slice(0, 30);
}

export function ensurePlayer(pseudo) {
  const p = normalizePseudo(pseudo);
  if (!p) throw new Error("Pseudo vide");
  if (!state.players[p]) state.players[p] = { createdAt: Date.now(), datasets: {} };
  save();
  return p;
}

export function deletePlayer(pseudo) {
  delete state.players[pseudo];
  if (state.currentGame?.player === pseudo) delete state.currentGame;
  if (state.lastPlayer === pseudo) state.lastPlayer = null;
  save();
}

/** Resets a player's data, for one dataset or for all of them (no datasetId). */
export function resetPlayer(pseudo, datasetId) {
  const p = state.players[pseudo];
  if (!p) return;
  if (datasetId) delete p.datasets[datasetId];
  else p.datasets = {};
  if (state.currentGame?.player === pseudo && (!datasetId || state.currentGame.dataset === datasetId)) delete state.currentGame;
  save();
}

export function playerDatasetIds(pseudo) {
  return Object.keys(state.players[pseudo]?.datasets || {});
}

export function getLast() {
  return { player: state.lastPlayer, dataset: state.lastDataset };
}

export function setLast(player, dataset) {
  state.lastPlayer = player;
  state.lastDataset = dataset;
  save();
}

// ---- current sequence (resumed after a page reload)

export function getCurrentGame() {
  return state.currentGame || null;
}

export function saveCurrentGame(game) {
  state.currentGame = game;
  save();
}

export function clearCurrentGame() {
  if (!state.currentGame) return;
  delete state.currentGame;
  save();
}

// ---- performance

function playerDataset(pseudo, datasetId, create = false) {
  const p = state.players[pseudo];
  if (!p) return null;
  if (!p.datasets[datasetId] && create) p.datasets[datasetId] = { stats: {}, sessions: [] };
  return p.datasets[datasetId] || null;
}

/** Stats per (question type, item) pair: { "qt|item": {box, ok, ko, last} } */
export function getStats(pseudo, datasetId) {
  return playerDataset(pseudo, datasetId, true)?.stats || {};
}

export function getSessions(pseudo, datasetId) {
  return playerDataset(pseudo, datasetId)?.sessions || [];
}

export function recordAnswer(pseudo, datasetId, key, correct, maxBox) {
  const ds = playerDataset(pseudo, datasetId, true);
  const s = ds.stats[key] || { box: 0, ok: 0, ko: 0, last: 0 };
  if (correct) {
    s.ok++;
    s.box = Math.min(maxBox, s.box + 1);
  } else {
    s.ko++;
    s.box = 0;
  }
  s.last = Date.now();
  ds.stats[key] = s;
  save();
}

export function recordSession(pseudo, datasetId, session) {
  const ds = playerDataset(pseudo, datasetId, true);
  ds.sessions.push(session);
  if (ds.sessions.length > 200) ds.sessions.splice(0, ds.sessions.length - 200);
  save();
}
