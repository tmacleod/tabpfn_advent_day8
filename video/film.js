// Every frame is a pure function of time: render(t). Numbers come from build/data.json, times from build/timeline.json.
const cv = document.getElementById("c"), g = cv.getContext("2d"), W = 1920, H = 1080;
const PAPER = "#fff6f3", FINE = "#f8d9d1", BOLD = "#eeb3a6", INK = "#1d1a1f", SOFT = "#6a5d60", YOU = "#6b3fa0", OFF = "#257de0", ON = "#c94f10", SCREEN = "#1d1a1f", GLOW = "#8ff0c0";
let D, T, IMG = {}, CLIP = {};
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, k) => a + (b - a) * k;
const ease = x => { x = clamp(x); return x * x * (3 - 2 * x) }, pop = x => { x = clamp(x); return 1 + 2.2 * Math.pow(x - 1, 3) + 1.2 * Math.pow(x - 1, 2) };
const L = i => T.lines[i], after = (t, i, d = 0) => t - L(i).start - d, S = n => T.scenes[n];
const rnd = i => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x) };

function font(px, w = 600) { g.font = `${w} ${px}px Fredoka` }
function text(s, x, y, px, { c = INK, w = 600, a = "left", b = "alphabetic" } = {}) { font(px, w); g.fillStyle = c; g.textAlign = a; g.textBaseline = b; g.fillText(s, x, y) }
function wrap(s, max) { const out = []; let l = ""; for (const w of s.split(" ")) { const n = l ? l + " " + w : w; if (g.measureText(n).width > max && l) { out.push(l); l = w } else l = n } out.push(l); return out }
function box(x, y, w, h, r, fill, stroke, lw = 5) { g.beginPath(); g.roundRect(x, y, w, h, r); if (fill) { g.fillStyle = fill; g.fill() } if (stroke) { g.strokeStyle = stroke; g.lineWidth = lw; g.stroke() } }
function paper(shift = 0, x0 = 0, y0 = 0, w = W, h = H) {
  g.save(); g.beginPath(); g.rect(x0, y0, w, h); g.clip(); g.fillStyle = PAPER; g.fillRect(x0, y0, w, h);
  for (const [d, c, l] of [[24, FINE, 1], [120, BOLD, 1.6]]) { g.strokeStyle = c; g.lineWidth = l; g.beginPath(); for (let x = x0 - ((shift % d) + d) % d; x < x0 + w; x += d) { g.moveTo(x, y0); g.lineTo(x, y0 + h) } for (let y = y0; y < y0 + h; y += d) { g.moveTo(x0, y); g.lineTo(x0 + w, y) } g.stroke() }
  g.restore()
}
function wash(a) { g.fillStyle = `rgba(255,246,243,${a})`; g.fillRect(0, 0, W, H) }

