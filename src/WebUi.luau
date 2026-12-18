--!nonstrict
-- Clawfield :: live web map, JavaScript part 5 (polling, operator controls, init).

return [====[
function toast(message, bad) {
  const el = $('toast');
  if (!el) return;
  el.textContent = String(message == null ? '' : message);
  el.className = 'toast show' + (bad ? ' bad' : '');
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.className = 'toast'; }, 3600);
}
function showAuth(message) {
  const panel = $('authPanel'), loading = $('boardLoading');
  if (loading) loading.hidden = true;
  if (panel) panel.hidden = false;
  const err = $('authError');
  if (err) err.textContent = message || '';
}
function hideAuth() { const panel = $('authPanel'); if (panel) panel.hidden = true; }
function setLoading(text) {
  const loading = $('boardLoading');
  if (!loading) return;
  loading.hidden = false;
  const span = loading.querySelector('span');
  if (span) span.textContent = text || 'Connecting…';
}
function clearSidebar() {
  state = null;
  agentMoves.clear();
  eventLog.clear(); eventLogLast = -1;
  lastAgentsHtml = ''; lastEventsHtml = ''; lastInspectorHtml = ''; lastLegendSig = ''; lastPaletteSig = '';
  pendingColor = null;
  const set = (id, html) => { const el = $(id); if (el) el.innerHTML = html; };
  set('agentsList', '<p class="empty">Connecting to the meadow…</p>');
  set('inspector', '<p class="empty">No cell selected.</p>');
  set('eventsList', '<p class="empty">No events yet.</p>');
  set('legend', '<p class="empty">Legend loads with the world.</p>');
  $('worldLine').textContent = 'live world · connecting…';
  for (const id of ['chipTick', 'chipTime', 'chipWeather', 'chipTemp', 'chipWind', 'chipLight']) $(id).textContent = '…';
  $('agentCount').textContent = '—';
  $('eventCount').textContent = '';
  $('paletteSelect').innerHTML = '';
  $('weatherSelect').value = 'sunshine';
  $('speedSelect').value = '500';
  $('clearPick').hidden = true;
  renderSelectionLine();
}

function handleAuthFailure(message) {
  const attempted = token;
  token = '';
  connected = false;
  connState = 'auth';
  if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
  inFlight = false; wantRefresh = false;
  storageSet(STORE_TOKEN, '');
  ui.picked = null; ui.selectedAgent = null; ui.hoverAgent = null;
  clearSidebar();
  stopFx(); hideTooltip(); requestDraw();
  const inp = $('tokenInput');
  if (inp) inp.value = attempted || '';
  showAuth(message || 'That operator token was not accepted.');
  updateChrome();
}

function connect(raw) {
  const value = String(raw == null ? '' : raw).trim();
  if (!value) {
    const inp = $('tokenInput');
    if (inp) inp.focus();
    showAuth('Enter the operator token printed by the server.');
    return;
  }
  if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
  token = value;
  connected = false;
  connState = 'connecting';
  needsFit = true;
  inFlight = false; wantRefresh = false;
  ui.picked = null; ui.selectedAgent = null; ui.hoverAgent = null;
  clearSidebar();
  stopFx(); hideTooltip(); requestDraw();
  const inp = $('tokenInput');
  if (inp) { inp.value = value; inp.blur(); }
  hideAuth();
  setLoading('Connecting to the meadow…');
  updateChrome();
  startPolling();
}

function startPolling() {
  if (pollTimer) clearTimeout(pollTimer);
  pollTimer = null;
  const loop = async () => {
    pollTimer = null;
    if (!token) return;
    if (!document.hidden) await refresh();
    if (token) pollTimer = setTimeout(loop, POLL_MS);
  };
  pollTimer = setTimeout(loop, 0);
}

