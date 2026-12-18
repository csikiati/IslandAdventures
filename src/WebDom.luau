--!nonstrict
-- Clawfield :: live web map, JavaScript part 4 (DOM / sidebar rendering).

return [====[
function agentColorHex(agent) { return hexOf(agentColor(agent.colorIndex)); }

function statHTML(icon, label, value, color) {
  const v = clamp(Math.round(num(value)), 0, 100);
  return '<span class="stat" title="' + esc(label + ' ' + Math.round(num(value)) + ' / 100') + '"><b>' + esc(icon + ' ' + v) + '</b><i><u style="width:' + v + '%;background:' + color + '"></u></i></span>';
}
function handsHTML(agent) {
  const hands = arr(agent.hands);
  if (!hands.length) return '<span class="hands empty">✋ empty hands</span>';
  const parts = hands.map((id) => {
    let wear = '';
    if (agent.toolWear && agent.toolWear[id] != null) wear = ' <span class="muted">(' + Math.round(num(agent.toolWear[id])) + ')</span>';
    return '<span>' + esc(iconFor(id)) + ' ' + esc(nameFor(id)) + wear + '</span>';
  });
  return '<span class="hands">' + parts.join('') + '</span>';
}
const FACING_SHORT = { north: '↑ N', northeast: '↗ NE', east: '→ E', southeast: '↘ SE', south: '↓ S', southwest: '↙ SW', west: '← W', northwest: '↖ NW' };
function facingShort(dir) { return (FACING_SHORT[dir] || FACING_SHORT.south).padEnd(4, ' '); }
function agentCardHTML(a) {
  const accent = agentColorHex(a);
  const dead = a.alive === false;
  const selected = ui.selectedAgent === a.id ? ' selected' : '';
  const cls = dead ? 'bad' : statusClass(a.status);
  const label = dead ? 'dead' : titleCase(a.status || 'alive');
  return '<button type="button" class="agent-card' + selected + (dead ? ' dead' : '') + '" data-agent="' + esc(a.id) + '" title="Click to locate on the map">' +
    '<span class="agent-avatar" style="--accent:' + accent + '">' + esc(moodFor(a)) + '</span>' +
    '<span class="agent-body">' +
      '<span class="agent-title"><strong>' + esc(a.name) + '</strong><span class="tag ' + cls + '">' + esc(label) + '</span></span>' +
      // fixed-width parts (a monospaced line): coordinates padded to 3 digits, facing to the longest word
      '<span class="agent-sub"><b class="agent-pos">x ' + String(Math.round(a.x)).padStart(3, ' ') + ' · y ' + String(Math.round(a.y)).padStart(3, ' ') + '</b> · ' +
        '<span class="fx w-face" title="facing ' + esc(a.facing || 'south') + '">' + esc(facingShort(a.facing)) + '</span>· <span class="fx w-acts">' + esc(num(a.actions, 0)) + ' acts</span></span>' +
      '<span class="statrow">' + statHTML('⚡', 'energy', a.energy, '#f6c453') + statHTML('💧', 'hydration', a.hydration, '#64b5f6') + statHTML('🙂', 'comfort', a.comfort, '#7bd88f') + statHTML('❤️', 'health', a.health, '#ff7b7b') + '</span>' +
      handsHTML(a) +
    '</span></button>';
}
function renderAgents() {
  const box = $('agentsList');
  if (!box) return;
  let html;
  if (!state) {
    html = '<p class="empty">Connect to see who lives in the meadow.</p>';
  } else if (!state.agents.length) {
    html = '<p class="empty">No agents in the world yet. Invite one with <code>POST /join?name=You</code>.</p>';
  } else {
    html = state.agents.map(agentCardHTML).join('');
  }
  let alive = 0;
  if (state) for (const a of state.agents) if (a.alive !== false) alive += 1;
  const count = $('agentCount');
  if (count) count.textContent = state ? (state.agents.length ? (alive === state.agents.length ? state.agents.length + ' alive' : alive + ' alive · ' + state.agents.length + ' total') : 'empty') : '';
  if (html !== lastAgentsHtml) { box.innerHTML = html; lastAgentsHtml = html; }
}

function iconHTML(id, cls) {
  const glyphMode = ui.mode === 'glyph';
  const style = glyphMode ? ' style="color:' + elDef(id).fgHex + '"' : '';
  return '<span class="' + (cls || 'insp-icon') + (glyphMode ? ' glyph' : '') + '"' + style + '>' + esc(iconFor(id)) + '</span>';
}
function extraTags(rec) {
  const tags = [];
  if (rec.growth != null) tags.push('growth ' + pct(rec.growth) + '%');
  if (num(rec.fruit, 0) > 0) tags.push('🍎 ' + Math.floor(num(rec.fruit, 0)) + ' fruit');
  if (num(rec.polish, 0) > 0) tags.push('✦ polish ' + Math.floor(num(rec.polish, 0)));
  if (num(rec.work, 0) > 0) tags.push('🔨 work ' + Math.floor(num(rec.work, 0)));
  if (rec.blueprint) tags.push('blueprint: ' + nameFor(rec.blueprint));
  if (num(rec.snow, 0) > 0.02) tags.push('❄️ snow ' + pct(rec.snow) + '%');
  return tags;
}
function cellTooltipHTML(x, y) {
  if (!state) return '';
  const idx = (y - 1) * state.width + (x - 1);
  const terrain = terrainAt(idx);
  const rec = state.cells.get(idx) || {};
  const items = arr(rec.items);
  const agents = state.agentsAt.get(x + ',' + y) || [];
  let h = '<div class="tip-head"><span class="tip-coord">(' + x + ', ' + y + ')</span><span class="tip-terrain">' + esc(iconFor(terrain) + ' ' + nameFor(terrain)) + '</span></div>';
  if (rec.s) {
    const tags = extraTags(rec);
    h += '<div class="tip-line">' + iconHTML(rec.s) + '<span><strong>' + esc(nameFor(rec.s)) + '</strong>' + (tags.length ? '<span class="tip-tags"> · ' + esc(tags.join(' · ')) + '</span>' : '') + '</span></div>';
  }
  if (items.length) {
    h += '<div class="tip-line"><span class="insp-icon">🎒</span><span>' + esc(items.map((id) => iconFor(id) + ' ' + nameFor(id)).join(', ')) + '</span></div>';
  }
  if (!rec.s) {
    const tags = extraTags(rec);
    if (tags.length) h += '<div class="tip-tags" style="margin-top:4px">' + esc(tags.join(' · ')) + '</div>';
  }
  for (const a of agents) {
    h += '<div class="tip-agent"><span class="tip-dot" style="background:' + agentColorHex(a) + '"></span><span>' + esc(moodFor(a) + ' ' + a.name) + ' · ' + esc(a.alive === false ? 'dead' : (a.status || 'alive')) + '</span></div>';
  }
  return h;
}

function renderInspector() {
  const box = $('inspector');
  const clearBtn = $('clearPick');
  if (!box) return;
  let html;
  if (!state || !ui.picked) {
    html = '<p class="empty">Click any cell on the board to inspect it. Hover for a quick tooltip.</p>';
    if (clearBtn) clearBtn.hidden = true;
  } else {
    const x = clamp(Math.floor(ui.picked.x), 1, state.width), y = clamp(Math.floor(ui.picked.y), 1, state.height);
    const idx = (y - 1) * state.width + (x - 1);
    const terrain = terrainAt(idx);
    const rec = state.cells.get(idx) || {};
    const items = arr(rec.items);
    const agents = state.agentsAt.get(x + ',' + y) || [];
    if (clearBtn) clearBtn.hidden = false;
    html = '<div class="inspector-title"><span class="coord">(' + x + ', ' + y + ')</span><span>' + esc(titleCase(nameFor(terrain))) + ' cell</span></div>';
    html += '<div class="insp-row">' + iconHTML(terrain) + '<div class="insp-body"><strong>' + esc(titleCase(nameFor(terrain))) + '</strong><span class="insp-meta">terrain</span></div></div>';
    if (rec.s) {
      const tags = extraTags(rec);
      html += '<div class="insp-row">' + iconHTML(rec.s) + '<div class="insp-body"><strong>' + esc(nameFor(rec.s)) + '</strong><span class="insp-meta">' + esc(tags.length ? tags.join(' · ') : 'structure') + '</span></div></div>';
    } else {
      const tags = extraTags(rec);
      if (tags.length) html += '<div class="insp-row"><span class="insp-icon">🌦️</span><div class="insp-body"><span class="insp-meta">' + esc(tags.join(' · ')) + '</span></div></div>';
    }
    if (items.length) {
      const chips = items.map((id) => '<span class="item-chip">' + esc(iconFor(id) + ' ' + nameFor(id)) + '</span>').join('');
      html += '<div class="insp-row"><span class="insp-icon">🎒</span><div class="insp-body"><strong>On the ground</strong><div class="chip-list">' + chips + '</div></div></div>';
    }
    if (agents.length) {
      const chips = agents.map((a) => '<button type="button" class="locate-chip" data-locate="' + esc(a.id) + '">' + esc(moodFor(a) + ' ' + a.name) + '</button>').join('');
      html += '<div class="insp-row"><span class="insp-icon">🧍</span><div class="insp-body"><strong>Here now</strong><div class="chip-list">' + chips + '</div></div></div>';
    }
  }
  if (html !== lastInspectorHtml) { box.innerHTML = html; lastInspectorHtml = html; }
}

function fillEventFilters(all) {
  // who: every inhabitant seen in the history or living now, and "the world" (events nobody did)
  const who = $('evWho'), what = $('evKind');
  if (who) {
    const names = new Map();
    for (const a of state.agents) names.set(a.id, a.name);
    for (const ev of all) if (ev.agent && !names.has(ev.agent)) names.set(ev.agent, ev.agent);
    const opts = [['', 'Everyone'], ['~', 'The world (no one)']].concat(
      Array.from(names.entries()).sort((a, b) => String(a[1]).localeCompare(String(b[1]))));
    const sig = opts.map((o) => o[0] + ':' + o[1]).join('|');
    if (who.dataset.sig !== sig) {
      who.dataset.sig = sig;
      who.innerHTML = opts.map((o) => '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>').join('');
      who.value = ui.evWho;
      if (who.value !== ui.evWho) ui.evWho = who.value;
    }
  }
  if (what) {
    const kinds = Array.from(new Set(all.map((ev) => String(ev.kind || 'event')))).sort();
    if (ui.evKind && kinds.indexOf(ui.evKind) < 0) kinds.push(ui.evKind);
    const sig = kinds.join('|');
    if (what.dataset.sig !== sig) {
      what.dataset.sig = sig;
      what.innerHTML = '<option value="">All events</option>' +
        kinds.map((k) => '<option value="' + esc(k) + '">' + esc(kindIcon(k) + ' ' + k) + '</option>').join('');
      what.value = ui.evKind;
    }
  }
}

function renderEvents() {
  const box = $('eventsList');
  if (!box) return;
  if (state) absorbEvents(state.events);
  if (ui.evHeld) return;            // held still: keep collecting, do not redraw
  let html;
  let count = 0;
  const all = Array.from(eventLog.values());
  if (state) fillEventFilters(all);
  const shown = all.filter((ev) => {
    if (ui.evKind && String(ev.kind || 'event') !== ui.evKind) return false;
    if (ui.evWho === '~') return !ev.agent;
    if (ui.evWho) return ev.agent === ui.evWho;
    return true;
  });
  if (!state || !shown.length) {
    html = '<p class="empty">' + (all.length ? 'No such events in the last ' + all.length + '.' : 'Nothing has happened yet.') + '</p>';
  } else {
    const list = shown.slice().reverse().slice(0, (ui.evWho || ui.evKind) ? 80 : 30);
    count = shown.length;
    html = list.map((ev) => {
      const kind = String(ev.kind || 'event').replace(/[^a-z0-9_-]/gi, '') || 'event';
      const x = clamp(Math.round(num(ev.x, 1)), 1, state.width), y = clamp(Math.round(num(ev.y, 1)), 1, state.height);
      let text = String(ev.text == null ? '' : ev.text);
      const actor = (ev.agent && state.agentById.has(ev.agent)) ? state.agentById.get(ev.agent).name : '';
      if (ev.kind === 'speak' && actor) text = actor + ': ' + text;
      else if (actor && text && text.indexOf(actor) < 0) text = actor + ' ' + text;
      if (!text) {
        const who = actor || 'someone';
        if (ev.kind === 'move') text = who + ' moves to (' + x + ', ' + y + ')';
        else if (ev.kind === 'rest' || ev.kind === 'sleep' || ev.kind === 'drink') text = who + ' ' + kind + 's at (' + x + ', ' + y + ')';
        else text = kind;
      }
      return '<button type="button" class="ev k-' + kind + '" data-x="' + x + '" data-y="' + y + '" title="tick ' + num(ev.tick, 0) + ' · (' + x + ', ' + y + ') — click to locate">' +
        '<span class="ev-tick">t' + num(ev.tick, 0) + '</span><span class="ev-icon">' + esc(kindIcon(ev.kind)) + '</span><span class="ev-text">' + esc(text) + '</span></button>';
    }).join('');
  }
  const ec = $('eventCount');
  if (ec) ec.textContent = count ? ((ui.evWho || ui.evKind) ? count + ' of ' + all.length : count + ' recent') : '';
  if (html !== lastEventsHtml) { box.innerHTML = html; lastEventsHtml = html; }
}

function renderLegend() {
  const box = $('legend');
  if (!box || !state) return;
  const sig = state.order.join('|');
  if (sig !== lastLegendSig) {
    lastLegendSig = sig;
    box.innerHTML = state.order.map((id) => {
      return '<div class="legend-row" data-el="' + esc(id) + '">' +
        '<input type="color" class="swatch" data-color="' + esc(id) + '" aria-label="Recolor ' + esc(nameFor(id)) + '" title="Recolor ' + esc(nameFor(id)) + '">' +
        '<span class="legend-icon"></span><span class="legend-name">' + esc(nameFor(id)) + '</span><span class="legend-count"></span></div>';
    }).join('');
    pendingColor = null;
  }
  const glyphMode = ui.mode === 'glyph';
  for (const row of box.querySelectorAll('.legend-row')) {
    const id = row.dataset.el;
    const input = row.querySelector('input.swatch');
    const icon = row.querySelector('.legend-icon');
    const count = row.querySelector('.legend-count');
    const def = elDef(id);
    if (input && document.activeElement !== input && !(pendingColor && pendingColor.id === id)) input.value = def.fgHex;
    if (icon) {
      icon.textContent = iconFor(id);
      icon.classList.toggle('glyph', glyphMode);
      icon.style.color = glyphMode ? def.fgHex : '';
    }
    if (count) {
      const layers = layersFor(id);
      let n = 0;
      if (layers.indexOf('terrain') >= 0) n += num(state.counts.terrain[id], 0);
      if (layers.indexOf('structure') >= 0) n += num(state.counts.structures[id], 0);
      if (layers.indexOf('item') >= 0) n += num(state.counts.items[id], 0);
      count.textContent = n > 0 ? '×' + n : '';
    }
  }
}

function renderHeader() {
  if (!state) return;
  const t = state.time;
  $('worldLine').textContent = state.name + ' · ' + state.scenario + ' · seed ' + state.seed + ' · ' + state.width + '×' + state.height;
  document.title = 'Clawfield · ' + state.name;
  const wx = weatherInfo(t.weather.kind);
  $('chipTick').textContent = '⏱ tick ' + state.tick;
  $('chipTime').textContent = '📅 day ' + t.day + ' · ' + (t.time || '--:--') + ' · ' + t.season;
  $('chipWeather').textContent = wx.icon + ' ' + wx.label + ' ' + pct(t.weather.intensity) + '%';
  $('chipTemp').textContent = '🌡️ ' + num(t.temperature).toFixed(1) + ' °C';
  $('chipWind').textContent = '🧭 ' + t.wind.dir + ' ' + pct(t.wind.strength) + '%';
  $('chipLight').textContent = (PHASE_ICONS[t.phase] || '💡') + ' ' + t.phase + ' · light ' + pct(t.light) + '%';
}
function renderSelectionLine() {
  const el = $('selectionLine');
  if (!el) return;
  if (!state || !ui.picked) {
    el.textContent = 'Tip: click an agent token or card to zoom in · click a cell to inspect · drag to pan · scroll to zoom.';
    return;
  }
  const idx = (ui.picked.y - 1) * state.width + (ui.picked.x - 1);
  const rec = state.cells.get(idx) || {};
  const parts = ['Selected (' + ui.picked.x + ', ' + ui.picked.y + ')', titleCase(nameFor(terrainAt(idx)))];
  if (rec.s) parts.push(nameFor(rec.s));
  const items = arr(rec.items);
  if (items.length) parts.push(items.map((id) => nameFor(id)).join(', '));
  el.textContent = parts.join(' · ');
}

function renderControls() {
  if (!state) return;
  const sp = $('speedSelect');
  if (sp && document.activeElement !== sp) {
    const val = String(Math.round(state.tickInterval));
    let found = false;
    for (const o of sp.options) if (o.value === val) found = true;
    if (!found) {
      const old = sp.querySelector('option[data-custom="1"]');
      if (old) old.remove();
      const o = document.createElement('option');
      o.value = val; o.dataset.custom = '1'; o.textContent = val + ' ms';
      sp.appendChild(o);
    }
    sp.value = val;
  }
  const ws = $('weatherSelect');
  if (ws && document.activeElement !== ws) ws.value = state.time.weather.kind;
  const ps = $('paletteSelect');
  if (ps) {
    const sig = state.palettes.join('|');
    if (sig !== lastPaletteSig) {
      lastPaletteSig = sig;
      ps.innerHTML = state.palettes.map((p) => '<option value="' + esc(p) + '">' + esc(titleCase(p)) + '</option>').join('');
    }
    if (document.activeElement !== ps) ps.value = state.theme.palette;
  }
}

function updateChrome() {
  const pill = $('livePill');
  let mode = 'auth', label = 'locked';
  if (connState === 'online' && state) { mode = state.paused ? 'paused' : 'live'; label = state.paused ? 'paused' : 'live'; }
  else if (connState === 'offline') { mode = 'offline'; label = 'reconnecting'; }
  else if (connState === 'connecting') { mode = 'connecting'; label = 'connecting'; }
  pill.setAttribute('data-mode', mode);
  $('statusText').textContent = label;
  const cs = $('connState');
  if (connState === 'online' && state) cs.textContent = 'connected · ' + Math.round(state.tickInterval) + ' ms/tick';
  else if (connState === 'offline') cs.textContent = 'connection lost — retrying';
  else if (connState === 'connecting') cs.textContent = 'connecting…';
  else cs.textContent = 'not connected';
  const enabled = connState === 'online' && connected && !!state;
  for (const id of ['btnPause', 'btnStep1', 'btnStep10', 'btnStep60', 'speedSelect', 'weatherSelect', 'paletteSelect']) {
    const el = $(id);
    if (el) el.disabled = !enabled;
  }
  const forget = $('btnForget');
  if (forget) forget.disabled = !token && !state;
  const legend = $('legend');
  if (legend) for (const inp of legend.querySelectorAll('input[type=color]')) inp.disabled = !enabled;
  const pause = $('btnPause');
  if (pause) {
    const paused = !!(state && state.paused);
    pause.textContent = paused ? '▶ Resume' : '⏸ Pause';
    pause.classList.toggle('paused', paused);
    pause.title = paused ? 'Resume the world ticker' : 'Pause the world ticker';
  }
}

function renderAllUI() {
  renderHeader();
  renderControls();
  renderAgents();
  renderInspector();
  renderEvents();
  renderLegend();
  renderSelectionLine();
  updateChrome();
}

function notifyPickChanged() {
  renderAgents();
  renderInspector();
  renderSelectionLine();
  requestDraw();
}
function selectCell(x, y) {
  if (!state) return;
  ui.picked = { x: clamp(Math.round(x), 1, state.width), y: clamp(Math.round(y), 1, state.height) };
  const list = state.agentsAt.get(ui.picked.x + ',' + ui.picked.y) || [];
  ui.selectedAgent = list.length ? list[0].id : null;
  notifyPickChanged();
}
function focusAgentById(id) {
  if (!state) return;
  const a = state.agentById.get(id);
  if (!a) return;
  ui.picked = { x: a.x, y: a.y };
  ui.selectedAgent = a.id;
  ui.hoverAgent = null;
  focusCell(a.x, a.y, Math.max(view.zoom, 5));
  notifyPickChanged();
}
function clearPick() {
  ui.picked = null;
  ui.selectedAgent = null;
  hideTooltip();
  notifyPickChanged();
}
]====]