// ---- characters
const talking = (who, t) => T.lines.find(l => l.who === who && t >= l.start && t < l.start + l.dur);
function openness(who, t) { const l = talking(who, t); if (!l) return 0; const k = (t - l.start) * T.fps, i = Math.floor(k); return Math.max(l.mouth[i] || 0, .6 * (l.mouth[i - 1] || 0)) }
const blinking = (t, seed) => { const p = 3.4, k = Math.floor(t / p), at = k * p + 0.6 + 2 * rnd(k + seed); return t > at && t < at + .13 };
// Beep's face, drawn into a screen rectangle: two soft eyes, and his heart trace for a mouth
function face(x, y, w, h, t, mood = "calm") {
  const o = openness("beep", t), u = w / 100; g.save(); g.beginPath(); g.roundRect(x, y, w, h, 4 * u); g.clip(); g.fillStyle = SCREEN; g.fillRect(x, y, w, h);
  g.strokeStyle = "rgba(143,240,192,.09)"; g.lineWidth = .4 * u; g.beginPath(); for (let i = 10; i < 100; i += 10) { g.moveTo(x + i * u, y); g.lineTo(x + i * u, y + h) } for (let j = 10 * u; j < h; j += 10 * u) { g.moveTo(x, y + j); g.lineTo(x + w, y + j) } g.stroke();
  g.shadowColor = GLOW; g.shadowBlur = 3 * u; g.strokeStyle = g.fillStyle = GLOW; g.lineWidth = 2.1 * u; g.lineCap = g.lineJoin = "round";
  const ey = y + h * .34, shut = blinking(t, 7) && mood !== "flat", look = mood === "side" ? -5 * u : 0;
  for (const s of [-1, 1]) { const ex = x + w / 2 + s * 17 * u + look; g.beginPath(); if (shut) { g.moveTo(ex - 5 * u, ey); g.lineTo(ex + 5 * u, ey); g.stroke() } else { g.ellipse(ex, ey, 3.6 * u, 5.2 * u, 0, 0, 7); g.fill(); g.save(); g.shadowBlur = 0; g.fillStyle = SCREEN; g.fillRect(ex - 6 * u, ey - 6 * u, 12 * u, 3.4 * u + (mood === "flat" ? 1.6 * u : 0)); g.restore(); g.beginPath(); g.moveTo(ex - 5.4 * u, ey - 2.6 * u); g.lineTo(ex + 5.4 * u, ey - 2.6 * u); g.stroke() } }
  const my = y + h * .72; g.beginPath();
  for (let i = 0; i <= 90; i++) { const q = i / 90, X = x + w * (.14 + .72 * q), env = Math.sin(Math.PI * q); let v = 0; if (mood !== "flat" || o > .05) { const s = (i * .9 + t * 46) % 30; v = o * h * .19 * env * Math.sin(i * .62 + t * 31) * (.55 + .45 * Math.sin(i * .23 - t * 17)); if (o < .05) { v = s < 2 ? s * 2 * u : s < 5 ? (4 - (s - 2) * 5.2) * u : s < 7 ? (-11.6 + (s - 5) * 5.8) * u : 0; v *= env } } g[i ? "lineTo" : "moveTo"](X, my + v) }
  g.stroke(); g.restore()
}
function beep(cx, top, w, t, mood) { // whole character, w = image width on screen
  const k = w / 1536, bob = 3 * Math.sin(t * 1.7); g.drawImage(IMG.b1, cx - w / 2, top + bob, w, w); face(cx - w / 2 + 458 * k, top + bob + 133 * k, 619 * k, 367 * k, t, mood)
}
function marz(cx, bottom, w, t, pose = "m") { // waist-up; mouth and eyes are swapped in from matching drawings
  const o = openness("marzipan", t), k = w / 1536, h = w, x = cx - w / 2, y = bottom - h + 5 * Math.sin(t * 2.1) - 10 * o; g.drawImage(IMG[pose], x, y, w, h);
  const patch = (im, r) => g.drawImage(IMG[im], r[0], r[1], r[2], r[3], x + r[0] * k, y + r[1] * k, r[2] * k, r[3] * k);
  if (pose === "m") { if (o > .62) patch("wideMouth", MOUTH); else if (o > .22) patch("midMouth", MOUTH); if (blinking(t, 3)) patch("blinkEyes", EYES) }
}
const MOUTH = [600, 545, 320, 170], EYES = [570, 380, 370, 110];
function cover(im, z = 1, fx = .5, fy = .5) { const iw = im.videoWidth || im.width, ih = im.videoHeight || im.height, k = Math.max(W / iw, H / ih) * z, w = iw * k, h = ih * k; const x = -(w - W) * fx, y = -(h - H) * fy; g.drawImage(im, x, y, w, h); return [x, y, k] }
function still(name, t, z0, z1, k, fx, fy, rect, mood) { const [x, y, s] = cover(IMG[name], lerp(z0, z1, ease(k)), fx, fy); if (rect) face(x + rect[0] * s, y + rect[1] * s, rect[2] * s, rect[3] * s, t, mood) }
const SW = [1290, 343, 310, 194], PA = [1612, 540, 254, 139];

function caption(t) {
  const l = T.lines.find(l => t >= l.start - .05 && t < l.start + l.dur + .12); if (!l || l.scene === "title") return;
  const name = l.who === "beep" ? "Beep" : "Marzipan", col = l.who === "beep" ? "#12805a" : YOU; font(38, 500); let rows = wrap(l.text, 1240); if (rows.length > 1) for (let m = 1200; m > 500 && wrap(l.text, m).length === rows.length; m -= 40) rows = wrap(l.text, m); const w = Math.max(...rows.map(r => g.measureText(r).width)) + 80, h = rows.length * 48 + 34, x = (W - w) / 2, y = H - 36 - h;
  box(x, y, w, h, 18, "rgba(255,255,255,.96)", INK, 4); rows.forEach((r, i) => text(r, W / 2, y + 52 + i * 48, 38, { a: "center", w: 500 })); font(28, 600); const nw = g.measureText(name).width + 36; box(x + 24, y - 24, nw, 42, 12, col); text(name, x + 42, y + 7, 28, { c: "#fff" })
}