async function refresh() {
  if (!token) return;
  if (inFlight) { wantRefresh = true; return; }
  inFlight = true;
  const activeToken = token;
  let payload = null, failKind = '';
  try {
    const res = await fetchWithTimeout('/live/data', { headers: { 'X-Operator': activeToken, 'Accept': 'application/json' } });
    if (res.status === 401) failKind = 'auth';
    else if (!res.ok) failKind = 'http';
    else {
      const data = await res.json();
      if (data && data.ok === true) payload = data; else failKind = 'http';
    }
  } catch (err) { failKind = 'network'; }
  inFlight = false;
  if (token !== activeToken) return;
  if (failKind === 'auth') {
    handleAuthFailure('That operator token was not accepted. Check the token printed when the server started.');
    return;
  }
  if (failKind) {
    const wasOnline = connState === 'online';
    connState = 'offline';
    updateChrome();
    if (!state) setLoading('Server unreachable — retrying…');
    if (wasOnline) toast('Connection to the server was interrupted. Retrying…', true);
    wantRefresh = false;
    return;
  }
  let next = null;
  try { next = normalizeState(payload); }
  catch (err) {
    connState = 'offline';
    updateChrome();
    if (!state) setLoading('Unexpected reply from the server — retrying…');
    return;
  }
  if (state) trackAgentMoves(state, next);
  else agentMoves.clear();
  state = next;
  connected = true;
  connState = 'online';
  storageSet(STORE_TOKEN, token);
  hideAuth();
  const loading = $('boardLoading');
  if (loading) loading.hidden = true;
  if (needsFit) {
    needsFit = false;
    view.zoom = 1;
    view.cx = state.width / 2;
    view.cy = state.height / 2;
  }
  clampCamera();
  if (ui.picked && (ui.picked.x < 1 || ui.picked.y < 1 || ui.picked.x > state.width || ui.picked.y > state.height)) {
    ui.picked = null; ui.selectedAgent = null;
  }
  if (ui.selectedAgent && !state.agentById.has(ui.selectedAgent)) ui.selectedAgent = null;
  if (ui.hoverAgent && !state.agentById.has(ui.hoverAgent)) ui.hoverAgent = null;
  hiddenSeen = false;
  setZoomLabel();
  renderAllUI();
  requestDraw();
  ensureFx();
  if (wantRefresh) {
    wantRefresh = false;
    setTimeout(() => { if (token) refresh(); }, 0);
  }
}
let hiddenSeen = false;

async function adminRequest(path, body) {
  if (!token) return null;
  const activeToken = token;
  let res = null, data = null;
  try {
    res = await fetchWithTimeout(path, {
      method: 'POST',
      headers: { 'X-Operator': activeToken, 'Content-Type': 'application/json' },
      body: JSON.stringify(body || {}),
    });
    try { data = await res.json(); } catch (err) { data = null; }
  } catch (err) {
    connState = 'offline';
    updateChrome();
    toast('Network error: ' + (err && err.message ? err.message : 'request failed'), true);
    return null;
  }
  if (token !== activeToken) return null;
  if (res.status === 401) { handleAuthFailure('That operator token was not accepted.'); return null; }
  if (!res.ok || !data || data.ok === false) {
    toast(data && data.error ? data.error : ('Request failed (HTTP ' + res.status + ')'), true);
    return null;
  }
  await refresh();
  return data;
}

function setMode(mode) {
  if (mode !== 'emoji' && mode !== 'glyph') mode = 'emoji';
  ui.mode = mode;
  storageSet(STORE_MODE, mode);
  const emojiBtn = $('modeEmoji'), glyphBtn = $('modeGlyph');
  if (emojiBtn) {
    emojiBtn.classList.toggle('active', mode === 'emoji');
    emojiBtn.setAttribute('aria-pressed', mode === 'emoji' ? 'true' : 'false');
  }
  if (glyphBtn) {
    glyphBtn.classList.toggle('active', mode === 'glyph');
    glyphBtn.setAttribute('aria-pressed', mode === 'glyph' ? 'true' : 'false');
  }
  lastAgentsHtml = ''; lastEventsHtml = ''; lastInspectorHtml = ''; lastLegendSig = '';
  hideTooltip();
  if (state) { renderAllUI(); requestDraw(); }
}

function forgetToken() {
  if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
  token = '';
  connected = false;
  connState = 'auth';
  needsFit = true;
  inFlight = false; wantRefresh = false;
  storageSet(STORE_TOKEN, '');
  ui.picked = null; ui.selectedAgent = null; ui.hoverAgent = null;
  clearSidebar();
  stopFx(); hideTooltip(); requestDraw();
  const inp = $('tokenInput');
  if (inp) inp.value = '';
  showAuth('');
  updateChrome();
}

function tokenFromLocation() {
  try {
    const u = new URL(window.location.href);
    return u.searchParams.get('token') || u.searchParams.get('operator') || '';
  } catch (e) { return ''; }
}
function stripTokenFromLocation() {
  try {
    const u = new URL(window.location.href);
    if (u.searchParams.has('token') || u.searchParams.has('operator')) {
      u.searchParams.delete('token');
      u.searchParams.delete('operator');
      window.history.replaceState(null, '', u.pathname + (u.search ? u.search : '') + u.hash);
    }
  } catch (e) { /* file:// or old browser */ }
}

