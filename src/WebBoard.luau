--!nonstrict
-- Clawfield :: live web map, JavaScript part 2 (camera and canvas board drawing).

return [====[
const view = { zoom: 1, cx: 50, cy: 50, w: 0, h: 0, dpr: 1 };
let boardCtx = null;
let drawQueued = false;

function fitScale() {
  if (!state || view.w <= 0 || view.h <= 0) return 1;
  return Math.min(view.w / state.width, view.h / state.height);
}
function cellPx() { return fitScale() * view.zoom; }
function setZoomLabel() {
  const el = $('zoomLabel');
  if (el) el.textContent = (view.zoom < 10 ? view.zoom.toFixed(1) : view.zoom.toFixed(0)) + '×';
}
function clampCamera() {
  if (!state) return;
  view.zoom = clamp(view.zoom, 1, 20);
  const cpx = cellPx();
  if (cpx <= 0) return;
  const vw = view.w / cpx, vh = view.h / cpx;
  view.cx = vw >= state.width ? state.width / 2 : clamp(view.cx, vw / 2, state.width - vw / 2);
  view.cy = vh >= state.height ? state.height / 2 : clamp(view.cy, vh / 2, state.height - vh / 2);
}
function requestDraw() {
  if (drawQueued) return;
  drawQueued = true;
  requestAnimationFrame(() => { drawQueued = false; drawBoard(); });
}

// Agent movement animation: tokens glide from their previous cell to the new
// one and leave a fading trail, so roaming NPCs are visibly on the move.
let moveRaf = 0;
function easeOutMove(t) { return 1 - (1 - t) * (1 - t); }
function agentDrawPos(a, now) {
  const mv = agentMoves.get(a.id);
  if (!mv) return { x: a.x, y: a.y, moving: false };
  const t = clamp((now - mv.start) / MOVE_ANIM_MS, 0, 1);
  const e = easeOutMove(t);
  return { x: mv.fx + (mv.tx - mv.fx) * e, y: mv.fy + (mv.ty - mv.fy) * e, moving: t < 1 };
}
function startMoveLoop() {
  if (moveRaf) return;
  moveRaf = requestAnimationFrame(stepMoveLoop);
}
function stepMoveLoop() {
  moveRaf = 0;
  const now = nowMs();
  for (const [id, mv] of Array.from(agentMoves.entries())) {
    if (now - mv.start >= MOVE_TRAIL_MS) agentMoves.delete(id);
  }
  requestDraw();
  if (agentMoves.size > 0) moveRaf = requestAnimationFrame(stepMoveLoop);
}
function trackAgentMoves(prev, next) {
  const now = nowMs();
  const alive = new Set();
  let active = false;
  for (const a of next.agents) {
    alive.add(a.id);
    const old = prev.agentById.get(a.id);
    if (!old) continue;
    const dx = a.x - old.x, dy = a.y - old.y;
    // A jump of more than three cells is a reset or a restored snapshot, not a step.
    if ((dx !== 0 || dy !== 0) && Math.abs(dx) <= 3 && Math.abs(dy) <= 3) {
      const cur = agentDrawPos(old, now);
      agentMoves.set(a.id, { fx: cur.x, fy: cur.y, tx: a.x, ty: a.y, start: now });
    }
    const mv = agentMoves.get(a.id);
    if (mv) {
      if (now - mv.start >= MOVE_TRAIL_MS) agentMoves.delete(a.id);
      else active = true;
    }
  }
  for (const id of Array.from(agentMoves.keys())) {
    if (!alive.has(id)) agentMoves.delete(id);
  }
  if (active) { requestDraw(); startMoveLoop(); }
}
function fitView() {
  if (!state) return;
  view.zoom = 1;
  view.cx = state.width / 2;
  view.cy = state.height / 2;
  clampCamera(); setZoomLabel(); requestDraw();
}
function focusCell(x, y, minZoom) {
  if (!state) return;
  view.zoom = clamp(Math.max(view.zoom, minZoom || 3.5), 1, 20);
  view.cx = num(x, view.cx);
  view.cy = num(y, view.cy);
  clampCamera(); setZoomLabel(); requestDraw();
}
function zoomAt(mx, my, factor) {
  if (!state) return;
  const cpx = cellPx();
  if (cpx <= 0) return;
  const wx = view.cx + (mx - view.w / 2) / cpx;
  const wy = view.cy + (my - view.h / 2) / cpx;
  const nz = clamp(view.zoom * factor, 1, 20);
  view.zoom = nz;
  const cpx2 = fitScale() * nz;
  if (cpx2 > 0) {
    view.cx = wx - (mx - view.w / 2) / cpx2;
    view.cy = wy - (my - view.h / 2) / cpx2;
  }
  clampCamera(); setZoomLabel(); requestDraw();
}
function zoomCenter(factor) {
  if (!state) return;
  view.zoom = clamp(view.zoom * factor, 1, 20);
  clampCamera(); setZoomLabel(); requestDraw();
}
function roundRectPath(ctx, x, y, w, h, r) {
  r = Math.max(0, Math.min(r, w / 2, h / 2));
  ctx.beginPath();
  if (r < 0.05) { ctx.rect(x, y, w, h); return; }
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

function drawIcon(ctx, id, cx, cy, size, alpha) {
  if (size < 1) return;
  const def = elDef(id);
  ctx.save();
  if (alpha != null) ctx.globalAlpha *= alpha;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  const px = Math.max(6, Math.round(size));
  if (ui.mode === 'glyph') {
    ctx.font = '700 ' + px + 'px ' + GLYPH_FONT;
    ctx.lineJoin = 'round';
    ctx.strokeStyle = 'rgba(0,0,0,.55)';
    ctx.lineWidth = Math.max(1, size * 0.14);
    ctx.strokeText(glyphFor(id), cx, cy + size * 0.04);
    ctx.fillStyle = def.fgHex || '#ffffff';
    ctx.fillText(glyphFor(id), cx, cy + size * 0.04);
  } else {
    ctx.font = px + 'px ' + EMOJI_FONT;
    ctx.shadowColor = 'rgba(0,0,0,.35)';
    ctx.shadowBlur = Math.max(1, size * 0.08);
    ctx.shadowOffsetY = Math.max(0.5, size * 0.04);
    ctx.fillStyle = '#ffffff';
    ctx.fillText(iconFor(id), cx, cy + size * 0.05);
  }
  ctx.restore();
}

function drawStructureTile(ctx, rec, px, py, cpx, cx, cy) {
  const id = rec.s;
  const def = elDef(id);
  const inset = Math.max(0.5, cpx * 0.055);
  roundRectPath(ctx, px + inset, py + inset, cpx - inset * 2, cpx - inset * 2, Math.max(1.2, cpx * 0.22));
  ctx.fillStyle = def.chipCss;
  ctx.fill();
  if (cpx >= 7) {
    ctx.strokeStyle = def.chipBorderCss;
    ctx.lineWidth = Math.max(0.6, cpx * 0.045);
    ctx.stroke();
  }
  let scale = 0.9;
  if (id === 'flower' || id === 'sprout' || id === 'sapling') {
    const g = rec.growth == null ? 1 : clamp(num(rec.growth, 1), 0, 1);
    scale = 0.58 + 0.36 * g;
  } else if (id === 'stump') scale = 0.78;
  drawIcon(ctx, id, cx, cy, cpx * scale, null);

  const fruit = Math.floor(num(rec.fruit, 0));
  if (fruit > 0 && cpx >= 5) {
    const apple = elDef('apple');
    const rr = Math.max(1.1, cpx * 0.085);
    const n = Math.min(3, fruit);
    for (let k = 0; k < n; k++) {
      const fx0 = px + cpx * (0.76 - k * 0.16), fy0 = py + cpx * 0.2;
      ctx.beginPath(); ctx.arc(fx0, fy0, rr, 0, Math.PI * 2);
      ctx.fillStyle = apple.fgCss; ctx.fill();
      ctx.lineWidth = Math.max(0.5, rr * 0.4); ctx.strokeStyle = 'rgba(0,0,0,.55)'; ctx.stroke();
    }
  }
  if (num(rec.polish, 0) > 0 && cpx >= 9) {
    ctx.save();
    ctx.font = Math.max(7, cpx * 0.34) + 'px ' + UI_FONT;
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = 'rgba(255,240,170,.95)';
    ctx.fillText('✦', px + cpx * 0.2, py + cpx * 0.2);
    ctx.restore();
  }
  if (num(rec.work, 0) > 0 && cpx >= 8) {
    const totalW = cpx * 0.66, bx = px + (cpx - totalW) / 2, by = py + cpx - Math.max(2.4, cpx * 0.15);
    const frac = clamp(num(rec.work, 0) / 4, 0.08, 1);
    ctx.fillStyle = 'rgba(0,0,0,.5)'; ctx.fillRect(bx, by, totalW, Math.max(1.4, cpx * 0.055));
    ctx.fillStyle = '#ffd166'; ctx.fillRect(bx, by, totalW * frac, Math.max(1.4, cpx * 0.055));
  }
}

function drawItemBadge(ctx, px, py, cpx, items, onStructure) {
  const last = items[items.length - 1];
  const count = items.length;
  let ix, iy, size, br;
  if (onStructure) {
    ix = px + cpx * 0.75; iy = py + cpx * 0.76; size = Math.max(6, cpx * 0.56); br = cpx * 0.27;
  } else {
    ix = px + cpx * 0.5; iy = py + cpx * 0.5; size = Math.max(6.5, cpx * 0.72); br = cpx * 0.34;
  }
  if (cpx >= 6) {
    ctx.beginPath(); ctx.arc(ix, iy, Math.max(3, br), 0, Math.PI * 2);
    ctx.fillStyle = onStructure ? 'rgba(8,12,20,.44)' : 'rgba(8,12,20,.20)';
    ctx.fill();
    if (onStructure) {
      ctx.strokeStyle = 'rgba(255,255,255,.16)';
      ctx.lineWidth = Math.max(0.5, cpx * 0.035);
      ctx.stroke();
    }
  }
  drawIcon(ctx, last, ix, iy, size, null);
  if (count > 1 && cpx >= 7) {
    const bx = ix + cpx * 0.19, by = iy - cpx * 0.2, r = Math.max(3.2, cpx * 0.18);
    ctx.beginPath(); ctx.arc(bx, by, r, 0, Math.PI * 2);
    ctx.fillStyle = '#ffd166'; ctx.fill();
    ctx.fillStyle = '#161006';
    ctx.font = '700 ' + Math.max(6, r * 1.25) + 'px ' + UI_FONT;
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(String(count), bx, by + r * 0.06);
  }
}

function drawSpeechBubbles(ctx, ox, oy, cpx, cw, ch) {
  const recent = new Map();
  for (const ev of state.events) {
    if (!ev || ev.kind !== 'speak') continue;
    const age = state.tick - num(ev.tick, -999);
    if (age < 0 || age > 5) continue;
    if (!ev.agent || !state.agentById.has(ev.agent)) continue;
    const prev = recent.get(ev.agent);
    if (!prev || num(ev.tick, 0) >= num(prev.tick, 0)) recent.set(ev.agent, ev);
  }
  const list = Array.from(recent.values()).sort((a, b) => num(a.tick, 0) - num(b.tick, 0)).slice(-3);
  if (!list.length) return;
  ctx.save();
  ctx.font = '600 11.5px ' + UI_FONT;
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  for (let idx = 0; idx < list.length; idx++) {
    const ev = list[idx];
    const a = state.agentById.get(ev.agent);
    if (!a || !a.alive) continue;
    let text = String(a.name || 'agent') + ': ' + String(ev.text == null ? '' : ev.text).replace(/\s+/g, ' ').trim();
    if (text.length > 80) text = text.slice(0, 79) + '…';
    const maxText = Math.max(60, Math.min(250, cw - 40));
    while (text.length > 5 && ctx.measureText(text).width > maxText) text = text.slice(0, -2) + '…';
    const tw = ctx.measureText(text).width;
    const bw0 = tw + 18, bh0 = 22;
    const apos = agentDrawPos(a, nowMs());
    const gx = ox + (apos.x - 0.5) * cpx, gy = oy + (apos.y - 0.5) * cpx;
    const r = Math.max(4, cpx * 0.48);
    const bx0 = clamp(gx - bw0 / 2, 6, Math.max(6, cw - bw0 - 6));
    let by0 = gy - r - bh0 - Math.max(6, cpx * 0.2) - idx * 3;
    const above = by0 >= 6;
    if (!above) by0 = gy + r + 9 + idx * 3;
    roundRectPath(ctx, bx0, by0, bw0, bh0, 8);
    ctx.fillStyle = 'rgba(255,249,235,.97)'; ctx.fill();
    ctx.strokeStyle = 'rgba(0,0,0,.28)'; ctx.lineWidth = 1; ctx.stroke();
    const tailX = clamp(gx, bx0 + 13, bx0 + bw0 - 13);
    ctx.beginPath();
    if (above) {
      ctx.moveTo(tailX - 5, by0 + bh0 - 0.5); ctx.lineTo(tailX, by0 + bh0 + 6); ctx.lineTo(tailX + 5, by0 + bh0 - 0.5);
    } else {
      ctx.moveTo(tailX - 5, by0 + 0.5); ctx.lineTo(tailX, by0 - 6); ctx.lineTo(tailX + 5, by0 + 0.5);
    }
    ctx.closePath(); ctx.fillStyle = 'rgba(255,249,235,.97)'; ctx.fill();
    ctx.fillStyle = '#1b2430';
    ctx.fillText(text, bx0 + 9, by0 + bh0 / 2 + 0.5);
  }
  ctx.restore();
}

function drawBoard() {
  if (!boardCtx) return;
  const ctx = boardCtx;
  const w = view.w, h = view.h;
  if (w <= 0 || h <= 0) return;
  ctx.setTransform(view.dpr, 0, 0, view.dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  ctx.fillStyle = '#070a10';
  ctx.fillRect(0, 0, w, h);
  if (!state) return;

  const W = state.width, H = state.height;
  const cpx = cellPx();
  if (cpx <= 0) return;
  const ox = w / 2 - view.cx * cpx;
  const oy = h / 2 - view.cy * cpx;
  const bw = W * cpx, bh = H * cpx;

  ctx.save();
  ctx.shadowColor = 'rgba(0,0,0,.55)'; ctx.shadowBlur = 34; ctx.shadowOffsetY = 12;
  ctx.fillStyle = '#0a0f17';
  ctx.fillRect(ox, oy, bw, bh);
  ctx.restore();

  ctx.save();
  ctx.beginPath(); ctx.rect(ox, oy, bw, bh); ctx.clip();
  const x0 = Math.max(1, Math.floor((0 - ox) / cpx) + 1);
  const x1 = Math.min(W, Math.ceil((w - ox) / cpx));
  const y0 = Math.max(1, Math.floor((0 - oy) / cpx) + 1);
  const y1 = Math.min(H, Math.ceil((h - oy) / cpx));
  const showPatterns = cpx >= 5.5 && typeof Path2D !== 'undefined';
  const grassDef = elDef('grass'), waterDef = elDef('water'), dirtDef = elDef('dirt');
  const waves = showPatterns ? new Path2D() : null;
  const tufts = showPatterns ? new Path2D() : null;
  const dots = showPatterns ? new Path2D() : null;

  // 1. Terrain fill and procedural texture.
  for (let y = y0; y <= y1; y++) {
    const rowOff = (y - 1) * W;
    for (let x = x0; x <= x1; x++) {
      const px = ox + (x - 1) * cpx, py = oy + (y - 1) * cpx;
      const idx = rowOff + x - 1;
      const ch = state.terrain.charAt(idx) || 'g';
      const def = ch === 'w' ? waterDef : (ch === 'd' ? dirtDef : grassDef);
      ctx.fillStyle = ((x + y) & 1) ? (def.fillOdd || def.fillEven) : def.fillEven;
      ctx.fillRect(px, py, cpx + 0.6, cpx + 0.6);
      if (showPatterns) {
        const hash = ((x * 73856093) ^ (y * 19349663)) >>> 0;
        if (ch === 'w') {
          const yy = py + cpx * (0.34 + ((hash % 5) * 0.07));
          waves.moveTo(px + cpx * 0.16, yy);
          waves.quadraticCurveTo(px + cpx * 0.3, yy - cpx * 0.13, px + cpx * 0.46, yy);
          waves.quadraticCurveTo(px + cpx * 0.62, yy + cpx * 0.13, px + cpx * 0.8, yy);
          if (cpx >= 11) {
            const y2 = yy + cpx * 0.3;
            waves.moveTo(px + cpx * 0.3, y2);
            waves.quadraticCurveTo(px + cpx * 0.42, y2 - cpx * 0.1, px + cpx * 0.55, y2);
            waves.quadraticCurveTo(px + cpx * 0.68, y2 + cpx * 0.1, px + cpx * 0.82, y2);
          }
        } else if (ch === 'g') {
          if (hash % 7 === 0) {
            const gx = px + cpx * (0.28 + ((hash >> 3) % 5) * 0.09);
            const gy = py + cpx * (0.56 + ((hash >> 6) % 3) * 0.08);
            tufts.moveTo(gx, gy); tufts.lineTo(gx - cpx * 0.08, gy - cpx * 0.2);
            tufts.moveTo(gx, gy); tufts.lineTo(gx + cpx * 0.02, gy - cpx * 0.24);
            tufts.moveTo(gx, gy); tufts.lineTo(gx + cpx * 0.1, gy - cpx * 0.17);
          }
        } else if (hash % 3 === 0) {
          const dx = px + cpx * (0.2 + ((hash >> 4) % 6) * 0.1);
          const dy = py + cpx * (0.25 + ((hash >> 8) % 5) * 0.11);
          dots.rect(dx, dy, Math.max(0.8, cpx * 0.09), Math.max(0.8, cpx * 0.09));
        }
      }
    }
  }
  if (showPatterns) {
    ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.strokeStyle = 'rgba(235,250,255,.28)'; ctx.lineWidth = Math.max(0.6, cpx * 0.075); ctx.stroke(waves);
    ctx.strokeStyle = 'rgba(255,255,255,.10)'; ctx.lineWidth = Math.max(0.6, cpx * 0.06); ctx.stroke(tufts);
    ctx.fillStyle = 'rgba(0,0,0,.16)'; ctx.fill(dots);
  }

  // 2. Classic glyph mode: terrain glyphs where nothing stands on top.
  if (ui.mode === 'glyph' && cpx >= 5) {
    ctx.save();
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = '700 ' + Math.max(6, cpx * 0.66) + 'px ' + GLYPH_FONT;
    ctx.globalAlpha = 0.5;
    for (let y = y0; y <= y1; y++) {
      const rowOff = (y - 1) * W;
      for (let x = x0; x <= x1; x++) {
        const idx = rowOff + x - 1;
        const rec = state.cells.get(idx);
        if (rec && (rec.s || (rec.items && rec.items.length))) continue;
        const ch = state.terrain.charAt(idx) || 'g';
        const tid = ch === 'w' ? 'water' : (ch === 'd' ? 'dirt' : 'grass');
        ctx.fillStyle = elDef(tid).fgCss;
        ctx.fillText(glyphFor(tid), ox + (x - 0.5) * cpx, oy + (y - 0.5) * cpx + cpx * 0.04);
      }
    }
    ctx.restore();
  }

  // 3. Snow cover.
  for (const rec of state.records) {
    if (!rec.snow) continue;
    const x = rec.i % W + 1, y = Math.floor(rec.i / W) + 1;
    if (x < x0 || x > x1 || y < y0 || y > y1) continue;
    ctx.fillStyle = 'rgba(236,244,255,' + clamp(0.14 + 0.46 * num(rec.snow), 0, 0.62).toFixed(3) + ')';
    ctx.fillRect(ox + (x - 1) * cpx, oy + (y - 1) * cpx, cpx + 0.4, cpx + 0.4);
  }

  // 4. Structures and loose items.
  for (const rec of state.records) {
    const items = rec.items && rec.items.length ? rec.items : null;
    if (!rec.s && !items) continue;
    const x = rec.i % W + 1, y = Math.floor(rec.i / W) + 1;
    if (x < x0 || x > x1 || y < y0 || y > y1) continue;
    const px = ox + (x - 1) * cpx, py = oy + (y - 1) * cpx;
    const cx = px + cpx / 2, cy = py + cpx / 2;
    if (rec.s) {
      drawStructureTile(ctx, rec, px, py, cpx, cx, cy);
      if (items) drawItemBadge(ctx, px, py, cpx, items, true);
    } else {
      drawItemBadge(ctx, px, py, cpx, items, false);
    }
  }

  // 5. Night dimming, and the warm light of houses and fires (a fire lights the dark as far as a house: 4 cells).
  const lightNow = clamp(num(state.time.light, 1), 0, 1);
  const dark = clamp((0.56 - lightNow) * 0.98, 0, 0.58);
  if (dark > 0.004) {
    ctx.fillStyle = 'rgba(7,11,26,' + dark.toFixed(3) + ')';
    ctx.fillRect(ox, oy, bw, bh);
    const strength = clamp(dark / 0.45, 0, 1.3);
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    const now = performance.now() / 1000;
    for (const rec of state.records) {
      if (rec.s !== 'house' && rec.s !== 'fire') continue;
      const x = rec.i % W + 1, y = Math.floor(rec.i / W) + 1;
      if (x < x0 - 5 || x > x1 + 5 || y < y0 - 5 || y > y1 + 5) continue;
      const gx = ox + (x - 0.5) * cpx, gy = oy + (y - 0.5) * cpx;
      const rad = cpx * 4.4;
      const grad = ctx.createRadialGradient(gx, gy, cpx * 0.1, gx, gy, rad);
      if (rec.s === 'fire') {
        // the same reach as a house, a little more orange, and it flickers
        const f = 0.85 + 0.15 * Math.sin(now * 7.3 + rec.i * 1.7) * Math.sin(now * 3.1 + rec.i);
        grad.addColorStop(0, 'rgba(255,170,70,' + (0.38 * strength * f).toFixed(3) + ')');
        grad.addColorStop(0.45, 'rgba(255,130,40,' + (0.14 * strength * f).toFixed(3) + ')');
        grad.addColorStop(1, 'rgba(255,110,30,0)');
      } else {
        grad.addColorStop(0, 'rgba(255,205,110,' + (0.34 * strength).toFixed(3) + ')');
        grad.addColorStop(0.45, 'rgba(255,180,80,' + (0.12 * strength).toFixed(3) + ')');
        grad.addColorStop(1, 'rgba(255,170,60,0)');
      }
      ctx.fillStyle = grad;
      ctx.fillRect(gx - rad, gy - rad, rad * 2, rad * 2);
    }
    ctx.restore();
  }

  // 6. Picked cell.
  if (ui.picked) {
    const px = ox + (ui.picked.x - 1) * cpx, py = oy + (ui.picked.y - 1) * cpx;
    const pad = Math.max(1.5, cpx * 0.1);
    roundRectPath(ctx, px - pad, py - pad, cpx + pad * 2, cpx + pad * 2, Math.max(2, cpx * 0.22));
    ctx.fillStyle = 'rgba(255,214,102,.10)'; ctx.fill();
    ctx.strokeStyle = 'rgba(255,214,102,.95)'; ctx.lineWidth = Math.max(1.6, cpx * 0.12); ctx.stroke();
  }

  // 7. Agents as board-game tokens with mood smileys. Movement trails are
  // drawn first, then tokens so the hovered agent sits above the rest and the
  // selected one on top of everyone. Each token always carries a label with
  // its name and live (x,y) position, and tokens glide between cells.
  const now = nowMs();
  for (const a of state.agents) {
    const mv = agentMoves.get(a.id);
    if (!mv) continue;
    const age = now - mv.start;
    if (age >= MOVE_TRAIL_MS) continue;
    if (mv.tx < x0 - 2 || mv.tx > x1 + 2 || mv.ty < y0 - 2 || mv.ty > y1 + 2) continue;
    const fade = clamp(1 - age / MOVE_TRAIL_MS, 0, 1);
    const col = agentColor(a.colorIndex);
    const fx = ox + (mv.fx - 0.5) * cpx, fy = oy + (mv.fy - 0.5) * cpx;
    const tx = ox + (mv.tx - 0.5) * cpx, ty = oy + (mv.ty - 0.5) * cpx;
    const len = Math.hypot(tx - fx, ty - fy);
    if (len < 0.5) continue;
    ctx.save();
    ctx.lineCap = 'round';
    ctx.strokeStyle = rgbCss(col, 0.16 + 0.5 * fade);
    ctx.lineWidth = Math.max(1.6, cpx * (0.13 + 0.09 * fade));
    ctx.beginPath(); ctx.moveTo(fx, fy); ctx.lineTo(tx, ty); ctx.stroke();
    const ang = Math.atan2(ty - fy, tx - fx);
    const hs = Math.max(4.5, Math.min(cpx * 0.36, len * 0.4));
    const ax = tx - Math.cos(ang) * hs * 0.35, ay = ty - Math.sin(ang) * hs * 0.35;
    ctx.fillStyle = rgbCss(col, 0.22 + 0.62 * fade);
    ctx.beginPath();
    ctx.moveTo(ax + Math.cos(ang) * hs, ay + Math.sin(ang) * hs);
    ctx.lineTo(ax + Math.cos(ang + 2.45) * hs, ay + Math.sin(ang + 2.45) * hs);
    ctx.lineTo(ax + Math.cos(ang - 2.45) * hs, ay + Math.sin(ang - 2.45) * hs);
    ctx.closePath(); ctx.fill();
    // Footsteps: small dots drifting along the trail.
    ctx.fillStyle = rgbCss(col, 0.14 + 0.4 * fade);
    for (let i = 1; i <= 3; i++) {
      const q = (i / 4 + ((now - mv.start) / 1400)) % 1;
      ctx.beginPath(); ctx.arc(fx + (tx - fx) * q, fy + (ty - fy) * q, Math.max(1.1, cpx * 0.075), 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
  }

  const rank = (a) => (ui.selectedAgent === a.id ? 2 : (ui.hoverAgent === a.id ? 1 : 0));
  const tokens = state.agents.slice().sort((a, b) => rank(a) - rank(b));
  const placedLabels = [];
  const labelQueue = [];
  for (const a of tokens) {
    if (a.x < x0 - 2 || a.x > x1 + 2 || a.y < y0 - 2 || a.y > y1 + 2) continue;
    const pos = agentDrawPos(a, now);
    const gx = ox + (pos.x - 0.5) * cpx, gy = oy + (pos.y - 0.5) * cpx;
    const r = Math.max(4.6, cpx * 0.48);
    const col = agentColor(a.colorIndex);
    const selected = ui.selectedAgent === a.id;
    const hovered = ui.hoverAgent === a.id;
    ctx.save();
    if (pos.moving) {
      const mv = agentMoves.get(a.id);
      const t = mv ? clamp((now - mv.start) / MOVE_ANIM_MS, 0, 1) : 1;
      ctx.beginPath(); ctx.arc(gx, gy, r + Math.max(2.4, r * 0.4) + (1 - t) * Math.max(3, r * 0.7), 0, Math.PI * 2);
      ctx.strokeStyle = rgbCss(col, 0.7 * (1 - t)); ctx.lineWidth = Math.max(1.4, r * 0.22); ctx.stroke();
    }
    if (selected || hovered) {
      ctx.beginPath(); ctx.arc(gx, gy, r + Math.max(2.2, r * 0.35), 0, Math.PI * 2);
      ctx.strokeStyle = selected ? 'rgba(255,214,102,.95)' : 'rgba(255,255,255,.65)';
      ctx.lineWidth = Math.max(1.4, r * 0.28); ctx.stroke();
    }
    ctx.shadowColor = 'rgba(0,0,0,.55)'; ctx.shadowBlur = Math.max(2, cpx * 0.35); ctx.shadowOffsetY = Math.max(1, cpx * 0.08);
    ctx.beginPath(); ctx.arc(gx, gy, r, 0, Math.PI * 2);
    ctx.fillStyle = a.alive ? rgbCss(col) : '#5b6675';
    ctx.fill();
    ctx.shadowColor = 'transparent'; ctx.shadowBlur = 0; ctx.shadowOffsetY = 0;
    ctx.lineWidth = Math.max(1.1, r * 0.18);
    ctx.strokeStyle = a.alive ? 'rgba(255,255,255,.92)' : 'rgba(255,255,255,.5)';
    ctx.stroke();
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    if (ui.mode === 'glyph') {
      ctx.font = '800 ' + Math.max(7, r * 1.2) + 'px ' + GLYPH_FONT;
      ctx.fillStyle = '#0d1219';
      ctx.fillText('@', gx, gy + r * 0.06);
    } else {
      ctx.font = Math.max(7, r * 1.55) + 'px ' + EMOJI_FONT;
      ctx.shadowColor = 'rgba(0,0,0,.35)'; ctx.shadowBlur = Math.max(1, r * 0.25); ctx.shadowOffsetY = 0.5;
      ctx.fillText(moodFor(a), gx, gy + r * 0.08);
      ctx.shadowColor = 'transparent'; ctx.shadowBlur = 0; ctx.shadowOffsetY = 0;
    }
    if (cpx >= 13 && a.alive) {
      const d = DIRS[a.facing] || DIRS.south;
      const len = Math.hypot(d.x, d.y) || 1;
      const nx = d.x / len, ny = d.y / len;
      const tipX = gx + nx * (r + Math.max(3, cpx * 0.24)), tipY = gy + ny * (r + Math.max(3, cpx * 0.24));
      const baseX = gx + nx * (r + cpx * 0.06), baseY = gy + ny * (r + cpx * 0.06);
      const px0 = -ny, py0 = nx, wing = Math.max(2, cpx * 0.15);
      ctx.beginPath();
      ctx.moveTo(tipX, tipY);
      ctx.lineTo(baseX + px0 * wing, baseY + py0 * wing);
      ctx.lineTo(baseX - px0 * wing, baseY - py0 * wing);
      ctx.closePath();
      ctx.fillStyle = 'rgba(255,255,255,.92)'; ctx.fill();
      ctx.lineWidth = Math.max(0.8, cpx * 0.045); ctx.strokeStyle = 'rgba(0,0,0,.5)'; ctx.stroke();
    }
    ctx.restore();
    labelQueue.push({ a: a, gx: gx, gy: gy, r: r, col: col });
  }

  // Labels are drawn in a second pass so no token covers another token's name
  // and coordinates. Each label is always visible and nudged to avoid overlap.
  for (const item of labelQueue) {
    const a = item.a, gx = item.gx, gy = item.gy, r = item.r, col = item.col;
    ctx.save();
    const label = String(a.name == null ? '' : a.name) + ' (' + Math.round(a.x) + ',' + Math.round(a.y) + ')';
    ctx.font = '700 ' + Math.max(10.5, Math.round(cpx * 0.36)) + 'px ' + UI_FONT;
    const tw = ctx.measureText(label).width, lh = Math.max(15, cpx * 0.52), lw = tw + lh * 0.7;
    const lx = clamp(gx - lw / 2, ox + 2, Math.max(ox + 2, ox + bw - lw - 2));
    const gap = Math.max(2, cpx * 0.14);
    const step = lh + Math.max(2, lh * 0.2);
    const aboveY = gy - r - lh - gap, belowY = gy + r + gap;
    const fits = (y) => y >= oy + 1 && y + lh <= oy + bh - 1;
    const hits = (y) => placedLabels.some((q) => lx < q.x + q.w + 3 && lx + lw + 3 > q.x && y < q.y + q.h + 2 && y + lh + 2 > q.y);
    const candidates = [aboveY, belowY];
    for (let k = 1; k <= 5; k++) { candidates.push(aboveY - k * step, belowY + k * step); }
    let ly = null;
    for (const cy of candidates) { if (fits(cy) && !hits(cy)) { ly = cy; break; } }
    if (ly === null) { for (const cy of candidates) { if (fits(cy)) { ly = cy; break; } } }
    if (ly === null) ly = clamp(aboveY, oy + 1, Math.max(oy + 1, oy + bh - lh - 1));
    placedLabels.push({ x: lx, y: ly, w: lw, h: lh });
    // A thin leader line keeps displaced labels attached to their token.
    if (ly + lh < gy - r - 1 || ly > gy + r + 1) {
      ctx.strokeStyle = 'rgba(255,255,255,.4)'; ctx.lineWidth = 1;
      ctx.beginPath();
      if (ly + lh < gy) { ctx.moveTo(clamp(gx, lx + 8, lx + lw - 8), ly + lh); ctx.lineTo(gx, gy - r); }
      else { ctx.moveTo(clamp(gx, lx + 8, lx + lw - 8), ly); ctx.lineTo(gx, gy + r); }
      ctx.stroke();
    }
    roundRectPath(ctx, lx, ly, lw, lh, lh / 2);
    ctx.fillStyle = 'rgba(8,12,20,.9)'; ctx.fill();
    ctx.strokeStyle = rgbCss(mixRgb(col, { r: 255, g: 255, b: 255 }, 0.3), 0.92);
    ctx.lineWidth = Math.max(1, Math.min(1.8, lh * 0.1)); ctx.stroke();
    ctx.fillStyle = '#f2f6fb'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(label, lx + lw / 2, ly + lh / 2 + 0.5);
    ctx.restore();
  }

  // 8. Recent speech bubbles.
  drawSpeechBubbles(ctx, ox, oy, cpx, w, h);
  ctx.restore();

  ctx.strokeStyle = 'rgba(255,255,255,.10)'; ctx.lineWidth = 1;
  ctx.strokeRect(ox + 0.5, oy + 0.5, Math.max(0, bw - 1), Math.max(0, bh - 1));
}
]====]
