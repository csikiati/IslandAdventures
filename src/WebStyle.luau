--!nonstrict
-- Clawfield :: stylesheet for the live web map (inlined by Web.page).

return [====[
:root{
  --bg:#070b12; --panel-line:rgba(255,255,255,.09);
  --text:#eef3f8; --muted:#91a0b3; --accent:#7bd88f; --accent2:#ffd166; --bad:#ff6b6b;
  --radius:16px;
  --font:system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans","DejaVu Sans",Arial,sans-serif;
  --mono:ui-monospace,"SFMono-Regular","Cascadia Mono",Consolas,"DejaVu Sans Mono",monospace;
}
*{box-sizing:border-box}
html,body{height:100%}
body{
  margin:0;min-height:100vh;font-family:var(--font);color:var(--text);
  background:radial-gradient(1200px 620px at 12% -10%,rgba(58,125,90,.28),transparent 60%),
    radial-gradient(900px 520px at 100% 0%,rgba(63,96,170,.2),transparent 55%),var(--bg);
  -webkit-font-smoothing:antialiased;
}
button,input,select{font:inherit;color:inherit}
button{cursor:pointer}
[hidden]{display:none!important}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.topbar{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;padding:14px 22px 10px;max-width:1760px;margin:0 auto}
.brand{display:flex;align-items:center;gap:12px;min-width:0}
.brand-mark{width:44px;height:44px;border-radius:14px;display:grid;place-items:center;font-size:26px;background:linear-gradient(145deg,#1d3a2a,#132033);border:1px solid rgba(255,255,255,.1);box-shadow:0 8px 24px rgba(0,0,0,.35);flex:none}
h1{font-size:22px;line-height:1.1;margin:0;letter-spacing:.2px;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.sub{margin:4px 0 0;color:var(--muted);font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:64vw}
.live-pill{display:inline-flex;align-items:center;gap:6px;font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;padding:3px 9px 3px 8px;border-radius:999px;background:rgba(123,216,143,.12);color:#9be7aa;border:1px solid rgba(123,216,143,.25)}
.live-pill .dot{width:8px;height:8px;border-radius:50%;background:currentColor;animation:pulse 1.8s infinite}
.live-pill[data-mode="paused"]{background:rgba(255,209,102,.12);color:#ffd97a;border-color:rgba(255,209,102,.28)}
.live-pill[data-mode="paused"] .dot{animation:none}
.live-pill[data-mode="offline"],.live-pill[data-mode="auth"]{background:rgba(255,107,107,.12);color:#ff9c9c;border-color:rgba(255,107,107,.28)}
.live-pill[data-mode="offline"] .dot,.live-pill[data-mode="auth"] .dot{animation:none}
.live-pill[data-mode="connecting"]{background:rgba(145,160,179,.12);color:#c3cedb;border-color:rgba(145,160,179,.25)}
.live-pill[data-mode="connecting"] .dot{animation:none}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(123,216,143,.55)}70%{box-shadow:0 0 0 7px rgba(123,216,143,0)}100%{box-shadow:0 0 0 0 rgba(123,216,143,0)}}
.chips{display:flex;gap:7px;flex-wrap:wrap;justify-content:flex-end}
.chip{font-size:12px;line-height:1;padding:7px 10px;border-radius:999px;background:rgba(17,26,40,.82);border:1px solid var(--panel-line);color:#dbe5ef;white-space:nowrap;font-variant-numeric:tabular-nums;text-align:center;box-sizing:border-box;overflow:hidden;text-overflow:ellipsis}
/* every chip keeps its place: fixed widths, so changing numbers and words do not shift the others */
.chips .chip{flex:none}
#chipTick{width:10.8em}#chipTime{width:16.6em}#chipWeather{width:11.6em}#chipTemp{width:8.4em}#chipWind{width:12em}#chipLight{width:12.4em}
.layout{display:grid;grid-template-columns:minmax(0,1fr) 376px;gap:16px;padding:4px 22px 22px;max-width:1760px;margin:0 auto;align-items:start;height:calc(100vh - 82px);min-height:560px}
.board-col{min-width:0;height:100%}
.map-card{height:100%;display:flex;flex-direction:column;background:linear-gradient(180deg,#101927,#0b111b);border:1px solid var(--panel-line);border-radius:var(--radius);overflow:hidden;box-shadow:0 20px 50px rgba(0,0,0,.35)}
.map-toolbar{display:flex;align-items:center;gap:10px;padding:9px 12px;border-bottom:1px solid var(--panel-line);background:rgba(255,255,255,.02);flex-wrap:wrap;flex:none}
.seg{display:inline-flex;background:#0a111b;border:1px solid var(--panel-line);border-radius:10px;padding:2px;gap:2px}
.segbtn{border:0;background:transparent;color:var(--muted);padding:6px 10px;border-radius:8px;font-size:12px;font-weight:600}
.segbtn.active{background:#1d2d43;color:#fff;box-shadow:inset 0 0 0 1px rgba(255,255,255,.08)}
.toolbar-spacer{flex:1}
.zoom-group{display:flex;align-items:center;gap:4px}
.tbtn{border:1px solid var(--panel-line);background:#101b2a;color:#dce7f4;min-width:32px;height:30px;border-radius:9px;font-weight:700;font-size:14px;padding:0 8px}
.tbtn:hover{background:#17263a}
.tbtn.wide{font-size:12px;font-weight:600;padding:0 11px}
.zoom-label{font-family:var(--mono);font-size:11.5px;color:var(--muted);min-width:42px;text-align:center}
.map-wrap{position:relative;flex:1;min-height:0;overflow:hidden;background:#070a10;touch-action:none;cursor:grab;outline:none;user-select:none}
.map-wrap.dragging{cursor:grabbing}
.map-wrap:focus-visible{box-shadow:inset 0 0 0 2px rgba(123,216,143,.6)}
#mapCanvas,#fxCanvas{position:absolute;inset:0;width:100%;height:100%;display:block}
#fxCanvas{pointer-events:none;z-index:2}
.hint{position:absolute;left:12px;bottom:11px;z-index:4;font-size:11px;color:#c8d3df;background:rgba(7,11,18,.72);border:1px solid var(--panel-line);padding:5px 9px;border-radius:8px;pointer-events:none}
.tooltip{position:absolute;z-index:6;max-width:260px;padding:9px 11px;border-radius:10px;background:rgba(9,14,23,.96);border:1px solid rgba(255,255,255,.14);box-shadow:0 12px 30px rgba(0,0,0,.45);font-size:12px;line-height:1.45;pointer-events:none}
.tooltip .tip-head{display:flex;gap:8px;align-items:center;justify-content:space-between;margin-bottom:3px}
.tip-coord{font-family:var(--mono);font-size:11px;color:var(--accent2)}
.tip-terrain{color:var(--muted)}
.tip-line{display:flex;gap:6px;align-items:flex-start;margin-top:2px}
.tip-tags{color:var(--muted);font-size:11px}
.tip-agent{display:flex;align-items:center;gap:6px;margin-top:3px}
.tip-dot{width:9px;height:9px;border-radius:50%;flex:none;border:1px solid rgba(255,255,255,.7)}
.board-loading{position:absolute;inset:0;z-index:7;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;background:rgba(7,10,16,.78);color:#cfdae6;font-size:13px}
.spinner{width:28px;height:28px;border-radius:50%;border:3px solid rgba(255,255,255,.15);border-top-color:var(--accent);animation:spin 1s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.auth{position:absolute;inset:0;z-index:8;display:grid;place-items:center;padding:18px;background:radial-gradient(ellipse at center,rgba(13,22,35,.86),rgba(5,8,13,.95))}
.auth-card{width:min(400px,100%);background:linear-gradient(180deg,#131f30,#0e1725);border:1px solid rgba(255,255,255,.12);border-radius:18px;padding:22px;box-shadow:0 24px 60px rgba(0,0,0,.5);text-align:center}
.auth-mark{font-size:30px;margin-bottom:4px}
.auth-card h2{margin:0 0 6px;font-size:19px}
.auth-card p{margin:0 0 14px;color:var(--muted);font-size:12.5px;line-height:1.55}
.auth-card input{width:100%;padding:10px 12px;border-radius:10px;border:1px solid rgba(255,255,255,.15);background:#08101a;outline:none;font-family:var(--mono);font-size:13px;margin-bottom:10px}
.auth-card input:focus{border-color:rgba(123,216,143,.65);box-shadow:0 0 0 3px rgba(123,216,143,.15)}
.auth-card .auth-err{min-height:16px;margin:10px 0 0;color:#ff9c9c;font-size:12px}
.primary{border:1px solid rgba(123,216,143,.4);background:linear-gradient(180deg,#2f8f55,#247344);color:#fff;font-weight:700}
.auth-card .primary{width:100%;padding:10px 12px;border-radius:10px;font-size:13.5px}
.primary:hover{filter:brightness(1.08)}
.btn{border:1px solid var(--panel-line);background:#142235;color:#e3ecf6;border-radius:10px;padding:8px 10px;font-size:12.5px;font-weight:600;transition:background .12s ease,transform .05s ease}
.btn:hover:not(:disabled){background:#1b2e46}
.btn:active:not(:disabled){transform:translateY(1px)}
.btn:disabled,select:disabled,input:disabled{opacity:.45;cursor:not-allowed}
.btn.primary{background:linear-gradient(180deg,#2f8f55,#247344)}
.btn.primary.paused{background:linear-gradient(180deg,#c48a1c,#96670e);border-color:rgba(255,209,102,.4)}
.btn.ghost{background:transparent;color:var(--muted)}
.toast{position:absolute;left:50%;bottom:18px;z-index:9;transform:translate(-50%,16px);opacity:0;pointer-events:none;background:#16273b;border:1px solid rgba(255,255,255,.16);color:#eef5fc;padding:9px 14px;border-radius:10px;font-size:12.5px;box-shadow:0 12px 30px rgba(0,0,0,.45);transition:opacity .18s ease,transform .18s ease;max-width:80%;text-align:center}
.toast.show{opacity:1;transform:translate(-50%,0)}
.toast.bad{background:#3b1a1e;border-color:rgba(255,107,107,.45)}
.map-foot{display:flex;align-items:center;gap:10px;padding:8px 13px;border-top:1px solid var(--panel-line);background:rgba(255,255,255,.02);font-size:12px;color:var(--muted);min-height:36px;flex:none}
.selection{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.side-col{height:100%;overflow-y:auto;display:flex;flex-direction:column;gap:12px;padding-right:3px;scrollbar-width:thin;scrollbar-color:#2a3d57 transparent}
.panel{background:linear-gradient(180deg,rgba(19,30,46,.92),rgba(13,21,33,.92));border:1px solid var(--panel-line);border-radius:14px;padding:12px 13px 13px;flex:none}
.panel-head{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:10px}
.panel-head h2{font-size:13px;letter-spacing:.07em;text-transform:uppercase;color:#c9d6e5;margin:0;font-weight:700}
.muted{color:var(--muted);font-size:11.5px;font-weight:500;letter-spacing:0}
.linkbtn{border:0;background:none;color:var(--accent);font-size:11.5px;padding:0}
.controls{display:grid;grid-template-columns:1.25fr 1fr .85fr .85fr;gap:7px;margin-bottom:10px}
.field-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.field{display:flex;flex-direction:column;gap:4px;font-size:11px;color:var(--muted);min-width:0}
.field select{width:100%;background:#0b1420;border:1px solid var(--panel-line);border-radius:9px;padding:7px 8px;font-size:12.5px;color:#e7eff8;outline:none}
.field select:focus{border-color:rgba(123,216,143,.55)}
.field .btn{width:100%;text-align:center}
.agents{display:flex;flex-direction:column;gap:8px}
.agent-card{display:flex;gap:10px;width:100%;text-align:left;border:1px solid var(--panel-line);background:rgba(9,15,24,.55);border-radius:12px;padding:9px 10px;color:inherit;transition:border-color .12s ease,background .12s ease;align-items:flex-start}
.agent-card:hover{border-color:rgba(255,255,255,.25);background:rgba(18,30,46,.8)}
.agent-card.selected{border-color:rgba(255,209,102,.75);box-shadow:0 0 0 1px rgba(255,209,102,.3)}
.agent-card.dead{opacity:.62}
.agent-avatar{flex:none;width:36px;height:36px;border-radius:50%;display:grid;place-items:center;font-size:22px;line-height:1;border:2px solid rgba(255,255,255,.85);box-shadow:0 4px 10px rgba(0,0,0,.35);background:var(--accent,#ff8a65)}
.agent-body{display:flex;flex-direction:column;gap:4px;min-width:0;flex:1}
.agent-title{display:flex;align-items:center;justify-content:space-between;gap:6px}
.agent-title strong{font-size:13.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tag{font-size:10.5px;padding:2px 7px;border-radius:999px;background:rgba(255,255,255,.08);color:#cfdbe8;white-space:nowrap;font-weight:600}
.tag.good{background:rgba(123,216,143,.14);color:#9be7aa}
.tag.warn{background:rgba(255,209,102,.14);color:#ffd97a}
.tag.bad{background:rgba(255,107,107,.15);color:#ff9c9c}
.agent-sub{font-size:11.5px;color:var(--muted);font-family:var(--mono);white-space:pre;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums}
.agent-sub .fx{display:inline-block}
.agent-sub .w-face{width:5ch}.agent-sub .w-acts{width:11ch}
.agent-pos{color:#ffd97a;font-weight:700}
.statrow{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:5px;margin-top:1px}
.stat{display:flex;flex-direction:column;gap:2px;font-size:10.5px;color:#cfdbe8;min-width:0}
.stat b{font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.stat i{display:block;height:4px;border-radius:99px;background:rgba(255,255,255,.1);overflow:hidden}
.stat u{display:block;height:100%;border-radius:99px;text-decoration:none}
.hands{font-size:11.5px;color:#c5d2e0;display:flex;flex-wrap:wrap;gap:3px 8px}
.hands.empty{color:var(--muted);font-style:italic}
.empty{margin:0;color:var(--muted);font-size:12px;line-height:1.5}
.ev-filters{display:flex;gap:6px;margin-bottom:8px;align-items:center}
.ev-filters select{flex:1;min-width:0;background:#0b1420;border:1px solid var(--panel-line);border-radius:9px;padding:5px 6px;font-size:12px;color:#e7eff8;outline:none}
.ev-pause{flex:none;background:#0b1420;border:1px solid var(--panel-line);border-radius:9px;padding:4px 8px;font-size:12px;cursor:pointer}
.ev-pause.on{background:#3a2a12;border-color:#ff9a3a}
.events{display:flex;flex-direction:column;gap:3px;max-height:232px;overflow-y:auto;padding-right:2px;scrollbar-width:thin}
.ev{display:flex;align-items:flex-start;gap:7px;width:100%;text-align:left;background:none;border:0;border-radius:8px;padding:5px 6px;color:#d9e3ee;font-size:12px;line-height:1.4}
.ev:hover{background:rgba(255,255,255,.06)}
.ev-tick{font-family:var(--mono);font-size:10.5px;color:var(--muted);min-width:40px;padding-top:1px;flex:none}
.ev-icon{flex:none;width:18px;text-align:center}
.ev-text{min-width:0;word-break:break-word}
.ev.k-speak .ev-text{color:#f3e3b3}
.ev.k-weather .ev-text{color:#b6d7f5}
.ev.k-build .ev-text,.ev.k-growth .ev-text{color:#b5e6bb}
.ev.k-death .ev-text,.ev.k-damage .ev-text,.ev.k-break .ev-text{color:#ffadad}
.legend{display:grid;grid-template-columns:1fr 1fr;gap:3px 8px}
.legend-row{display:flex;align-items:center;gap:6px;padding:3px 4px;border-radius:8px;min-width:0}
.legend-row:hover{background:rgba(255,255,255,.05)}
.swatch{flex:none;width:18px;height:18px;padding:0;border:1px solid rgba(255,255,255,.3);border-radius:6px;background:none;cursor:pointer;overflow:hidden;-webkit-appearance:none;appearance:none}
.swatch::-webkit-color-swatch-wrapper{padding:0}
.swatch::-webkit-color-swatch{border:none}
.swatch::-moz-color-swatch{border:none}
.legend-icon{flex:none;width:20px;text-align:center;font-size:15px;line-height:1}
.legend-icon.glyph{font-family:var(--mono);font-weight:800;font-size:14px}
.legend-name{font-size:11.5px;color:#d5e0ec;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex:1;min-width:0}
.legend-count{font-family:var(--mono);font-size:10px;color:var(--muted);min-width:20px;text-align:right;flex:none}
.inspector-title{display:flex;align-items:center;gap:8px;margin-bottom:7px;font-size:14px;font-weight:700}
.inspector-title .coord{font-family:var(--mono);color:var(--accent2);font-size:12px}
.insp-row{display:flex;gap:8px;align-items:flex-start;padding:5px 0;border-top:1px solid rgba(255,255,255,.06);font-size:12.5px}
.insp-row:first-of-type{border-top:0;padding-top:0}
.insp-icon{flex:none;width:22px;text-align:center;font-size:16px;line-height:1.25}
.insp-icon.glyph{font-family:var(--mono);font-weight:800}
.insp-body{min-width:0;flex:1}
.insp-body strong{font-weight:650}
.insp-meta{display:block;color:var(--muted);font-size:11.5px;margin-top:1px}
.chip-list{display:flex;flex-wrap:wrap;gap:4px;margin-top:2px}
.item-chip{display:inline-flex;align-items:center;gap:4px;padding:2px 7px;border-radius:999px;background:rgba(255,255,255,.07);font-size:11.5px}
.locate-chip{border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.05);color:#e7eff8;border-radius:999px;padding:3px 8px;font-size:11.5px;display:inline-flex;align-items:center;gap:5px;margin:2px 4px 2px 0}
.locate-chip:hover{background:rgba(255,255,255,.12)}
@media (max-width:1100px){
  .layout{grid-template-columns:1fr;height:auto;min-height:0}
  .board-col{height:auto}
  .map-card{height:auto}
  .map-wrap{height:min(78vh,760px);flex:none}
  .side-col{height:auto;overflow:visible;padding-right:0}
  .sub{max-width:90vw}
}
@media (max-width:640px){
  .topbar{padding:12px 12px 8px}
  .layout{padding:2px 12px 16px;gap:12px}
  .chips{justify-content:flex-start}
  .map-wrap{height:64vh}
  .hint{display:none}
  .controls{grid-template-columns:1fr 1fr}
  .legend{grid-template-columns:1fr 1fr}
}
@media (prefers-reduced-motion:reduce){.live-pill .dot,.spinner{animation:none}}
]====]