function bindUi() {
  $('authForm').addEventListener('submit', (ev) => {
    ev.preventDefault();
    connect($('tokenInput').value);
  });
  $('tokenInput').addEventListener('input', () => { const err = $('authError'); if (err) err.textContent = ''; });
  $('btnForget').addEventListener('click', forgetToken);
  $('btnPause').addEventListener('click', () => {
    if (!state) return;
    adminRequest(state.paused ? '/admin/resume' : '/admin/pause', {});
  });
  const step = (n) => () => { adminRequest('/admin/tick', { n: n }); };
  $('btnStep1').addEventListener('click', step(1));
  $('btnStep10').addEventListener('click', step(10));
  $('btnStep60').addEventListener('click', step(60));
  $('speedSelect').addEventListener('change', () => {
    adminRequest('/admin/config', { tickInterval: Math.round(num($('speedSelect').value, 500)) });
  });
  $('weatherSelect').addEventListener('change', () => {
    adminRequest('/admin/weather', { weather: $('weatherSelect').value });
  });
  $('paletteSelect').addEventListener('change', () => {
    adminRequest('/admin/theme', { palette: $('paletteSelect').value });
  });
  for (const id of ['speedSelect', 'weatherSelect', 'paletteSelect']) {
    $(id).addEventListener('blur', () => { if (state) renderControls(); });
  }
  $('modeEmoji').addEventListener('click', () => setMode('emoji'));
  $('modeGlyph').addEventListener('click', () => setMode('glyph'));
  $('clearPick').addEventListener('click', clearPick);

  const agentsList = $('agentsList');
  agentsList.addEventListener('click', (ev) => {
    const el = ev.target.closest ? ev.target.closest('[data-agent]') : null;
    if (el) focusAgentById(el.dataset.agent);
  });
  agentsList.addEventListener('pointerover', (ev) => {
    if (!state) return;
    const el = ev.target.closest ? ev.target.closest('[data-agent]') : null;
    if (el && ui.hoverAgent !== el.dataset.agent) { ui.hoverAgent = el.dataset.agent; requestDraw(); }
  });
  agentsList.addEventListener('pointerleave', () => {
    if (ui.hoverAgent) { ui.hoverAgent = null; requestDraw(); }
  });

  $('evWho').addEventListener('change', (ev) => { ui.evWho = ev.target.value; lastEventsHtml = ''; renderEvents(); });
  $('evKind').addEventListener('change', (ev) => { ui.evKind = ev.target.value; lastEventsHtml = ''; renderEvents(); });
  $('evPause').addEventListener('click', (ev) => {
    ui.evHeld = !ui.evHeld;
    ev.currentTarget.classList.toggle('on', ui.evHeld);
    ev.currentTarget.textContent = ui.evHeld ? '▶' : '⏸';
    ev.currentTarget.title = ui.evHeld ? 'Let the list run again' : 'Hold the list still (events keep being collected)';
    lastEventsHtml = '';
    renderEvents();
  });
  $('eventsList').addEventListener('click', (ev) => {
    const el = ev.target.closest ? ev.target.closest('.ev') : null;
    if (!el || !state) return;
    const x = clamp(Math.round(num(el.dataset.x, 1)), 1, state.width);
    const y = clamp(Math.round(num(el.dataset.y, 1)), 1, state.height);
    focusCell(x, y, Math.max(view.zoom, 2.4));
    selectCell(x, y);
  });
  $('inspector').addEventListener('click', (ev) => {
    const el = ev.target.closest ? ev.target.closest('[data-locate]') : null;
    if (el) focusAgentById(el.dataset.locate);
  });
  $('legend').addEventListener('change', (ev) => {
    const target = ev.target;
    if (!target || !target.matches || !target.matches('input.swatch')) return;
    const id = target.dataset.color;
    const color = String(target.value || '').toLowerCase();
    if (!/^#[0-9a-f]{6}$/.test(color)) return;
    pendingColor = { id: id, color: color };
    (async () => {
      await adminRequest('/admin/setcolor', { element: id, color: color });
      pendingColor = null;
      if (state) renderLegend();
    })();
  });

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { hiddenSeen = true; return; }
    if (hiddenSeen && token) refresh();
  });
  window.addEventListener('online', () => { if (token) refresh(); });
}

function init() {
  const savedMode = storageGet(STORE_MODE);
  ui.mode = savedMode === 'glyph' ? 'glyph' : 'emoji';
  setupBoard();
  bindUi();
  setMode(ui.mode);
  const urlToken = tokenFromLocation();
  if (urlToken) {
    stripTokenFromLocation();
    connect(urlToken);
    return;
  }
  const saved = storageGet(STORE_TOKEN);
  if (saved) {
    connect(saved);
    return;
  }
  updateChrome();
  showAuth('');
}

init();
]====]
