--!nonstrict
-- Clawfield :: live web map, JavaScript part 3 (weather FX, resize, pointer input).

return [====[
const fx = { w: 0, h: 0, dpr: 1, cw: 0, ch: 0, parts: [], kind: '', raf: 0, last: 0, windX: 0, windY: 0, strength: 0.3 };
let fxCtx = null;
let drag = null;

function clearFx() {
  if (!fxCtx) return;
  fxCtx.setTransform(1, 0, 0, 1, 0, 0);
  fxCtx.clearRect(0, 0, fx.cw, fx.ch);
}
function stopFx() {
  if (fx.raf) cancelAnimationFrame(fx.raf);
  fx.raf = 0; fx.kind = ''; fx.parts = [];
  clearFx();
}
function windDelta(dir) { return DIRS[dir] || { x: 1, y: 0 }; }
function makeFxParticle(kind, initial) {
  if (kind === 'rain') {
    return {
      x: Math.random() * (fx.w + 160) - 80,
      y: initial ? Math.random() * fx.h : -20 - Math.random() * 40,
      len: 7 + Math.random() * 10, spd: 460 + Math.random() * 320,
    };
  }
  return {
    x: Math.random() * (fx.w + 80) - 40,
    y: initial ? Math.random() * fx.h : -10 - Math.random() * 30,
    r: 1 + Math.random() * 1.7, vy: 24 + Math.random() * 36,
    ph: Math.random() * 6.28, sway: 9 + Math.random() * 18,
  };
}
function ensureFx() {
  if (!fxCtx || !state) { stopFx(); return; }
  const time = state.time || {};
  const rain = num(time.rain, 0), snow = num(time.snow, 0);
  const kind = rain > 0.02 ? 'rain' : (snow > 0.02 ? 'snow' : '');
  const inten = kind === 'rain' ? rain : (kind === 'snow' ? snow : 0);
  const wd = windDelta(time.wind ? time.wind.dir : 'east');
  fx.windX = wd.x; fx.windY = wd.y;
  fx.strength = clamp(num(time.wind ? time.wind.strength : 0.3, 0.3), 0, 1);
  if (!kind) { stopFx(); return; }
  if (kind !== fx.kind) {
    fx.kind = kind;
    fx.parts = [];
    const count = Math.round((kind === 'rain' ? 110 : 90) + (kind === 'rain' ? 160 : 130) * clamp(inten, 0, 1));
    for (let i = 0; i < count; i++) fx.parts.push(makeFxParticle(kind, true));
  }
  if (!fx.raf) { fx.last = performance.now(); fx.raf = requestAnimationFrame(fxStep); }
}
function fxStep(now) {
  if (!fxCtx || !fx.kind) { fx.raf = 0; return; }
  const dt = Math.min(0.05, Math.max(0, (now - fx.last) / 1000));
  fx.last = now;
  const w = fx.w, h = fx.h;
  fxCtx.setTransform(fx.dpr, 0, 0, fx.dpr, 0, 0);
  fxCtx.clearRect(0, 0, w, h);
  const wind = fx.windX * (60 + fx.strength * 170);
  if (fx.kind === 'rain') {
    fxCtx.lineCap = 'round'; fxCtx.lineWidth = 1.15; fxCtx.strokeStyle = 'rgba(178,216,255,.45)';
    fxCtx.beginPath();
    for (const p of fx.parts) {
      const vx = wind + 18, vy = p.spd + fx.windY * 110;
      p.x += vx * dt; p.y += vy * dt;
      if (p.y > h + 20) { p.y = -20 - Math.random() * 30; p.x = Math.random() * (w + 160) - 80; }
      if (p.x > w + 30) p.x = -30; else if (p.x < -30) p.x = w + 30;
      const k = p.len / Math.max(1, Math.hypot(vx, vy));
      fxCtx.moveTo(p.x, p.y);
      fxCtx.lineTo(p.x - vx * k, p.y - vy * k);
    }
    fxCtx.stroke();
  } else if (fx.kind === 'snow') {
    fxCtx.fillStyle = 'rgba(255,255,255,.86)';
    for (const p of fx.parts) {
      p.y += (p.vy + fx.windY * 24) * dt;
      p.x += (Math.sin(now / 900 + p.ph) * p.sway + fx.windX * fx.strength * 46) * dt;
      if (p.y > h + 8) { p.y = -8; p.x = Math.random() * (w + 80) - 40; }
      if (p.x > w + 10) p.x = -10; else if (p.x < -10) p.x = w + 10;
      fxCtx.beginPath(); fxCtx.arc(p.x, p.y, p.r, 0, Math.PI * 2); fxCtx.fill();
    }
  }
  fx.raf = requestAnimationFrame(fxStep);
}

function layoutBoard() {
  const wrap = $('mapWrap'), canvas = $('mapCanvas'), fxc = $('fxCanvas');
  if (!wrap || !canvas || !fxc) return;
  const rect = wrap.getBoundingClientRect();
  const w = Math.max(1, Math.round(rect.width)), h = Math.max(1, Math.round(rect.height));
  const dpr = clamp(window.devicePixelRatio || 1, 1, 2.5);
  view.w = w; view.h = h; view.dpr = dpr;
  for (const c of [canvas, fxc]) {
    const cw = Math.max(1, Math.round(w * dpr)), ch = Math.max(1, Math.round(h * dpr));
    if (c.width !== cw) c.width = cw;
    if (c.height !== ch) c.height = ch;
    c.style.width = w + 'px'; c.style.height = h + 'px';
  }
  boardCtx = canvas.getContext('2d');
  fxCtx = fxc.getContext('2d');
  fx.w = w; fx.h = h; fx.dpr = dpr; fx.cw = fxc.width; fx.ch = fxc.height;
  if (fx.kind) { fx.kind = ''; fx.parts = []; }
  if (fx.raf) { cancelAnimationFrame(fx.raf); fx.raf = 0; }
  clearFx();
  if (state) clampCamera();
  drawBoard();
  ensureFx();
}

function eventCell(ev) {
  if (!state) return null;
  const wrap = $('mapWrap');
  const rect = wrap.getBoundingClientRect();
  const mx = ev.clientX - rect.left, my = ev.clientY - rect.top;
  const cpx = cellPx();
  if (cpx <= 0) return null;
  const ox = view.w / 2 - view.cx * cpx, oy = view.h / 2 - view.cy * cpx;
  const x = Math.floor((mx - ox) / cpx) + 1, y = Math.floor((my - oy) / cpx) + 1;
  if (x < 1 || y < 1 || x > state.width || y > state.height) return null;
  return { x: x, y: y, mx: mx, my: my };
}
function updateHoverFromEvent(ev) {
  const tip = $('tooltip');
  if (!state || !tip) return;
  const cell = eventCell(ev);
  if (!cell) { tip.hidden = true; return; }
  tip.innerHTML = cellTooltipHTML(cell.x, cell.y);
  tip.hidden = false;
  const tw = tip.offsetWidth, th = tip.offsetHeight;
  let left = cell.mx + 16, top = cell.my + 14;
  if (left + tw > view.w - 8) left = cell.mx - tw - 14;
  if (top + th > view.h - 8) top = cell.my - th - 12;
  tip.style.left = Math.max(8, left) + 'px';
  tip.style.top = Math.max(8, top) + 'px';
}
function hideTooltip() {
  const tip = $('tooltip');
  if (tip) { tip.hidden = true; tip.innerHTML = ''; }
}
function handleBoardClick(ev) {
  const cell = eventCell(ev);
  hideTooltip();
  if (!cell) { ui.picked = null; ui.selectedAgent = null; notifyPickChanged(); return; }
  ui.picked = { x: cell.x, y: cell.y };
  const list = state.agentsAt.get(cell.x + ',' + cell.y) || [];
  ui.selectedAgent = list.length ? list[0].id : null;
  notifyPickChanged();
}
function handleBoardDoubleClick(ev) {
  const cell = eventCell(ev);
  if (!cell) return;
  const list = state.agentsAt.get(cell.x + ',' + cell.y) || [];
  if (list.length) focusAgentById(list[0].id);
  else { selectCell(cell.x, cell.y); zoomAt(cell.mx, cell.my, 1.9); }
}

function bindBoard() {
  const wrap = $('mapWrap');
  wrap.addEventListener('pointerdown', (ev) => {
    if (!state || ev.button !== 0) return;
    try { wrap.setPointerCapture(ev.pointerId); } catch (e) { /* not capturable */ }
    drag = { id: ev.pointerId, x: ev.clientX, y: ev.clientY, cx: view.cx, cy: view.cy, cpx: Math.max(0.0001, cellPx()), moved: false };
    hideTooltip();
  });
  wrap.addEventListener('pointermove', (ev) => {
    if (drag && drag.id === ev.pointerId) {
      const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
      if (!drag.moved && Math.hypot(dx, dy) > 4) { drag.moved = true; wrap.classList.add('dragging'); }
      if (drag.moved) {
        view.cx = drag.cx - dx / drag.cpx;
        view.cy = drag.cy - dy / drag.cpx;
        clampCamera(); requestDraw();
      }
      return;
    }
    if (ev.pointerType === 'touch') return;
    updateHoverFromEvent(ev);
  });
  const finish = (ev) => {
    if (!drag || drag.id !== ev.pointerId) return;
    const wasMoved = drag.moved;
    drag = null;
    wrap.classList.remove('dragging');
    try { wrap.releasePointerCapture(ev.pointerId); } catch (e) { /* already released */ }
    if (ev.type === 'pointerup' && !wasMoved) handleBoardClick(ev);
  };
  wrap.addEventListener('pointerup', finish);
  wrap.addEventListener('pointercancel', finish);
  wrap.addEventListener('pointerleave', () => { if (!drag) hideTooltip(); });
  wrap.addEventListener('dblclick', (ev) => { if (state) handleBoardDoubleClick(ev); });
  wrap.addEventListener('wheel', (ev) => {
    if (!state) return;
    ev.preventDefault();
    const rect = wrap.getBoundingClientRect();
    zoomAt(ev.clientX - rect.left, ev.clientY - rect.top, ev.deltaY < 0 ? 1.18 : 1 / 1.18);
  }, { passive: false });
  wrap.addEventListener('keydown', (ev) => {
    if (!state) return;
    const cpx = cellPx();
    if (cpx <= 0) return;
    const stepX = (view.w / cpx) * 0.12, stepY = (view.h / cpx) * 0.12;
    let used = true;
    if (ev.key === 'ArrowLeft') view.cx -= stepX;
    else if (ev.key === 'ArrowRight') view.cx += stepX;
    else if (ev.key === 'ArrowUp') view.cy -= stepY;
    else if (ev.key === 'ArrowDown') view.cy += stepY;
    else if (ev.key === '+' || ev.key === '=') zoomCenter(1.25);
    else if (ev.key === '-' || ev.key === '_') zoomCenter(0.8);
    else if (ev.key === '0') fitView();
    else if (ev.key === 'Escape') { ui.picked = null; ui.selectedAgent = null; hideTooltip(); notifyPickChanged(); }
    else used = false;
    if (used) {
      ev.preventDefault();
      if (ev.key.indexOf('Arrow') === 0) { clampCamera(); requestDraw(); }
    }
  });
}

function setupBoard() {
  bindBoard();
  layoutBoard();
  if (typeof ResizeObserver !== 'undefined') {
    let queued = 0;
    const ro = new ResizeObserver(() => {
      if (queued) return;
      queued = requestAnimationFrame(() => { queued = 0; layoutBoard(); });
    });
    ro.observe($('mapWrap'));
  } else {
    window.addEventListener('resize', layoutBoard);
  }
  $('zoomIn').addEventListener('click', () => zoomCenter(1.3));
  $('zoomOut').addEventListener('click', () => zoomCenter(1 / 1.3));
  $('zoomFit').addEventListener('click', fitView);
}
]====]