// ---- pieces
function dots(x, y, n, k, col, { cols = 50, s = 17, gap = 6, tags = 0, base = "#ead0c9" } = {}) { // 1,000 early beats; the caught ones fill in. A tagged beat turns into a little paper tag
  for (let i = 0; i < 1000; i++) { const X = x + (i % cols) * (s + gap), Y = y + Math.floor(i / cols) * (s + gap); g.fillStyle = i < n * k ? col : base; g.beginPath(); if (tags > rnd(i)) { if (i >= n * k) g.fillStyle = "#cdbde3"; g.moveTo(X - 1, Y + 1); g.lineTo(X + s * .68, Y + 1); g.lineTo(X + s + 2, Y + s / 2); g.lineTo(X + s * .68, Y + s - 1); g.lineTo(X - 1, Y + s - 1); g.closePath(); g.fill(); g.fillStyle = PAPER; g.beginPath(); g.arc(X + s * .72, Y + s / 2, 2.4, 0, 7) } else g.arc(X + s / 2, Y + s / 2, s / 2, 0, 7); g.fill() }
}
function counter(n, x, y, col, k) { text(String(Math.round(n * k)), x, y, 210, { c: col }); font(210); const w = g.measureText(String(Math.round(n * k))).width; text("of 1,000", x + w + 26, y - 72, 46, { c: SOFT, w: 500 }); text("early beats caught", x + w + 26, y - 18, 46, { c: SOFT, w: 500 }) }
function meter(a, x, y, k) { g.globalAlpha = clamp(k); text(`${a.seconds} seconds`, x, y, 46, { w: 500 }); text(`${a.tokens}k tokens`, x, y + 54, 46, { w: 500 }); g.globalAlpha = 1 }
function chip(s, x, y, col, k = 1) { font(38); const w = g.measureText(s).width + 48; g.save(); g.translate(x, y); const z = pop(k); g.scale(z, z); box(0, -44, w, 62, 14, col); text(s, 24, 0, 38, { c: "#fff" }); g.restore(); return w + 18 }
function trace(c, x, y, w, h, t0, t1, upto = 1e9, col = INK, lw = 4) { const s = [...c.trace].map(Math.abs).sort((a, b) => a - b)[Math.floor(c.trace.length * .995)] || 1; g.strokeStyle = col; g.lineWidth = lw; g.lineJoin = "round"; g.beginPath(); let on = 0; for (let i = Math.floor(t0 * 100); i < Math.min(c.trace.length, t1 * 100, upto * 100); i++) { const X = x + (i / 100 - t0) / (t1 - t0) * w, Y = y - clamp(c.trace[i] / s, -1.25, 1.25) * h; on ? g.lineTo(X, Y) : g.moveTo(X, Y); on = 1 } g.stroke() }
const early = c => c.beats.filter(b => b.kind === 1);
function board(t, scene, title, col, a, i, tags, chips) { // one arm: dots, counter, cost
  paper(t * 20); wash(.45); const k = ease(after(t, i, .2) / 1.1); let x = 620; chips.forEach(([s, c, at]) => { if (t > at) x += chip(s, x, 120, c, (t - at) / .35) });
  dots(620, 165, a.caught, after(t, i, .3) > 0 ? k : 0, col, { tags }); if (after(t, i, .3) > 0) { counter(a.caught, 620, 850, col, k); meter(a, 1450, 778, after(t, i, 1.1) / .3) } }

