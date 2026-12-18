--!nonstrict
-- Clawfield :: live web map, JavaScript part 1 (helpers, state, API plumbing).
-- Concatenated with WebBoard and WebUi inside one IIFE by Web.page().

return [====[
const POLL_MS = 400;
const FETCH_TIMEOUT_MS = 6000;
const MOVE_ANIM_MS = 480;
const MOVE_TRAIL_MS = 2400;
const STORE_TOKEN = 'clawfield.operatorToken';
const STORE_MODE = 'clawfield.iconMode';
const EMOJI_FONT = '"Segoe UI Emoji","Apple Color Emoji","Noto Color Emoji","Twemoji Mozilla",sans-serif';
const GLYPH_FONT = 'Consolas,"Cascadia Mono","DejaVu Sans Mono","Liberation Mono",monospace';
const UI_FONT = 'system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans","DejaVu Sans",sans-serif';
const $ = (id) => document.getElementById(id);

function esc(value) {
  return String(value == null ? '' : value).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
function arr(value) { return Array.isArray(value) ? value : []; }
function clamp(v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); }
function num(value, fallback) { const n = Number(value); return isFinite(n) ? n : (fallback === undefined ? 0 : fallback); }
function pct(value) { return Math.round(clamp(num(value), 0, 1) * 100); }
function titleCase(s) { s = String(s == null ? '' : s); return s ? s.charAt(0).toUpperCase() + s.slice(1) : s; }
function nowMs() { return (typeof performance !== 'undefined' && performance.now) ? performance.now() : Date.now(); }

function parseHex(hex) {
  let h = String(hex == null ? '' : hex).trim().replace(/^#/, '');
  if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
  if (!/^[0-9a-fA-F]{6}$/.test(h)) return { r: 255, g: 0, b: 255 };
  const n = parseInt(h, 16);
  return { r: (n >> 16) & 255, g: (n >> 8) & 255, b: n & 255 };
}
function mixRgb(a, b, t) { return { r: Math.round(a.r + (b.r - a.r) * t), g: Math.round(a.g + (b.g - a.g) * t), b: Math.round(a.b + (b.b - a.b) * t) }; }
function scaleRgb(a, f) { return { r: Math.round(clamp(a.r * f, 0, 255)), g: Math.round(clamp(a.g * f, 0, 255)), b: Math.round(clamp(a.b * f, 0, 255)) }; }
function rgbCss(c, alpha) { return alpha == null ? 'rgb(' + c.r + ',' + c.g + ',' + c.b + ')' : 'rgba(' + c.r + ',' + c.g + ',' + c.b + ',' + alpha + ')'; }
function hexOf(c) { return '#' + [c.r, c.g, c.b].map((v) => clamp(Math.round(v), 0, 255).toString(16).padStart(2, '0')).join(''); }
function agentColor(index) {
  const list = state && state.theme && state.theme.agents ? state.theme.agents : [];
  if (!list.length) return { r: 255, g: 255, b: 255 };
  const i = ((Math.max(1, Math.floor(num(index, 1))) - 1) % list.length + list.length) % list.length;
  return list[i];
}

const DIRS = {
  north: { x: 0, y: -1 }, northeast: { x: 1, y: -1 }, east: { x: 1, y: 0 }, southeast: { x: 1, y: 1 },
  south: { x: 0, y: 1 }, southwest: { x: -1, y: 1 }, west: { x: -1, y: 0 }, northwest: { x: -1, y: -1 },
};
const WEATHERS = [
  { id: 'sunshine', label: 'Sunshine', icon: '☀️' }, { id: 'cloudy', label: 'Cloudy', icon: '☁️' },
  { id: 'rain', label: 'Rain', icon: '🌧️' }, { id: 'storm', label: 'Storm', icon: '⛈️' },
  { id: 'snow', label: 'Snow', icon: '❄️' },
];
const PHASE_ICONS = { dawn: '🌅', day: '☀️', dusk: '🌇', night: '🌙' };
const KIND_ICONS = { fire: '🔥', move: '🚶', speak: '💬', weather: '🌦️', break: '💥', death: '💀', damage: '💢', build: '🏗️', lift: '🪨', growth: '🌱', grow: '🌱', decay: '🍂', house: '🏠', eat: '🍎', drink: '💧', drop: '📦', take: '✋', craft: '🔨' };
const STATUS_CLASS = { rested: 'good', comfortable: 'good', uneasy: 'warn', distressed: 'bad', miserable: 'bad', failing: 'bad' };
const TERRAIN_CHAR = { g: 'grass', w: 'water', d: 'dirt' };
const FALLBACK_EL = {
  fgHex: '#ffffff', bgHex: '#202020', fgRgb: { r: 255, g: 255, b: 255 }, bgRgb: { r: 32, g: 32, b: 32 },
  fgCss: '#ffffff', bgCss: '#202020', chipRgb: { r: 60, g: 60, b: 60 }, chipCss: 'rgb(60,60,60)',
  chipBorderCss: 'rgba(255,255,255,.25)', fillEven: '#333333', fillOdd: '#2c2c2c', baseRgb: { r: 50, g: 50, b: 50 },
};

let token = '';
let state = null;
let connected = false;
let connState = 'auth';
let needsFit = true;
let pollTimer = null;
let inFlight = false;
let wantRefresh = false;
let toastTimer = null;
let pendingColor = null;
let lastAgentsHtml = '';
let lastEventsHtml = '';
let lastInspectorHtml = '';
let lastLegendSig = '';
let lastPaletteSig = '';
const ui = { mode: 'emoji', picked: null, selectedAgent: null, hoverAgent: null, evWho: '', evKind: '', evHeld: false };
// The page's own event history (by seq), longer than one poll's, so a filter still finds an inhabitant's events.
const eventLog = new Map();
const EVENT_LOG_MAX = 1500;
let eventLogLast = -1;
function absorbEvents(events) {
  for (const ev of events) {
    const seq = num(ev.seq, NaN);
    if (!Number.isFinite(seq)) continue;
    if (seq + 400 < eventLogLast) { eventLog.clear(); eventLogLast = -1; }   // a different (reloaded) world
    if (seq > eventLogLast) { eventLog.set(seq, ev); eventLogLast = seq; }
  }
  while (eventLog.size > EVENT_LOG_MAX) eventLog.delete(eventLog.keys().next().value);
}
// Recent agent moves: id -> { fx, fy, tx, ty, start } (cells and timestamp).
// Lets the board glide tokens between cells and draw fading movement trails.
const agentMoves = new Map();

function storageGet(key) { try { return window.localStorage.getItem(key) || ''; } catch (e) { return ''; } }
function storageSet(key, value) { try { if (value) window.localStorage.setItem(key, value); else window.localStorage.removeItem(key); } catch (e) { /* private mode */ } }

function weatherInfo(kind) {
  for (const w of WEATHERS) if (w.id === kind) return w;
  return { id: kind || 'sunshine', label: titleCase(kind || 'sunshine'), icon: '🌤️' };
}
function kindIcon(kind) { return KIND_ICONS[kind] || '✨'; }
function statusClass(status) { return STATUS_CLASS[status] || ''; }
function elDef(id) { return (state && state.theme && state.theme.elements && state.theme.elements[id]) || FALLBACK_EL; }
function metaFor(id) { return (state && state.elements && state.elements[id]) || {}; }
function nameFor(id) { return metaFor(id).name || String(id == null ? '?' : id); }
function glyphFor(id) { return metaFor(id).glyph || '?'; }
function iconFor(id) {
  const meta = metaFor(id);
  if (ui.mode === 'glyph') return meta.glyph || '?';
  return meta.icon || meta.glyph || '?';
}
function layersFor(id) { return arr(metaFor(id).layers); }
function terrainAt(index) { return TERRAIN_CHAR[(state && state.terrain ? state.terrain.charAt(index) : '') || 'g'] || 'grass'; }
function moodFor(agent) {
  if (!agent.alive) return '💀';
  if (num(agent.health, 100) <= 25) return '🤕';
  const c = num(agent.comfort, 70);
  if (c >= 85) return '😄';
  if (c >= 65) return '🙂';
  if (c >= 45) return '😐';
  if (c >= 25) return '😟';
  return '😣';
}

function normalizeState(raw) {
  raw = raw || {};
  raw.elements = raw.elements || {};
  raw.order = arr(raw.order);
  if (!raw.order.length) raw.order = Object.keys(raw.elements);
  raw.agents = arr(raw.agents);
  raw.events = arr(raw.events);
  raw.records = arr(raw.records);
  raw.palettes = arr(raw.palettes);
  raw.counts = raw.counts || {};
  raw.counts.terrain = raw.counts.terrain || {};
  raw.counts.structures = raw.counts.structures || {};
  raw.counts.items = raw.counts.items || {};
  raw.time = raw.time || {};
  raw.time.weather = raw.time.weather || { kind: 'sunshine', intensity: 0.7 };
  raw.time.wind = raw.time.wind || { dir: 'east', strength: 0.3 };
  raw.width = Math.max(1, Math.floor(num(raw.width, 100)));
  raw.height = Math.max(1, Math.floor(num(raw.height, 100)));
  raw.terrain = typeof raw.terrain === 'string' ? raw.terrain : '';
  raw.tick = num(raw.tick, 0);
  raw.tickInterval = num(raw.tickInterval, 500);

  const theme = raw.theme || {};
  theme.palette = theme.palette || 'meadow';
  const rawEls = theme.elements || {};
  const outEls = {};
  for (const id of raw.order) {
    const src = rawEls[id] || {};
    const fg = parseHex(src.fg || '#ffffff');
    const bg = parseHex(src.bg || '#101010');
    const chip = mixRgb(bg, fg, 0.46);
    outEls[id] = {
      fgHex: hexOf(fg), bgHex: hexOf(bg), fgRgb: fg, bgRgb: bg, fgCss: rgbCss(fg), bgCss: rgbCss(bg),
      chipRgb: chip, chipCss: rgbCss(chip), chipBorderCss: rgbCss(mixRgb(fg, { r: 255, g: 255, b: 255 }, 0.35), 0.25),
    };
    if (id === 'grass' || id === 'water' || id === 'dirt') {
      const base = mixRgb(bg, fg, 0.36);
      outEls[id].baseRgb = base;
      outEls[id].fillEven = rgbCss(base);
      outEls[id].fillOdd = rgbCss(scaleRgb(base, 0.93));
    }
  }
  theme.elements = outEls;
  theme.agents = arr(theme.agents).map(parseHex);
  const outUi = {};
  for (const key of Object.keys(theme.ui || {})) {
    if (typeof theme.ui[key] === 'string') outUi[key] = parseHex(theme.ui[key]);
  }
  theme.ui = Object.assign({ text: { r: 233, g: 238, b: 242 }, muted: { r: 154, g: 164, b: 173 }, night: { r: 11, g: 16, b: 32 } }, outUi);
  raw.theme = theme;

  const cells = new Map();
  for (const rec of raw.records) if (rec && typeof rec.i === 'number') cells.set(rec.i, rec);
  raw.cells = cells;

  const byId = new Map();
  const at = new Map();
  for (const a of raw.agents) {
    a.hands = arr(a.hands);
    a.toolWear = a.toolWear || {};
    a.energy = num(a.energy, 100);
    a.hydration = num(a.hydration, 100);
    a.comfort = num(a.comfort, 70);
    a.health = num(a.health, 100);
    a.wetness = num(a.wetness, 0);
    a.x = num(a.x, 1);
    a.y = num(a.y, 1);
    byId.set(a.id, a);
    const key = a.x + ',' + a.y;
    if (!at.has(key)) at.set(key, []);
    at.get(key).push(a);
  }
  raw.agentById = byId;
  raw.agentsAt = at;
  return raw;
}

async function fetchWithTimeout(url, options) {
  const opts = Object.assign({}, options || {});
  opts.cache = 'no-store';
  let ctrl = null;
  let timer = null;
  if (typeof AbortController !== 'undefined') {
    ctrl = new AbortController();
    opts.signal = ctrl.signal;
    timer = setTimeout(() => ctrl.abort(), FETCH_TIMEOUT_MS);
  }
  try { return await fetch(url, opts); }
  finally { if (timer) clearTimeout(timer); }
}
]====]
