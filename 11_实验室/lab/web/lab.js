/* Page of the experiment lab. Every number shown is computed by lab_server.py / lab_core.py (Python, mlcommon.py of folder 10)
   or read from the files of folder 10; this file only draws and sends settings. */
"use strict";
(async function () {
  /* ---------------------------------------------------------------- server */
  const api = async (p, opt) => {
    const r = await fetch(p.replace(/^\//, ""), opt);
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.error || ("HTTP " + r.status));
    return j;
  };
  const post = (p, body) => api(p, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  const I = await api("/api/init");
  const G = I.grid, N = G.r.length, R = G.R, C = G.C, T = I.targets, L = I.locs, NT = T.length;
  const idx = new Int32Array(R * C).fill(-1);
  for (let i = 0; i < N; i++) idx[G.r[i] * C + G.c[i]] = i;
  const locOfCell = new Int32Array(N).fill(-1);
  L.rows.forEach((r, k) => { locOfCell[r] = k; });

  /* ---------------------------------------------------------------- helpers */
  const $ = s => document.querySelector(s);
  function h(tag, a, ...kids) {
    const e = tag === "svg" || a && a.svg ? document.createElementNS("http://www.w3.org/2000/svg", tag) : document.createElement(tag);
    if (a) for (const k in a) {
      const v = a[k];
      if (v == null || v === false || k === "svg") continue;
      if (k === "class") e.setAttribute("class", v);
      else if (k === "html") e.innerHTML = v;
      else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
      else if (k === "style") e.style.cssText = v;
      else e.setAttribute(k, v === true ? "" : v);
    }
    for (const c of kids.flat(3)) if (c != null && c !== false) e.append(c.nodeType ? c : document.createTextNode(String(c)));
    return e;
  }
  const S = (tag, a, ...k) => h(tag, Object.assign({ svg: true }, a || {}), ...k);
  const fin = v => v != null && isFinite(v);
  const f2 = v => (!fin(v) ? "—" : (v < 0 ? "−" : "") + Math.abs(v).toFixed(2));
  const f3 = v => (!fin(v) ? "—" : (v < 0 ? "−" : "") + Math.abs(v).toFixed(3));
  const sig = (v, d) => (!fin(v) ? "—" : Math.abs(v) >= 10 ** (d || 3) ? Math.round(v).toLocaleString("en-US") : String(Number(v.toPrecision(d || 3))));
  const int = v => Math.round(v).toLocaleString("en-US");
  const pct = v => (fin(v) ? Math.round(v * 100) + "%" : "—");
  const isConc = t => ["As", "Pb", "CN", "BaP", "TPH"].includes(t);
  const showVal = (t, v) => (!fin(v) ? "—" : isConc(t) ? sig(10 ** v, 3) + " mg/kg" : f2(v));
  const TN = Object.assign({}, I.tn, { lev_ge_medium: "污染等级≥中（达公园筛选值）", lev_high: "污染等级=高（达商业筛选值）" }), MN = I.mn, MC = I.mc;
  const ZN = z => I.zn[I.zones[z]] || I.zones[z];
  const dec64 = (s, Type) => { const b = atob(s), u = new Uint8Array(b.length); for (let q = 0; q < b.length; q++) u[q] = b.charCodeAt(q); return new Type(u.buffer); };
  const METHODS = ["zone", "rule_ca", "rf", "nca"];
  const PURPS = ["#ece9f2", "#b3a2cf", "#5b3f8c"];
  const OUT7 = ["As", "Pb", "CN", "BaP", "TPH", "asb_detected", "level"];
  const NEED = "实测超标位置：砷、铅或苯并(a)芘的实测浓度达到或超过 C4SL 公园用地筛选值的取样位置（即污染等级≥中）";

  /* colours: blue ramp = value of the indicator; grey ramp = value of an input layer; purple = clean cover; one colour per method */
  const SEQ = ["#eaf3fe", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"];
  const GREYS = ["#f3f3f3", "#3d3d3d"];
  const DIVS = ["#1757ac", "#6aabf1", "#efefef", "#f6a27a", "#b8481a"];
  const LEVELS = ["#f0b4cf", "#d1437e", "#7a1040"];
  const CATS = ["#8dd3c7", "#bebada", "#fb8072", "#80b1d3", "#fdb462", "#b3de69", "#fccde5", "#bc80bd", "#d9d9d9"];
  const EMPTY = [218, 218, 218], STRUCT = [154, 154, 154], SITE = [244, 244, 244], COVER = [91, 63, 140], NONE = [236, 233, 242], INFILL = [0, 184, 148];
  const hex = s => [1, 3, 5].map(q => parseInt(s.slice(q, q + 2), 16));
  const ramp = st => { const c = st.map(hex); return t => { t = Math.max(0, Math.min(1, fin(t) ? t : 0)); const x = t * (c.length - 1), i = Math.min(Math.floor(x), c.length - 2), f = x - i; return [0, 1, 2].map(q => Math.round(c[i][q] + (c[i + 1][q] - c[i][q]) * f)); }; };
  const seq = ramp(SEQ), grey = ramp(GREYS), div = ramp(DIVS), purp = ramp(PURPS);
  const DOM = {};
  T.forEach((t, j) => { const v = L.Y.map(y => y[j]); DOM[t] = isConc(t) ? [Math.min(...v), Math.max(...v)] : [0, 1]; });
  const colourOf = (t, v) => (!fin(v) ? EMPTY : seq((v - DOM[t][0]) / (DOM[t][1] - DOM[t][0])));
  const TIP = $("#tip");
  const tip = (e, html) => { TIP.innerHTML = html; TIP.style.display = "block"; TIP.style.left = Math.min(e.clientX + 14, innerWidth - TIP.offsetWidth - 8) + "px"; TIP.style.top = (e.clientY + 12) + "px"; };
  const untip = () => { TIP.style.display = "none"; };
  const PHASE = p => (p === "P1" ? "2020 年勘察" : "2022 年补充勘察");
  const cellLabel = i => `元胞 ${G.cell_id[i]}　${ZN(G.zone[i])}${G.soil[i] ? "" : "　构筑物"}${G.sampled[i] ? "<br>取样位置 " + L.holes[locOfCell[i]] : ""}`;
  const layerLabel = l => (I.layers.find(x => x.layer === l) || { label: l }).label;

  /* ---------------------------------------------------------------- site map on a canvas */
  const EDGES = (() => {
    const s = [], at = (r, c) => (r < 0 || c < 0 || r >= R || c >= C ? -1 : idx[r * C + c]);
    for (let i = 0; i < N; i++) {
      const r = G.r[i], c = G.c[i], y = R - 1 - r, z = G.zone[i];
      const e = at(r, c + 1), w = at(r, c - 1), n = at(r + 1, c), so = at(r - 1, c);
      if (e < 0 || G.zone[e] !== z) s.push([c + 1, y, c + 1, y + 1]);
      if (w < 0) s.push([c, y, c, y + 1]);
      if (n < 0 || G.zone[n] !== z) s.push([c, y, c + 1, y]);
      if (so < 0) s.push([c, y + 1, c + 1, y + 1]);
    }
    return s;
  })();
  class SiteMap {
    constructor(host, o) {
      this.host = host; this.o = o || {}; this.px = this.o.px || 4; this.last = null;
      this.dpr = Math.max(1, devicePixelRatio || 1);
      this.cv = h("canvas");
      this.off = document.createElement("canvas"); this.off.width = C; this.off.height = R;
      this.img = this.off.getContext("2d").createImageData(C, R);
      host.append(this.cv);
      this.size(this.px);
      this.cv.addEventListener("mousemove", e => { const i = this.at(e); if (i >= 0 && this.o.hover) tip(e, this.o.hover(i)); else untip(); });
      this.cv.addEventListener("mouseleave", untip);
      this.cv.addEventListener("click", e => { const i = this.at(e); if (i >= 0 && this.o.click) this.o.click(i); });
    }
    size(px) {
      this.px = px;
      this.cv.width = Math.round(C * px * this.dpr); this.cv.height = Math.round(R * px * this.dpr);
      this.cv.style.width = C * px + "px"; this.cv.style.height = R * px + "px";
    }
    fit(maxW) {
      const H = this.host.clientHeight;
      if (!H) return;
      this.size(Math.max(1.5, Math.min(7, H / R, (maxW || 1e9) / C)));
      if (this.last) this.draw(...this.last);
    }
    at(e) {
      const b = this.cv.getBoundingClientRect(), c = Math.floor((e.clientX - b.left) / b.width * C), r = R - 1 - Math.floor((e.clientY - b.top) / b.height * R);
      return c < 0 || c >= C || r < 0 || r >= R ? -1 : idx[r * C + c];
    }
    draw(col, opt) {
      this.last = [col, opt];
      opt = opt || {};
      const d = this.img.data; d.fill(255);
      for (let i = 0; i < N; i++) {
        const v = G.soil[i] ? col(i) : STRUCT, p = ((R - 1 - G.r[i]) * C + G.c[i]) * 4;
        d[p] = v[0]; d[p + 1] = v[1]; d[p + 2] = v[2]; d[p + 3] = 255;
      }
      this.off.getContext("2d").putImageData(this.img, 0, 0);
      const g = this.cv.getContext("2d"), sx = this.cv.width / C, sy = this.cv.height / R, dp = this.dpr;
      g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, this.cv.width, this.cv.height); g.imageSmoothingEnabled = false;
      g.drawImage(this.off, 0, 0, this.cv.width, this.cv.height);
      g.strokeStyle = "#8a8a8a"; g.lineWidth = Math.max(1, dp * 0.8); g.beginPath();
      for (const [a, b, c2, d2] of EDGES) { g.moveTo(a * sx, b * sy); g.lineTo(c2 * sx, d2 * sy); }
      g.stroke();
      for (const dt of opt.dots || []) {
        g.beginPath(); g.arc((G.c[dt.i] + 0.5) * sx, (R - 1 - G.r[dt.i] + 0.5) * sy, Math.max(1.6 * dp, (dt.r || 0.45) * sx), 0, 2 * Math.PI);
        if (dt.fill) { g.fillStyle = dt.fill; g.fill(); }
        g.lineWidth = (dt.lw || 1) * dp; g.strokeStyle = dt.stroke || "#1f2328"; g.stroke();
      }
      if (opt.sel >= 0) { g.lineWidth = 2 * dp; g.strokeStyle = "#1f2328"; g.strokeRect((G.c[opt.sel] - 1) * sx, (R - 1 - G.r[opt.sel] - 1) * sy, 3 * sx, 3 * sy); }
      const y0 = this.cv.height - 6 * dp, x1 = this.cv.width - 6 * dp;
      g.fillStyle = "#1f2328"; g.fillRect(x1 - 20 * sx, y0, 20 * sx, 2 * dp);
      g.font = `${11 * dp}px sans-serif`; g.textAlign = "center"; g.fillText("100 m", x1 - 10 * sx, y0 - 4 * dp);
    }
    png() { return this.cv.toDataURL("image/png"); }
  }
  const allDots = () => L.rows.map(r => ({ i: r, r: 0.42, lw: 0.9 }));
  const dotsOf = locs => (locs || L.rows.map((_, q) => q)).map(q => ({ i: L.rows[q], r: 0.42, lw: 0.9 }));
  function rampLegend(t) {
    const [a, b] = DOM[t];
    const ticks = isConc(t) ? [0, 1 / 3, 2 / 3, 1].map(f => sig(10 ** (a + f * (b - a)), 2)) : ["0", "0.5", "1"];
    return h("div", null, h("div", null, isConc(t) ? `${TN[t]}（mg/kg，对数刻度）` : `${TN[t]}的概率`),
      h("div", { class: "ramp", style: `background:linear-gradient(to right,${SEQ.join(",")})` }), h("div", { class: "ramp-lab" }, ticks.map(x => h("span", null, x))));
  }
  const sw = (rgb, label) => h("span", null, h("span", { class: "sw", style: `background:${typeof rgb === "string" ? rgb : `rgb(${rgb.join(",")})`}` }), label);
  const dotKey = label => h("span", null, h("span", { class: "dot" }), label);

  /* ---------------------------------------------------------------- small SVG charts */
  function hbars(items, o) {
    o = o || {};
    const W = o.width || 360, rowH = o.rowH || 32, lw = o.labelW || 130, H = items.length * rowH + 30;
    const vals = items.flatMap(x => [x.v, x.ref]).filter(fin);
    let lo = Math.min(0, ...vals), hi = Math.max(0, ...vals);
    if (o.domain) { lo = o.domain[0]; hi = o.domain[1]; }
    else { const st = hi - lo > 1.2 ? 0.5 : hi - lo > 0.12 ? 0.1 : 0.01; lo = Math.floor(lo / st + 1e-9) * st; hi = Math.ceil(hi / st - 1e-9) * st; if (hi - lo < 3 * st) hi = lo + 3 * st; }
    const X = v => lw + (v - lo) / (hi - lo) * (W - lw - 50);
    const b0 = o.base != null ? o.base : 0, fmt = o.fmt || f2;
    const svg = S("svg", { width: W / 18 + "rem", height: H / 18 + "rem", viewBox: `0 0 ${W} ${H}` });
    items.forEach((x, q) => {
      const y = q * rowH + 6;
      svg.append(S("text", { x: lw - 10, y: y + rowH / 2 + 1, "text-anchor": "end", "dominant-baseline": "middle", "font-size": 15, fill: "#1f2328" }, x.label));
      if (fin(x.v)) {
        svg.append(S("rect", { x: Math.min(X(b0), X(x.v)), y: y + 6, width: Math.max(1.5, Math.abs(X(x.v) - X(b0))), height: rowH - 13, fill: x.color || "#57606a", rx: 2 }));
        svg.append(S("text", { x: X(Math.max(b0, x.v)) + 6, y: y + rowH / 2 + 1, "dominant-baseline": "middle", "font-size": 14.5, fill: "#1f2328", "font-weight": 600 }, fmt(x.v)));
      }
      if (fin(x.ref)) svg.append(S("line", { x1: X(x.ref), x2: X(x.ref), y1: y + 2, y2: y + rowH - 3, stroke: "#1f2328", "stroke-width": 2 }));
    });
    svg.append(S("line", { x1: X(b0), x2: X(b0), y1: 2, y2: H - 24, stroke: "#1f2328", "stroke-width": 1 }));
    const atLo = Math.abs(lo - b0) < 1e-9;
    if (o.zeroLabel !== false) svg.append(S("text", { x: X(b0), y: H - 8, "text-anchor": atLo ? "start" : "middle", "font-size": 12.5, fill: "#57606a" }, o.zeroLabel || "0（基准）"));
    if (!atLo) svg.append(S("text", { x: X(lo), y: H - 8, "text-anchor": "start", "font-size": 12.5, fill: "#8c959f" }, fmt(lo)));
    svg.append(S("text", { x: X(hi), y: H - 8, "text-anchor": "end", "font-size": 12.5, fill: "#8c959f" }, fmt(hi)));
    return svg;
  }
  function lineChart(series, o) {
    o = o || {};
    const W = o.width || 560, H = o.height || 340, x0 = 66, x1 = W - 20, y0 = 14, y1 = H - 50;
    const xl = o.x, yl = o.y;
    const X = v => x0 + (v - xl[0]) / (xl[1] - xl[0]) * (x1 - x0), Y = v => y1 - (v - yl[0]) / (yl[1] - yl[0]) * (y1 - y0);
    const svg = S("svg", { width: W / 18 + "rem", height: H / 18 + "rem", viewBox: `0 0 ${W} ${H}` });
    for (const t of o.xt || []) { svg.append(S("line", { x1: X(t), x2: X(t), y1: y0, y2: y1, stroke: "#eef0f2" })); svg.append(S("text", { x: X(t), y: y1 + 17, "text-anchor": "middle", "font-size": 13.5, fill: "#57606a" }, o.xf ? o.xf(t) : t)); }
    for (const t of o.yt || []) { svg.append(S("line", { x1: x0, x2: x1, y1: Y(t), y2: Y(t), stroke: "#eef0f2" })); svg.append(S("text", { x: x0 - 8, y: Y(t) + 4, "text-anchor": "end", "font-size": 13.5, fill: "#57606a" }, o.yf ? o.yf(t) : t)); }
    for (const hl of o.hlines || []) { svg.append(S("line", { x1: x0, x2: x1, y1: Y(hl.y), y2: Y(hl.y), stroke: "#1f2328", "stroke-dasharray": "4 3" })); svg.append(S("text", { x: x0 + 6, y: Y(hl.y) - 6, "font-size": 13.5, fill: "#1f2328" }, hl.label)); }
    for (const s of series) {
      if (s.pts.length > 1) svg.append(S("polyline", { points: s.pts.map(p => `${X(p[0])},${Y(p[1])}`).join(" "), fill: "none", stroke: s.color, "stroke-width": 2.2 }));
      for (const b of s.bars || []) {
        svg.append(S("line", { x1: X(b[0]), x2: X(b[0]), y1: Y(b[2]), y2: Y(b[1]), stroke: s.color, "stroke-width": 1.6, opacity: 0.55 }));
        svg.append(S("line", { x1: X(b[0]) - 4, x2: X(b[0]) + 4, y1: Y(b[1]), y2: Y(b[1]), stroke: s.color, "stroke-width": 1.4, opacity: 0.55 }));
        svg.append(S("line", { x1: X(b[0]) - 4, x2: X(b[0]) + 4, y1: Y(b[2]), y2: Y(b[2]), stroke: s.color, "stroke-width": 1.4, opacity: 0.55 }));
      }
      for (const p of s.dots ? s.pts : []) svg.append(S("circle", { cx: X(p[0]), cy: Y(p[1]), r: 4, fill: s.color }));
      for (const m of s.marks || []) svg.append(S("circle", { cx: X(m[0]), cy: Y(m[1]), r: 6.5, fill: "#fff", stroke: s.color, "stroke-width": 2.4 }));
    }
    if (o.xlabel) svg.append(S("text", { x: (x0 + x1) / 2, y: H - 8, "text-anchor": "middle", "font-size": 14.5, fill: "#1f2328" }, o.xlabel));
    if (o.ylabel) svg.append(S("text", { x: 14, y: (y0 + y1) / 2, "text-anchor": "middle", "font-size": 14.5, fill: "#1f2328", transform: `rotate(-90 14 ${(y0 + y1) / 2})` }, o.ylabel));
    return svg;
  }
  const methodLegend = ms => h("div", { class: "legend row" }, ms.map(m => sw(MC[m], MN[m])));
  const seg = (opts, cur, set, cls) => h("div", { class: "seg" + (cls ? " " + cls : "") }, opts.map(([v, l]) => h("button", { class: cur === v ? "on" : null, onclick: () => set(v) }, l)));
  const field = (label, ctl, hint) => h("div", { class: "field" }, h("span", null, label, hint ? h("span", { class: "hint" }, hint) : null), ctl);
  const selectOf = (opts, cur, set) => { const s = h("select", { onchange: e => set(e.target.value) }, opts.map(([v, l]) => h("option", { value: v }, l))); s.value = cur; return s; };
  const pager = (prev, next) => h("div", { class: "pager" }, prev ? h("button", { class: "ghost", title: prev[1], onclick: () => go(prev[0]) }, prev[0] === "home" ? "← 元胞自动机实验" : "← 上一步") : h("span"),
    next ? h("button", { class: "primary", onclick: () => go(next[0]) }, next[1] + " →") : h("span"));

  // side panel: two columns (left, right) on wide windows, one column otherwise (lab.css .side.two); tail spans both
  const fillSide = (side, left, right, tail) => side.replaceChildren(h("div", { class: "col" }, left.filter(Boolean)), h("div", { class: "col" }, right.filter(Boolean)), ...tail);

  /* ---------------------------------------------------------------- Python source */
  let CODE = null;
  const codeFn = async name => { if (!CODE) CODE = (await api("/api/code")).functions; return CODE.find(f => f.name === name); };
  const KW = /\b(def|for|in|if|else|elif|return|while|not|and|or|True|False|None|import|from|class|with|as|lambda|break|continue|is|global|nonlocal|try|except|raise)\b/g;
  const escH = s => s.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  function pyLine(s) {
    let q = null, cut = -1;
    for (let p = 0; p < s.length; p++) { const ch = s[p]; if (q) { if (ch === "\\") p++; else if (ch === q) q = null; } else if (ch === '"' || ch === "'") q = ch; else if (ch === "#") { cut = p; break; } }
    const a = cut >= 0 ? s.slice(0, cut) : s, b = cut >= 0 ? s.slice(cut) : "";
    return escH(a).replace(KW, '<span class="kw">$1</span>') + (b ? `<span class="cm">${escH(b)}</span>` : "");
  }
  function renderCode(host, fn, needles) {
    host.innerHTML = "";
    let first = null;
    fn.lines.forEach((ln, q) => {
      const on = (needles || []).some(n => ln.includes(n));
      const el = h("span", { class: "ln" + (on ? " hl" : ""), html: `<b>${fn.start + q}</b>${pyLine(ln)}` });
      if (on && !first) first = el;
      host.append(el);
    });
    return first;
  }

  /* ---------------------------------------------------------------- drawer (cell computation, code) */
  const drawer = { open(title, ...body) { $("#d-title").replaceChildren(title); $("#d-body").replaceChildren(...body.filter(x => x != null)); $("#drawer").classList.add("on"); }, close() { $("#drawer").classList.remove("on"); } };
  $("#d-close").onclick = () => { drawer.close(); if (st.sel >= 0) { st.sel = -1; redraw(); } };
  async function showCode(fnName, needles, note) {
    const fn = await codeFn(fnName);
    const box = h("div", { class: "code" });
    drawer.open(h("span", null, fn.name, h("div", { class: "small" }, `${fn.file}　第 ${fn.start}–${fn.start + fn.lines.length - 1} 行`)), note ? h("p", { class: "small" }, note) : null, box);
    const first = renderCode(box, fn, needles);
    if (first) $("#d-body").scrollTop = Math.max(0, first.offsetTop - 160);
  }

  /* ---------------------------------------------------------------- export to one file */
  function exportFile(title, sections) {
    const css = "body{font-family:'Microsoft YaHei','PingFang SC',Arial,sans-serif;font-size:19px;line-height:1.6;color:#1f2328;max-width:1080px;margin:32px auto;padding:0 24px}" +
      "h1{font-size:28px;margin:0 0 6px}h2{font-size:23px;margin:40px 0 10px;padding-top:16px;border-top:1px solid #e3e6ea}table{border-collapse:collapse;font-size:16px;margin:8px 0}" +
      "th,td{border-bottom:1px solid #e3e6ea;padding:6px 12px;text-align:right}th{background:#fafafa}td:first-child,th:first-child{text-align:left}" +
      ".note{color:#57606a;font-size:16px}img{max-width:100%}.figs{display:flex;gap:24px;flex-wrap:wrap;align-items:flex-start}";
    const stamp = new Date().toLocaleString("zh-CN", { hour12: false });
    const body = sections.map(([hd, x]) => `<h2>${hd}</h2>${x}`).join("");
    const html = `<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>${title}</title><style>${css}</style></head><body><h1>${title}</h1>` +
      `<p class="note">导出于 ${stamp}。计算由 lab_core.py 调用文件夹 10 的 mlcommon.py 完成；两个文件的 SHA-256 前 16 位：${Object.entries(I.code).map(([k, v]) => k + " " + v).join("，")}。</p>` +
      `${body}</body></html>`;
    const a = h("a", { href: URL.createObjectURL(new Blob([html], { type: "text/html" })), download: title.replace(/[\\/:*?"<>|\s]+/g, "_") + ".html" });
    document.body.append(a); a.click(); a.remove();
  }
  function describe(k, v) {
    if (v == null) return "—";
    if (k === "layers") return v.length === I.layers.length ? "全部 15 个" : v.length ? v.map(layerLabel).join("、") : "无";
    if (k === "targets") {
      if (v.length === NT) return "全部 8 项";
      if (v.length === 2 && v.includes("lev_ge_medium") && v.includes("lev_high")) return "仅三档污染等级（含 ≥中［达公园筛选值］、=高［达商业筛选值］两道门槛）";
      if (v.length === 1 && v[0] === "lev_ge_medium") return "仅是否达公园筛选值（污染等级≥中，1 项）";
      return v.map(t => TN[t]).join("、");
    }
    if (k === "variants") return v.map(x => I.variant_cn[x]).join("、");
    if (k === "scheme") return v === "random" ? "随机 5 折" : "100 m 分块 5 折";
    if (k === "locations") return v ? v + " 个" : "全部（每次划分 106–107 个）";
    if (typeof v === "boolean") return v ? "开" : "关";
    if (k === "hide_frac") return Math.round(v * 100) + "%";
    return String(v);
  }
  const KEYS = ["scheme", "repeats", "split_seed", "locations", "layers", "variants", "neighbour", "targets", "steps", "hidden", "lr", "hide_frac", "n_init", "train_seed", "rf_trees", "rf_min_leaf"];
  function settingsTable(st_) {
    const rows = KEYS.filter(k => !(k === "repeats" && st_.scheme === "block") && !((k === "rf_trees" || k === "rf_min_leaf") && !st_.rf)).map(k => {
      const v = describe(k, st_[k]), m = describe(k, I.defaults[k]), d = JSON.stringify(st_[k]) !== JSON.stringify(I.defaults[k]) && !["scheme", "repeats", "variants", "rf"].includes(k);
      return `<tr><td>${I.setting_cn[k]}</td><td>${d ? "<b>" + v + "</b>" : v}</td><td>${m}</td></tr>`;
    });
    return `<table><tr><th>设置</th><th>本次</th><th>论文主设置</th></tr>${rows.join("")}</table><p class="note">加粗为与论文主设置不同的项。其余设置（状态维数 8、图层投影维数 6、权重衰减 0.002、最多 350 次迭代、验证集损失 80 次迭代未下降即早停）与论文主设置相同。</p>`;
  }
  function summaryTable(sm, ref) {
    const outs = OUT7.filter(o => sm.some(r => r.outcome === o)), ms = ["zone", "voronoi_1nn", "rule_ca", "rf", "nca", "nca_layers", "nca_seeds"].filter(m => sm.some(r => r.method === m));
    const v = (arr, m, o) => { const r = arr && arr.find(x => x.method === m && x.outcome === o); return r ? r.skill_mean : null; };
    return `<table><tr><th>方法</th>${outs.map(o => `<th>${TN[o]}</th>`).join("")}</tr>` + ms.map(m => `<tr><td>${MN[m]}</td>${outs.map(o => `<td>${f3(v(sm, m, o))}${ref && v(ref, m, o) != null ? `<br><span class="note">主设置 ${f3(v(ref, m, o))}</span>` : ""}</td>`).join("")}</tr>`).join("") +
      "</table><p class='note'>技能得分（误差降低比例）= 1 − 误差 ÷ 基准的误差，越高越好；各次划分的平均。基准：测试集以外全部取样位置的中位数（浓度）或比例（二值指标）。</p>";
  }

  /* ================================================================ state shared by the views */
  const st = { src: "main", outcome: "As", sel: -1, job: null, view: "home" };
  const sources = {
    main: { id: "main", name: "论文主设置", summary: I.main.summary, need: I.main.need, pairs: I.main.pairs, importance: I.main.importance.map(r => Object.assign({ method: "nca" }, r)),
      settings: I.defaults, hasFinal: true, hasDecision: true, reference: null }
  };
  function addSource(r) {
    sources[r.id] = { id: r.id, name: r.name, summary: r.summary, need: r.need, pairs: r.pairs, auc: r.auc, settings: r.settings, hasFinal: r.has_final,
      hasDecision: r.has_decision != null ? r.has_decision : (r.settings && r.settings.scheme === "random"), run: r.run,
      reference: r.reference, importance: r.importance, sameSplits: r.same_splits, fits: r.fits, notes: r.notes };
  }
  const SRC0 = await api("/api/sources");
  SRC0.sources.forEach(addSource);
  const srcOf = () => sources[st.src];
  const targetsOf = id => (sources[id].settings || I.defaults).targets;
  const trace = { key: null, nca: null, rule: null, ruleSteps: 24, K: 16, locs: null };
  async function loadTrace() {
    const ts = targetsOf(st.src);
    if (!ts.includes(st.outcome)) st.outcome = ts[0];
    const key = st.src + "|" + st.outcome;
    if (trace.key === key) return;
    const t = await api(`/api/trace?src=${st.src}&outcome=${st.outcome}`);
    Object.assign(trace, { key, nca: dec64(t.nca, Float32Array), rule: dec64(t.rule, Float32Array), ruleSteps: t.rule_steps, K: t.steps, locs: t.locs.length === L.rows.length ? null : t.locs });
  }
  const jOf = () => T.indexOf(st.outcome);
  const ruleVal = (i, k) => trace.rule[Math.min(k, trace.ruleSteps) * N + i];
  function ruleText(i, k) {
    return `${TN[st.outcome]} ${showVal(st.outcome, ruleVal(i, k))}`;
  }
  const ncaVal = (i, k) => trace.nca[Math.min(k, trace.K) * N + i];
  function drawRule(map, k) { map.draw(i => colourOf(st.outcome, ruleVal(i, k)), { dots: dotsOf(trace.locs), sel: st.sel }); }
  function drawNca(map, k) { map.draw(i => colourOf(st.outcome, ncaVal(i, k)), { dots: dotsOf(trace.locs), sel: st.sel }); }
  function ruleNote(k) {
    if (k === 0) return "第 0 步：按所在分区中位数与三项历史污染源图层赋初始先验值，取样位置载入实测值。";
    if (k > trace.ruleSteps) return `共 ${trace.ruleSteps} 步八邻域扩散，已达稳态。`;
    let m = 0;
    for (let i = 0; i < N; i++) m += Math.abs(ruleVal(i, k) - ruleVal(i, k - 1));
    return `第 ${k} 步：同分区八邻域加权平滑并保持取样位置实测值约束，较上一步平均变化 ${sig(m / N, 2)}${isConc(st.outcome) ? "（log10 单位）" : ""}。`;
  }
  function ncaNote(k) {
    if (k === 0) return "第 0 步：取样位置载入标准化实测值，未取样元胞起始置为 0（基准值）。";
    if (k > trace.K) return `共 ${trace.K} 步反应扩散演化，第 ${trace.K} 步后输出预测场。`;
    let m = 0;
    for (let i = 0; i < N; i++) m += Math.abs(ncaVal(i, k) - ncaVal(i, k - 1));
    return `第 ${k} 步：读出值较上一步平均变化 ${sig(m / N, 2)}${isConc(st.outcome) ? "（log10 单位）" : ""}。`;
  }
  const legendMaps = () => h("div", { class: "legend" }, rampLegend(st.outcome), h("div", { class: "legend row" }, sw(STRUCT, "构筑物"), dotKey(trace.locs ? "训练所用的取样位置" : "取样位置")));
  const outcomeSelect = () => selectOf(targetsOf(st.src).map(t => [t, TN[t]]), st.outcome, async v => { st.outcome = v; await loadTrace(); refresh(); });
  const sourceSelect = () => selectOf(Object.values(sources).map(s => [s.id, s.name]), st.src, async v => { st.src = v; await loadTrace(); refresh(); });

  /* player: reset, play, step and a slider, for one view */
  const ICON = { play: '<svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>', pause: '<svg viewBox="0 0 24 24"><path d="M6 5h4v14H6zM14 5h4v14h-4z"/></svg>',
    reset: '<svg viewBox="0 0 24 24"><path d="M12 5V1L7 6l5 5V7c3.3 0 6 2.7 6 6s-2.7 6-6 6-6-2.7-6-6H4c0 4.4 3.6 8 8 8s8-3.6 8-8-3.6-8-8-8z"/></svg>',
    step: '<svg viewBox="0 0 24 24"><path d="M6 18l8.5-6L6 6v12zM16 6v12h2V6h-2z"/></svg>' };
  class Player {
    constructor(K, onStep) {
      this.K = K; this.k = K(); this.onStep = onStep; this.timer = null;
      this.count = h("div", { class: "count" });
      this.bPlay = h("button", { class: "round play", title: "逐步运行（空格键）", html: ICON.play, onclick: () => this.play() });
      this.range = h("input", { type: "range", min: 0, max: K(), step: 1, value: this.k, "aria-label": "步数", oninput: e => { this.stop(); this.set(+e.target.value); } });
      this.el = h("div", { class: "player" }, this.count, h("div", { class: "btns" },
        h("button", { class: "round", title: "回到第 0 步", html: ICON.reset, onclick: () => { this.stop(); this.set(0); } }), this.bPlay,
        h("button", { class: "round", title: "下一步（→ 键）", html: ICON.step, onclick: () => this.next() })), this.range);
      this.update();
    }
    set(k) { this.k = k; this.update(); this.onStep(k); }
    next() { this.stop(); if (this.k < this.K()) this.set(this.k + 1); }
    update() { const K = this.K(); this.k = Math.min(this.k, K); this.range.max = K; this.range.value = this.k; this.count.innerHTML = `第<b>${this.k}</b>步　共 ${K} 步`; }
    play() {
      if (this.timer) { this.stop(); return; }
      if (this.k >= this.K()) this.set(0);
      this.bPlay.innerHTML = ICON.pause;
      this.timer = setInterval(() => { if (this.k >= this.K()) { this.stop(); return; } this.set(this.k + 1); }, 480);
    }
    stop() { if (this.timer) { clearInterval(this.timer); this.timer = null; } this.bPlay.innerHTML = ICON.play; }
  }
  addEventListener("keydown", e => {
    const p = VIEWS[st.view] && VIEWS[st.view].player;
    if (!p || ["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName) && document.activeElement.type !== "range") return;
    if (e.code === "Space") { e.preventDefault(); p.play(); }
    if (e.code === "ArrowRight") { e.preventDefault(); p.next(); }
    if (e.code === "ArrowLeft") { e.preventDefault(); p.stop(); if (p.k > 0) p.set(p.k - 1); }
  });
  const mapFigure = (title, sub) => { const cv = h("div", { class: "cv" }), note = h("p", { class: "mapnote" }); const sm = h("small", null, sub || ""); return { el: h("figure", { class: "map" }, h("figcaption", null, title, sm), cv, note), cv, note, sub: sm }; };

  /* ================================================================ 0  the two cellular automata on the site */
  const VIEWS = {};
  VIEWS.home = {
    build(root) {
      this.fr = mapFigure("规则型元胞自动机", "档案污染源先验 + 八邻域扩散"); this.fn = mapFigure("神经元胞自动机（RD-NCA）", "");
      this.mr = new SiteMap(this.fr.cv, { hover: i => cellLabel(i) + "<br>" + ruleText(i, this.player.k), click: i => cellDetail(i, this.player.k) });
      this.mn = new SiteMap(this.fn.cv, { hover: i => cellLabel(i) + `<br>${TN[st.outcome]} ${showVal(st.outcome, ncaVal(i, this.player.k))}`, click: i => cellDetail(i, this.player.k) });
      this.player = new Player(() => Math.max(trace.K, trace.ruleSteps), () => this.draw());
      this.side = h("aside", { class: "side" });
      root.append(h("div", { class: "screen" }, h("div", { class: "maps" }, this.fr.el, this.fn.el), this.side));
    },
    refresh() {
      this.player.update();
      this.fn.sub.textContent = srcOf().name;
      this.side.replaceChildren(
        h("section", null, h("h2", null, "场地网格上的运行"), h("p", { class: "muted" }, `5 m × 5 m 网格（${int(I.site.cells)} 个元胞，圆点为 ${L.rows.length} 个取样位置）。左图为预设历史污染源先验的规则型元胞自动机，右图为由场地数据训练的神经元胞自动机（RD-NCA）；点选任意元胞可查看该步的邻域与隐藏层计算。`)),
        h("section", null, this.player.el),
        h("section", null, field("显示的指标", outcomeSelect()), Object.keys(sources).length > 1 ? field("神经元胞自动机", sourceSelect()) : null),
        h("section", null, legendMaps(true)),
        h("div", { class: "grow" }),
        pager(null, ["data", "开始：1 数据与图层"]));
      this.draw();
    },
    draw() { const k = this.player.k; drawRule(this.mr, k); drawNca(this.mn, k); this.fr.note.textContent = ruleNote(k); this.fn.note.textContent = ncaNote(k); },
    fit() { const W = (innerWidth - this.side.offsetWidth - 200) / 2; this.mr.fit(W); this.mn.fit(W); }
  };

  /* ================================================================ 1  data and layers */
  const GROUP_CN = { "Site subdivision": "场地分区", "Recorded disturbance": "历史扰动记录", "Ground surface": "地表" };
  VIEWS.data = {
    tab: "layers", layer: "d6_infilled", ind: "level", cache: {},
    build(root) {
      this.f = mapFigure("", "");
      this.m = new SiteMap(this.f.cv, { hover: i => cellLabel(i) + "<br>" + this.hoverText(i) });
      this.side = h("aside", { class: "side two" });
      root.append(h("div", { class: "screen" }, h("div", { class: "maps" }, this.f.el), this.side));
    },
    hoverText(i) {
      if (this.tab === "layers") { const l = this.cur; if (!l) return ""; const v = l.raw[i]; return "取值：" + (v == null ? "空" : l.classes ? l.classes[v] : sig(v, 4)) + "　编码后：" + l.channels.map(c => c.values[i]).join("、"); }
      const k = locOfCell[i]; return k < 0 ? "" : this.valText(k);
    },
    valText(k, short) {
      const t = this.ind;
      if (t === "level") return (short ? "" : "污染等级") + ["低", "中", "高"][L.level[k]];
      if (t === "asb_detected") return short ? (L.Y[k][5] ? "是" : "否") : L.Y[k][5] ? "检出石棉" : "未检出石棉";
      return `${short ? "" : TN[t] + " "}${L.bdl[t][k] ? "<" : ""}${sig(L.raw[t][k], 3)} mg/kg`;
    },
    async refresh() {
      const side = this.side;
      const intro = h("section", null, h("h2", null, "数据与图层"), h("p", { class: "muted" },
        `场地划为 5 m × 5 m 的网格单元，共 ${int(I.site.cells)} 个元胞，元胞自动机在这一网格上运行。每个元胞带 ${I.layers.length} 个输入图层；${L.rows.length} 个取样位置带实测值。`),
        seg([["layers", `输入图层（${I.layers.length}）`], ["locs", `取样位置（${L.rows.length}）`]], this.tab, v => { this.tab = v; this.refresh(); }, "full"));
      if (this.tab === "layers") {
        if (!this.cache[this.layer]) this.cache[this.layer] = await api("/api/layer/" + this.layer);
        const l = this.cur = this.cache[this.layer];
        const list = h("div", { class: "layers" });
        let g0 = null;
        for (const x of I.layers) {
          if (x.group !== g0) { list.append(h("div", { class: "gh" }, GROUP_CN[x.group] || x.group)); g0 = x.group; }
          list.append(h("label", null, h("input", { type: "radio", name: "layer", checked: x.layer === this.layer, onchange: () => { this.layer = x.layer; this.refresh(); } }), x.label));
        }
        const leg = l.classes ? h("div", { class: "legend" }, l.classes.map((c, q) => sw(CATS[q % CATS.length], c))) :
          this.layer === "d6_infilled" ? h("div", { class: "legend" }, sw(INFILL, "回填范围"), sw(SITE, "回填范围外")) :
            h("div", null, h("div", null, "编码后的取值（0–1）"), h("div", { class: "ramp", style: `background:linear-gradient(to right,${GREYS.join(",")})` }), h("div", { class: "ramp-lab" }, h("span", null, "0"), h("span", null, "1")));
        fillSide(side, [intro,
          h("section", null, h("h3", null, l.label), leg, h("p", { class: "small", style: "margin-top:.6rem" }, `类型：${l.kind}；编码：${l.encoding}`, h("br"), "来源：" + l.source))],
          [h("section", null, list)],
          [pager(["home", "元胞自动机实验"], ["rule", "下一步：规则型元胞自动机"])]);
        this.f.el.querySelector("figcaption").firstChild.textContent = "输入图层：" + l.label;
        this.f.sub.textContent = "圆点为取样位置";
      } else {
        this.cur = null;
        const inds = [["level", "污染等级"], ...["As", "Pb", "CN", "BaP", "TPH"].map(t => [t, TN[t]]), ["asb_detected", "检出石棉"]];
        const leg = this.ind === "level" ? h("div", { class: "legend" }, ["污染等级低（未超公园筛选值）", "污染等级中（达公园筛选值、未超商业值）", "污染等级高（达商业用地筛选值）"].map((lb, q) => sw(LEVELS[q], lb))) :
          this.ind === "asb_detected" ? h("div", { class: "legend" }, sw("#1f2328", "检出"), sw("#ffffff", "未检出")) : rampLegend(this.ind);
        const rows = L.cell_id.map((id, k) => h("tr", null, h("td", { class: "l" }, L.holes[k]), h("td", { class: "l" }, I.zn[L.zone[k]]), h("td", { class: "l" }, L.phase[k] === "P1" ? "2020 年" : "2022 年"), h("td", null, this.valText(k, true))));
        fillSide(side, [intro, h("section", null, field("指标", selectOf(inds, this.ind, v => { this.ind = v; this.refresh(); })), leg,
          h("p", { class: "small", style: "margin-top:.6rem" }, "每个位置取各深度填土样品的最高值；“<”为低于检出限，按检出限记。"))],
          [h("section", null, h("div", { class: "scroll tablebox" }, h("table", { class: "t" }, h("thead", null, h("tr", null, h("th", { class: "l" }, "勘探孔"), h("th", { class: "l" }, "分区"), h("th", { class: "l" }, "勘察"), h("th", null, inds.find(x => x[0] === this.ind)[1]))), h("tbody", null, rows))))],
          [pager(["home", "元胞自动机实验"], ["rule", "下一步：规则型元胞自动机"])]);
        this.f.el.querySelector("figcaption").firstChild.textContent = "取样位置的实测值：" + inds.find(x => x[0] === this.ind)[1];
        this.f.sub.textContent = "2020 年勘察与 2022 年补充勘察";
      }
      this.f.note.textContent = "";
      this.draw();
    },
    draw() {
      if (this.tab === "layers") {
        const l = this.cur;
        if (l.classes) this.m.draw(i => (l.raw[i] == null ? EMPTY : hex(CATS[l.raw[i] % CATS.length])), { dots: allDots() });
        else this.m.draw(i => { const v = l.channels[0].values[i]; return v == null ? EMPTY : this.layer === "d6_infilled" ? (v === 1 ? INFILL : SITE) : grey(v); }, { dots: allDots() });
      } else {
        const t = this.ind, j = T.indexOf(t);
        const fill = k => t === "level" ? LEVELS[L.level[k]] : t === "asb_detected" ? (L.Y[k][5] ? "#1f2328" : "#ffffff") : `rgb(${colourOf(t, L.Y[k][j]).join(",")})`;
        this.m.draw(() => SITE, { dots: L.rows.map((r, k) => ({ i: r, r: 0.75, lw: 0.7, fill: fill(k) })) });
      }
    },
    fit() { this.m.fit(innerWidth - this.side.offsetWidth - 200); }
  };

  /* ================================================================ 2  rule-based cellular automaton */
  const skillOf = (sm, m, o) => { const r = sm && sm.find(x => x.method === m && x.outcome === o && (x.scheme == null || x.scheme === "random")); return r ? r.skill_mean : NaN; };
  VIEWS.rule = {
    build(root) {
      this.f = mapFigure("规则型元胞自动机", "");
      this.m = new SiteMap(this.f.cv, { hover: i => cellLabel(i) + "<br>" + ruleText(i, this.player.k) });
      this.player = new Player(() => trace.ruleSteps, () => this.draw());
      this.side = h("aside", { class: "side two" });
      root.append(h("div", { class: "screen" }, h("div", { class: "maps" }, this.f.el), this.side));
    },
    refresh() {
      this.player.update();
      this.f.sub.textContent = trace.locs ? `${srcOf().name}的取样位置` : "全部取样位置";
      const sm = sources.main.summary;
      const items = OUT7.map(o => ({ label: TN[o], v: skillOf(sm, "rule_ca", o), color: MC.rule_ca }));
      const better = items.filter(x => x.v > 0).length;
      fillSide(this.side, [
        h("section", null, h("h2", null, "规则型元胞自动机"), h("p", null, "不设可训练参数：第 0 步由所在分区中位数叠加三项记录污染源图层（回填范围、燃油设施、1992 年图 2–4 m 开挖范围）构成初始先验场，取样位置置为实测值；随后在同分区八邻域内经 24 步扩散平滑收敛。")),
        h("section", null, this.player.el, field("显示的指标", outcomeSelect())),
        h("section", null, legendMaps(true))],
        [h("section", null, h("h3", null, "5 折交叉验证：技能得分（误差降低比例）"), hbars(items, { width: 400, labelW: 130 }),
          h("p", { class: "small" }, `论文主设置，15 次随机划分的平均；大于 0 表示误差低于基准（非测试位置中位数或比例）。7 项指标中有 ${better} 项优于基准；若不使用历史图层而仅取区内最近勘探孔（无图层最近邻 CA），污染等级技能得分为 −0.44。`))],
        [pager(["data", "数据与图层"], ["nca", "下一步：神经元胞自动机的训练"])]);
      this.draw();
    },
    draw() { drawRule(this.m, this.player.k); this.f.note.textContent = ruleNote(this.player.k); },
    fit() { this.m.fit(innerWidth - this.side.offsetWidth - 200); }
  };

  /* ================================================================ 3  neural cellular automaton: watch and train */
  const cfg = JSON.parse(JSON.stringify(I.defaults));
  cfg.input = "nca"; cfg.importance = false; cfg.targetPreset = "all";
  const PRESETS = { all: T.slice(), level: ["lev_ge_medium", "lev_high"], need: ["lev_ge_medium"] };
  function runSettings() {
    const s = JSON.parse(JSON.stringify(cfg));
    s.variants = !s.layers.length ? ["nca_seeds"] : [s.input];
    ["input", "importance", "targetPreset"].forEach(k => delete s[k]);
    return s;
  }
  function diffKeys(s) {
    const keys = Object.keys(I.defaults).filter(k => !["scheme", "repeats", "variants", "rf", "n_init_final"].includes(k) && JSON.stringify(s[k]) !== JSON.stringify(I.defaults[k]));
    if (s.variants[0] !== "nca") keys.unshift("variants");
    return keys;
  }
  VIEWS.nca = {
    tab: "run",
    build(root) {
      this.f = mapFigure("神经元胞自动机", "");
      this.m = new SiteMap(this.f.cv, { hover: i => cellLabel(i) + `<br>${TN[st.outcome]} ${showVal(st.outcome, ncaVal(i, this.player.k))}`, click: i => cellDetail(i, this.player.k) });
      this.player = new Player(() => trace.K, () => this.draw());
      this.side = h("aside", { class: "side two" });
      root.append(h("div", { class: "screen" }, h("div", { class: "maps" }, this.f.el), this.side));
    },
    refresh() {
      this.player.update();
      this.f.sub.textContent = srcOf().name;
      const tabs = h("section", null, h("h2", null, "神经元胞自动机的训练"),
        seg([["run", "逐步运行"], ["train", "训练设置"]], this.tab, v => { this.tab = v; this.refresh(); }, "full"));
      const nav = [pager(["rule", "规则型元胞自动机"], ["compare", "下一步：方法比较"])];
      if (this.tab === "run") {
        fillSide(this.side, [tabs,
          h("section", null, h("p", null, `每个元胞维护 ${I.defaults.state} 维连续状态。每一步，元胞感知自身状态、八邻域零通量拉普拉斯差值与双向空间梯度，以及压缩后的场地图层特征，经 ${I.defaults.hidden} 个隐藏单元计算反应扩散增量（全网共 732 个可训练参数）；演化 ${I.defaults.steps} 步后读出 8 项目标预测值。`),
            h("button", { class: "link", onclick: () => showCode("NCA.forward", this.player.k === 0 ? ['Xp = np.tanh(X @ p["Wx"]', "S = S0.copy()"] : ["for _ in range(T):", "Lap = L @ S", "Dx = Gx @ S", 'U = np.tanh(H @ p["W2"]', "S_pre = D + dt * U"], "单步反应扩散更新对应下列代码（高亮行）。") }, "查看单步更新代码")),],
          [h("section", null, this.player.el, field("显示的指标", outcomeSelect()), field("模型", sourceSelect())),
          h("section", null, legendMaps(false))], nav);
      } else { const tp = this.trainPanel(); fillSide(this.side, [tabs, ...tp.slice(0, -1)], tp.slice(-1), nav); }
      this.draw();
    },
    trainPanel() {
      const re = () => this.refresh();
      const loc = cfg.locations || 107;
      const locVal = h("b", null, cfg.locations ? cfg.locations + " 个" : "全部（106–107 个）");
      const locR = h("input", { type: "range", min: 20, max: 107, step: 1, value: loc, list: "loc-ticks", style: "width:100%", "aria-label": "训练所用的取样位置", oninput: e => { const v = +e.target.value; cfg.locations = v >= 107 ? 0 : v; locVal.textContent = cfg.locations ? cfg.locations + " 个" : "全部（106–107 个）"; this.updateEstimate(); } });
      const ticks = h("datalist", { id: "loc-ticks" }, [20, 40, 60, 80, 107].map(v => h("option", { value: v })));
      const tsel = seg([["all", "全部 8 项"], ["level", "仅三档等级"], ["need", "仅公园超标"], ["custom", "自选"]], cfg.targetPreset, v => { cfg.targetPreset = v; if (PRESETS[v]) cfg.targets = PRESETS[v].slice(); re(); }, "full");
      const chips = cfg.targetPreset === "custom" ? h("div", { class: "chips" }, T.map(t => h("span", { class: "chip" + (cfg.targets.includes(t) ? " on" : ""), onclick: () => {
        cfg.targets = cfg.targets.includes(t) ? cfg.targets.filter(x => x !== t) : T.filter(x => x === t || cfg.targets.includes(x)); if (!cfg.targets.length) cfg.targets = [t]; re(); } }, TN[t]))) : null;
      const tnote = {
        all: "论文主设置：同时联合训练 5 项化学浓度 + 石棉检出 + 两道有序等级门槛（共 8 项）。",
        level: "将低 / 中 / 高三档拆为两道有序累积门槛同时训练：① 污染等级≥中（达公园筛选值）+ ② 污染等级=高（达商业筛选值），既保留等级先后顺序，又无需假定三档等距。",
        need: "仅训练第一道门槛（1 项）：污染等级≥中（即是否达到 C4SL 公园用地筛选值）。",
        custom: "点击上方标签自由勾选参与训练的目标指标（至少保留 1 项）。"
      }[cfg.targetPreset];
      const swc = (key) => h("label", { class: "switch" }, h("input", { type: "checkbox", checked: cfg[key], onchange: e => { cfg[key] = e.target.checked; re(); } }), h("i"));
      const num = (key, opts, fmt) => selectOf(opts.map(o => [o, fmt ? fmt(o) : o]), cfg[key], v => { cfg[key] = +v; re(); });
      const lay = h("div", { class: "layers" });
      let g0 = null;
      for (const l of I.layers) {
        if (l.group !== g0) { lay.append(h("div", { class: "gh" }, GROUP_CN[l.group] || l.group)); g0 = l.group; }
        lay.append(h("label", null, h("input", { type: "checkbox", checked: cfg.layers.includes(l.layer), onchange: e => { cfg.layers = e.target.checked ? I.layers.map(x => x.layer).filter(x => x === l.layer || cfg.layers.includes(x)) : cfg.layers.filter(x => x !== l.layer); re(); } }), l.label));
      }
      const more = h("details", { class: "more", open: this.moreOpen || null, ontoggle: e => { this.moreOpen = e.target.open; } }, h("summary", null, "更多设置"),
        field("步数", num("steps", [4, 8, 12, 16, 24, 32])), field("隐藏单元", num("hidden", [8, 12, 16, 24, 32])), field("学习率", num("lr", [0.0005, 0.001, 0.002, 0.003, 0.005])),
        field("每次迭代隐藏的训练位置", num("hide_frac", [0.1, 0.2, 0.3, 0.4, 0.5], v => Math.round(v * 100) + "%"), "仅在隐藏的位置上计算误差"),
        field("初始化次数", num("n_init", [1, 3, 5]), "每次划分训练几次，取平均"),
        field("划分", seg([["random", "随机 5 折"], ["block", "100 m 分块"]], cfg.scheme, v => { cfg.scheme = v; re(); })),
        cfg.scheme === "random" ? field("轮数", num("repeats", [1, 2, 3], v => `${v} 轮（${5 * v} 次划分）`)) : null,
        field("划分的随机种子", h("input", { type: "number", value: cfg.split_seed, onchange: e => { cfg.split_seed = +e.target.value; re(); } }), "也用于抽取取样位置"),
        field("训练的随机种子", h("input", { type: "number", value: cfg.train_seed, onchange: e => { cfg.train_seed = +e.target.value; re(); } })),
        field("同时训练随机森林", swc("rf")), cfg.rf ? field("随机森林的树数", num("rf_trees", [100, 250, 500, 1000])) : null, cfg.rf ? field("最小叶节点", num("rf_min_leaf", [1, 3, 5, 10])) : null,
        field("同时计算置换特征重要性", swc("importance"), "约多 1 分钟"),
        h("div", { class: "field" }, h("span", null, `输入图层（${cfg.layers.length} / ${I.layers.length}）`), h("span", null, h("button", { class: "link", onclick: () => { cfg.layers = I.layers.map(l => l.layer); re(); } }, "全部"), "　",
          h("button", { class: "link", onclick: () => { cfg.layers = []; re(); } }, "清空"))), lay);
      this.est = h("p", { class: "small" });
      this.diffBox = h("div");
      this.updateEstimate();
      const busy = st.job && st.job.status === "running";
      return [
        h("section", null,
          h("div", { class: "field" }, h("span", null, "训练所用的取样位置"), locVal), locR, ticks,
          h("div", { class: "ramp-lab" }, ["20", "40", "60", "80", "全部"].map(x => h("span", null, x))),
          h("p", { class: "small", style: "margin-top:.4rem" }, "在每次划分的训练位置中随机保留这一数目，测试位置不变。")),
        h("section", null, h("div", { style: "margin-bottom:.4rem" }, "训练的目标指标"), tsel, chips, tnote ? h("p", { class: "small", style: "margin-top:.4rem" }, tnote) : null),
        h("section", null, field("输入", seg([["nca", "图层与实测值"], ["nca_layers", "仅图层"], ["nca_seeds", "仅实测值"]], cfg.input, v => { cfg.input = v; re(); })),
          field("邻域信息交换", swc("neighbour"), "关闭即置零八邻域算子"), more),
        h("section", null, this.diffBox, this.est,
          h("button", { class: "primary block", disabled: busy || null, onclick: () => this.train() }, busy ? "正在运行" : "训练并检验"),
          this.progressBox = h("div"))];
    },
    updateEstimate() {
      const s = runSettings();
      const keys = diffKeys(s);
      this.diffBox.replaceChildren(h("div", { class: "diff" }, h("b", null, "与论文主设置的差别："), keys.length ? keys.map(k => `${I.setting_cn[k]} ${describe(k, s[k])}`).join("；") : "无",
        keys.length ? h("span", null, "　", h("button", { class: "link", onclick: () => { Object.assign(cfg, JSON.parse(JSON.stringify(I.defaults)), { input: "nca", importance: false, targetPreset: "all" }); this.refresh(); } }, "恢复主设置")) : null));
      const nSplits = s.scheme === "random" ? 5 * s.repeats : 5, fits = nSplits * s.n_init, waves = Math.ceil(fits / I.workers);
      const mins = Math.max(1, Math.round((waves * 22 + (s.rf ? 15 : 0) + 25 + (cfg.importance ? 60 : 0)) / 60));
      this.est.textContent = `${nSplits} 次划分，神经元胞自动机训练 ${fits} 次${s.rf ? `，随机森林 ${nSplits} 次` : ""}，另训练全场模型 ${s.n_init_final} 次；预计约 ${mins} 分钟。`;
    },
    async train() {
      try {
        const r = await post("/api/run", { settings: runSettings(), name: "", options: { final: true, importance: cfg.importance } });
        st.job = { id: r.job, status: "running", phase: "准备", done: 0, total: 0, log: [] };
        this.refresh(); poll();
      } catch (e) { this.progressBox.replaceChildren(h("div", { class: "err" }, e.message)); }
    },
    showProgress() {
      const j = st.job;
      if (!j || !this.progressBox) return;
      if (j.status === "running") {
        const p = j.total ? Math.round(100 * j.done / j.total) : 0;
        this.progressBox.replaceChildren(h("div", { class: "progress" }, h("i", { style: `width:${p}%` })),
          h("div", { class: "small" }, `${j.phase || "准备"}：${j.done || 0} / ${j.total || "…"}　已用 ${Math.round(j.elapsed || 0)} 秒${j.eta != null ? `，约剩 ${Math.max(1, Math.round(j.eta / 60))} 分钟` : ""}　`,
            h("button", { class: "link", onclick: () => post(`/api/job/${j.id}/cancel`) }, "停止")),
          h("div", { class: "small", style: "color:var(--ink3)" }, (j.log || []).length ? j.log[j.log.length - 1] : ""));
      } else if (j.status === "done") {
        this.progressBox.replaceChildren(h("p", { class: "result" }, `已完成：${j.result.name}。左图已换为本次的全场模型。`), h("button", { class: "ghost", onclick: () => go("compare") }, "查看比较 →"));
      } else this.progressBox.replaceChildren(h("div", { class: "err" }, j.status === "cancelled" ? "已停止。" : j.error || "出错"));
    },
    draw() { drawNca(this.m, this.player.k); this.f.note.textContent = ncaNote(this.player.k); },
    fit() { this.m.fit(innerWidth - this.side.offsetWidth - 200); }
  };
  async function poll() {
    const j = st.job;
    const v = await api(`/api/job/${j.id}`);
    Object.assign(j, v);
    if (v.status === "running") { if (st.view === "nca") VIEWS.nca.showProgress(); setTimeout(poll, 1000); return; }
    if (v.status === "done") { addSource(v.result); st.src = v.result.id; await loadTrace(); }
    if (st.view === "nca") { VIEWS.nca.refresh(); VIEWS.nca.showProgress(); }
  }

  /* cell computation of the neural cellular automaton */
  async function cellDetail(i, k) {
    st.sel = i; redraw();
    const j = jOf();
    const head = h("span", null, `元胞 ${G.cell_id[i]}　第 ${k} 步`, h("div", { class: "small" }, cellLabel(i).replace(/<br>/g, "　").replace(/^元胞 \S+　/, "")));
    const parts = [h("p", null, h("b", null, "规则型元胞自动机："), ruleText(i, k))];
    if (k > 0) {
      const c = await api(`/api/cell?src=${st.src}&i=${i}&k=${k}`);
      const strip = (v, t) => { const m = Math.max(1e-9, ...v.map(Math.abs)); return h("div", null, h("div", { class: "small" }, t), h("div", { class: "strip" }, v.map((x, q) => h("span", { title: `${q + 1}：${sig(x, 3)}`, style: `background:rgb(${div(0.5 + x / m / 2).join(",")})` })))); };
      parts.push(h("p", null, h("b", null, "神经元胞自动机："), `${TN[st.outcome]} ${showVal(st.outcome, c.readout[j])}`, h("span", { class: "small" }, `（${(srcOf().settings || I.defaults).n_init_final} 次全场训练的平均）`)),
        h("p", { class: "small" }, `以下为第 1 次全场训练在该元胞第 ${k} 步的计算。色块：蓝为负，橙为正；鼠标移上显示数值。`),
        strip(c.s, `第 ${k - 1} 步的状态 S（${c.s.length} 维）`), strip(c.m, "八邻域零通量拉普拉斯差值 L·S"), strip(c.pre, `隐藏单元线性激活（${c.pre.length} 个）`),
        strip(c.h, `ReLU 激活后：${c.h.filter(x => x > 0).length} 个大于 0`), strip(c.d, "本步状态增量 ΔS"),
        h("p", { class: "small" }, "非零图层输入：", c.inputs.length ? c.inputs.map(x => `${x[0]} ${sig(x[1], 2)}`).join("；") : "无", c.seeds ? "。该元胞为已知取样位置，受实测值约束。" : "。"));
    } else parts.push(h("p", null, "第 0 步：取样位置载入标准化实测值，未取样元胞起始置为 0（基准值）。"));
    drawer.open(head, ...parts);
  }

  /* ================================================================ 4  comparison of the methods */
  const FOCUS_CN = {
    "all 8 outcomes (main run)": "全部 8 项联合训练（论文主设置：5 项浓度 + 石棉 + 两道等级门槛）",
    "level only (2 outcomes)": "仅三档污染等级（2 道门槛：≥中［达公园筛选值］、=高［达商业筛选值］）",
    "needs treatment only (1 outcome)": "仅是否达公园超标线（1 道门槛：污染等级≥中）"
  };
  const needOf = (src, m) => (src.need || []).find(r => r.method === m);
  VIEWS.compare = {
    tab: "methods", outcome: "level", measure: "need_auc",
    build(root) { this.root = h("div", { class: "page" }); root.append(this.root); },
    refresh() {
      const src = srcOf();
      const top = h("div", { class: "top" }, h("h2", null, "方法比较"), field("运行", sourceSelect()));
      const tabs = seg([["methods", "各方法预测表现"], ["fewer", "减少训练位置"], ["focus", "不同训练目标"], ["perm", "置换特征重要性"]], this.tab, v => { this.tab = v; this.refresh(); });
      const body = h("div");
      this.root.replaceChildren(top, tabs, body, h("div", { style: "max-width:46rem;margin-top:2rem" }, pager(["nca", "神经元胞自动机的训练"], ["decision", "下一步：修复决策"])));
      this[this.tab](body, src);
    },
    methods(body, src) {
      const sch = (src.settings || I.defaults).scheme;
      const sm = src.summary.filter(r => r.scheme === sch);
      const outs = OUT7.filter(o => sm.some(r => r.outcome === o));
      if (!outs.includes(this.outcome)) this.outcome = outs[0];
      const o = this.outcome;
      const ms = ["nca", "nca_layers", "nca_seeds", "rule_ca", "rf", "zone", "voronoi_1nn"].filter(m => sm.some(r => r.method === m));
      const get = (arr, m) => arr && arr.find(x => x.method === m && x.outcome === o && (x.scheme == null || x.scheme === sch));
      const items = ms.map(m => ({ label: MN[m], v: get(sm, m) ? get(sm, m).skill_mean : NaN, ref: src.reference && get(src.reference, m) ? get(src.reference, m).skill_mean : null, color: MC[m] }));
      const n = get(sm, ms[0]) ? get(sm, ms[0]).splits : "";
      const pr = b => src.pairs && src.pairs.find(x => x.method === ms.find(m => m.startsWith("nca")) && x.against === b && x.outcome === o && (x.scheme == null || x.scheme === sch));
      const a = pr("rule_ca"), b = pr("zone");
      body.append(h("div", { class: "panels" },
        h("div", null, h("div", { class: "field", style: "max-width:30rem" }, h("span", null, "指标"), selectOf(outs.map(x => [x, TN[x]]), o, v => { this.outcome = v; this.refresh(); })),
          h("div", { class: "chart-title" }, `${TN[o]}：技能得分 / 误差降低比例（越高越好）`), hbars(items, { width: 560, labelW: 230 }),
          src.reference ? h("p", { class: "small" }, src.sameSplits === false ? "竖线：论文主设置的结果（划分与本次不同）。" : "竖线：论文主设置在同一批划分上的结果。") : null),
        h("div", { style: "max-width:26rem" },
          a && b ? h("div", { class: "pair" }, h("div", null, h("div", { class: "t" }, "神经元胞自动机误差低于规则型元胞自动机"), h("div", { class: "n" }, `${a.splits_where_method_is_better} / ${a.splits} 次划分`)),
            h("div", null, h("div", { class: "t" }, "神经元胞自动机误差低于分区中位数"), h("div", { class: "n" }, `${b.splits_where_method_is_better} / ${b.splits} 次划分`))) : null,
          h("p", { class: "small" }, `${src.name}；${n} 次划分的平均。技能得分（误差降低比例）= 1 − 误差 ÷ 基准的误差。误差：浓度为 log10 单位的平均绝对误差，二值指标为 Brier 分数，污染等级为两项 Brier 分数之和。基准：非测试位置的中位数或比例。`),
          h("button", { class: "ghost", onclick: () => exportRun(src) }, "导出为单个文件"))));
    },
    fewer(body) {
      const F = I.paper.fewer, xOf = s => (s.startsWith("106") ? 107 : +s);
      const MEAS = { need_auc: ["是否超标：AUC（越高越好）", [0.6, 0.9], [0.6, 0.7, 0.8, 0.9], f2], treated_without_need_catch_90: ["90% 目标召回率下折外假阳性率（未超标被覆盖比例，越低越好）", [0, 1.05], [0, 0.25, 0.5, 0.75, 1], pct],
        level_error_reduction: ["污染等级：技能得分 / 误差降低比例（越高越好）", [0, 0.35], [0, 0.1, 0.2, 0.3], f2] };
      const [yl, dom, yt, yf] = MEAS[this.measure];
      const runs = Object.values(sources).filter(s => s.id !== "main" && s.need && (s.settings.scheme === "random"));
      const series = METHODS.map(m => ({ color: MC[m], dots: true, pts: F.filter(r => r.method === m).map(r => [xOf(r.locations_fitted), r[this.measure]]).sort((a, b) => a[0] - b[0]),
        marks: runs.map(s => { const r = needOf(s, m); const v = this.measure === "level_error_reduction" ? skillOf(s.summary, m, "level") : r && r[this.measure]; return fin(v) ? [s.settings.locations || 107, v] : null; }).filter(Boolean) }));
      const at = (m, x) => { const r = F.find(q => q.method === m && xOf(q.locations_fitted) === x); return r ? r[this.measure] : NaN; };
      const line = ["nca", "rule_ca", "zone", "rf"].map(m => `${MN[m]}由 ${yf(at(m, 107))} 变为 ${yf(at(m, 20))}`).join("，");
      body.append(h("p", { class: "lead", style: "margin-top:1.2rem" }, "在每次划分的训练位置（106–107 个）中随机保留 80、60、40、20 个，各方法仅用保留的位置训练，测试位置不变；15 次随机划分。" + NEED + "。"),
        h("div", { class: "panels" }, h("div", { style: "max-width:38rem" }, seg([["need_auc", "AUC"], ["treated_without_need_catch_90", "未超标位置被覆盖的比例"], ["level_error_reduction", "污染等级技能得分"]], this.measure, v => { this.measure = v; this.refresh(); }),
          h("div", { class: "chart-title", style: "margin-top:1rem" }, yl),
          lineChart(series, { width: 640, height: 380, x: [15, 112], y: dom, xt: [20, 40, 60, 80, 107], xf: v => (v === 107 ? "106–107" : v), yt, yf, xlabel: "训练所用的取样位置数" }),
          methodLegend(METHODS), h("p", { class: "small" }, "实线与实心点：论文结果（文件夹 10，checks/10_fewer_locations.csv）。空心圆：本实验室的运行" + (runs.length ? `（${runs.length} 次）` : "（尚无）") + "。")),
          h("div", { style: "max-width:24rem" }, h("p", { class: "result" }, `取样位置由 106–107 个减至 20 个：${line}。`),
            h("p", { class: "small" }, "AUC：在测试位置中任取一个实测超标位置和一个未超标位置，前者预测概率更高的比例。折外假阳性率：由同轮其余 4 折标定 90% 目标召回率分类阈值时，测试折未超标位置中被划入覆盖的比例。"))));
    },
    focus(body) {
      const cols = [["level_error_reduction", "污染等级技能得分（越高越好）", f3], ["need_error_reduction", "是否超标技能得分（越高越好）", f3], ["need_auc", "是否超标的 AUC（越高越好）", f3], ["treated_without_need_catch_90", "90% 召回率下折外假阳性率（越低越好）", pct]];
      const rows = I.paper.focus.map(r => ({ name: FOCUS_CN[r.trained_on] || r.trained_on, v: r, mine: false }));
      for (const s of Object.values(sources)) {
        if (s.id === "main" || !s.need) continue;
        const r = needOf(s, s.settings.variants[0]) || needOf(s, "nca");
        if (!r) continue;
        rows.push({ name: `${s.name}：${describe("targets", s.settings.targets)}`, v: Object.assign({ level_error_reduction: skillOf(s.summary, s.settings.variants[0], "level") }, r), mine: true });
      }
      const p = I.paper.focus, best = p[0], lv = p[1], nd = p[2];
      body.append(h("p", { class: "lead", style: "margin-top:1.2rem" }, "神经元胞自动机同时预测 8 项指标。下表比较仅训练其中部分指标时，修复决策所依据的“是否超标”预测结果。" + NEED + "。15 次随机划分。"),
        h("div", { class: "scroll" }, h("table", { class: "t", style: "font-size:.95rem" }, h("thead", null, h("tr", null, h("th", { class: "l" }, "训练的指标"), cols.map(c => h("th", { style: "white-space:normal;max-width:11rem" }, c[1])))),
          h("tbody", null, rows.map(r => h("tr", { class: r.mine ? "mine" : null }, h("td", { class: "l" }, r.name), cols.map(c => h("td", null, c[2](r.v[c[0]])))))))),
        h("p", { class: "result" }, `仅训练污染等级或是否超标时，是否超标的 AUC 为 ${f3(lv.need_auc)}、${f3(nd.need_auc)}；同时训练 8 项时为 ${f3(best.need_auc)}。`),
        h("p", { class: "small" }, "前三行为论文结果（文件夹 10，checks/10_target_focus.csv）；底色标出的行为本实验室的运行。在第 3 步“训练设置”中选择训练的指标后运行，结果会加入此表。"));
    },
    perm(body, src) {
      const rowsOf = s => (s.importance || []).filter(r => r.method === "nca" && fin(r.level)).sort((a, b) => b.level - a.level);
      const main = rowsOf(sources.main), mine = src.id !== "main" ? rowsOf(src) : [];
      const chart = (rows, title) => h("div", null, h("div", { class: "chart-title" }, title), hbars(rows.slice(0, 8).map(r => ({ label: layerLabel(r.layer), v: r.level, color: "#57606a" })), { width: 560, labelW: 250, fmt: v => v.toFixed(3), zeroLabel: "0（随机置换后误差不变）" }));
      body.append(h("p", { class: "lead", style: "margin-top:1.2rem" }, "将单个图层的取值在网格元胞间随机置换后重新预测，测试集污染等级误差增加越多，表明模型越依赖该图层（置换特征重要性）。每个图层随机置换 5 次，取 15 次随机划分的平均。"),
        h("div", { class: "panels" }, chart(main, "论文主设置：随机置换后污染等级误差增加量（前 8 个图层）"),
          mine.length ? chart(mine, `${src.name}：随机置换后污染等级误差增加量`) : h("p", { class: "small", style: "max-width:22rem" }, src.id === "main" ? "" : "本次运行未计算置换特征重要性。可在第 3 步“训练设置”的“更多设置”中开启“同时计算置换特征重要性”。")),
        h("p", { class: "result" }, `误差增加最多的是 ${layerLabel(main[0].layer)}（${main[0].level.toFixed(3)}）和 ${layerLabel(main[1].layer)}（${main[1].level.toFixed(3)}），其余图层不超过 ${main[2].level.toFixed(4)}。`));
    },
    fit() { }
  };

  /* ================================================================ 5  remediation decision */
  const DEFN = {
    park: { short: "定义一：公园筛选值", hint: "定义一：砷、铅或苯并(a)芘的实测浓度达到或超过 C4SL 公园用地筛选值的取样位置（即污染等级≥中，共 30/133 个）", locs: "实测超标位置", prob: "超标概率" },
    park_asb: { short: "定义二：公园筛选值或检出石棉", hint: "定义二：达到公园筛选值或检出石棉的取样位置（共 78/133 个）", locs: "实测超标或检出石棉的位置", prob: "超标或检出石棉的概率" } };
  const CATCH = [[1, "全部"], [0.9, "90%"], [0.8, "80%"]];
  const catchCN = c => (CATCH.find(x => x[0] === c) || [null, "—"])[1];
  const missMean = r => r.missed_by_round.reduce((a, b) => a + b, 0) / r.rounds;
  const about = v => (Number.isInteger(v) ? `${v}` : `约 ${Math.round(v)}`);
  const dec = { definition: "park", method: "nca", catch: 0.9 };
  VIEWS.decision = {
    build(root) {
      this.f = mapFigure("全深度 600 mm 洁净覆土情景（15 次划分划入覆盖的比例）", "");
      this.m = new SiteMap(this.f.cv, { hover: i => cellLabel(i) + this.hoverText(i) });
      this.side = h("aside", { class: "side two" });
      root.append(h("div", { class: "screen" }, h("div", { class: "maps" }, this.f.el), this.side));
    },
    hoverText(i) {
      if (!this.freq || !G.soil[i]) return "";
      const k = Math.round(this.freq[i] * (this.nSplits || 15)), ns = this.nSplits || 15;
      if (G.sampled[i]) return "<br>" + (this.freq[i] >= 0.5 ? `按实测值铺覆盖层（${ns}/${ns}）` : `按实测值不铺覆盖层（0/${ns}）`);
      return `<br>${ns} 次划分平均${DEFN[dec.definition].prob} ${f3(this.prob[i])}<br>${ns} 次划分中有 ${k}/${ns} 次（${pct(this.freq[i])}）划入覆盖层`;
    },
    async refresh() {
      const src = srcOf(), D = DEFN[dec.definition], st_ = src.settings || I.defaults;
      const intro = h("section", null, h("h2", null, "修复决策（覆土情景估算）"),
        h("ol", { class: "how" },
          h("li", null, "每次交叉验证划分各自拟合模型，输出每个 5 m 网格单元的超标预测概率。"),
          h("li", null, "采用折外阈值标定：每次划分仅用同轮其余 4 折确定达到目标召回率的分类阈值，用于该次划分的全场预测图。"),
          h("li", null, "汇总全深度 600 mm 洁净覆土情景下 15 次划分的平均面积与土方量（论文结合 1.0 m 分层后，深部核心回填体收敛至 4.38–6.18 公顷，支撑深层免挖补勘与浅层核验覆土）。")));
      if (!src.hasDecision || st_.scheme !== "random" || !targetsOf(st.src).includes("lev_ge_medium")) {
        fillSide(this.side, [intro, h("p", null, "该运行非随机交叉验证或未训练“污染等级≥中（达公园筛选值）”，无法按折外阈值标定计算覆盖范围。"), field("运行", sourceSelect())], [], [pager(["compare", "方法比较"], null)]);
        return;
      }
      const availM = ["zone", "rule_ca", ...(st_.rf ? ["rf"] : []), ...(st_.variants || ["nca"])].filter((v, q, a) => a.indexOf(v) === q);
      if (!availM.includes(dec.method)) dec.method = availM[availM.length - 1];
      const defOpts = targetsOf(st.src).includes("asb_detected") ? [["park", "定义一（公园标准）"], ["park_asb", "定义二（含石棉）"]] : [["park", "定义一（公园标准）"]];
      if (defOpts.length === 1) dec.definition = "park";
      const out = h("div");
      fillSide(this.side, [intro,
        h("section", null, field("运行", sourceSelect()),
          field("超标判定口径", seg(defOpts, dec.definition, v => { dec.definition = v; this.refresh(); })),
          h("p", { class: "hint", style: "margin:-.3rem 0 .5rem" }, DEFN[dec.definition].hint),
          field("方法", selectOf(availM.map(m => [m, MN[m]]), dec.method, v => { dec.method = v; this.refresh(); })),
          h("div", { class: "field" }, h("span", null, "目标召回率", h("span", { class: "hint" }, DEFN[dec.definition].locs)), seg(CATCH, dec.catch, v => { dec.catch = v; this.refresh(); }, "full"))),],
        [h("section", null, out)], [pager(["compare", "方法比较"], null)]);
      this.f.sub.textContent = `${src.name}；${MN[dec.method]}`;
      let r;
      try { r = await api(`/api/decision?src=${st.src}&definition=${dec.definition}&method=${dec.method}&catch=${dec.catch}`); }
      catch (e) { out.replaceChildren(h("div", { class: "err" }, e.message)); return; }
      this.freq = dec64(r.freq, Float32Array);
      this.prob = dec64(r.prob, Float32Array);
      this.nSplits = r.n_splits || 15;
      const miss = missMean(r), n = r.need_locations, D2 = DEFN[dec.definition];
      const cell = (t, n2) => h("div", null, h("div", { class: "t" }, t), h("div", { class: "n" }, n2));
      const rampLeg = h("div", { style: "margin:.8rem 0 .4rem" }, h("div", { class: "small" }, `${this.nSplits} 次划分中判定铺设洁净覆盖层的比例`),
        h("div", { class: "ramp", style: `background:linear-gradient(to right,${PURPS.join(",")})` }),
        h("div", { class: "ramp-lab" }, ["0%", "25%", "50%", "75%", "100%"].map(x => h("span", null, x))));
      out.replaceChildren(
        h("div", { class: "rowhead" }, h("h3", null, "折外检验结果（15 次划分汇总）"), h("button", { class: "link", onclick: () => this.tradeoff() }, "覆盖面积与召回率关系曲线")),
        h("div", { class: "pair" },
          cell(`${this.nSplits} 次划分平均面积（占土体 ${pct(r.site_share_of_soil)}）`, `${f2(r.site_ha_treated)} 公顷`),
          cell(`最低至最高一次划分（中位数 ${f2(r.site_ha_median)}）`, `${f2(r.site_ha_min)}–${f2(r.site_ha_max)} 公顷`),
          cell(`${this.nSplits} 次划分平均覆盖土`, `${int(r.cover_soil_m3)} m³`),
          cell(`折外已覆盖 / 未覆盖（共 ${n} 个）`, `${about(n - miss)} / ${about(miss)} 个`)),
        rampLeg,
        h("p", { class: "small" }, ["覆盖层为 600 mm 洁净土，每个网格单元 15 m³", r.rounds > 1 ? `已覆盖与未覆盖的位置数为 ${r.rounds} 轮折外检验的平均（各轮未覆盖 ${r.missed_by_round.join("、")} 个）` : null,
          `折外分类阈值均值 ${f3(r.cut_off)}（实际折外召回率 ${pct(r.share_caught)}）`].filter(Boolean).join("；") + "。"));
      this.f.note.textContent = "深紫至浅紫：15 次划分中该元胞被划入 600 mm 洁净覆盖层的比例（100% 至 0%）；灰色：构筑物；圆点：取样位置。";
      this.draw();
    },
    async tradeoff() {
      const D = DEFN[dec.definition], rows = [];
      const tr = await api(`/api/tradeoff?src=${st.src}&definition=${dec.definition}`);
      const mkeys = Object.keys(tr.curves).filter(m => m !== "zone_infill");
      for (const m of mkeys) for (const c of [1, 0.9, 0.8]) {
        try { rows.push(Object.assign({ method: m, catch: c }, await api(`/api/decision?src=${st.src}&definition=${dec.definition}&method=${m}&catch=${c}`))); } catch (e) { /* method absent */ }
      }
      const series = mkeys.map((m, qi) => {
        const pts = tr.curves[m], jit = (qi - (mkeys.length - 1) / 2) * 0.003;
        const r90 = rows.find(q => q.method === m && q.catch === 0.9);
        return {
          color: MC[m],
          pts: pts.map(x => [x[0], x[1]]),
          bars: r90 ? [[Math.min(1.015, Math.max(0.005, r90.share_caught + jit)), r90.site_ha_min, r90.site_ha_max]] : [],
          marks: rows.filter(q => q.method === m && q.catch).map(q => [q.share_caught, q.site_ha_treated])
        };
      });
      drawer.open(h("span", null, "覆盖面积与折外召回率的关系", h("div", { class: "small" }, `${srcOf().name}；${D.short}`)),
        lineChart(series, { width: 520, height: 360, x: [0.45, 1.03], y: [0, 18.5], xt: [0.5, 0.6, 0.7, 0.8, 0.9, 1], xf: v => Math.round(v * 100) + "%", yt: [0, 3, 6, 9, 12, 15, 18],
          xlabel: `折外召回率（${D.locs}）`, ylabel: "平均铺设覆盖层的面积（公顷）", hlines: [{ y: tr.soil_ha, label: `全部土体 ${f2(tr.soil_ha)} 公顷` }] }),
        methodLegend(mkeys), h("p", { class: "small" }, "空心圆为 100%、90%、80% 目标召回率对应的折外检验点；90% 处竖线表示 15 次划分中覆盖面积的最低值至最高值。"));
    },
    draw() { if (this.freq) this.m.draw(i => purp(this.freq[i]), { dots: allDots() }); },
    fit() { this.m.fit(innerWidth - this.side.offsetWidth - 200); }
  };

  async function exportRun(src) {
    const holder = h("div", { style: "position:absolute;left:-9999px;width:400px;height:900px" });
    document.body.append(holder);
    const kN = trace.K, kR = trace.ruleSteps || 24, mR = new SiteMap(holder, { px: 4 }), mN = new SiteMap(holder, { px: 4 });
    drawRule(mR, kR); drawNca(mN, kN);
    const decs = [];
    if (src.hasDecision && (src.settings || I.defaults).targets.includes("lev_ge_medium")) for (const d of ["park", "park_asb"]) for (const m of METHODS) for (const c of [1, 0.9, 0.8]) {
      try { const r = await api(`/api/decision?src=${src.id}&definition=${d}&method=${m}&catch=${c}`); decs.push(`<tr><td>${DEFN[d].short}</td><td>${MN[m]}</td><td>${catchCN(c)}</td><td>${f3(r.cut_off)}</td><td>${f2(r.site_ha_treated)}（${f2(r.site_ha_min)}–${f2(r.site_ha_max)}）</td><td>${int(r.cover_soil_m3)}</td><td>${about(missMean(r))} / ${r.need_locations}</td></tr>`); } catch (e) { /* method absent */ }
    }
    const sch = (src.settings || I.defaults).scheme;
    exportFile(`元胞自动机实验　${src.name}`, [
      ["设置", settingsTable(src.settings || I.defaults)],
      ["检验结果", summaryTable(src.summary.filter(r => r.scheme === sch), src.reference)],
      [`全场预测（最终收敛步）`, `<p class="note">颜色：${isConc(st.outcome) ? `${TN[st.outcome]}（mg/kg，对数刻度），由浅到深为 ${sig(10 ** DOM[st.outcome][0], 2)} 至 ${sig(10 ** DOM[st.outcome][1], 2)}` : `${TN[st.outcome]}的概率，由浅到深为 0 至 1`}；圆点为取样位置；灰色为构筑物。</p><div class="figs"><figure><img src="${mR.png()}" width="${C * 4}"><figcaption>规则型元胞自动机（第 ${kR} 步）</figcaption></figure><figure><img src="${mN.png()}" width="${C * 4}"><figcaption>神经元胞自动机 RD-NCA（第 ${kN} 步）</figcaption></figure></div>`],
      ["修复决策", decs.length ? `<table><tr><th>实测超标位置</th><th>方法</th><th>目标召回率</th><th>折外分类阈值</th><th>面积（公顷）</th><th>覆盖土（m³）</th><th>折外未覆盖位置</th></tr>${decs.join("")}</table><p class="note">实测超标位置：定义一为砷、铅或苯并(a)芘的实测浓度达到或超过公园用地筛选值的取样位置（污染等级为中或高）；定义二再加上检出石棉的取样位置。分类阈值由同轮其余 4 折的折外预测标定，概率不低于阈值的网格单元铺 600 mm 洁净覆盖层（每个网格单元 15 m³）。</p>` : "<p>本次运行无全场模型。</p>"]]);
    holder.remove();
  }

  /* ================================================================ records */
  VIEWS.runs = {
    build(root) { this.root = h("div", { class: "page" }); root.append(this.root); },
    async refresh() {
      const runs = (await api("/api/runs")).runs.slice().reverse();
      const host = this.root;
      host.replaceChildren(h("h2", null, "运行记录"), h("p", { class: "muted" }, "每次运行自动记录设置、随机种子和结果（lab/runs）。勾选记录，与论文主设置并排比较。表中数值为污染等级的误差降低比例（越高越好）。"));
      if (!runs.length) { host.append(h("p", null, "尚无记录。")); return; }
      const chosen = new Set(), cmp = h("div");
      host.append(h("div", { class: "scroll", style: "max-height:45vh" }, h("table", { class: "t" }, h("thead", null, h("tr", null, ["", "时间", "名称", "与主设置的差别", "划分", "神经元胞自动机", "分区中位数", "随机森林", "规则型元胞自动机", "用时"].map((x, q) => h("th", { class: q < 5 ? "l" : null }, x)))),
        h("tbody", null, runs.map(r => h("tr", null, h("td", null, h("input", { type: "checkbox", onchange: e => { e.target.checked ? chosen.add(r.run) : chosen.delete(r.run); compare(); } })),
          h("td", { class: "l" }, String(r.time).replace("T", " ").slice(0, 16)), h("td", { class: "l" }, r.name || "—"), h("td", { class: "l", style: "white-space:normal;max-width:22rem" }, r.differences),
          h("td", { class: "l" }, r.scheme === "random" ? `随机 ${r.repeats} 轮` : "分块"), ...["nca", "zone", "rf", "rule_ca"].map(m => h("td", null, f2(r["level_skill_" + m]))), h("td", null, Math.round(r.seconds) + " 秒")))))), cmp);
      async function compare() {
        if (!chosen.size) { cmp.replaceChildren(); return; }
        const data = await Promise.all([...chosen].map(id => api(`/api/saved/${id}`)));
        const cols = [{ name: "论文主设置", sm: I.main.summary.filter(r => r.scheme === "random") }, ...data.map(d => ({ name: d.record.name || d.record.run, sm: d.summary.filter(r => r.scheme === d.record.settings.scheme) }))];
        cmp.replaceChildren(h("h3", { style: "margin-top:1.6rem" }, "神经元胞自动机的误差降低比例"),
          h("table", { class: "t" }, h("thead", null, h("tr", null, h("th", { class: "l" }, "指标"), cols.map(c => h("th", null, c.name)))),
            h("tbody", null, OUT7.map(o => h("tr", null, h("td", { class: "l" }, TN[o]), cols.map(c => { const m = c.sm.find(x => x.method.startsWith("nca") && x.outcome === o); return h("td", null, m ? f3(m.skill_mean) : "—"); }))))),
          h("p", { class: "small" }, "论文主设置为 15 次随机划分的平均；记录的划分范围见上表。"),
          h("div", { style: "display:flex;gap:.6rem;flex-wrap:wrap" }, data.map(d => h("button", { class: "ghost", onclick: () => exportSaved(d) }, "导出 " + (d.record.name || d.record.run)))));
      }
    },
    fit() { }
  };
  function exportSaved(d) {
    const ref = I.main.summary;
    exportFile(`元胞自动机实验　${d.record.name || d.record.run}`, [["设置", settingsTable(d.record.settings)], ["检验结果", summaryTable(d.summary.filter(r => r.scheme === d.record.settings.scheme), d.record.settings.scheme === "random" && d.record.settings.repeats === 3 ? ref.filter(r => r.scheme === "random") : null)],
      ["修复决策", d.decision && d.decision.length ? `<table><tr><th>实测超标位置</th><th>方法</th><th>覆盖比例</th><th>面积（公顷）</th><th>覆盖土（m³）</th><th>未覆盖的位置</th></tr>${d.decision.map(r => `<tr><td>${DEFN[r.definition].short}</td><td>${MN[r.method]}</td><td>${catchCN(r.catch_at_least)}</td><td>${f2(r.site_ha_treated)}</td><td>${int(r.cover_soil_m3)}</td><td>${about(r.missed / d.record.settings.repeats)} / ${r.need_treatment / d.record.settings.repeats}</td></tr>`).join("")}</table><p class="note">未覆盖的位置：各轮检验的平均。</p>` : "<p>本次运行只含交叉验证。</p>"],
      ["随机种子", `<p>划分 ${d.record.seeds.split_seed}；训练 ${d.record.seeds.train_seed}。用时 ${d.record.seconds} 秒。</p>`]]);
  }

  /* ================================================================ code */
  VIEWS.code = {
    build(root) { this.list = h("div", { class: "list" }); this.body = h("div", { class: "codebody" }); root.append(h("div", { class: "codeview" }, this.list, this.body)); },
    async refresh() {
      if (this.done) return;
      this.done = true;
      const fns = (await api("/api/code")).functions;
      const show = q => { [...this.list.querySelectorAll("button")].forEach((b, i) => b.classList.toggle("on", i === q)); const c = h("div", { class: "code" }); this.body.replaceChildren(h("p", { class: "small", style: "padding:1rem 1.2rem 0" }, `${fns[q].file}　第 ${fns[q].start}–${fns[q].start + fns[q].lines.length - 1} 行`), c); renderCode(c, fns[q], []); };
      this.list.replaceChildren(h("div", { class: "gh" }, "mlcommon.py（文件夹 10：训练与对比）"), ...fns.map((f, q) => [!f.file.includes("mlcommon") && q && fns[q - 1].file.includes("mlcommon") ? h("div", { class: "gh" }, "lab_core.py（设置与汇总）") : null, h("button", { onclick: () => show(q) }, f.name)]).flat());
      show(0);
    },
    fit() { }
  };

  /* ================================================================ navigation */
  const built = {};
  function redraw() { const v = VIEWS[st.view]; if (v && v.draw) v.draw(); }
  function refresh() { const v = VIEWS[st.view]; if (v) { v.refresh(); requestAnimationFrame(() => v.fit()); } }
  async function go(view) {
    if (!VIEWS[view]) view = "home";
    Object.values(VIEWS).forEach(v => v.player && v.player.stop());
    st.view = view;
    if (location.hash.slice(1).split("/")[0] !== view) history.replaceState(null, "", "#" + view);
    document.querySelectorAll("[data-view]").forEach(a => a.classList.toggle("on", a.dataset.view === view));
    document.querySelectorAll(".view").forEach(v => v.classList.toggle("on", v.id === "v-" + view));
    drawer.close(); st.sel = -1;
    if (!built[view]) { VIEWS[view].build($("#v-" + view)); built[view] = true; }
    await VIEWS[view].refresh();
    requestAnimationFrame(() => VIEWS[view].fit());
  }
  document.querySelectorAll("[data-view]").forEach(a => a.onclick = () => go(a.dataset.view));
  const large = $("#large");
  const fitView = () => { if (built[st.view]) VIEWS[st.view].fit(); };
  const setLarge = on => { document.documentElement.classList.toggle("large", on); large.checked = on; localStorage.setItem("lab-large", on ? "1" : ""); requestAnimationFrame(fitView); };
  large.onchange = e => setLarge(e.target.checked);
  const q = new URLSearchParams(location.search);
  setLarge(q.has("size") ? q.get("size") === "large" : localStorage.getItem("lab-large") === "1");
  addEventListener("resize", fitView);
  addEventListener("hashchange", () => { const v = location.hash.slice(1).split("/")[0]; if (v !== st.view) go(v); });
  const [v0, s0, t0] = location.hash.slice(1).split("/");          // #view/source/tab, e.g. #nca/last/train
  if (t0 && VIEWS[v0] && "tab" in VIEWS[v0]) VIEWS[v0].tab = t0;
  const ids = Object.keys(sources);
  if (s0 === "last" && ids.length > 1) st.src = ids[ids.length - 1];
  await loadTrace();
  if (SRC0.running) { st.job = SRC0.running; poll(); }
  await go(v0 || "home");
  window.__lab = { st, sources, trace, VIEWS };
})();