const SCENES = {
  open(t) {
    const c = D.clips[0], a = 5.4, sp = 9.8, now = a + t - .4, hi = clamp((t - L(0).start - 1.9) / .4), m = [...c.trace].map(Math.abs).sort((p, q) => p - q)[Math.floor(c.trace.length * .995)]; paper(0);
    if (hi > 0) for (const b of early(c)) if (b.t > a && b.t < now) { const X = (b.t - a) / sp * W; g.fillStyle = `rgba(201,79,16,${.2 * hi})`; g.fillRect(X - 34, 130, 68, 640); g.globalAlpha = hi; text("early", X, 114, 27, { c: ON, a: "center" }); g.globalAlpha = 1 }
    trace(c, 0, 520, W, 260, a, a + sp, now); if (now > a && now < a + sp) { const i = Math.floor(now * 100) - 1; g.fillStyle = ON; g.beginPath(); g.arc((i / 100 - a) / sp * W, 520 - clamp(c.trace[i] / m, -1.25, 1.25) * 260, 11, 0, 7); g.fill() }
    if (t < 4.2) { g.globalAlpha = clamp(1 - (t - 3.4) / .8) * clamp(t / .5); text("The Skipped Beat", 90, 950, 88); text("Advent of TabPFN-4, Door 08", 92, 1010, 40, { c: SOFT, w: 500 }); g.globalAlpha = 1 }
  },
  switch(t) { if (t < L(2).start - .1) { if (CLIP.intro && 0) return; paper(t * 20); wash(.35); marz(960, 1130, 1060, t) } else still("s_switch", t, 1.02, 1.12, after(t, 2) / 7, .35, .35, SW) },
  hearts(t) {
    paper(0); wash(.55); const s = S("hearts"), q = ease((t - s - 2.2) / 1.2), wolf = ease(after(t, 4) / .6), cols = 11, w = 150, h = 72; let a = 0, b = 0; g.globalAlpha = 1 - wolf;
    D.minis.map((m, i) => ({ m, i })).forEach(({ m, i }) => { const test = m.fold === 0, X0 = 96 + (i % cols) * (w + 8), Y0 = 60 + Math.floor(i / cols) * (h + 2); let X1, Y1; if (test) { X1 = 1330 + (b % 3) * (w + 8); Y1 = 140 + Math.floor(b / 3) * 71; b++ } else { X1 = 70 + (a % 7) * (w + 8); Y1 = 140 + Math.floor(a / 7) * 54; a++ } const X = lerp(X0, X1, q), Y = lerp(Y0, Y1, q), hh = lerp(h, test ? 66 : 50, q), show = clamp((t - s) * 90 - i, 0, 1); if (!show) return; g.strokeStyle = q > .5 ? (test ? ON : SOFT) : INK; g.lineWidth = 2.2; g.beginPath(); const p = clamp((t - s) * 1.1 - i / 160); m.trace.slice(0, Math.max(2, m.trace.length * p)).forEach((v, j) => g[j ? "lineTo" : "moveTo"](X + j / 160 * w, Y + hh / 2 - v * hh * .46)); g.stroke() });
    if (q > .6) { g.globalAlpha = (q - .6) / .4 * (1 - wolf); text("learn from these", 70, 104, 48, { c: SOFT }); text("then meet these strangers", 1300, 104, 48, { c: ON }); g.strokeStyle = INK; g.lineWidth = 4; g.setLineDash([14, 12]); g.beginPath(); g.moveTo(1245, 60); g.lineTo(1245, 870); g.stroke(); g.setLineDash([]) } g.globalAlpha = 1;
    if (wolf > 0) { g.globalAlpha = wolf; const cr = ease(after(t, 4, 1.9) / .9); text("1,000 normal beats", 330, 130, 52); for (let i = 0; i < 1000; i++) { const bad = [37, 151, 248, 333, 420, 512, 618, 731, 846, 955].indexOf(i), X = 330 + (i % 40) * 22, Y = 170 + Math.floor(i / 40) * 25, lit = bad >= 0 && cr * 10 > bad; g.fillStyle = lit ? ON : "#dcc9c4"; g.beginPath(); g.arc(X + 8, Y + 8, lit ? 14 : 8, 0, 7); g.fill() } if (cr > 0) text("10 false alarms allowed", 1220, 260, 46, { c: ON }); beep(1500, 330, 700, t); g.globalAlpha = 1 }
  },
  plain(t) { board(t, "plain", "", OFF, D.plain, 6, 0, [["Plain model", OFF, S("plain") + .2]]); if (t < L(6).start - .1) marz(300, 1130, 720, t); else beep(290, 210, 760, t) },
  both(t) {
    const thr = L(7).start + L(7).dur - .75, spin = L(8).start - .15, chips = [["Name tags", YOU, L(7).start + .3], ["Thinking", ON, thr]];
    if (t > thr && t < spin) { const k = (t - thr) / (spin - thr); still("s_switch", t, 1.12, 1.35, k, .5, .3, SW); clock(960, 520, 300, k, 60, 1); return }
    board(t, "both", "", ON, D.both, 8, clamp(after(t, 7, .3) / 2.4), chips); if (t < spin) { marz(300, 1130, 720, t); [17, 17, 17, 52, 52].forEach((p, i) => bigTag(740 + i * 235, 690, `person ${p}`, after(t, 7, .5 + i * .22), i, p === 17 ? YOU : "#12805a")) } else beep(290, 210, 760, t)
  },
  party(t) { const s = S("party"), k = (t - s) / 5; still("s_party", t, 1.0, 1.1, k, .5, .5, PA); confetti(t - s, 1); const q = after(t, 9); if (q < 1.9) { g.save(); g.translate(1430, 210); g.rotate(-.06); const z = pop(q / .35); g.scale(z, z); box(-190, -120, 380, 190, 26, ON, INK, 7); text("+103", 0, 36, 150, { c: "#fff", a: "center" }); g.restore() } },
  freeze(t) { const s = S("freeze"), k = clamp((t - s - .25) / 1.5); g.filter = "grayscale(1) contrast(.92)"; const z = lerp(1.1, 2.6, ease(k)), [x, y, m] = cover(IMG.s_party, z, lerp(.5, .985, ease(k)), lerp(.5, .60, ease(k))); g.filter = "none"; g.fillStyle = "rgba(29,26,31,.28)"; g.fillRect(0, 0, W, H); face(x + PA[0] * m, y + PA[1] * m, PA[2] * m, PA[3] * m, t, "flat"); confetti(s - S("party"), .55, true) },
  truth(t) {
    const show = L(12).start - .2; if (t < show) { paper(0); wash(.4); marz(960, 1130, 1060, t, "oh"); return }
    board(t, "truth", "", OFF, D.tag, 12, 1, [["Name tags", YOU, 0], ["Thinking off", OFF, L(12).start + 1.4]].map((c, i) => i ? c : [c[0], c[1], show])); beep(290, 210, 760, t)
  },
  title(t) { paper(0); wash(.2); const a = ease(after(t, 13) / .3), b = ease(after(t, 13, 1.75) / .3); g.globalAlpha = a; text("It wasn't the thinking.", W / 2, 470, 140, { a: "center", c: ON }); if (b > 0) { const w = 900; g.strokeStyle = INK; g.lineWidth = 12; g.beginPath(); g.moveTo(600 + 0, 432); g.lineTo(600 + w * 0, 432); g.stroke() } g.globalAlpha = b; text("It was the name tag.", W / 2, 670, 140, { a: "center", c: OFF }); g.globalAlpha = 1 },
  tests(t) {
    paper(0); wash(.5); const X = v => 1010 + v * 17, y0 = 300, k = i => ease(after(t, 15, .2 + i * .45) / .5), bar = ease(after(t, 14, 1.8) / .5); text("Extra beats caught by Thinking, per 1,000", 150, 130, 54); text("same table, same name tags or none, only the switch changes", 150, 185, 38, { c: SOFT, w: 500 });
    g.strokeStyle = INK; g.lineWidth = 4; g.beginPath(); g.moveTo(X(0), 240); g.lineTo(X(0), 800); g.stroke(); text("0", X(0), 846, 40, { a: "center" });
    if (bar > 0) { g.strokeStyle = "#12805a"; g.lineWidth = 8; g.setLineDash([20, 14]); g.beginPath(); g.moveTo(X(20), 800); g.lineTo(X(20), 800 - 560 * bar); g.stroke(); g.setLineDash([]); text("+20: worth paying for", X(20) + 22, 272, 42, { c: "#12805a" }) }
    ["Rhythm table, with tags", "Rhythm table, no tags", "Beats only, with tags"].forEach((n, i) => { const y = y0 + 40 + i * 165, q = k(i), r = D.tests[i]; if (q <= 0) return; g.globalAlpha = q; text(n, 150, y + 56, 42, { w: 500 }); g.fillStyle = ON; const x = X(r.gain * q); g.fillRect(x, y + 14, X(0) - x, 58); g.strokeStyle = INK; g.lineWidth = 5; g.beginPath(); g.moveTo(X(r.lo), y + 96); g.lineTo(X(r.hi), y + 96); g.moveTo(X(r.lo), y + 84); g.lineTo(X(r.lo), y + 108); g.moveTo(X(r.hi), y + 84); g.lineTo(X(r.hi), y + 108); g.stroke(); text(String(r.gain).replace("-", "\u2212"), X(0) + 22, y + 62, 60); g.globalAlpha = 1 }); if (k(2) >= 1) text("black line: 95% interval", 150, 846, 32, { c: SOFT, w: 500 })
  },
  five(t) {
    paper(0); wash(.45); const q = L(17).start; if (t < q) { marz(520, 1130, 960, t); clock(1390, 470, 300, 0, 300, 0); return }
    const k = clamp((t - q) / 1.5), k2 = ease(after(t, 17, 1.6) / .6), k3 = ease(after(t, 17, 4.0) / 1.4); clock(420, 460, 280, k, 300, 0);
    if (k2 > 0) { g.globalAlpha = k2; [["Off", D.five.off, OFF], ["5 minutes", D.five.on, ON]].forEach(([n, v, c], i) => { const y = 220 + i * 130; text(n, 850, y + 62, 46, { w: 500 }); g.fillStyle = c; g.beginPath(); g.roundRect(1080, y, v * k2, 88, [0, 10, 10, 0]); g.fill(); text(String(v), 1080 + v + 20, y + 66, 64) }); text("early beats caught per 1,000, one of four groups of people", 850, 520, 34, { c: SOFT, w: 500 }); g.globalAlpha = 1 }
    if (k3 > 0) { text("The bill", 850, 640, 46, { w: 500 }); const n = Math.round(D.five.bill); for (let i = 0; i < n; i++) if (k3 * n > i) { box(1080 + i * 78, 590 + (i % 2) * 6, 66, 84, 8, "#fff", INK, 4); text("$", 1113 + i * 78, 650 + (i % 2) * 6, 46, { a: "center", c: ON }) } if (k3 > .95) text("9 times", 1080, 770, 72, { c: ON }) }
  },
  clips(t) {
    paper(0); wash(.4); const two = after(t, 18, 3.0) > 0, c = D.clips[two ? 1 : 0], t0 = two ? L(18).start + 3 : S("clips"), k = clamp((t - t0) / 1.5), x = 330, w = 1490; text(two ? "Thinking's worst clip" : "Thinking's best clip", x, 110, 64); g.save(); g.beginPath(); g.rect(x, 140, w, 300); g.clip(); trace(c, x, 300, w, 125, 0, 20, k * 20, INK, 3); g.restore();
    const e = early(c), rows = [["Experts", INK, b => 1], ["Name tag", OFF, b => b.off], ["+ Thinking", ON, b => b.on]]; rows.forEach(([n, col, f], i) => { const y = 480 + i * 118; text(n, x - 30, y + 54, 42, { a: "right", c: col }); g.strokeStyle = BOLD; g.lineWidth = 3; g.beginPath(); g.moveTo(x, y + 76); g.lineTo(x + w, y + 76); g.stroke(); let n1 = 0; for (const b of e) if (f(b)) { n1++; if (b.t < k * 20) { g.fillStyle = col; g.beginPath(); g.roundRect(x + b.t / 20 * w - 12, y + 14, 24, 52, 6); g.fill() } } if (k >= 1) text(i ? `${n1} of ${e.length}` : `${e.length} early`, x + w, y - 4, 38, { a: "right" }) })
  },
  rule(t) {
    paper(0); wash(.35); marzRule(t); const card = ease((t - S("rule")) / .5); g.save(); g.translate(lerp(900, 0, card), 0); box(1060, 90, 800, 730, 26, "#fff", INK, 6); text("Marzipan's rule", 1110, 180, 60, { c: YOU });
    const rows = [[after(t, 19, 1.2), "1", "Rows from the same person or", "machine? Add the name tag."], [after(t, 19, 5.0), "", "Leave the switch off.", ""], [after(t, 20, .1), "2", "Test the switch against that,", "not against the plain model."], [after(t, 20, 2.2), "3", "Flip it only if it wins", "by enough."]]; let y = 270; for (const [q, n, a, b] of rows) { if (q > 0) { g.globalAlpha = ease(q / .3); if (n) { g.fillStyle = YOU; g.beginPath(); g.arc(1138, y - 14, 30, 0, 7); g.fill(); text(n, 1138, y + 1, 42, { c: "#fff", a: "center" }) } text(a, 1190, y, 42, { w: 500 }); if (b) text(b, 1190, y + 52, 42, { w: 500 }); g.globalAlpha = 1 } y += b ? 158 : 100 } g.restore(); text("group_col=\"person_id\"", 1110, 790, 34, { c: SOFT, w: 500 })
  },
  end(t) {
    const last = L(22).start + L(22).dur + .1; paper(t * 40); wash(.4); const e = ease((t - last) / .5);
    if (e < 1) { marz(330, 1130, 800, t); beep(1610, 190, 800, t, t > L(22).start ? "side" : "calm") }
    g.globalAlpha = 1; box(590, 130, 760, 520, 26, "#fff", INK, 6); text("Try it on your table", 640, 220, 56, { c: YOU }); text("name_tag_test.py", 640, 290, 48, { w: 500 }); text("Play the hearts", 640, 410, 56, { c: YOU }); text("tmacleod.github.io/", 640, 474, 42, { w: 500 }); text("tabpfn_advent_day8", 640, 526, 42, { w: 500 }); text("Code: github.com/tmacleod/tabpfn_advent_day8", 640, 606, 29, { c: SOFT, w: 500 });
    if (e > 0) { wash(e * .97); g.globalAlpha = e; text("The Skipped Beat", W / 2, 330, 120, { a: "center" }); text("tmacleod.github.io/tabpfn_advent_day8", W / 2, 430, 54, { a: "center", c: OFF, w: 500 }); trace(D.clips[0], 0, 640, W, 120, 0, 8.7, (t - last) * 3.2); text("Finished recordings, not live monitoring. Not medical advice.", W / 2, 900, 36, { a: "center", c: SOFT, w: 500 }); text("Hearts: MIT-BIH Arrhythmia and Supraventricular databases, PhysioNet, ODC-By 1.0", W / 2, 952, 36, { a: "center", c: SOFT, w: 500 }); g.globalAlpha = 1 }
  }
};
function marzRule(t) { const o = openness("marzipan", t), k = 1080 / 1088, x = -70, y = 4 * Math.sin(t * 2) + 14; g.drawImage(IMG.rule, x, y, 1920 * k, H); if (o > .22) { const m = IMG[o > .62 ? "wideMouth" : "midMouth"], [a, b, w, h] = MOUTH, s = .985; g.drawImage(m, a, b, w, h, x + 402 * k - w * s / 2, y + 436 * k - h * s / 2, w * s, h * s) } }
function bigTag(x, y, s, q, i, col) { if (q <= 0) return; const d = Math.exp(-2.2 * q), k = ease(q / .28); g.save(); g.translate(x, lerp(-160, y, k)); g.rotate(.22 * d * Math.sin(q * 9 + i)); g.strokeStyle = INK; g.lineWidth = 4; g.beginPath(); g.moveTo(0, -48); g.quadraticCurveTo(10, 6, 0, 34); g.stroke(); g.beginPath(); g.moveTo(-60, 14); g.lineTo(60, 14); g.lineTo(98, 48); g.lineTo(98, 152); g.lineTo(-98, 152); g.lineTo(-98, 48); g.closePath(); g.fillStyle = "#fffdf6"; g.fill(); g.lineWidth = 5; g.stroke(); g.beginPath(); g.arc(0, 38, 9, 0, 7); g.fillStyle = PAPER; g.fill(); g.lineWidth = 4; g.stroke(); text(s, 0, 114, 38, { a: "center", c: col }); g.restore() }
function clock(cx, cy, r, k, secs, dark) { g.save(); if (dark) { g.fillStyle = "rgba(29,26,31,.35)"; g.fillRect(0, 0, W, H) } g.fillStyle = "#fff"; g.strokeStyle = INK; g.lineWidth = 12; g.beginPath(); g.arc(cx, cy, r, 0, 7); g.fill(); const turns = k * secs / 60; g.fillStyle = "rgba(201,79,16,.28)"; g.beginPath(); g.moveTo(cx, cy); g.arc(cx, cy, r - 6, -Math.PI / 2, -Math.PI / 2 + Math.min(turns, 1) * 2 * Math.PI); g.fill(); g.beginPath(); g.arc(cx, cy, r, 0, 7); g.stroke(); for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; g.lineWidth = i % 3 ? 5 : 10; g.beginPath(); g.moveTo(cx + Math.cos(a) * r * .84, cy + Math.sin(a) * r * .84); g.lineTo(cx + Math.cos(a) * r * .92, cy + Math.sin(a) * r * .92); g.stroke() } const a = turns * 2 * Math.PI - Math.PI / 2; g.strokeStyle = ON; g.lineCap = "round"; g.lineWidth = 14; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(a) * r * .74, cy + Math.sin(a) * r * .74); g.stroke(); g.fillStyle = INK; g.beginPath(); g.arc(cx, cy, 16, 0, 7); g.fill(); text(`${Math.round(k * secs)} s`, cx, cy + r * .52, 64, { a: "center" }); g.restore() }
function confetti(q, a, still) { const cols = [ON, OFF, "#f2a600", "#00b894", YOU, "#fff"]; g.globalAlpha = a; for (let i = 0; i < 130; i++) { const v = 260 + 240 * rnd(i + 9), y = ((rnd(i) * 1300 + q * v) % 1300) - 110, x = rnd(i + 50) * W + 40 * Math.sin(q * 3 + i), r = q * (2 + 5 * rnd(i + 2)) + i; g.save(); g.translate(x, y); g.rotate(r); g.scale(1, Math.cos(q * 6 + i) * .8 + .2); g.fillStyle = still ? "#8d8587" : cols[i % 6]; g.fillRect(-9, -15, 18, 30); g.restore() } g.globalAlpha = 1 }

function render(t) { g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.filter = "none"; g.lineCap = "butt"; const n = Object.keys(T.scenes).filter(s => T.scenes[s] <= t + 1e-6).pop(); SCENES[n](t); g.globalAlpha = 1; caption(t) }

// remove the flat background around a character by flooding in from the edges
function cutout(im) { const c = new OffscreenCanvas(im.width, im.height), x = c.getContext("2d"); x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, c.width, c.height), p = d.data, w = c.width, h = c.height, seen = new Uint8Array(w * h), st = [], r0 = p[0], g0 = p[1], b0 = p[2]; const ok = i => Math.abs(p[i * 4] - r0) + Math.abs(p[i * 4 + 1] - g0) + Math.abs(p[i * 4 + 2] - b0) < 26; for (let i = 0; i < w; i++) st.push(i); for (let j = 0; j < h; j++) st.push(j * w, j * w + w - 1); while (st.length) { const i = st.pop(); if (seen[i] || !ok(i)) continue; seen[i] = 1; const X = i % w; if (X) st.push(i - 1); if (X < w - 1) st.push(i + 1); if (i >= w) st.push(i - w); if (i < w * (h - 1)) st.push(i + w) } for (let i = 0; i < w * h; i++) if (seen[i]) p[i * 4 + 3] = 0; x.putImageData(d, 0, 0); return c }
// soft-edged patch, so a swapped mouth has no visible border
function patchOf(im, r) { const c = new OffscreenCanvas(im.width, im.height), x = c.getContext("2d"); x.filter = "blur(14px)"; x.fillStyle = "#000"; x.beginPath(); x.ellipse(r[0] + r[2] / 2, r[1] + r[3] / 2, r[2] / 2 - 26, r[3] / 2 - 24, 0, 0, 7); x.fill(); x.filter = "none"; x.globalCompositeOperation = "source-in"; x.drawImage(im, 0, 0); return c }
const load = u => new Promise((ok, no) => { const i = new Image; i.onload = () => ok(i); i.onerror = no; i.src = u });
window.ready = (async () => {
  [D, T] = await Promise.all(["build/data.json", "build/timeline.json"].map(u => fetch(u).then(r => r.json()))); await Promise.all([400, 500, 600].map(w => document.fonts.load(`${w} 40px Fredoka`)));
  const a = "build/art/", [m, bl, wi, oh, b1, sw, pa, ru] = await Promise.all(["m1", "m_blink", "m_wide", "m_oh", "b1", "s_switch", "s_party", "m_rule"].map(n => load(a + n + ".png")));
  IMG = { m: cutout(m), oh: cutout(oh), b1: cutout(b1), rule: cutout(ru), s_switch: sw, s_party: pa, midMouth: patchOf(bl, MOUTH), wideMouth: patchOf(wi, MOUTH), blinkEyes: patchOf(bl, EYES) }; return T.end
})();
