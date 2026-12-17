/* =========================================================================
   Barking Reach · Made-Ground Stratigraphy, Fill History & RD-NCA
   - Strictly aligned with CDRF 2027 Final Submission (Figures 1–3)
   - One-colour-one-quantity palette & exact 732-weight RD-NCA engine
   ========================================================================= */
(function () {
  'use strict';

  const D = window.TWIN_DATA;
  if (!D) {
    console.error('Missing window.TWIN_DATA');
    return;
  }

  // -----------------------------------------------------------------------
  // 1. Binary Decoding & 8-Neighbour Spatial Operators (mlcommon.py)
  // -----------------------------------------------------------------------
  function u8(b64) {
    const bin = atob(b64);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  function f32(b64) {
    const bytes = u8(b64);
    const buf = new ArrayBuffer(bytes.byteLength);
    new Uint8Array(buf).set(bytes);
    return new Float32Array(buf);
  }

  const N = D.meta.n_cells; // 6843
  const ROWS = D.meta.rows;
  const COLS = D.meta.cols;

  const G = {
    r: u8(D.grid.r),
    c: u8(D.grid.c),
    soil: u8(D.grid.soil),
    sampled: u8(D.grid.sampled),
    zone: u8(D.grid.zone),
    infill: u8(D.grid.infill),
    margin: u8(D.grid.margin),
    age: u8(D.grid.age),
    rail66: u8(D.grid.rail66),
    dtm: u8(D.grid.dtm),
  };

  const ZONE_NAMES_EN = ['North', 'Central', 'Texaco', 'Dagenham Breach'];
  const ZONE_NAMES_ZH = ['北区', '中区', 'Texaco 区', 'Dagenham Breach 区'];

  const HORIZON_LABEL = {
    shallow_0_1m: { zh: '上部 0–1.0 m', en: 'Upper 0–1.0 m', n: 91 },
    deep_gt_1m:   { zh: '1.0 m 以下',   en: 'Below 1.0 m',   n: 69 },
    all_depths:   { zh: '全深度',       en: 'All depths',    n: 133 },
  };

  const layerVals = D.layers.map((L) => u8(L.vals));
  const COVER_FREQ = {
    shallow_0_1m: u8(D.cover_freq.shallow_0_1m),
    deep_gt_1m: u8(D.cover_freq.deep_gt_1m),
    all_depths: u8(D.cover_freq.all_depths),
  };

  const rcGrid = new Int32Array(ROWS * COLS).fill(-1);
  let rSum = 0, cSum = 0;
  for (let i = 0; i < N; i++) {
    rcGrid[G.r[i] * COLS + G.c[i]] = i;
    rSum += G.r[i];
    cSum += G.c[i];
  }
  const rMid = rSum / N;
  const cMid = cSum / N;

  function cellAt(rr, cc) {
    if (rr < 0 || rr >= ROWS || cc < 0 || cc >= COLS) return -1;
    return rcGrid[rr * COLS + cc];
  }

  // Exact zero-row-sum 8-neighbour Laplacian L = A - I & Sobel Gx, Gy
  const nbIdx = new Int32Array(N * 8).fill(-1);
  const nbDeg = new Uint8Array(N);
  const nbWx = new Float32Array(N * 8);
  const nbWy = new Float32Array(N * 8);

  for (let i = 0; i < N; i++) {
    const rr = G.r[i], cc = G.c[i];
    let cnt = 0;
    for (let dr = -1; dr <= 1; dr++) {
      for (let dc = -1; dc <= 1; dc++) {
        if (dr === 0 && dc === 0) continue;
        const nb = cellAt(rr + dr, cc + dc);
        if (nb >= 0) {
          const wOrth = dr === 0 || dc === 0 ? 2.0 : 1.0;
          nbIdx[i * 8 + cnt] = nb;
          nbWx[i * 8 + cnt] = (dc * wOrth) / 8.0;
          nbWy[i * 8 + cnt] = (dr * wOrth) / 8.0;
          cnt++;
        }
      }
    }
    nbDeg[i] = cnt;
  }

  // -----------------------------------------------------------------------
  // 2. Real 732-Weight RD-NCA Forward Engine
  // -----------------------------------------------------------------------
  const CE = D.ca_engine;
  const NX = CE.channels.length;
  const CS = CE.cs;
  const PROJ = CE.proj;
  const HID = CE.hidden;
  const NC = CE.n_cont;
  const NT = CE.targets.length;
  const X_FULL = f32(CE.X);
  const LOC_ROWS = CE.loc_rows;
  const N_LOC = LOC_ROWS.length;

  const OUTCOME_META = {
    lev_ge_medium: { j: 6, isConc: false, zh: '超标概率', en: 'Exceedance prob.', lo: 0.05, hi: 0.78 },
    Pb:            { j: 1, isConc: true,  zh: '铅 Pb',    en: 'Lead Pb',          lo: 1.55, hi: 3.45 },
    As:            { j: 0, isConc: true,  zh: '砷 As',    en: 'Arsenic As',       lo: 0.90, hi: 2.35 },
    BaP:           { j: 3, isConc: true,  zh: '苯并(a)芘', en: 'BaP',              lo: -0.6, hi: 1.55 },
  };

  function sigmoid(x) {
    const c = x < -30 ? -30 : x > 30 ? 30 : x;
    return 1.0 / (1.0 + Math.exp(-c));
  }

  const CA_MODELS = {};
  const CA_Y = {};
  ['deep_gt_1m', 'shallow_0_1m', 'all_depths'].forEach((hk) => {
    CA_Y[hk] = f32(CE.horizons[hk].Y);
    CA_MODELS[hk] = {};
    ['nca', 'nca_seeds', 'nca_layers'].forEach((vk) => {
      CA_MODELS[hk][vk] = CE.horizons[hk][vk].map((m) => ({
        Wx: f32(m.Wx),
        bx: f32(m.bx),
        W1: f32(m.W1),
        b1: f32(m.b1),
        W2: f32(m.W2),
        b2: f32(m.b2),
        alpha: Float32Array.from(m.a_diff, sigmoid),
        gamma: Float32Array.from(m.a_keep, sigmoid),
        mu: Float64Array.from(m.mu),
        sd: Float64Array.from(m.sd),
        logit_base: Float64Array.from(m.logit_base),
      }));
    });
  });

  const simCache = new Map();

  function getCASimulation(horizonKey, variantKey) {
    const cacheKey = `${horizonKey}|${variantKey}`;
    if (simCache.has(cacheKey)) return simCache.get(cacheKey);

    const models = CA_MODELS[horizonKey][variantKey];
    const Y = CA_Y[horizonKey];
    const useLayers = variantKey !== 'nca_seeds';
    const useSeeds = variantKey !== 'nca_layers';
    const totalSteps = CE.steps; // 16
    const dt = CE.step_scale / totalSteps;

    const ensReadout = new Float32Array((totalSteps + 1) * N * NT);
    const seedCellMask = new Uint8Array(N);
    const seedCellExceed = new Int8Array(N).fill(-1);

    const S = new Float32Array(N * CS);
    const S_next = new Float32Array(N * CS);
    const Lap = new Float32Array(N * CS);
    const Dx = new Float32Array(N * CS);
    const Dy = new Float32Array(N * CS);
    const Xp = new Float32Array(N * PROJ);
    const base = new Float32Array(N * HID);

    for (let mIdx = 0; mIdx < models.length; mIdx++) {
      const M = models[mIdx];
      const S0 = new Float32Array(N * CS);
      const mask = new Float32Array(N * CS);

      if (useSeeds) {
        for (let loc = 0; loc < N_LOC; loc++) {
          let anyFin = false;
          for (let j = 0; j < NT; j++) {
            if (Number.isFinite(Y[loc * NT + j])) { anyFin = true; break; }
          }
          if (!anyFin) continue;
          const row = LOC_ROWS[loc];
          if (mIdx === 0) {
            seedCellMask[row] = 1;
            const excV = Y[loc * NT + 6];
            if (Number.isFinite(excV)) seedCellExceed[row] = excV === 1.0 ? 1 : 0;
          }
          for (let j = 0; j < NC; j++) {
            const yv = Y[loc * NT + j];
            if (Number.isFinite(yv)) {
              S0[row * CS + j] = (yv - M.mu[j]) / M.sd[j];
              mask[row * CS + j] = 1.0;
            }
          }
          for (let b = 0; b < NT - NC; b++) {
            const yv = Y[loc * NT + NC + b];
            if (Number.isFinite(yv)) {
              const lb = M.logit_base[b];
              S0[row * CS + NC + b] = yv === 1.0 ? Math.min(4.5, Math.max(1.5, 2.2 - lb)) : -2.2;
              mask[row * CS + NC + b] = 1.0;
            }
          }
        }
      }

      const Wx = M.Wx, bx = M.bx, W1 = M.W1, b1 = M.b1, W2 = M.W2, b2 = M.b2;
      for (let i = 0; i < N; i++) {
        const xOff = i * NX, xpOff = i * PROJ;
        for (let p = 0; p < PROJ; p++) {
          let acc = bx[p];
          if (useLayers) {
            for (let c = 0; c < NX; c++) acc += X_FULL[xOff + c] * Wx[c * PROJ + p];
          }
          Xp[xpOff + p] = Math.tanh(acc);
        }
        const bOff = i * HID;
        for (let h = 0; h < HID; h++) {
          let acc = b1[h];
          for (let p = 0; p < PROJ; p++) acc += Xp[xpOff + p] * W1[(32 + p) * HID + h];
          base[bOff + h] = acc;
        }
      }

      S.set(S0);
      accumulateReadout(ensReadout, 0, S, M, models.length);

      const alpha = M.alpha, gamma = M.gamma;
      const pVec = new Float32Array(32);
      const hVec = new Float32Array(HID);

      for (let step = 1; step <= totalSteps; step++) {
        for (let i = 0; i < N; i++) {
          const deg = nbDeg[i], i8 = i * 8, sOff = i * CS;
          if (deg === 0) {
            for (let d = 0; d < CS; d++) { Lap[sOff + d] = 0; Dx[sOff + d] = 0; Dy[sOff + d] = 0; }
          } else {
            const invDeg = 1.0 / deg;
            for (let d = 0; d < CS; d++) {
              const si = S[sOff + d];
              let sumL = 0, sumX = 0, sumY = 0;
              for (let k = 0; k < deg; k++) {
                const sn = S[nbIdx[i8 + k] * CS + d];
                const diff = sn - si;
                sumL += sn;
                sumX += nbWx[i8 + k] * diff;
                sumY += nbWy[i8 + k] * diff;
              }
              Lap[sOff + d] = sumL * invDeg - si;
              Dx[sOff + d] = sumX;
              Dy[sOff + d] = sumY;
            }
          }
        }

        for (let i = 0; i < N; i++) {
          const sOff = i * CS, bOff = i * HID;
          for (let d = 0; d < CS; d++) {
            pVec[d] = S[sOff + d];
            pVec[8 + d] = Lap[sOff + d];
            pVec[16 + d] = Dx[sOff + d];
            pVec[24 + d] = Dy[sOff + d];
          }
          for (let h = 0; h < HID; h++) {
            let z1 = base[bOff + h];
            for (let p = 0; p < 32; p++) z1 += pVec[p] * W1[p * HID + h];
            hVec[h] = z1 > 0 ? z1 : 0;
          }
          for (let d = 0; d < CS; d++) {
            let u = b2[d];
            for (let h = 0; h < HID; h++) u += hVec[h] * W2[h * CS + d];
            u = Math.tanh(u);
            const sPre = S[sOff + d] + alpha[d] * Lap[sOff + d] + dt * u;
            const mg = mask[sOff + d] * gamma[d];
            S_next[sOff + d] = (1.0 - mg) * sPre + mg * S0[sOff + d];
          }
        }
        S.set(S_next);
        accumulateReadout(ensReadout, step, S, M, models.length);
      }
    }

    const res = { totalSteps, readout: ensReadout, seedCellMask, seedCellExceed };
    simCache.set(cacheKey, res);
    return res;
  }

  function accumulateReadout(ensReadout, step, S, M, nModels) {
    const invM = 1.0 / nModels;
    const stepBase = step * N * NT;
    for (let i = 0; i < N; i++) {
      const sOff = i * CS, oOff = stepBase + i * NT;
      for (let j = 0; j < NC; j++) {
        ensReadout[oOff + j] += (S[sOff + j] * M.sd[j] + M.mu[j]) * invM;
      }
      for (let b = 0; b < NT - NC; b++) {
        ensReadout[oOff + NC + b] += sigmoid(S[sOff + NC + b] + M.logit_base[b]) * invM;
      }
    }
  }

  // Spatial coordinates (1 unit = 5 m)
  const wx = new Float32Array(N);
  const wz = new Float32Array(N);
  const dtmM = new Float32Array(N);
  let wxMin = Infinity, wxMax = -Infinity, wzMin = Infinity, wzMax = -Infinity;

  for (let i = 0; i < N; i++) {
    wx[i] = G.c[i] - cMid;
    wz[i] = -(G.r[i] - rMid);
    dtmM[i] = D.meta.dtm_min + (G.dtm[i] / 255.0) * (D.meta.dtm_max - D.meta.dtm_min);
    if (wx[i] < wxMin) wxMin = wx[i];
    if (wx[i] > wxMax) wxMax = wx[i];
    if (wz[i] < wzMin) wzMin = wz[i];
    if (wz[i] > wzMax) wzMax = wz[i];
  }

  const samplesByCell = new Map();
  D.samples.forEach((s) => {
    const ci = s[0];
    if (!samplesByCell.has(ci)) samplesByCell.set(ci, []);
    samplesByCell.get(ci).push(s);
  });
  const locByCell = new Map();
  D.locations.forEach((loc) => locByCell.set(loc.cell_idx, loc));
  const secSet = new Set(D.section.cell_indices);

  // Choose default 7x7 focus cell straddling the Dagenham Breach mapped-infill boundary
  const deepSeeds = new Set();
  for (let loc = 0; loc < N_LOC; loc++) {
    if (Number.isFinite(CA_Y.deep_gt_1m[loc * NT + 6])) deepSeeds.add(LOC_ROWS[loc]);
  }
  let bestFocusCell = D.meta.hero_cell, bestScore = -1;
  for (let i = 0; i < N; i++) {
    if (G.soil[i] !== 1 || G.zone[i] !== 3 || G.infill[i] !== 1) continue;
    const rr = G.r[i], cc = G.c[i];
    let nInf = 0, nOut = 0, nSeed = 0, nSoil = 0;
    for (let dr = -3; dr <= 3; dr++) {
      for (let dc = -3; dc <= 3; dc++) {
        const ni = cellAt(rr + dr, cc + dc);
        if (ni >= 0 && G.soil[ni] === 1) {
          nSoil++;
          if (G.infill[ni] === 1) nInf++; else nOut++;
          if (deepSeeds.has(ni)) nSeed++;
        }
      }
    }
    if (nSoil >= 44 && nInf >= 14 && nOut >= 10) {
      const sc = Math.min(nInf, nOut) * 2 + Math.min(nSeed, 3) * 10;
      if (sc > bestScore) { bestScore = sc; bestFocusCell = i; }
    }
  }

  let anchorInfill = bestFocusCell, anchorMargin = D.meta.hero_cell;
  for (let i = 0; i < N; i++) {
    if (G.soil[i] === 1 && G.zone[i] === 3 && G.infill[i] === 1 && G.r[i] >= 18 && G.r[i] <= 26 && G.c[i] >= 64) anchorInfill = i;
    if (G.soil[i] === 1 && G.margin[i] === 1 && G.r[i] >= 46 && G.r[i] <= 56) anchorMargin = i;
  }

  // -----------------------------------------------------------------------
  // 3. State & Camera Framing (Generous Bottom Margin so South Tip Never Clips)
  // -----------------------------------------------------------------------
  const urlParams = new URLSearchParams(window.location.search);
  const state = {
    lang: urlParams.get('lang') === 'zh' ? 'zh' : 'en',
    page: 0,
    playing: true,
    autoNext: true,
    t: 0,
    autoAdvanceTimer: null,
    focusCell: bestFocusCell,
    hoverCell: -1,
    p1Layer: -1, // -1 = 5-group exploded stack overview; 0..14 = individual model input layer
    p4Horizon: 'shallow_0_1m',
    userOrbitOffset: { theta: 0, phi: 0, distScale: 1.0 },
    lastFrameMs: performance.now(),

    ca: {
      manual: false,
      stepping: false,
      stepTimer: null,
      step: 0,
      animStep: 0,
      maxSteps: 16,
      stepFlashMs: 0,
      horizon: 'deep_gt_1m', // 'deep_gt_1m' | 'shallow_0_1m' | 'all_depths'
      variant: 'nca',        // 'nca' | 'nca_layers' | 'nca_seeds'
      outcome: 'lev_ge_medium',
      topView: false,
      rightTab: 'step',      // 'step' | 'cv'
      layerPulse: 0,         // 0..1 highlights mapped infill & zone layers entering cells in Phase 1
    },
  };

  // Camera targets shifted slightly North (-Z) and pulled back so South tip (+Z) clears the bottom transport bar cleanly
  const PAGES = [
    {
      id: '00',
      dur: 7.0,
      tabZh: '研究场地',
      tabEn: 'Site',
      cam: { theta: -0.40, phi: 0.86, dist: 264, target: [4, -3, -5] },
    },
    {
      id: '01',
      dur: 13.0,
      tabZh: '填筑历史',
      tabEn: 'Fill History',
      cam: { theta: -0.50, phi: 0.96, dist: 282, target: [4, 11, -4] },
    },
    {
      id: '02',
      dur: 16.0,
      tabZh: '深度分层',
      tabEn: 'Stratification',
      cam: { theta: -0.42, phi: 1.00, dist: 268, target: [2, -2, -4] },
    },
    {
      id: '03',
      dur: 24.0,
      tabZh: 'RD-NCA 演化',
      tabEn: 'RD-NCA',
      cam: { theta: -0.44, phi: 0.90, dist: 242, target: [3, -2, -3] },
    },
    {
      id: '04',
      dur: 18.0,
      tabZh: '土方策略',
      tabEn: 'Earthworks',
      cam: { theta: -0.18, phi: 0.86, dist: 328, target: [3.8, -2, -5] },
    },
  ];

  const T = (zh, en) => (state.lang === 'zh' ? zh : en);

  // -----------------------------------------------------------------------
  // 4. Strict One-Colour-One-Quantity Ramp Functions (render_figures.py)
  // -----------------------------------------------------------------------
  const tmpColor = new THREE.Color();

  function lerp(a, b, t) { return a + (b - a) * t; }
  function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
  function smoothstep(e0, e1, x) {
    const t = clamp01((x - e0) / Math.max(1e-6, e1 - e0));
    return t * t * (3 - 2 * t);
  }

  // Strictly Monochromatic Royal-to-Ice Blue Ramp for ALL RD-NCA Outputs (vividly distinct from grey structures)
  const BLUE_STOPS = [
    [0.00, 0.043, 0.094, 0.173], // #0b182c
    [0.28, 0.086, 0.231, 0.439], // #163b70
    [0.56, 0.169, 0.431, 0.761], // #2b6ec2
    [0.80, 0.427, 0.690, 0.949], // #6db0f2
    [1.00, 0.918, 0.961, 1.000], // #eaf5ff
  ];

  function caNormOf(outcomeKey, rawVal) {
    const om = OUTCOME_META[outcomeKey];
    return clamp01((rawVal - om.lo) / (om.hi - om.lo));
  }

  function ncaBlueRGB(norm01, flashBoost, dimFactor) {
    const k = clamp01(norm01);
    let sIdx = 0;
    while (sIdx < BLUE_STOPS.length - 2 && k > BLUE_STOPS[sIdx + 1][0]) sIdx++;
    const a = BLUE_STOPS[sIdx], b = BLUE_STOPS[sIdx + 1];
    const u = (k - a[0]) / Math.max(1e-6, b[0] - a[0]);
    const fb = flashBoost || 0;
    const dm = dimFactor === undefined ? 1.0 : dimFactor;
    return [
      Math.min(1, lerp(a[1], b[1], u) + fb * 0.28) * dm,
      Math.min(1, lerp(a[2], b[2], u) + fb * 0.36) * dm,
      Math.min(1, lerp(a[3], b[3], u) + fb * 0.42) * dm,
    ];
  }

  // -----------------------------------------------------------------------
  // 5. Three.js Stage Construction
  // -----------------------------------------------------------------------
  const container = document.getElementById('webgl-container');
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(container.clientWidth, container.clientHeight);
  renderer.setClearColor(0x090b0f, 1);
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(34, container.clientWidth / container.clientHeight, 1, 950);

  const worldGroup = new THREE.Group();
  scene.add(worldGroup);

  (function buildSurveyFloor() {
    const verts = [];
    const pad = 14;
    const x0 = Math.floor((wxMin - pad) / 10) * 10, x1 = Math.ceil((wxMax + pad) / 10) * 10;
    const z0 = Math.floor((wzMin - pad) / 10) * 10, z1 = Math.ceil((wzMax + pad) / 10) * 10;
    for (let x = x0; x <= x1; x += 20) {
      for (let z = z0; z <= z1; z += 20) {
        verts.push(x - 0.9, 0, z, x + 0.9, 0, z, x, 0, z - 0.9, x, 0, z + 0.9);
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    const floor = new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color: 0xeceae4, transparent: true, opacity: 0.08 }));
    floor.position.y = -18.0;
    worldGroup.add(floor);
  })();

  function createCellPrismGeometry() {
    const geo = new THREE.BoxGeometry(0.78, 1.0, 0.78);
    geo.translate(0, 0.5, 0);
    const nrm = geo.attributes.normal;
    const cols = new Float32Array(nrm.count * 3);
    for (let i = 0; i < nrm.count; i++) {
      const nx = Math.abs(nrm.getX(i)), ny = nrm.getY(i);
      const shade = ny > 0.5 ? 1.0 : ny < -0.5 ? 0.28 : nx > 0.5 ? 0.74 : 0.56;
      cols[i * 3] = shade; cols[i * 3 + 1] = shade; cols[i * 3 + 2] = shade;
    }
    geo.setAttribute('color', new THREE.BufferAttribute(cols, 3));
    return geo;
  }

  const cellGeo = createCellPrismGeometry();
  const trayUpperGroup = new THREE.Group();
  const trayDeepGroup = new THREE.Group();
  worldGroup.add(trayUpperGroup, trayDeepGroup);

  const trayUpper = new THREE.InstancedMesh(cellGeo, new THREE.MeshBasicMaterial({ vertexColors: true }), N);
  const trayDeep = new THREE.InstancedMesh(cellGeo, new THREE.MeshBasicMaterial({ vertexColors: true }), N);
  trayUpper.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  trayDeep.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  for (let i = 0; i < N; i++) {
    tmpColor.setRGB(0.5, 0.55, 0.6);
    trayUpper.setColorAt(i, tmpColor);
    trayDeep.setColorAt(i, tmpColor);
  }
  trayUpperGroup.add(trayUpper);
  trayDeepGroup.add(trayDeep);

  // 15 Structure cells: Solid light-pewter architectural mass + crisp wireframe on BOTH trays
  const zoneCentroids = [0, 1, 2, 3].map((zId) => {
    let sx = 0, sz = 0, cnt = 0;
    for (let i = 0; i < N; i++) {
      if (G.soil[i] === 1 && G.zone[i] === zId) {
        sx += wx[i]; sz += wz[i]; cnt++;
      }
    }
    return { zId, x: cnt ? sx / cnt : 0, z: cnt ? sz / cnt : 0 };
  });

  function createStructureGroup() {
    const grp = new THREE.Group();
    const structIndices = [];
    const verts = [];
    const h = 2.3;
    for (let i = 0; i < N; i++) {
      if (G.soil[i] === 1) continue;
      structIndices.push(i);
      const x = wx[i], z = wz[i], s = 0.46;
      const c = [
        [x - s, 0, z - s], [x + s, 0, z - s], [x + s, 0, z + s], [x - s, 0, z + s],
        [x - s, h, z - s], [x + s, h, z - s], [x + s, h, z + s], [x - s, h, z + s],
      ];
      [[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]].forEach(([a, b]) => verts.push(...c[a], ...c[b]));
    }
    const sGeo = new THREE.BoxGeometry(0.90, h, 0.90);
    sGeo.translate(0, h * 0.5, 0);
    const sMesh = new THREE.InstancedMesh(
      sGeo,
      new THREE.MeshBasicMaterial({ color: 0xbcc3ce }),
      structIndices.length
    );
    const dObj = new THREE.Object3D();
    structIndices.forEach((ci, k) => {
      dObj.position.set(wx[ci], 0, wz[ci]);
      dObj.updateMatrix();
      sMesh.setMatrixAt(k, dObj.matrix);
    });
    sMesh.instanceMatrix.needsUpdate = true;
    grp.add(sMesh);

    const wGeo = new THREE.BufferGeometry();
    wGeo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    grp.add(new THREE.LineSegments(wGeo, new THREE.LineBasicMaterial({ color: 0xeceae4, transparent: true, opacity: 0.72 })));
    return grp;
  }
  trayUpperGroup.add(createStructureGroup());
  trayDeepGroup.add(createStructureGroup());

  function buildMaskContour(predFn, yOffset, colorHex, opacity) {
    const verts = [];
    for (let i = 0; i < N; i++) {
      if (!predFn(i)) continue;
      const rr = G.r[i], cc = G.c[i], x = wx[i], z = wz[i];
      const nW = cellAt(rr, cc - 1);
      if (nW < 0 || !predFn(nW)) verts.push(x - 0.5, yOffset, z - 0.5, x - 0.5, yOffset, z + 0.5);
      const nE = cellAt(rr, cc + 1);
      if (nE < 0 || !predFn(nE)) verts.push(x + 0.5, yOffset, z - 0.5, x + 0.5, yOffset, z + 0.5);
      const nS = cellAt(rr - 1, cc);
      if (nS < 0 || !predFn(nS)) verts.push(x - 0.5, yOffset, z + 0.5, x + 0.5, yOffset, z + 0.5);
      const nN = cellAt(rr + 1, cc);
      if (nN < 0 || !predFn(nN)) verts.push(x - 0.5, yOffset, z - 0.5, x + 0.5, yOffset, z - 0.5);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    return new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color: colorHex, transparent: true, opacity }));
  }

  function buildZoneInternalLines(yOffset, opacity) {
    const verts = [];
    for (let i = 0; i < N; i++) {
      const rr = G.r[i], cc = G.c[i], x = wx[i], z = wz[i];
      const nE = cellAt(rr, cc + 1);
      if (nE >= 0 && G.zone[nE] !== G.zone[i]) verts.push(x + 0.5, yOffset, z - 0.5, x + 0.5, yOffset, z + 0.5);
      const nN = cellAt(rr + 1, cc);
      if (nN >= 0 && G.zone[nN] !== G.zone[i]) verts.push(x - 0.5, yOffset, z - 0.5, x + 0.5, yOffset, z - 0.5);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    return new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color: 0xd8e2ec, transparent: true, opacity }));
  }

  // Strict semantic boundary contours: Mineral Verdigris = Mapped Historical Infill, Champagne Ochre = Breach Margin
  function buildSemanticContourGroup(predFn, yOffset, colorHex, initOpacity) {
    const grp = new THREE.Group();
    const shadow = buildMaskContour(predFn, yOffset - 0.16, 0x090b0f, initOpacity * 0.52);
    const main = buildMaskContour(predFn, yOffset, colorHex, initOpacity);
    grp.add(shadow, main);
    grp.userData.setOpacity = (op) => {
      main.material.opacity = op;
      shadow.material.opacity = op * 0.52;
    };
    return grp;
  }

  const upperPerim = buildMaskContour(() => true, 0.22, 0xeceae4, 0.30);
  const upperZones = buildZoneInternalLines(0.24, 0.18);
  const upperInfillLine = buildSemanticContourGroup((i) => G.infill[i] === 1, 0.38, 0x35b597, 0.0);
  const upperMarginLine = buildSemanticContourGroup((i) => G.margin[i] === 1, 0.36, 0xdf9f3c, 0.0);
  trayUpperGroup.add(upperPerim, upperZones, upperInfillLine, upperMarginLine);

  const deepPerim = buildMaskContour(() => true, 0.22, 0xeceae4, 0.28);
  const deepZones = buildZoneInternalLines(0.24, 0.18);
  const deepInfillLine = buildSemanticContourGroup((i) => G.infill[i] === 1, 0.38, 0x35b597, 0.92);
  const deepMarginLine = buildSemanticContourGroup((i) => G.margin[i] === 1, 0.36, 0xdf9f3c, 0.84);
  trayDeepGroup.add(deepPerim, deepZones, deepInfillLine, deepMarginLine);

  function setUpperContourDatum(targetY) {
    upperPerim.position.y = targetY - 0.25;
    upperZones.position.y = targetY - 0.25;
    upperMarginLine.position.y = targetY - 0.36;
    upperInfillLine.position.y = targetY - 0.36;
  }

  function setDeepContourDatum(targetY) {
    deepPerim.position.y = targetY - 0.25;
    deepZones.position.y = targetY - 0.25;
    deepMarginLine.position.y = targetY - 0.36;
    deepInfillLine.position.y = targetY - 0.36;
  }

  // Sampled location markers per horizon: Carmine = exceeds park C4SL, Ivory = below C4SL
  function buildSampledMarkers(horizonKey) {
    const Y = CA_Y[horizonKey];
    const grp = new THREE.Group();
    const vExc = [], vBelow = [];
    const cExc = [], cBelow = [];
    for (let loc = 0; loc < N_LOC; loc++) {
      const excV = Y[loc * NT + 6];
      if (!Number.isFinite(excV)) continue;
      const ci = LOC_ROWS[loc];
      const x = wx[ci], z = wz[ci], s = 0.43;
      const isExc = excV === 1.0;
      const arr = isExc ? vExc : vBelow;
      const cArr = isExc ? cExc : cBelow;
      arr.push(
        x - s, 0.45, z - s, x + s, 0.45, z - s,
        x + s, 0.45, z - s, x + s, 0.45, z + s,
        x + s, 0.45, z + s, x - s, 0.45, z + s,
        x - s, 0.45, z + s, x - s, 0.45, z - s
      );
      for (let q = 0; q < 8; q++) cArr.push(ci);
    }
    const gE = new THREE.BufferGeometry();
    gE.setAttribute('position', new THREE.Float32BufferAttribute(vExc, 3));
    const lE = new THREE.LineSegments(gE, new THREE.LineBasicMaterial({ color: 0xd84a62, transparent: true, opacity: 0.95 }));
    lE.userData.cellIdxs = new Uint32Array(cExc);
    grp.add(lE);
    const gB = new THREE.BufferGeometry();
    gB.setAttribute('position', new THREE.Float32BufferAttribute(vBelow, 3));
    const lB = new THREE.LineSegments(gB, new THREE.LineBasicMaterial({ color: 0xeceae4, transparent: true, opacity: 0.82 }));
    lB.userData.cellIdxs = new Uint32Array(cBelow);
    grp.add(lB);
    grp.visible = false;
    return grp;
  }

  function syncSampledMarkerHeights(grp, matArr) {
    if (!grp || !grp.visible) return;
    for (let m = 0; m < grp.children.length; m++) {
      const ln = grp.children[m];
      const pos = ln.geometry.attributes.position;
      const arr = pos.array;
      const cIdxs = ln.userData.cellIdxs;
      for (let k = 0, len = cIdxs.length; k < len; k++) {
        arr[k * 3 + 1] = matArr[cIdxs[k] * 16 + 5] + 0.14;
      }
      pos.needsUpdate = true;
    }
  }

  const seedMarkersByHorizon = {
    shallow_0_1m: buildSampledMarkers('shallow_0_1m'),
    deep_gt_1m: buildSampledMarkers('deep_gt_1m'),
    all_depths: buildSampledMarkers('all_depths'),
  };
  trayDeepGroup.add(seedMarkersByHorizon.shallow_0_1m, seedMarkersByHorizon.deep_gt_1m, seedMarkersByHorizon.all_depths);

  const framePad = 2.8;
  const fx0 = wxMin - framePad, fx1 = wxMax + framePad;
  const fz0 = wzMin - framePad, fz1 = wzMax + framePad;

  function buildSurveyRectFrame(colorHex, opacity) {
    const v = [
      fx0, 0, fz0, fx1, 0, fz0, fx1, 0, fz0, fx1, 0, fz1,
      fx1, 0, fz1, fx0, 0, fz1, fx0, 0, fz1, fx0, 0, fz0,
    ];
    [[fx0, fz0], [fx1, fz0], [fx1, fz1], [fx0, fz1]].forEach(([cx, cz]) => {
      v.push(cx - 1.4, 0, cz, cx + 1.4, 0, cz, cx, 0, cz - 1.4, cx, 0, cz + 1.4);
    });
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    return new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color: colorHex, transparent: true, opacity }));
  }

  const upperRectFrame = buildSurveyRectFrame(0xffffff, 0.0);
  const deepRectFrame = buildSurveyRectFrame(0xffffff, 0.22);
  trayUpperGroup.add(upperRectFrame);
  trayDeepGroup.add(deepRectFrame);

  const stemGeo = new THREE.BufferGeometry();
  stemGeo.setAttribute(
    'position',
    new THREE.Float32BufferAttribute(
      [fx0, 0, fz0, fx0, 1, fz0, fx1, 0, fz0, fx1, 1, fz0, fx1, 0, fz1, fx1, 1, fz1, fx0, 0, fz1, fx0, 1, fz1],
      3
    )
  );
  const alignmentStems = new THREE.LineSegments(
    stemGeo,
    new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.0 })
  );
  worldGroup.add(alignmentStems);

  const sliceSheetFrame = buildSurveyRectFrame(0xffffff, 0.0);
  worldGroup.add(sliceSheetFrame);

  // Exploded 5-Layer Isometric Archival Stack (Page 01)
  const explodedGroup = new THREE.Group();
  worldGroup.add(explodedGroup);

  const STRATA_DEFS = [
    {
      yTarget: 7.5,
      en: 'First reclamation period (4 stages, 1721–post 1940)',
      zh: '首次围垦填垫年代（1721 年至 1940 年后，共 4 期）',
      color: 0x8f97a3,
      hex: '#8f97a3',
      contourFn: (i) => G.age[i] >= 3,
      pointFn: (i) => (G.age[i] > 0 ? 0.28 + 0.18 * G.age[i] : 0),
      tint: [0.56, 0.59, 0.64],
    },
    {
      yTarget: 15.0,
      en: 'Historic land uses & railway lines (1916 / 1939 / 1966)',
      zh: '历史用地类别（8 类）与 1916 / 1939 / 1966 年铁路线',
      color: 0x9ab8d9,
      hex: '#9ab8d9',
      contourFn: (i) => layerVals[3][i] > 128,
      pointFn: (i) => Math.max(layerVals[4][i] / 255, layerVals[7][i] / 255, G.rail66[i], (layerVals[13][i] / 255) * 0.65),
      tint: [0.60, 0.72, 0.85],
    },
    {
      yTarget: 22.5,
      en: 'Power-station structures & 2–4 m foundation excavations',
      zh: '原电站建构筑物与 2–4 m 基础开挖范围',
      color: 0xeceae4,
      hex: '#eceae4',
      contourFn: (i) => layerVals[12][i] > 128 || layerVals[8][i] > 128,
      pointFn: (i) => Math.max(layerVals[12][i] / 255, layerVals[9][i] / 255, layerVals[8][i] / 255),
      tint: [0.92, 0.92, 0.89],
    },
    {
      yTarget: 30.0,
      en: 'Fuel or oil tanks, bunds and plant (Arup, 2019)',
      zh: '油罐、围堰与设备遗存（Arup, 2019）',
      color: 0xe3cca1,
      hex: '#e3cca1',
      contourFn: (i) => layerVals[2][i] > 128,
      pointFn: (i) => (layerVals[2][i] > 20 ? 0.94 : 0),
      tint: [0.89, 0.80, 0.63],
    },
    {
      yTarget: 37.5,
      en: 'Mapped historical infill (1,179 cells · Arup, 2019)',
      zh: '历史回填范围（1,179 个元胞 · Arup, 2019）',
      color: 0x35b597,
      hex: '#35b597',
      contourFn: (i) => G.infill[i] === 1,
      pointFn: (i) => (G.infill[i] === 1 ? 1.0 : 0),
      tint: [0.21, 0.71, 0.59],
    },
  ];

  const strataPlanes = STRATA_DEFS.map((sd) => {
    const grp = new THREE.Group();
    const frame = buildSurveyRectFrame(0xffffff, 0.42);
    const perim = buildMaskContour(() => true, 0.02, 0xffffff, 0.14);
    const featContour = buildMaskContour(sd.contourFn, 0.06, sd.color, 0.88);
    const pVerts = [], pCols = [];
    for (let i = 0; i < N; i++) {
      const w = sd.pointFn(i);
      if (w <= 0.04) continue;
      pVerts.push(wx[i], 0.05, wz[i]);
      pCols.push(sd.tint[0] * w, sd.tint[1] * w, sd.tint[2] * w);
    }
    const pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute('position', new THREE.Float32BufferAttribute(pVerts, 3));
    pGeo.setAttribute('color', new THREE.Float32BufferAttribute(pCols, 3));
    const pts = new THREE.Points(
      pGeo,
      new THREE.PointsMaterial({ size: 2.3, sizeAttenuation: false, vertexColors: true, transparent: true, opacity: 0.9 })
    );
    grp.add(frame, perim, featContour, pts);
    grp.visible = false;
    explodedGroup.add(grp);
    return { def: sd, group: grp, frame, perim, featContour, pts };
  });

  // Borehole Columns (Page 02)
  const boreholeGroup = new THREE.Group();
  worldGroup.add(boreholeGroup);
  const DEPTH_SCALE = 1.50;

  const holeStems = [];
  samplesByCell.forEach((arr, ci) => {
    let maxD = 0.5;
    arr.forEach((s) => { if (s[3] > maxD) maxD = s[3]; });
    holeStems.push({ ci, maxD });
  });

  const stemLineGeo = new THREE.BufferGeometry();
  const stemPositions = new Float32Array(holeStems.length * 6);
  stemLineGeo.setAttribute('position', new THREE.BufferAttribute(stemPositions, 3));
  boreholeGroup.add(new THREE.LineSegments(stemLineGeo, new THREE.LineBasicMaterial({ color: 0xd0dbe7, transparent: true, opacity: 0.42 })));

  const sampleNodesMesh = new THREE.InstancedMesh(
    new THREE.BoxGeometry(0.68, 0.52, 0.68),
    new THREE.MeshBasicMaterial({}),
    D.samples.length
  );
  sampleNodesMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  for (let k = 0; k < D.samples.length; k++) {
    tmpColor.setHex(D.samples[k][4] === 1 ? 0xd84a62 : 0xeceae4);
    sampleNodesMesh.setColorAt(k, tmpColor);
  }
  boreholeGroup.add(sampleNodesMesh);
  boreholeGroup.visible = false;

  // 7x7 / 3x3 Stencil Reticle in 3D (Page 03)
  const stencil3D = (function buildStencilMesh() {
    const grp = new THREE.Group();
    const s3 = 1.62, s7 = 3.62;
    const v = [
      -s3, 0.8, -s3, s3, 0.8, -s3, s3, 0.8, -s3, s3, 0.8, s3, s3, 0.8, s3, -s3, 0.8, s3, -s3, 0.8, s3, -s3, 0.8, -s3,
      -s7, 0.5, -s7, s7, 0.5, -s7, s7, 0.5, -s7, s7, 0.5, s7, s7, 0.5, s7, -s7, 0.5, s7, -s7, 0.5, s7, -s7, 0.5, -s7,
    ];
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    grp.add(new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.92 })));
    grp.visible = false;
    worldGroup.add(grp);
    return grp;
  })();

  // Verified metadata & physical scales for all 15 RD-NCA input layers (from 09_数据清洗与图层/data/layer_catalogue.csv)
  const LAYER_CATALOG = {
    zone:                        { kind: 'zone',   srcEn: 'Arup 2021 Dwg 50',          srcZh: 'Arup 2021 图 50',             typeEn: 'Categorical · 4 zone channels',      typeZh: '类别变量 · 4 个分区通道' },
    d6_infilled:                 { kind: 'infill', srcEn: 'Arup 2019 PRA Dwg 6',       srcZh: 'Arup 2019 图 6',              typeEn: 'Binary (0/1)',                       typeZh: '二值变量 (0/1)' },
    d5_fuel_oil:                 { kind: 'binary', srcEn: 'Arup 2019 PRA Dwg 5',       srcZh: 'Arup 2019 图 5',              typeEn: 'Binary (0/1)',                       typeZh: '二值变量 (0/1)' },
    d6_landuse_any:              { kind: 'binary', srcEn: 'Arup 2019 PRA Dwg 6',       srcZh: 'Arup 2019 图 6',              typeEn: 'Binary (0/1)',                       typeZh: '二值变量 (0/1)' },
    d6_rail_1916:                { kind: 'binary', srcEn: 'Arup 2019 PRA Dwg 6',       srcZh: 'Arup 2019 图 6',              typeEn: 'Binary (0/1)',                       typeZh: '二值变量 (0/1)' },
    lidar_dtm_mean_mOD:          { kind: 'cont',   srcEn: 'EA LiDAR DTM (1 m)',        srcZh: '英国环境署 LiDAR (1 m)',       typeEn: 'Continuous · Ground elevation',      typeZh: '连续变量 · 地面高程', loEn: '1.0 m OD', hiEn: '5.1 m OD', loZh: '1.0 m OD', hiZh: '5.1 m OD' },
    ea_hld_dagenham_dock_dist_m: { kind: 'cont',   srcEn: 'EA Historic Landfill',      srcZh: '英国环境署历史填埋场目录',     typeEn: 'Continuous · Euclidean distance',    typeZh: '连续变量 · 平面距离', loEn: '0 m', hiEn: '321 m', loZh: '0 m', hiZh: '321 m' },
    d6_rail_1939:                { kind: 'binary', srcEn: 'Arup 2019 PRA Dwg 6',       srcZh: 'Arup 2019 图 6',              typeEn: 'Binary (0/1)',                       typeZh: '二值变量 (0/1)' },
    bb_excav_2_4m:               { kind: 'binary', srcEn: 'Balfour Beatty 1992 Dwg',   srcZh: 'Balfour Beatty 1992 年图',    typeEn: 'Binary (0/1)',                       typeZh: '二值变量 (0/1)' },
    d4_excav_depth_m:            { kind: 'cont',   srcEn: 'Arup 2019 PRA Dwg 4',       srcZh: 'Arup 2019 图 4',              typeEn: 'Ordinal · 6 depth classes',          typeZh: '有序变量 · 6 档开挖深度', loEn: '0 m', hiEn: '14 m (6 classes)', loZh: '0 m', hiZh: '14 m（6 档）' },
    lidar_dtm_range_m:           { kind: 'cont',   srcEn: 'EA LiDAR DTM (1 m)',        srcZh: '英国环境署 LiDAR (1 m)',       typeEn: 'Continuous · log10 in-cell relief',  typeZh: '连续变量 · 格内高差 (log10)', loEn: '0.01 m', hiEn: '3.82 m', loZh: '0.01 m', hiZh: '3.82 m' },
    bb_fill_age:                 { kind: 'cont',   srcEn: 'Balfour Beatty 1992 Dwg',   srcZh: 'Balfour Beatty 1992 年图',    typeEn: 'Ordinal · 4 reclamation stages',     typeZh: '有序变量 · 4 期围垦年代', loEn: 'Unclassified / 1721', hiEn: 'Post-1940', loZh: '未分级 / 1721', hiZh: '1940 年后' },
    d5_station_structure:        { kind: 'binary', srcEn: 'Arup 2019 PRA Dwg 5',       srcZh: 'Arup 2019 图 5',              typeEn: 'Binary (0/1)',                       typeZh: '二值变量 (0/1)' },
    d6_landuse:                  { kind: 'cont',   srcEn: 'Arup 2019 PRA Dwg 6',       srcZh: 'Arup 2019 图 6',              typeEn: 'Categorical · 8 land-use channels',  typeZh: '类别变量 · 8 个历史用地通道', loEn: 'None', hiEn: '8 classes (1864–1991)', loZh: '无记录', hiZh: '8 类历史工业用地' },
    ll2005_dist_tank_label_m:    { kind: 'cont',   srcEn: 'OS Land-Line.Plus (2005)',  srcZh: 'OS Land-Line.Plus (2005)',    typeEn: 'Continuous · Distance to Tank label', typeZh: '连续变量 · 到储罐标注距离', loEn: '0.6 m', hiEn: '163 m', loZh: '0.6 m', hiZh: '163 m' },
  };
  const ZONE_P1_RGB = [
    [0.31, 0.39, 0.49], // North: cool slate
    [0.44, 0.47, 0.52], // Central: architectural pewter
    [0.72, 0.58, 0.39], // Texaco: warm sandstone
    [0.21, 0.62, 0.52], // Dagenham Breach: mineral verdigris-slate
  ];
  const ZONE_P1_HEX = ['#4f637d', '#707885', '#b89463', '#369e85'];

  // Section A–A' Delicate Translucent 3D Architectural Glass Slice Plane (Page 04)
  const section3DBar = (function buildSectionBar() {
    const grp = new THREE.Group();
    const idxs = D.section.cell_indices;
    const iW = idxs[0], iE = idxs[idxs.length - 1];
    const x0 = wx[iW] - 0.5, x1 = wx[iE] + 0.5, zSec = wz[iW];
    const len = x1 - x0, cx = 0.5 * (x0 + x1), h = 3.2;

    // Subtle frosted vertical slice sheet rising from the row-75 transect
    const planeGeo = new THREE.PlaneGeometry(len, h);
    const planeMat = new THREE.MeshBasicMaterial({
      color: 0xeceae4,
      transparent: true,
      opacity: 0.06,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    const planeMesh = new THREE.Mesh(planeGeo, planeMat);
    planeMesh.position.set(cx, 0.4 + h * 0.5, zSec);
    grp.add(planeMesh);

    // Fine 1px perimeter hairline on the vertical slice plane (matches strataPlanes & survey frame)
    const v = [
      x0, 0.4, zSec, x0, 0.4 + h, zSec,
      x1, 0.4, zSec, x1, 0.4 + h, zSec,
      x0, 0.4 + h, zSec, x1, 0.4 + h, zSec,
    ];
    const lGeo = new THREE.BufferGeometry();
    lGeo.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    grp.add(new THREE.LineSegments(lGeo, new THREE.LineBasicMaterial({ color: 0xeceae4, transparent: true, opacity: 0.28 })));

    grp.visible = false;
    trayUpperGroup.add(grp);
    return { group: grp, x0, x1, zSec, topY: 0.4 + h };
  })();

  const hoverCursor = (function buildHoverCursor() {
    const s = 0.52;
    const v = [-s, 0.6, -s, s, 0.6, -s, s, 0.6, -s, s, 0.6, s, s, 0.6, s, -s, 0.6, s, -s, 0.6, s, -s, 0.6, -s];
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    const m = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0xffffff }));
    m.visible = false;
    worldGroup.add(m);
    return m;
  })();

  // -----------------------------------------------------------------------
  // 6. Top 15 Layer Bar Spectrum, Monochrome SVG Icons & Transport Controls
  // -----------------------------------------------------------------------
  const ICO_PLAY  = '<svg viewBox="0 0 14 14" width="11" height="11" fill="currentColor"><path d="M3.5 2.4l8.2 4.6-8.2 4.6z"/></svg>';
  const ICO_PAUSE = '<svg viewBox="0 0 14 14" width="11" height="11" fill="currentColor"><rect x="3" y="2.5" width="2.6" height="9" rx="0.6"/><rect x="8.4" y="2.5" width="2.6" height="9" rx="0.6"/></svg>';
  const ICO_ZERO  = '<svg viewBox="0 0 14 14" width="11" height="11" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 2.8v8.4"/><path d="M10.8 3.2L5.5 7l5.3 3.8"/></svg>';
  const ICO_PREV  = '<svg viewBox="0 0 14 14" width="11" height="11" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9.2 3L4.8 7l4.4 4"/></svg>';
  const ICO_STEP  = '<svg viewBox="0 0 14 14" width="11" height="11" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3.2 3.2L8.5 7l-5.3 3.8"/><path d="M11 2.8v8.4"/></svg>';

  const elNavTabs = document.getElementById('nav-tabs');
  const navTabBtns = PAGES.map((P, idx) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'nav-tab' + (idx === 0 ? ' active' : '');
    btn.innerHTML = `<span class="nt-idx">${P.id}</span><span class="nt-lbl"></span>`;
    btn.addEventListener('click', () => goToPage(idx, 0));
    elNavTabs.appendChild(btn);
    return btn;
  });

  const btnPrev = document.getElementById('btn-prev');
  const btnNext = document.getElementById('btn-next');
  const btnPlay = document.getElementById('btn-play');
  const btnAutoNext = document.getElementById('btn-autonext');
  const btnLang = document.getElementById('btn-lang');
  const btnResetCam = document.getElementById('btn-reset-cam');
  const btnCloseSec = document.getElementById('btn-close-sec');
  const scrubberWrap = document.getElementById('scrubber-wrap');
  const scrubberFill = document.getElementById('scrubber-fill');
  const scrubberHead = document.getElementById('scrubber-head');
  const timeReadout = document.getElementById('time-readout');
  const elHoverTip = document.getElementById('hover-tip');

  function stopCAStepping() {
    state.ca.stepping = false;
    if (state.ca.stepTimer) {
      clearInterval(state.ca.stepTimer);
      state.ca.stepTimer = null;
    }
  }

  function enterManualCA() {
    state.ca.manual = true;
    setPlaying(false);
  }

  function setCAViewMode(topFlag) {
    state.ca.topView = topFlag;
    state.userOrbitOffset.theta = 0;
    state.userOrbitOffset.phi = 0;
    state.userOrbitOffset.distScale = 1.0;
    if (topFlag) {
      tweenCameraTo({ theta: 0.0, phi: 0.06, dist: 244, target: [0, 0, -2] }, 0.8);
    } else {
      tweenCameraTo(PAGES[3].cam, 0.8);
    }
  }

  function setPlaying(flag) {
    state.playing = flag;
    if (flag) {
      state.ca.manual = false;
      stopCAStepping();
      if (state.page === 1 && state.p1Layer !== -1) {
        state.p1Layer = -1;
        refreshStaticHUD();
      }
    }
    clearAutoAdvance();
    btnPlay.innerHTML = state.playing
      ? `${ICO_PAUSE}<span>${T('暂停', 'Pause')}</span>`
      : `${ICO_PLAY}<span>${T('播放', 'Play')}</span>`;
  }

  function clearAutoAdvance() {
    if (state.autoAdvanceTimer) {
      clearTimeout(state.autoAdvanceTimer);
      state.autoAdvanceTimer = null;
    }
  }

  btnPrev.addEventListener('click', () => goToPage((state.page + PAGES.length - 1) % PAGES.length, 0));
  btnNext.addEventListener('click', () => goToPage((state.page + 1) % PAGES.length, 0));
  btnPlay.addEventListener('click', () => {
    const dur = PAGES[state.page].dur;
    if (!state.playing && state.t >= dur - 0.05) state.t = 0;
    setPlaying(!state.playing);
  });

  btnAutoNext.addEventListener('click', () => {
    state.autoNext = !state.autoNext;
    clearAutoAdvance();
    updateSwitchLabels();
  });

  btnLang.addEventListener('click', () => {
    state.lang = state.lang === 'zh' ? 'en' : 'zh';
    document.documentElement.lang = state.lang === 'zh' ? 'zh-CN' : 'en';
    updateSwitchLabels();
    refreshStaticHUD();
    refreshDynamicHUD();
    renderSectionSVG();
  });

  btnResetCam.addEventListener('click', () => {
    if (state.page === 3) setCAViewMode(false);
    gsap.to(state.userOrbitOffset, { theta: 0, phi: 0, distScale: 1.0, duration: 0.7, ease: 'power2.out' });
  });

  if (btnCloseSec) {
    btnCloseSec.addEventListener('click', () => {
      clearAutoAdvance();
      setPlaying(false);
      state.t = 3.0;
      refreshDynamicHUD();
    });
  }

  function scrubFromEvent(ev) {
    const rect = scrubberWrap.getBoundingClientRect();
    const u = clamp01((ev.clientX - rect.left) / Math.max(1, rect.width));
    clearAutoAdvance();
    state.ca.manual = false;
    stopCAStepping();
    state.t = u * PAGES[state.page].dur;
    refreshDynamicHUD();
  }

  let isScrubbing = false;
  scrubberWrap.addEventListener('pointerdown', (ev) => {
    isScrubbing = true;
    scrubberWrap.setPointerCapture(ev.pointerId);
    scrubFromEvent(ev);
  });
  scrubberWrap.addEventListener('pointermove', (ev) => {
    if (isScrubbing) scrubFromEvent(ev);
  });
  scrubberWrap.addEventListener('pointerup', () => {
    isScrubbing = false;
  });

  window.addEventListener('keydown', (ev) => {
    if (ev.code === 'Space') {
      ev.preventDefault();
      if (state.page === 3 && state.ca.manual) toggleManualCAPlay();
      else btnPlay.click();
    } else if (ev.code === 'ArrowRight') {
      if (state.page === 3 && state.ca.manual) {
        stopCAStepping();
        setManualCAStep(Math.min(state.ca.maxSteps, state.ca.step + 1));
      } else {
        goToPage((state.page + 1) % PAGES.length, 0);
      }
    } else if (ev.code === 'ArrowLeft') {
      if (state.page === 3 && state.ca.manual) {
        stopCAStepping();
        setManualCAStep(Math.max(0, state.ca.step - 1));
      } else {
        goToPage((state.page + PAGES.length - 1) % PAGES.length, 0);
      }
    }
  });

  function updateSwitchLabels() {
    navTabBtns.forEach((b, i) => {
      b.querySelector('.nt-lbl').textContent = state.lang === 'zh' ? PAGES[i].tabZh : PAGES[i].tabEn;
      b.classList.toggle('active', i === state.page);
    });
    btnPlay.innerHTML = state.playing
      ? `${ICO_PAUSE}<span>${T('暂停', 'Pause')}</span>`
      : `${ICO_PLAY}<span>${T('播放', 'Play')}</span>`;
    btnAutoNext.textContent = state.autoNext
      ? T('自动翻页: 开', 'Auto-next: On')
      : T('自动翻页: 关', 'Auto-next: Off');
    btnAutoNext.classList.toggle('on', state.autoNext);
    btnLang.textContent = state.lang === 'zh' ? '中文 · EN' : 'EN · 中文';
    btnResetCam.textContent = T('复位视角', 'Reset View');
    if (btnCloseSec) btnCloseSec.textContent = T('返回平面图', 'Back to Map');
  }

  // -----------------------------------------------------------------------
  // 7. Camera & Hover Tooltip
  // -----------------------------------------------------------------------
  const camRig = {
    theta: PAGES[0].cam.theta,
    phi: PAGES[0].cam.phi,
    dist: PAGES[0].cam.dist,
    tx: PAGES[0].cam.target[0],
    ty: PAGES[0].cam.target[1],
    tz: PAGES[0].cam.target[2],
  };

  function tweenCameraTo(camSpec, durSec) {
    gsap.to(camRig, {
      theta: camSpec.theta,
      phi: camSpec.phi,
      dist: camSpec.dist,
      tx: camSpec.target[0],
      ty: camSpec.target[1],
      tz: camSpec.target[2],
      duration: durSec,
      ease: 'power2.inOut',
      overwrite: true,
    });
  }

  function applyCamera() {
    const isTop = state.page === 3 && state.ca.topView;
    const sway = isTop ? 0 : Math.sin(performance.now() * 0.00018) * 0.018;
    const th = camRig.theta + state.userOrbitOffset.theta + sway;
    const ph = Math.max(0.04, Math.min(1.36, camRig.phi + state.userOrbitOffset.phi));
    const d = camRig.dist * state.userOrbitOffset.distScale;
    const sinPhi = Math.sin(ph);
    camera.position.set(
      camRig.tx + d * sinPhi * Math.sin(th),
      camRig.ty + d * Math.cos(ph),
      camRig.tz + d * sinPhi * Math.cos(th)
    );
    camera.lookAt(camRig.tx, camRig.ty, camRig.tz);
  }

  const raycaster = new THREE.Raycaster();
  const pointerNDC = new THREE.Vector2();
  let dragging = false;
  let dragStart = { x: 0, y: 0, th: 0, ph: 0 };

  renderer.domElement.addEventListener('pointerdown', (ev) => {
    dragging = true;
    dragStart = { x: ev.clientX, y: ev.clientY, th: state.userOrbitOffset.theta, ph: state.userOrbitOffset.phi };
  });

  window.addEventListener('pointerup', (ev) => {
    if (dragging) {
      const moved = Math.hypot(ev.clientX - dragStart.x, ev.clientY - dragStart.y);
      dragging = false;
      if (moved < 5 && state.hoverCell >= 0 && G.soil[state.hoverCell] === 1) {
        state.focusCell = state.hoverCell;
        refreshDynamicHUD();
      }
    }
  });

  renderer.domElement.addEventListener('pointerleave', () => {
    state.hoverCell = -1;
    hoverCursor.visible = false;
    elHoverTip.style.display = 'none';
  });

  renderer.domElement.addEventListener('pointermove', (ev) => {
    const rect = renderer.domElement.getBoundingClientRect();
    pointerNDC.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
    pointerNDC.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;

    if (dragging) {
      elHoverTip.style.display = 'none';
      state.userOrbitOffset.theta = dragStart.th - (ev.clientX - dragStart.x) * 0.0055;
      state.userOrbitOffset.phi = Math.max(-0.65, Math.min(0.45, dragStart.ph - (ev.clientY - dragStart.y) * 0.0045));
      return;
    }

    raycaster.setFromCamera(pointerNDC, camera);
    const targets = [];
    if (trayUpperGroup.visible) targets.push(trayUpper);
    if (trayDeepGroup.visible) targets.push(trayDeep);
    const hits = raycaster.intersectObjects(targets, false);
    if (hits.length > 0 && hits[0].instanceId !== undefined) {
      const ci = hits[0].instanceId;
      state.hoverCell = ci;
      const trayY = hits[0].object === trayDeep ? trayDeepGroup.position.y : trayUpperGroup.position.y;
      hoverCursor.position.set(wx[ci], trayY + 0.45, wz[ci]);
      hoverCursor.visible = true;
      showHoverTooltip(ev.clientX, ev.clientY, ci);
    } else {
      state.hoverCell = -1;
      hoverCursor.visible = false;
      elHoverTip.style.display = 'none';
    }
  });

  renderer.domElement.addEventListener(
    'wheel',
    (ev) => {
      ev.preventDefault();
      state.userOrbitOffset.distScale = Math.max(0.5, Math.min(1.6, state.userOrbitOffset.distScale * (ev.deltaY > 0 ? 1.07 : 0.93)));
    },
    { passive: false }
  );

  function formatOutcomeVal(outcomeKey, val) {
    const om = OUTCOME_META[outcomeKey];
    if (!om.isConc) return val.toFixed(2);
    const mg = Math.pow(10, val);
    return (mg >= 100 ? Math.round(mg).toLocaleString('en-US') : mg.toPrecision(3)) + ' mg/kg';
  }

  function formatCellShortVal(outcomeKey, val) {
    const om = OUTCOME_META[outcomeKey];
    if (!om.isConc) return val.toFixed(2);
    const mg = Math.pow(10, val);
    if (mg >= 1000) return (mg / 1000).toFixed(1) + 'k';
    if (mg >= 10) return String(Math.round(mg));
    return mg.toFixed(1);
  }

  function showHoverTooltip(mx, my, ci) {
    const rRaw = G.r[ci] + D.meta.r_min, cRaw = G.c[ci] + D.meta.c_min;
    const zName = state.lang === 'zh' ? ZONE_NAMES_ZH[G.zone[ci]] : ZONE_NAMES_EN[G.zone[ci]];
    const infTxt = G.infill[ci]
      ? T('历史回填范围内', 'Inside mapped infill')
      : G.margin[ci]
      ? T('Breach 分区边缘', 'Breach margin')
      : T('历史回填范围外', 'Outside mapped infill');

    const simAct = getCASimulation(state.page === 3 ? state.ca.horizon : 'deep_gt_1m', state.page === 3 ? state.ca.variant : 'nca');
    const k = state.page === 3 ? state.ca.step : 16;
    const outKey = state.page === 3 ? state.ca.outcome : 'lev_ge_medium';
    const v = simAct.readout[(k * N + ci) * NT + OUTCOME_META[outKey].j];
    const smps = samplesByCell.get(ci);
    const holeTxt = smps && smps.length
      ? `${locByCell.get(ci)?.holes || smps[0][1]} (${smps.length} ${T('份样品', 'samples')})`
      : T('无取样记录', 'Unsampled');

    let thirdLine = `${state.lang === 'zh' ? OUTCOME_META[outKey].zh : OUTCOME_META[outKey].en}: <strong>${formatOutcomeVal(outKey, v)}</strong>`;
    if (state.page === 1 && state.p1Layer >= 0) {
      const L = D.layers[state.p1Layer];
      const cat = LAYER_CATALOG[L.key];
      const rawU8 = layerVals[state.p1Layer][ci];
      let lvTxt = '';
      if (cat.kind === 'zone') lvTxt = zName;
      else if (cat.kind === 'infill' || cat.kind === 'binary') lvTxt = rawU8 > 127 ? T('是 (1)', 'Yes (1)') : T('否 (0)', 'No (0)');
      else if (L.key === 'lidar_dtm_mean_mOD') lvTxt = `${dtmM[ci].toFixed(2)} m OD`;
      else lvTxt = `${(rawU8 / 255).toFixed(2)} (0–1)`;
      thirdLine = `${state.lang === 'zh' ? L.zh : L.en}: <strong>${lvTxt}</strong>`;
    }

    elHoverTip.innerHTML =
      `<strong>R${String(rRaw).padStart(3, '0')}C${String(cRaw).padStart(3, '0')}</strong> · ${zName}<br>` +
      `${infTxt} · ${holeTxt}<br>` +
      thirdLine;
    elHoverTip.style.display = 'block';
    elHoverTip.style.left = `${Math.min(window.innerWidth - 330, mx + 16)}px`;
    elHoverTip.style.top = `${Math.max(70, my - 28)}px`;
  }

  // -----------------------------------------------------------------------
  // 8. Page 03 CA Step Timeline & Manual Stepping
  //    Auto-play shows Causal Sequence ONLY (NO misleading Seeds-Only wave!):
  //      0.0 - 4.5s: Highlight Site Zone & Mapped Historical Infill layers on Step 0 grid
  //      4.5 - 16.0s: Step 0 -> 16 RD-NCA evolution (infill rises 0.35->0.62, margin drops 0.35->0.23)
  //      16.0 - 21.0s: Hold converged Step 16 for reading
  // -----------------------------------------------------------------------
  function setManualCAStep(k) {
    const prev = state.ca.step;
    state.ca.step = Math.max(0, Math.min(state.ca.maxSteps, k));
    if (state.ca.step !== prev) state.ca.stepFlashMs = performance.now();
    refreshDynamicHUD();
  }

  function toggleManualCAPlay() {
    enterManualCA();
    if (state.ca.stepping) {
      stopCAStepping();
      refreshDynamicHUD();
      return;
    }
    if (state.ca.step >= state.ca.maxSteps) {
      state.ca.step = 0;
      state.ca.animStep = 0;
      state.ca.stepFlashMs = performance.now();
    }
    state.ca.stepping = true;
    state.ca.stepTimer = setInterval(() => {
      if (state.ca.step >= state.ca.maxSteps) {
        stopCAStepping();
        refreshDynamicHUD();
        return;
      }
      setManualCAStep(state.ca.step + 1);
    }, 520);
    refreshDynamicHUD();
  }

  function syncAutoCATimeline(t) {
    if (state.ca.manual) {
      state.ca.layerPulse = 0;
      return;
    }
    state.ca.variant = 'nca';

    if (t < 3.8) {
      // Phase 1: Highlight Site Zone & Mapped Historical Infill layers entering Step 0 cells
      if (state.ca.horizon !== 'deep_gt_1m') state.ca.horizon = 'deep_gt_1m';
      state.ca.layerPulse = Math.sin(clamp01(t / 3.6) * Math.PI);
      if (state.ca.step !== 0) {
        state.ca.step = 0;
        state.ca.animStep = 0;
      }
    } else if (t < 18.8) {
      // Phase 2: Below 1.0 m Step 0 -> 16 evolution (0.62 inside infill vs 0.23 in Breach margin)
      if (state.ca.horizon !== 'deep_gt_1m') {
        state.ca.horizon = 'deep_gt_1m';
        state.ca.stepFlashMs = performance.now();
      }
      state.ca.layerPulse = 0;
      const nextStep = Math.min(16, Math.floor(((t - 3.8) / 10.6) * 16) + 1);
      if (nextStep !== state.ca.step) {
        state.ca.step = nextStep;
        state.ca.stepFlashMs = performance.now();
      }
    } else {
      // Phase 3 (18.8 - 24.0s): Switch to Upper 0–1.0 m converged Step 16 to show uniform 0.11 contrast!
      state.ca.layerPulse = 0;
      if (state.ca.horizon !== 'shallow_0_1m') {
        state.ca.horizon = 'shallow_0_1m';
        state.ca.step = 16;
        state.ca.animStep = 16;
        state.ca.stepFlashMs = performance.now();
      } else if (state.ca.step !== 16) {
        state.ca.step = 16;
        state.ca.animStep = 16;
      }
    }
  }

  // -----------------------------------------------------------------------
  // 9. Five-Page Academic Prose & Visual Modules (Humanizer-zh + Paper v2)
  // -----------------------------------------------------------------------
  const elKicker = document.getElementById('page-kicker');
  const elTitle = document.getElementById('page-title');
  const elSummary = document.getElementById('page-summary');
  const elContextPills = document.getElementById('context-pills');
  const elMetricStrip = document.getElementById('metric-strip');
  const elRightStage = document.getElementById('right-stage');
  const elTopTelemetry = document.getElementById('top-telemetry');
  const elSectionDrawer = document.getElementById('section-drawer');
  const elLeaderSvg = document.getElementById('leader-svg');
  const elReticleLayer = document.getElementById('reticle-layer');

  const activeReticles = {};
  function buildReticle(key, colorCls, headTxt, valTxt, offsetX, offsetY) {
    const tag = document.createElement('div');
    tag.className = `reticle-tag ${colorCls}`;
    tag.innerHTML =
      `<div class="reticle-box"><span></span></div>` +
      `<div class="reticle-card" style="left:${offsetX}px;top:${offsetY}px">` +
      `<div class="rc-head">${headTxt}</div><div class="rc-val">${valTxt}</div></div>`;
    elReticleLayer.appendChild(tag);
    activeReticles[key] = { el: tag, ox: offsetX, oy: offsetY };
  }

  function goToPage(idx, startTime) {
    clearAutoAdvance();
    stopCAStepping();
    state.page = idx;
    state.t = startTime || 0;
    state.p1Layer = -1;
    state.ca.manual = false;
    state.ca.topView = false;
    state.ca.step = 0;
    state.ca.animStep = 0;
    state.ca.layerPulse = 0;
    elRightStage.classList.toggle('top-align', idx === 0 || idx === 1 || idx === 3);
    state.userOrbitOffset.theta = 0;
    state.userOrbitOffset.phi = 0;
    state.userOrbitOffset.distScale = 1.0;
    tweenCameraTo(PAGES[idx].cam, 1.0);
    updateSwitchLabels();
    refreshStaticHUD();
    refreshDynamicHUD();
  }

  function buildLeadProfileSVG() {
    const panels = [
      { id: 'TP052', pts: D.profiles.TP052.pts, xOff: 0 },
      { id: 'BH037', pts: D.profiles.BH037.pts, xOff: 184 },
    ];
    const pW = 176, pH = 128, padL = 22, padR = 62, padT = 22, padB = 18;
    const wAx = pW - padL - padR, hAx = pH - padT - padB;
    const xLog = (pb) => {
      const lv = Math.log10(Math.max(10, Math.min(20000, pb)));
      return padL + ((lv - 1.0) / (Math.log10(20000) - 1.0)) * wAx;
    };
    const yDep = (dm) => padT + (Math.min(13.0, Math.max(0, dm)) / 13.0) * hAx;

    let out = `<svg viewBox="0 0 362 ${pH}" style="width:100%;height:${pH}px;display:block;margin-top:4px">`;
    panels.forEach((P) => {
      const gx = P.xOff;
      const xC4 = xLog(1300).toFixed(1);
      const y1m = yDep(1.0).toFixed(1);
      out += `<g transform="translate(${gx},0)">`;
      out += `<text x="${padL}" y="12" fill="#eceae4" font-size="10.5" font-weight="600" font-family="CascadiaMonoLocal, monospace">${P.id}</text>`;
      out += `<rect x="${padL}" y="${padT}" width="${wAx}" height="${(Number(y1m) - padT).toFixed(1)}" fill="rgba(236,234,228,0.10)" />`;
      out += `<line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + hAx}" stroke="rgba(236,234,228,0.28)" />`;
      out += `<line x1="${padL}" y1="${padT + hAx}" x2="${padL + wAx}" y2="${padT + hAx}" stroke="rgba(236,234,228,0.28)" />`;
      out += `<line x1="${xC4}" y1="${padT}" x2="${xC4}" y2="${padT + hAx}" stroke="#d84a62" stroke-width="1" stroke-dasharray="3,2" />`;
      [0, 4, 8, 12].forEach((dm) => {
        const yy = yDep(dm).toFixed(1);
        out += `<text x="${padL - 4}" y="${(Number(yy) + 3).toFixed(1)}" fill="#a3a9b5" font-size="8.8" font-family="CascadiaMonoLocal, monospace" text-anchor="end">${dm}</text>`;
      });
      let prevLblY = -Infinity;
      P.pts.forEach((pt) => {
        const xx = xLog(pt.Pb);
        const yy = yDep(pt.depth_m);
        const hi = pt.exc_Pb;
        const dStr = Number.isInteger(pt.depth_m) ? `${pt.depth_m}.0` : String(pt.depth_m);
        const pbStr = Math.round(pt.Pb).toLocaleString('en-US');
        out += `<line x1="${padL}" y1="${yy.toFixed(1)}" x2="${xx.toFixed(1)}" y2="${yy.toFixed(1)}" stroke="rgba(236,234,228,0.45)" stroke-width="1" />`;
        out += `<circle cx="${xx.toFixed(1)}" cy="${yy.toFixed(1)}" r="${hi ? 3.2 : 2.7}" fill="${hi ? '#d84a62' : '#eceae4'}" stroke="#090b0f" stroke-width="0.8" />`;
        const ty = Math.max(prevLblY + 13.5, yy + 3.0);
        prevLblY = ty;
        out += `<text x="${(xx + 4.5).toFixed(1)}" y="${ty.toFixed(1)}" fill="${hi ? '#f5b4bf' : '#eceae4'}" font-size="8.5" font-family="CascadiaMonoLocal, monospace">${dStr}m: ${pbStr}</text>`;
      });
      out += `<text x="${padL}" y="${pH - 3}" fill="#666d7a" font-size="8.5" font-family="CascadiaMonoLocal, monospace">10</text>`;
      out += `<text x="${xC4}" y="${pH - 3}" fill="#d84a62" font-size="8.5" font-family="CascadiaMonoLocal, monospace" text-anchor="middle">1,300</text>`;
      out += `</g>`;
    });
    out += `</svg>`;
    return out;
  }
  function setKicker(idxStr, labelStr) {
    elKicker.innerHTML =
      `<span class="kicker-idx">${idxStr}</span>` +
      `<span>${labelStr}</span>` +
      `<span class="kicker-rule"></span>`;
  }

  function refreshStaticHUD() {
    document.getElementById('sys-eyebrow').innerHTML =
      `<span class="brand-mark">BARKING REACH</span>` +
      `<span class="brand-sep"></span>` +
      `<span class="brand-title">${T('人工填土地层与公园土方计算设计', 'Made-Ground Stratigraphy and Park Earthworks')}</span>`;
    document.getElementById('sys-sub').textContent = T(
      '5 m 网格 · 6,828 个土体元胞 (17.07 公顷) · 15 个构筑物元胞 · CDRF 2027',
      '5 m grid · 6,828 soil cells (17.07 ha) · 15 structure cells · CDRF 2027'
    );

    elContextPills.innerHTML = '';
    elReticleLayer.innerHTML = '';
    elLeaderSvg.innerHTML = '';
    elMetricStrip.className = 'metric-strip';
    Object.keys(activeReticles).forEach((k) => delete activeReticles[k]);

    // Exact horizon badges (NEVER writes "深层历史回填" for the entire >1.0 m interval)
    const bUp = document.createElement('div');
    bUp.className = 'tray-badge';
    bUp.id = 'badge-tray-up';
    bUp.style.opacity = '0';
    bUp.textContent = T('上部 0–1.0 m (n = 91)', 'Upper 0–1.0 m (n = 91)');
    const bDp = document.createElement('div');
    bDp.className = 'tray-badge deep';
    bDp.id = 'badge-tray-dp';
    bDp.style.opacity = '0';
    bDp.textContent = T('1.0 m 以下 (n = 69)', 'Below 1.0 m (n = 69)');
    elReticleLayer.appendChild(bUp);
    elReticleLayer.appendChild(bDp);

    if (state.page === 0) {
      setKicker('00', T('研究场地与公园情景', 'Site and Park Scenario'));
      elTitle.textContent = T('人工填土地层与填筑历史', 'Made-Ground Stratigraphy and Fill History');
      elSummary.textContent = T(
        '原 Barking 电站场地留有最厚达 15 m 的人工填土。2021 年商业方案原拟封闭 88% 的场地，本研究设定 17.07 公顷非封闭公园情景，探讨分层材料信息对竖向与覆土决策的作用。',
        'Up to 15 m of made ground underlies the former Barking Power Station. Whereas a 2021 commercial scheme would have sealed 88% of the site, this study examines a 17.07 ha unsealed park scenario.'
      );
      elMetricStrip.innerHTML = `
        <div class="m-item"><span class="m-num">6,828</span><span class="m-lbl">${T('土体元胞 (17.07 公顷)', 'Soil cells (17.07 ha)')}</span></div>
        <div class="m-item"><span class="m-num">98.1%</span><span class="m-lbl">${T('无取样记录元胞', 'Unsampled grid cells')}</span></div>
        <div class="m-item"><span class="m-num">${D.meta.dtm_min.toFixed(1)}–${D.meta.dtm_max.toFixed(1)} m</span><span class="m-lbl">${T('现状地面高程 (OD)', 'Ground elevation (OD)')}</span></div>
      `;
      elRightStage.innerHTML = `
        <div class="tele-block">
          <div class="tele-head"><span>${T('场地分区与图例（图 1a）', 'Site Zones and Map Key (Fig. 1a)')}</span><span class="th-tag">5 m × 5 m · N ↑</span></div>
          <div class="legend-list">
            <div class="leg-row"><span class="leg-swatch" style="background:var(--infill)"></span><span>${T('历史回填范围（1,179 个元胞，Arup 2019）', 'Mapped historical infill (1,179 cells, Arup 2019)')}</span></div>
            <div class="leg-row"><span class="leg-swatch" style="background:var(--margin)"></span><span>${T('Breach 分区内回填范围外（218 个元胞）', 'Dagenham Breach margin outside infill (218 cells)')}</span></div>
            <div class="leg-row"><span class="leg-swatch" style="background:#384252;border:1px solid rgba(236,234,228,0.22)"></span><span>${T('历史回填范围外（北区、中区、Texaco 区：5,431 格）', 'Outside mapped infill (North, Central, Texaco: 5,431)')}</span></div>
            <div class="leg-row"><span class="leg-swatch" style="background:#bcc3ce;border:1px solid #eceae4"></span><span>${T('构筑物（15 个元胞，中区泵房遗存）', 'Structure (15 cells)')}</span></div>
            <div class="leg-row"><span class="leg-line" style="border-top-color:#d4dae3"></span><span>${T('场地分区界线（4 个分区已标于图面）', 'Zone boundary (4 zones labelled on map)')}</span></div>
          </div>
        </div>
      `;
      zoneCentroids.forEach((zc) => {
        const zDiv = document.createElement('div');
        zDiv.className = 'zone-map-lbl' + (zc.zId === 3 ? ' breach' : '');
        zDiv.id = `zlbl-${zc.zId}`;
        zDiv.textContent = state.lang === 'zh' ? ZONE_NAMES_ZH[zc.zId] : ZONE_NAMES_EN[zc.zId];
        elReticleLayer.appendChild(zDiv);
      });
    } else if (state.page === 1) {
      setKicker('01', T('档案与地形图层', 'Archival and Terrain Layers'));
      elTitle.textContent = T('围垦过程与历史回填边界', 'Reclamation Stages and Mapped Infill');
      elSummary.textContent = T(
        '场地自 1721 年起分四期围垦，叠加电站设施、铁路与油罐遗存。档案图纸与地形资料编码为 15 个网格图层（23 个输入通道），点击右侧任一图层可在网格上检视其空间分布。',
        'Four reclamation stages since 1721, power-station structures, railways, and fuel depots were encoded into 15 grid layers (23 channels). Click any layer on the right to inspect its 5 m spatial distribution.'
      );
      elMetricStrip.innerHTML = `
        <div class="m-item"><span class="m-num">15</span><span class="m-lbl">${T('档案与地形图层', 'Archival & terrain layers')}</span></div>
        <div class="m-item"><span class="m-num infill">1,179</span><span class="m-lbl">${T('历史回填范围元胞', 'Mapped infill cells')}</span></div>
        <div class="m-item"><span class="m-num margin">218</span><span class="m-lbl">${T('Breach 回填外边缘元胞', 'Breach margin cells')}</span></div>
      `;

      const layerBtnsHtml = D.layers.map((L, idx) => {
        // Zero-anchored importance bar: zero axis at 10% of the track, positive values extend right
        // (0.0205 = full 90%), negative values extend left from the axis.
        const span = (Math.min(Math.abs(L.imp), 0.0205) / 0.0205) * 90;
        const barStyle = L.imp >= 0
          ? `left:10%;width:${Math.max(span, L.imp > 0 ? 1.2 : 0).toFixed(2)}%`
          : `right:90%;width:${span.toFixed(2)}%`;
        const barCls = L.imp < 0 ? 'neg' : L.key === 'd6_infilled' ? 'infill' : L.key === 'zone' ? 'zone' : '';
        const impTxt = String(L.imp_str).replace('-', '\u2212');
        const isAct = state.p1Layer === idx;
        const isTop = idx < 2;
        return (
          `<button type="button" class="p1-lrow ${isAct ? 'active' : ''} ${isTop ? 'top-imp' : ''}" data-lidx="${idx}">` +
          `<span class="p1-lnum">${String(idx + 1).padStart(2, '0')}</span>` +
          `<span class="p1-lname">${state.lang === 'zh' ? L.zh : L.en}</span>` +
          `<span class="p1-lbar-track"><span class="p1-lbar-zero"></span><span class="p1-lbar-fill ${barCls}" style="${barStyle}"></span></span>` +
          `<span class="p1-limp">${impTxt}</span>` +
          `</button>`
        );
      }).join('');

      let detailHtml = '';
      if (state.p1Layer < 0) {
        detailHtml = `
          <div style="color:var(--fg);font-weight:500;margin-bottom:5px">${T('当前画面：五类档案图层三维叠合总览', 'Active View: 5-Group Exploded Archival Stack')}</div>
          <div class="inline-key-grid">
            <div class="ik-item"><span class="leg-swatch" style="background:var(--infill)"></span><span>${T('历史回填范围 (1,179 格)', 'Mapped infill (1,179)')}</span></div>
            <div class="ik-item"><span class="leg-swatch" style="background:var(--margin)"></span><span>${T('Breach 边缘带 (218 格)', 'Breach margin (218)')}</span></div>
          </div>
        `;
      } else {
        const L = D.layers[state.p1Layer];
        const cat = LAYER_CATALOG[L.key];
        const arr = layerVals[state.p1Layer];
        let yesCnt = 0;
        for (let i = 0; i < N; i++) {
          if (G.soil[i] === 1 && arr[i] > 127) yesCnt++;
        }
        const metaLine = `${T('来源', 'Source')}: <strong style="color:var(--fg)">${state.lang === 'zh' ? cat.srcZh : cat.srcEn}</strong> · ${state.lang === 'zh' ? cat.typeZh : cat.typeEn}`;
        let keyLine = '';
        if (cat.kind === 'zone') {
          keyLine = `<div class="inline-key-grid" style="margin-top:6px">` +
            ZONE_P1_HEX.map((hx, zId) => `<div class="ik-item"><span class="leg-swatch" style="background:${hx}"></span><span>${state.lang === 'zh' ? ZONE_NAMES_ZH[zId] : ZONE_NAMES_EN[zId]}</span></div>`).join('') +
            `</div>`;
        } else if (cat.kind === 'infill') {
          keyLine = `<div class="inline-key-grid" style="margin-top:6px">
            <div class="ik-item"><span class="leg-swatch" style="background:var(--infill)"></span><span>${T(`历史回填内 (${yesCnt.toLocaleString()} 格)`, `Inside infill (${yesCnt.toLocaleString()} cells)`)}</span></div>
            <div class="ik-item"><span class="leg-swatch" style="background:#232a35;border:1px solid rgba(236,234,228,0.25)"></span><span>${T(`回填范围外 (${(6828 - yesCnt).toLocaleString()} 格)`, `Outside (${(6828 - yesCnt).toLocaleString()} cells)`)}</span></div>
          </div>`;
        } else if (cat.kind === 'binary') {
          keyLine = `<div class="inline-key-grid" style="margin-top:6px">
            <div class="ik-item"><span class="leg-swatch" style="background:#ead29c"></span><span>${T(`有该项记录 (${yesCnt.toLocaleString()} 格)`, `Recorded (${yesCnt.toLocaleString()} soil cells)`)}</span></div>
            <div class="ik-item"><span class="leg-swatch" style="background:#202630;border:1px solid rgba(236,234,228,0.25)"></span><span>${T(`无该项记录 (${(6828 - yesCnt).toLocaleString()} 格)`, `Unrecorded (${(6828 - yesCnt).toLocaleString()} cells)`)}</span></div>
          </div>`;
        } else {
          keyLine = `
            <div class="p1-arch-ramp"></div>
            <div class="ramp-ticks"><span>${state.lang === 'zh' ? cat.loZh : cat.loEn}</span><span>${state.lang === 'zh' ? cat.hiZh : cat.hiEn}</span></div>
          `;
        }
        detailHtml = `
          <div style="color:var(--fg);font-weight:560;margin-bottom:2px">${String(state.p1Layer + 1).padStart(2, '0')} · ${state.lang === 'zh' ? L.zh : L.en}</div>
          <div>${metaLine}</div>
          ${keyLine}
        `;
      }

      elRightStage.innerHTML = `
        <div class="tele-block">
          <div class="tele-head">
            <span>${T('进入模型的 15 个场地图层（点击查看）', '15 Model Input Layers (Click to Map)')}</span>
            <button type="button" class="ca-btn ${state.p1Layer === -1 ? 'active' : ''}" id="btn-p1-stack" style="height:23px;padding:0 8px;font-size:11px">${T('五类叠合总览', '5-Group Stack')}</button>
          </div>
          <div class="p1-layer-sub">${T('按 RD-NCA 置换重要性排序（条长代表打乱该图层后预测技能得分的降幅；竖线为零）', 'Ordered by RD-NCA permutation importance (bar = skill-score drop when permuted; tick = zero)')}</div>
          <div class="p1-layer-list" id="p1-layer-list">${layerBtnsHtml}</div>
          <div class="p1-detail-box">${detailHtml}</div>
        </div>
      `;

      document.getElementById('btn-p1-stack').addEventListener('click', () => {
        state.p1Layer = -1;
        refreshStaticHUD();
        refreshDynamicHUD();
      });
      document.getElementById('p1-layer-list').querySelectorAll('[data-lidx]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const clicked = Number(btn.dataset.lidx);
          state.p1Layer = state.p1Layer === clicked ? -1 : clicked;
          if (state.p1Layer >= 0) {
            clearAutoAdvance();
            setPlaying(false);
          }
          refreshStaticHUD();
          refreshDynamicHUD();
        });
      });

      if (state.p1Layer === -1) {
        STRATA_DEFS.forEach((sd, idx) => {
          const sb = document.createElement('div');
          sb.className = 'strata-map-badge';
          sb.id = `sbadge-${idx}`;
          sb.style.borderColor = sd.hex;
          sb.innerHTML = `<span style="color:${sd.hex};font-weight:700">${String(idx + 1).padStart(2, '0')}</span>`;
          elReticleLayer.appendChild(sb);
        });
      } else if (D.layers[state.p1Layer].key === 'zone') {
        zoneCentroids.forEach((zc) => {
          const zDiv = document.createElement('div');
          zDiv.className = 'zone-map-lbl' + (zc.zId === 3 ? ' breach' : '');
          zDiv.id = `zlbl-${zc.zId}`;
          zDiv.textContent = state.lang === 'zh' ? ZONE_NAMES_ZH[zc.zId] : ZONE_NAMES_EN[zc.zId];
          elReticleLayer.appendChild(zDiv);
        });
      }
    } else if (state.page === 2) {
      setKicker('02', T('勘察取样与深度分层（图 1）', 'Sampling and Depth Stratification (Fig. 1)'));
      elTitle.textContent = T('1.0 m 上下填土的超标差异', 'Exceedance Contrast Above and Below 1.0 m');
      elSummary.textContent = T(
        '两次勘察在 133 个位置获取 208 份人工填土样品，按公共公园 C4SL（砷 170、铅 1,300、苯并(a)芘 21 mg/kg）评估。上部 0–1.0 m 回填内外超标率接近，1.0 m 以下超标集中在历史回填范围内。',
        'Two investigations yielded 208 made-ground samples at 133 locations against public-park C4SLs (As 170, Pb 1,300, BaP 21 mg/kg). Rates are similar in 0–1.0 m, whereas deep exceedances concentrate inside mapped infill.'
      );
      elMetricStrip.className = 'metric-strip two-col';
      elMetricStrip.innerHTML = `
        <div class="m-item"><span class="m-num">10.0% / 11.1%</span><span class="m-lbl">${T('上部 0–1.0 m 回填内 (1/10) 与外 (9/81)', 'Upper 0–1.0 m inside (1/10) vs. outside (9/81)')}</span></div>
        <div class="m-item"><span class="m-num exceed">69.2% / 14.0%</span><span class="m-lbl">${T('1.0 m 以下回填内 (18/26) 与外 (6/43)', 'Below 1.0 m inside (18/26) vs. outside (6/43)')}</span></div>
      `;

      const rSh = D.rates.shallow_0_1m, rDp = D.rates.deep_gt_1m, rAll = D.rates.all_depths, p27 = D.paired27;
      elRightStage.innerHTML = `
        <div class="tele-block">
          <div class="tele-head"><span>${T('取样点图例与回填内外超标率（图 1b–c）', 'Sample Key & Exceedance Rate (Fig. 1b–c)')}</span><span class="th-tag">C4SL</span></div>
          <div class="inline-key-grid" style="margin-bottom:9px;padding-bottom:8px;border-bottom:1px solid var(--fg-faint)">
            <div class="ik-item"><span class="leg-dot" style="background:var(--exceed)"></span><span>${T('实测超过公园 C4SL', 'Exceeds park C4SL')}</span></div>
            <div class="ik-item"><span class="leg-dot" style="background:var(--fg)"></span><span>${T('实测低于公园 C4SL', 'Below park C4SL')}</span></div>
            <div class="ik-item"><span class="leg-swatch" style="background:var(--infill)"></span><span>${T('历史回填范围内', 'Inside mapped infill')}</span></div>
            <div class="ik-item"><span class="leg-swatch" style="background:var(--outside)"></span><span>${T('历史回填范围外', 'Outside mapped infill')}</span></div>
          </div>
          <div class="bar-list" style="gap:6px">
            <div class="bar-row"><span class="bar-lbl">${T('0–1.0 m 回填内', '0–1.0 m Inside')}</span><div class="bar-track"><div class="bar-fill infill" style="width:${rSh.in_pct}%"></div></div><span class="bar-val">10.0% (1/10)</span></div>
            <div class="bar-row"><span class="bar-lbl">${T('0–1.0 m 回填外', '0–1.0 m Outside')}</span><div class="bar-track"><div class="bar-fill" style="width:${rSh.out_pct}%"></div></div><span class="bar-val">11.1% (9/81)</span></div>
            <div class="bar-row"><span class="bar-lbl hi">${T('1.0 m 以下回填内', 'Below 1.0 m Inside')}</span><div class="bar-track"><div class="bar-fill infill" style="width:${rDp.in_pct}%"></div></div><span class="bar-val">69.2% (18/26)</span></div>
            <div class="bar-row"><span class="bar-lbl">${T('1.0 m 以下回填外', 'Below 1.0 m Outside')}</span><div class="bar-track"><div class="bar-fill" style="width:${rDp.out_pct}%"></div></div><span class="bar-val">14.0% (6/43)</span></div>
            <div class="bar-row"><span class="bar-lbl">${T('全深度回填内', 'All depths Inside')}</span><div class="bar-track"><div class="bar-fill infill" style="width:${rAll.in_pct}%"></div></div><span class="bar-val">70.4% (19/27)</span></div>
            <div class="bar-row"><span class="bar-lbl">${T('全深度回填外', 'All depths Outside')}</span><div class="bar-track"><div class="bar-fill" style="width:${rAll.out_pct}%"></div></div><span class="bar-val">10.4% (11/106)</span></div>
          </div>
        </div>
        <div class="tele-block">
          <div class="tele-head"><span>${T('铅浓度随深度变化与区间一致性（图 1d–e）', 'Lead with Depth (mg/kg) & Agreement (Fig. 1d–e)')}</span><span class="th-tag">Pb ≥ 1,300</span></div>
          ${buildLeadProfileSVG()}
          <div style="margin-top:6px;font-size:11.8px;line-height:1.48;color:var(--fg-mid)">
            ${T(`上下均测位置 (n = 27)：回填外 18 处结果全同；回填内 9 处中有 ${p27.in_deep_only} 处仅在 1.0 m 以下超标。`, `Locations screened in both intervals (n = 27): all 18 outside infill agree; ${p27.in_deep_only} of 9 inside infill exceed only below 1.0 m.`)}
          </div>
        </div>
      `;

      const tpPts = D.profiles.TP052.pts;
      const bhPts = D.profiles.BH037.pts;
      const tpTxt = tpPts.map((p) => `${p.depth_m} m: ${Math.round(p.Pb).toLocaleString('en-US')}`).join(' | ') + ' mg/kg';
      const bhTxt = `${bhPts[0].depth_m} m: ${Math.round(bhPts[0].Pb).toLocaleString('en-US')} | ${bhPts[1].depth_m}–${bhPts[bhPts.length - 1].depth_m} m: ${Math.round(bhPts[1].Pb)}–${Math.round(bhPts[bhPts.length - 1].Pb)} mg/kg`;
      buildReticle('tp052', 'exceed', T('TP052 · 铅浓度剖面', 'TP052 · Lead Profile'), tpTxt, 20, 22);
      buildReticle('bh037', '', T('BH037 · 铅浓度剖面', 'BH037 · Lead Profile'), bhTxt, -240, -76);
    } else if (state.page === 3) {
      buildPage3UI();
    } else if (state.page === 4) {
      setKicker('04', T('折外标定与土方策略（图 3）', 'Out-of-Fold Calibration and Earthworks (Fig. 3)'));
      elTitle.textContent = T('90% 召回率覆土量与分层土方策略', 'Clean-Cover Volumes and Depth-Specific Earthworks');
      elSummary.textContent = T(
        '在 15 次交叉验证折外验证集上按 90% 超标召回率标定阈值（600 mm 覆土）。历史回填区宜保持或抬高标高以原位留用深部填土，低风险区布置深挖要素并经局部取样核验。',
        'Thresholds were calibrated on held-out folds for 90% exceedance recall (600 mm cover). Over mapped infill, maintaining or raising levels retains deeper fill in situ, while excavations are sited in lower-risk areas verified locally.'
      );

      const hOpts = [
        { k: 'shallow_0_1m', zh: '0–1.0 m (14.33 ha)', en: '0–1.0 m (14.33 ha)' },
        { k: 'all_depths',   zh: '全深度 (10.50 ha)',  en: 'All (10.50 ha)' },
        { k: 'deep_gt_1m',   zh: '1.0 m 以下 (5.64 ha)', en: '>1.0 m (5.64 ha)' },
      ];
      const segBar = document.createElement('div');
      segBar.className = 'seg-pill-bar';
      hOpts.forEach((ho) => {
        const pill = document.createElement('button');
        pill.type = 'button';
        pill.className = 'ctx-pill' + (state.p4Horizon === ho.k ? ' active' : '');
        pill.textContent = state.lang === 'zh' ? ho.zh : ho.en;
        pill.addEventListener('click', () => {
          state.p4Horizon = ho.k;
          refreshStaticHUD();
          refreshDynamicHUD();
        });
        segBar.appendChild(pill);
      });
      elContextPills.appendChild(segBar);

      elMetricStrip.className = 'metric-strip two-col';
      elMetricStrip.innerHTML = `
        <div class="m-item"><span class="m-num nca">85,961 m³</span><span class="m-lbl">${T('上部 0–1.0 m 覆土 (14.33 公顷)', 'Upper 0–1.0 m cover (14.33 ha)')}</span></div>
        <div class="m-item"><span class="m-num">5.64 ${T('公顷', 'ha')}</span><span class="m-lbl">${T('1.0 m 以下开挖前评估范围', 'Below 1.0 m pre-excavation area')}</span></div>
      `;

      elRightStage.innerHTML = `
        <div class="tele-block">
          <div class="tele-head"><span>${T('地图色标：15 次交叉验证划入比例（图 3c）', 'Map Scale: Share of 15 CV Splits (Fig. 3c)')}</span><span class="th-tag">90% ${T('召回', 'recall')}</span></div>
          <div class="ca-blue-ramp" style="margin-top:2px"></div>
          <div class="ramp-ticks"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></div>
          <div style="margin-top:5px;font-size:11.8px;color:var(--fg-mid)">
            ${T('颜色越浅白表示 15 次划分中被划入的比例越高；含取样位置的元胞直接取实测结果。', 'Lighter blue-white indicates a higher share of the 15 splits delineating the cell; sampled cells take the measured result.')}
          </div>
          <div class="inline-key-grid" style="margin-top:8px;padding-top:7px;border-top:1px solid var(--fg-faint)">
            <div class="ik-item"><span class="leg-line" style="border-top-color:var(--infill)"></span><span>${T('历史回填范围边界', 'Mapped infill boundary')}</span></div>
            <div class="ik-item"><span class="leg-line" style="border-top-color:var(--margin)"></span><span>${T('Breach 分区边缘', 'Breach margin')}</span></div>
            <div class="ik-item">
              <svg width="18" height="10" viewBox="0 0 18 10" style="flex-shrink:0">
                <line x1="1" y1="2" x2="1" y2="8" stroke="#eceae4" stroke-width="1.2" />
                <line x1="17" y1="2" x2="17" y2="8" stroke="#eceae4" stroke-width="1.2" />
                <line x1="1" y1="5" x2="17" y2="5" stroke="#eceae4" stroke-width="1.2" stroke-dasharray="4,2,1,2" />
              </svg>
              <span>${T('剖面线 A–A′', 'Section A–A′')}</span>
            </div>
            <div class="ik-item"><span class="leg-swatch" style="background:#bcc3ce;border:1px solid #eceae4"></span><span>${T('构筑物 (15 格)', 'Structure (15 cells)')}</span></div>
          </div>
        </div>
        <div class="tele-block">
          <div class="tele-head"><span>${T('90% 目标下的划定面积与洁净土量（图 3b）', 'Area and Clean Soil at 90% Target (Fig. 3b)')}</span><span class="th-tag">600 mm</span></div>
          <div class="bar-list" style="gap:6.5px">
            <div class="bar-row"><span class="bar-lbl">${T('全部外露土体', 'All exposed soil')}</span><div class="bar-track"><div class="bar-fill" style="width:100%"></div></div><span class="bar-val">17.07 ha</span></div>
            <div class="bar-row"><span class="bar-lbl hi">${T('上部 0–1.0 m', 'Upper 0–1.0 m')}</span><div class="bar-track"><div class="bar-fill nca" style="width:${((14.33 / 17.07) * 100).toFixed(1)}%"></div></div><span class="bar-val">14.33 ha</span></div>
            <div class="bar-row"><span class="bar-lbl hi">${T('全深度 (62,970 m³)', 'All depths')}</span><div class="bar-track"><div class="bar-fill nca" style="width:${((10.50 / 17.07) * 100).toFixed(1)}%"></div></div><span class="bar-val">10.50 ha</span></div>
            <div class="bar-row"><span class="bar-lbl">${T('1.0 m 以下评估区', 'Below 1.0 m')}</span><div class="bar-track"><div class="bar-fill nca" style="width:${((5.64 / 17.07) * 100).toFixed(1)}%"></div></div><span class="bar-val">5.64 ha</span></div>
          </div>
          <div style="margin-top:7px;font-size:12px;color:var(--fg-mid)">
            ${T('全场满铺需洁净土 102,420 m³；上部 0–1.0 m 平均需 85,961 m³。', 'Full-site cover requires 102,420 m³; upper 0–1.0 m averages 85,961 m³.')}
          </div>
          <button type="button" class="ctrl-btn on" id="btn-toggle-sec" style="width:100%;height:32px;font-size:12.5px;margin-top:9px">
            ${T('查看剖面 A–A′ 与四项竖向策略（第 75 行，295 m）', 'Open Section A–A′ & Grading Rules (Row 75, 295 m)')}
          </button>
        </div>
      `;

      const btnSec = document.getElementById('btn-toggle-sec');
      if (btnSec) {
        btnSec.addEventListener('click', () => {
          clearAutoAdvance();
          setPlaying(false);
          state.t = state.t < 7.8 ? 9.0 : 2.0;
          refreshDynamicHUD();
        });
      }

      // High-Contrast Clickable A and A' Endpoint Badges on the Plan Map!
      ['a', 'ap'].forEach((k) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'sec-end-badge';
        b.id = `sec-end-${k}`;
        b.textContent = k === 'a' ? 'A' : 'A′';
        b.title = T('点击打开剖面 A–A′', 'Click to open Section A–A′');
        b.addEventListener('click', () => {
          clearAutoAdvance();
          setPlaying(false);
          state.t = 9.0;
          refreshDynamicHUD();
        });
        elReticleLayer.appendChild(b);
      });
      renderSectionSVG();
    }
  }

  // -----------------------------------------------------------------------
  // 10. Page 03 UI: Causal Fill-History Explanation + Clean Blue-Scale Matrix
  // -----------------------------------------------------------------------
  function buildPage3UI() {
    setKicker('03', T('RD-NCA 空间补全（图 2）', 'RD-NCA Map Completion (Fig. 2)'));
    elTitle.textContent = T('历史回填范围内外的分层超标概率', 'Exceedance Probability Across Mapped Infill');
    elSummary.textContent = T(
      'RD-NCA（732 个权重）结合 15 个场地图层与八邻域状态，经 16 个计算步估计超标概率。场地分区（0.020）与历史回填范围（0.019）的置换重要性最高；未取样 Breach 元胞在 1.0 m 以下的预测均值为回填内 0.62、边缘带 0.23，上部 0–1.0 m 均为 0.11。',
      'RD-NCA (732 weights) updates eight-neighbour cell states over 16 steps with 15 site layers. Site zone (0.020) and mapped infill (0.019) have the highest permutation importance; in unsampled Breach cells, mean probability is 0.62 inside infill versus 0.23 in the margin below 1.0 m, and 0.11 at 0–1.0 m.'
    );

    const consoleBox = document.createElement('div');
    consoleBox.className = 'ca-console';
    consoleBox.innerHTML = `
      <div class="ca-player-top">
        <span class="ca-step-badge" id="ca-step-badge"></span>
        <span class="ca-delta-readout" id="ca-delta-readout"></span>
      </div>
      <div class="ca-player-btns">
        <button type="button" class="ca-btn" id="ca-btn-zero">${ICO_ZERO}<span>${T('第 0 步', 'Step 0')}</span></button>
        <button type="button" class="ca-btn" id="ca-btn-prev" aria-label="Previous step">${ICO_PREV}</button>
        <button type="button" class="ca-btn active" id="ca-btn-run"></button>
        <button type="button" class="ca-btn" id="ca-btn-next">${ICO_STEP}<span>${T('+1 步', '+1')}</span></button>
      </div>
      <input type="range" class="ca-step-slider" id="ca-step-slider" min="0" max="16" step="1" value="${state.ca.step}" />
      <div class="ca-switch-row" id="ca-horizon-row">
        <span class="ca-switch-lbl">${T('深度', 'Depth')}</span>
        <div class="seg-track">
          <button type="button" class="ca-btn" data-hz="deep_gt_1m">${T('1.0 m 以下', 'Below 1.0 m')}</button>
          <button type="button" class="ca-btn" data-hz="shallow_0_1m">${T('上部 0–1.0 m', 'Upper 0–1.0 m')}</button>
          <button type="button" class="ca-btn" data-hz="all_depths">${T('全深度', 'All depths')}</button>
        </div>
      </div>
      <div class="ca-switch-row" id="ca-input-row">
        <span class="ca-switch-lbl">${T('输入', 'Input')}</span>
        <div class="seg-track">
          <button type="button" class="ca-btn" data-var="nca">${T('图层+实测', 'Layers+Meas.')}</button>
          <button type="button" class="ca-btn" data-var="nca_layers">${T('仅图层', 'Layers only')}</button>
          <button type="button" class="ca-btn" data-var="nca_seeds">${T('仅实测', 'Meas. only')}</button>
        </div>
        <button type="button" class="ca-btn" id="ca-btn-topview" style="height:29px"></button>
      </div>
    `;
    elContextPills.appendChild(consoleBox);
    elMetricStrip.innerHTML = '';

    document.getElementById('ca-btn-zero').addEventListener('click', () => {
      enterManualCA(); stopCAStepping(); state.ca.animStep = 0; setManualCAStep(0);
    });
    document.getElementById('ca-btn-prev').addEventListener('click', () => {
      enterManualCA(); stopCAStepping(); setManualCAStep(state.ca.step - 1);
    });
    document.getElementById('ca-btn-next').addEventListener('click', () => {
      enterManualCA(); stopCAStepping(); setManualCAStep(state.ca.step + 1);
    });
    document.getElementById('ca-btn-run').addEventListener('click', () => toggleManualCAPlay());
    document.getElementById('ca-step-slider').addEventListener('input', (ev) => {
      enterManualCA(); stopCAStepping();
      state.ca.animStep = Number(ev.target.value);
      setManualCAStep(Number(ev.target.value));
    });

    consoleBox.querySelectorAll('[data-hz]').forEach((b) => {
      b.addEventListener('click', () => {
        enterManualCA();
        state.ca.horizon = b.dataset.hz;
        state.ca.stepFlashMs = performance.now();
        refreshDynamicHUD();
      });
    });

    consoleBox.querySelectorAll('[data-var]').forEach((b) => {
      b.addEventListener('click', () => {
        enterManualCA(); stopCAStepping();
        state.ca.variant = b.dataset.var;
        state.ca.step = 0; state.ca.animStep = 0;
        toggleManualCAPlay();
      });
    });

    document.getElementById('ca-btn-topview').addEventListener('click', () => {
      setCAViewMode(!state.ca.topView);
      refreshDynamicHUD();
    });

    // Right Stage: Only TWO clean, legible modules!
    const cellDivs = [];
    for (let k = 0; k < 49; k++) {
      cellDivs.push(
        `<div class="nm-cell ${k === 24 ? 'is-center' : ''}" data-slot="${k}">` +
        `<span class="nm-seed-dot" style="display:none"></span>` +
        `<span class="nm-val">--</span>` +
        `<div class="nm-bar" style="width:0%"></div>` +
        `</div>`
      );
    }

    elRightStage.innerHTML = `
      <div class="tele-block">
        <div class="tele-head">
          <span>${T('历史回填边界 7×7 元胞超标概率（点击选格）', '7×7 Exceedance Probability Across Infill Edge')}</span>
          <span class="th-tag" id="ca-focus-id"></span>
        </div>
        <div class="num-matrix-grid" id="num-matrix-grid">
          <div class="num-matrix-stencil"></div>
          ${cellDivs.join('')}
        </div>
        <div class="ca-blue-ramp"></div>
        <div class="ramp-ticks"><span>0.0 (${T('低概率', 'Low')})</span><span>0.5</span><span>1.0 (${T('高概率', 'High')})</span></div>
        <div class="inline-key-grid" style="margin-top:6px;padding-top:6px;border-top:1px solid var(--fg-faint)">
          <div class="ik-item"><span class="leg-dot" style="background:var(--exceed)"></span><span>${T('实测超过 C4SL', 'Exceeds C4SL')}</span></div>
          <div class="ik-item"><span class="leg-dot" style="background:var(--fg)"></span><span>${T('实测低于 C4SL', 'Below C4SL')}</span></div>
          <div class="ik-item"><span class="leg-line" style="border-top-color:var(--infill)"></span><span>${T('青绿线/顶边：历史回填内', 'Teal: Inside mapped infill')}</span></div>
          <div class="ik-item"><span class="leg-line" style="border-top-color:var(--margin)"></span><span>${T('琥珀线：Breach 边缘带', 'Amber: Breach margin')}</span></div>
        </div>
      </div>

      <div class="tele-block">
        <div class="tele-head">
          <span id="p3-chart-title"></span>
          <button type="button" class="ca-btn" id="btn-p3-tab" style="padding:2px 8px;font-size:12px"></button>
        </div>
        <div id="p3-lower-body"></div>
      </div>
    `;

    document.getElementById('num-matrix-grid').querySelectorAll('.nm-cell').forEach((el) => {
      el.addEventListener('click', () => {
        const ciAttr = Number(el.dataset.ci);
        if (ciAttr >= 0 && G.soil[ciAttr] === 1) {
          state.focusCell = ciAttr;
          refreshDynamicHUD();
        }
      });
    });

    document.getElementById('btn-p3-tab').addEventListener('click', () => {
      state.ca.rightTab = state.ca.rightTab === 'step' ? 'cv' : 'step';
      refreshDynamicHUD();
    });

    // Two clean floating Breach gauges on the 3D map (Inside Infill 1,023 vs Breach Margin 213)
    ['infill', 'margin'].forEach((gk) => {
      const gDiv = document.createElement('div');
      gDiv.className = `zone-gauge-tag ${gk === 'margin' ? 'margin' : ''}`;
      gDiv.id = `zg-${gk}`;
      gDiv.innerHTML =
        `<div class="zg-top"><span class="zg-lbl" id="zg-lbl-${gk}"></span><span class="zg-num" id="zg-num-${gk}">--</span></div>` +
        `<div class="zg-track"><div class="zg-fill" id="zg-fill-${gk}" style="width:35%"></div></div>`;
      elReticleLayer.appendChild(gDiv);
    });
  }

  function updatePage3Widgets() {
    const hz = state.ca.horizon;
    const hzMeta = HORIZON_LABEL[hz];
    const hzName = state.lang === 'zh' ? hzMeta.zh : hzMeta.en;
    const sim = getCASimulation(hz, state.ca.variant);
    const k = Math.min(state.ca.step, sim.totalSteps);
    const j = OUTCOME_META[state.ca.outcome].j;

    let sumInf = 0, cntInf = 0, sumMrg = 0, cntMrg = 0, sumSite = 0, cntSite = 0;
    const curBase = k * N * NT;
    for (let i = 0; i < N; i++) {
      if (G.soil[i] === 0) continue;
      const v = sim.readout[curBase + i * NT + j];
      sumSite += v; cntSite++;
      if (G.zone[i] === 3 && G.sampled[i] === 0) {
        if (G.infill[i] === 1) { sumInf += v; cntInf++; }
        else { sumMrg += v; cntMrg++; }
      }
    }
    const meanInf = cntInf ? sumInf / cntInf : 0;
    const meanMrg = cntMrg ? sumMrg / cntMrg : 0;
    const meanSite = cntSite ? sumSite / cntSite : 0;

    // Console update
    const elBadge = document.getElementById('ca-step-badge');
    const elDelta = document.getElementById('ca-delta-readout');
    const elRun = document.getElementById('ca-btn-run');
    const elSlider = document.getElementById('ca-step-slider');
    const elTopBtn = document.getElementById('ca-btn-topview');

    if (elBadge) {
      elBadge.textContent = T(`计算步 ${String(k).padStart(2, '0')} / 16`, `Step ${String(k).padStart(2, '0')} / 16`);
    }
    if (elDelta) {
      if (state.ca.layerPulse > 0.05) {
        elDelta.textContent = T('载入场地分区与历史回填图层', 'Loading site zone & mapped infill layers');
      } else {
        elDelta.textContent = `${hzName} · ${T('全场平均', 'Site mean')} ${meanSite.toFixed(2)}`;
      }
    }
    if (elRun) {
      const running = state.ca.manual ? state.ca.stepping : state.playing;
      elRun.innerHTML = running
        ? `${ICO_PAUSE}<span>${T('暂停', 'Pause')}</span>`
        : `${ICO_PLAY}<span>${T('逐步推演', 'Step Run')}</span>`;
      elRun.classList.toggle('active', running);
    }
    if (elSlider) elSlider.value = String(k);
    if (elTopBtn) {
      elTopBtn.textContent = state.ca.topView ? T('三维柱高', '3D Columns') : T('平面俯视', '2D Plan');
      elTopBtn.classList.toggle('active', state.ca.topView);
    }

    document.querySelectorAll('#ca-horizon-row [data-hz]').forEach((b) => {
      b.classList.toggle('active', b.dataset.hz === hz);
    });
    document.querySelectorAll('#ca-input-row [data-var]').forEach((b) => {
      b.classList.toggle('active', b.dataset.var === state.ca.variant);
    });

    // Update 7x7 Blue-Scale Numerical Matrix
    const ci = state.focusCell;
    const rr0 = G.r[ci], cc0 = G.c[ci];
    const focusIdEl = document.getElementById('ca-focus-id');
    if (focusIdEl) {
      focusIdEl.textContent = `R${String(rr0 + D.meta.r_min).padStart(3, '0')}C${String(cc0 + D.meta.c_min).padStart(3, '0')}`;
    }

    const nmGrid = document.getElementById('num-matrix-grid');
    if (nmGrid) {
      const nodes = nmGrid.querySelectorAll('.nm-cell');
      let slot = 0;
      for (let dr = 3; dr >= -3; dr--) {
        for (let dc = -3; dc <= 3; dc++) {
          const el = nodes[slot++];
          const ni = cellAt(rr0 + dr, cc0 + dc);
          el.dataset.ci = String(ni);
          const dotSpan = el.children[0];
          const valSpan = el.children[1];
          const barDiv = el.children[2];

          if (ni < 0 || G.soil[ni] === 0) {
            el.style.backgroundColor = '#080c12';
            el.classList.remove('is-infill');
            dotSpan.style.display = 'none';
            valSpan.textContent = '—';
            barDiv.style.width = '0%';
            continue;
          }

          const vCur = sim.readout[curBase + ni * NT + j];
          const norm = clamp01(vCur);
          const rgb = ncaBlueRGB(norm, 0, 1.0);
          el.style.backgroundColor = `rgb(${Math.round(rgb[0] * 255)},${Math.round(rgb[1] * 255)},${Math.round(rgb[2] * 255)})`;
          el.classList.toggle('is-infill', G.infill[ni] === 1);

          if (sim.seedCellMask[ni] === 1) {
            dotSpan.style.display = 'block';
            dotSpan.style.backgroundColor = sim.seedCellExceed[ni] === 1 ? '#d84a62' : '#eceae4';
          } else {
            dotSpan.style.display = 'none';
          }

          valSpan.textContent = vCur.toFixed(2);
          barDiv.style.width = `${Math.round(norm * 100)}%`;
        }
      }
    }

    // Update Floating Breach Gauges (Strictly matching Figure 2b: 1,023 infill cells vs 213 margin cells)
    const setGauge = (gk, zhLbl, enLbl, val) => {
      const lEl = document.getElementById(`zg-lbl-${gk}`);
      const nEl = document.getElementById(`zg-num-${gk}`);
      const fEl = document.getElementById(`zg-fill-${gk}`);
      if (!lEl || !nEl || !fEl) return;
      lEl.textContent = T(zhLbl, enLbl);
      nEl.textContent = val.toFixed(2);
      fEl.style.width = `${Math.round(clamp01(val) * 100)}%`;
    };
    setGauge('infill', 'Breach 回填内 (1,023 格)', 'Breach Infill (1,023)', meanInf);
    setGauge('margin', 'Breach 边缘带 (213 格)', 'Breach Margin (213)', meanMrg);

    // Lower Right Module: Tab A = Step Evolution + Top Layer Importance; Tab B = Proper-Scale CV Loss + Horizon-Matched Skill Scores
    renderPage3LowerModule(sim, hz, hzName, k);

    // Dynamic Top-Right Telemetry (ALWAYS reflects active depth interval!)
    const hSkill = D.horizon_skill[hz];
    const fmtPct = (v) => {
      const r = Math.abs(v) < 0.5 ? 0 : Math.round(v);
      return r > 0 ? `+${r}%` : r < 0 ? `−${Math.abs(r)}%` : '0%';
    };
    elTopTelemetry.innerHTML =
      `<div><strong>${hzName}</strong> (n = ${hzMeta.n}；${T('全场平均', 'site mean')} ${meanSite.toFixed(2)})</div>` +
      `<div>${T('技能得分', 'Skill')}: ${T('图层+实测', 'Layers+Meas.')} <strong>${fmtPct(hSkill.nca.level)}</strong> · ${T('仅图层', 'Layers')} <strong>${fmtPct(hSkill.nca_layers.level)}</strong> · ${T('仅实测', 'Meas.')} <strong>${fmtPct(hSkill.nca_seeds.level)}</strong></div>`;
  }

  function renderPage3LowerModule(sim, hz, hzName, curStep) {
    const titleEl = document.getElementById('p3-chart-title');
    const btnTab = document.getElementById('btn-p3-tab');
    const bodyEl = document.getElementById('p3-lower-body');
    if (!titleEl || !btnTab || !bodyEl) return;

    const hSkill = D.horizon_skill[hz];
    const fmtPct = (v) => {
      const r = Math.abs(v) < 0.5 ? 0 : Math.round(v);
      return r > 0 ? `+${r}%` : r < 0 ? `−${Math.abs(r)}%` : '0%';
    };

    if (state.ca.rightTab === 'cv') {
      titleEl.textContent = T('交叉验证损失收敛与输入评估', 'Cross-Validation Loss & Input Skill');
      btnTab.textContent = T('看逐步演化与图层重要性', 'Step Curve & Layers');

      // Proper Y-axis scale derived directly from D.loss_curve (1.093 .. 1.579 -> 1.02 .. 1.62)
      const lc = D.loss_curve;
      let yLo = Infinity, yHi = -Infinity;
      lc.forEach((pt) => {
        if (pt.val_q25 < yLo) yLo = pt.val_q25;
        if (pt.fit !== null && pt.fit < yLo) yLo = pt.fit;
        if (pt.val_q75 > yHi) yHi = pt.val_q75;
        if (pt.fit !== null && pt.fit > yHi) yHi = pt.fit;
      });
      const yMin = Math.floor((yLo - 0.05) * 20) / 20;
      const yMax = Math.ceil((yHi + 0.05) * 20) / 20;

      const W = 344, H = 104, padL = 38, padR = 12, padT = 12, padB = 20;
      const pw = W - padL - padR, ph = H - padT - padB;
      const xOf = (it) => padL + (it / 160) * pw;
      const yOf = (v) => padT + (1 - clamp01((v - yMin) / (yMax - yMin))) * ph;

      const polyTop = [], polyBot = [], pathVal = [], pathFit = [];
      lc.forEach((pt) => {
        const x = xOf(pt.iter).toFixed(1);
        polyTop.push(`${x},${yOf(pt.val_q75).toFixed(1)}`);
        polyBot.unshift(`${x},${yOf(pt.val_q25).toFixed(1)}`);
        pathVal.push(`${x},${yOf(pt.val).toFixed(1)}`);
        if (pt.fit !== null) pathFit.push(`${x},${yOf(pt.fit).toFixed(1)}`);
      });
      const x80 = xOf(80).toFixed(1);

      bodyEl.innerHTML = `
        <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:104px;display:block">
          <line x1="${padL}" y1="${padT + ph}" x2="${W - padR}" y2="${padT + ph}" stroke="rgba(236,234,228,0.18)" />
          <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + ph}" stroke="rgba(236,234,228,0.18)" />
          <line x1="${x80}" y1="${padT}" x2="${x80}" y2="${padT + ph}" stroke="#5b97d8" stroke-dasharray="3,3" />
          <text x="${Number(x80) + 5}" y="${padT + 10}" fill="#d6e7fa" font-size="10.5">${T('中位早停 80 步', 'Median stop: 80')}</text>
          <polygon points="${polyTop.concat(polyBot).join(' ')}" fill="rgba(91,151,216,0.17)" />
          <polyline points="${pathFit.join(' ')}" fill="none" stroke="rgba(236,234,228,0.38)" stroke-width="1.2" />
          <polyline points="${pathVal.join(' ')}" fill="none" stroke="#6fa6de" stroke-width="2.0" />
          <text x="${padL - 5}" y="${padT + 8}" fill="#a3a9b5" font-size="10" font-family="CascadiaMonoLocal, monospace" text-anchor="end">${yMax.toFixed(2)}</text>
          <text x="${padL - 5}" y="${padT + ph}" fill="#a3a9b5" font-size="10" font-family="CascadiaMonoLocal, monospace" text-anchor="end">${yMin.toFixed(2)}</text>
          <text x="${padL}" y="${H - 4}" fill="#a3a9b5" font-size="10" font-family="CascadiaMonoLocal, monospace">0</text>
          <text x="${W - padR}" y="${H - 4}" fill="#a3a9b5" font-size="10" text-anchor="end">${T('训练迭代（45 次拟合验证损失中位数与四分位距）', 'Iterations (45-fit median val. loss & IQR)')}</text>
        </svg>
        <div class="bar-list" style="margin-top:8px">
          <div style="font-size:12px;color:var(--fg-mid)">${T(`污染等级误差降幅（当前：${hzName} / 括号为全深度图 2c）`, `Contamination-level skill (${hzName} / All depths Fig. 2c)`)}</div>
          <div class="bar-row"><span class="bar-lbl hi">${T('场地图层 + 实测值', 'Layers + Meas.')}</span><div class="bar-track"><div class="bar-fill nca" style="width:${Math.max(2, (hSkill.nca.level / 30) * 100)}%"></div></div><span class="bar-val">${fmtPct(hSkill.nca.level)} (+27%)</span></div>
          <div class="bar-row"><span class="bar-lbl hi">${T('仅场地图层', 'Site layers only')}</span><div class="bar-track"><div class="bar-fill nca" style="width:${Math.max(2, (hSkill.nca_layers.level / 30) * 100)}%"></div></div><span class="bar-val">${fmtPct(hSkill.nca_layers.level)} (+27%)</span></div>
          <div class="bar-row"><span class="bar-lbl">${T('仅实测值', 'Measurements only')}</span><div class="bar-track"><div class="bar-fill nca" style="width:${Math.max(2, (hSkill.nca_seeds.level / 30) * 100)}%"></div></div><span class="bar-val">${fmtPct(hSkill.nca_seeds.level)} (+11%)</span></div>
        </div>
      `;
      return;
    }

    // Default Tab A: Unsampled Dagenham Breach Step 0 -> 16 Trajectory + Top-3 Layer Permutation Importance
    titleEl.textContent = T(`Breach 未取样元胞演化 (${hzName})`, `Unsampled Breach Evolution (${hzName})`);
    btnTab.textContent = T('看损失与技能得分', 'Loss & Skill');

    const K = sim.totalSteps;
    const j = OUTCOME_META.lev_ge_medium.j;
    const cIn = new Float32Array(K + 1);
    const cMg = new Float32Array(K + 1);

    for (let s = 0; s <= K; s++) {
      let sI = 0, nI = 0, sM = 0, nM = 0;
      const bOff = s * N * NT;
      for (let i = 0; i < N; i++) {
        if (G.soil[i] === 1 && G.zone[i] === 3 && G.sampled[i] === 0) {
          if (G.infill[i] === 1) { sI += sim.readout[bOff + i * NT + j]; nI++; }
          else { sM += sim.readout[bOff + i * NT + j]; nM++; }
        }
      }
      cIn[s] = nI ? sI / nI : 0;
      cMg[s] = nM ? sM / nM : 0;
    }

    const W = 344, H = 96, padL = 34, padR = 12, padT = 10, padB = 18;
    const pw = W - padL - padR, ph = H - padT - padB;
    const xOf = (s) => padL + (s / K) * pw;
    const yOf = (v) => padT + (1 - clamp01(v / 0.80)) * ph;
    const maxS = Math.max(0, curStep);

    const ptsIn = [], ptsMg = [], ghostIn = [];
    for (let s = 0; s <= K; s++) {
      const x = xOf(s).toFixed(1);
      ghostIn.push(`${x},${yOf(cIn[s]).toFixed(1)}`);
      if (s <= maxS) {
        ptsIn.push(`${x},${yOf(cIn[s]).toFixed(1)}`);
        ptsMg.push(`${x},${yOf(cMg[s]).toFixed(1)}`);
      }
    }

    // Same bar colours as the Page 01 layer list: zone = ivory, mapped infill = teal, others = muted ivory
    const top3 = D.layers.slice(0, 3).map((L, idx) => {
      const w = Math.min(100, Math.max(1.2, (L.imp / 0.0205) * 100));
      const bg = L.key === 'zone' ? '#eceae4' : L.key === 'd6_infilled' ? 'var(--infill)' : 'rgba(220,216,206,0.62)';
      return `<div class="bar-row"><span class="bar-lbl ${idx < 2 ? 'hi' : ''}">${state.lang === 'zh' ? L.zh : L.en}</span><div class="bar-track"><div class="bar-fill" style="width:${w.toFixed(1)}%;background:${bg}"></div></div><span class="bar-val">${L.imp_str}</span></div>`;
    }).join('');

    let yInLbl = Math.max(12, yOf(cIn[maxS]) - 6);
    let yMgLbl = Math.min(padT + ph - 2, yOf(cMg[maxS]) + 13);
    if (Math.abs(yMgLbl - yInLbl) < 17.5) {
      yInLbl = Math.max(12, Math.min(yInLbl, yMgLbl - 17.5));
    }

    bodyEl.innerHTML = `
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:96px;display:block">
        <line x1="${padL}" y1="${padT + ph}" x2="${W - padR}" y2="${padT + ph}" stroke="rgba(236,234,228,0.18)" />
        <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + ph}" stroke="rgba(236,234,228,0.18)" />
        <line x1="${padL}" y1="${yOf(0.4).toFixed(1)}" x2="${W - padR}" y2="${yOf(0.4).toFixed(1)}" stroke="rgba(236,234,228,0.06)" stroke-dasharray="2,3" />
        <polyline points="${ghostIn.join(' ')}" fill="none" stroke="rgba(53,181,151,0.22)" stroke-width="1.2" />
        ${ptsMg.length > 1 ? `<polyline points="${ptsMg.join(' ')}" fill="none" stroke="#df9f3c" stroke-width="1.8" />` : ''}
        ${ptsIn.length > 1 ? `<polyline points="${ptsIn.join(' ')}" fill="none" stroke="#35b597" stroke-width="2.2" />` : ''}
        <circle cx="${xOf(maxS).toFixed(1)}" cy="${yOf(cIn[maxS]).toFixed(1)}" r="3.4" fill="#35b597" />
        <circle cx="${xOf(maxS).toFixed(1)}" cy="${yOf(cMg[maxS]).toFixed(1)}" r="3.0" fill="#df9f3c" />
        <text x="${W - padR}" y="${yInLbl.toFixed(1)}" fill="#35b597" font-size="10.5" text-anchor="end">${T('历史回填内', 'Inside infill')} ${cIn[maxS].toFixed(2)}</text>
        <text x="${W - padR}" y="${yMgLbl.toFixed(1)}" fill="#df9f3c" font-size="10.5" text-anchor="end">${T('回填外边缘', 'Breach margin')} ${cMg[maxS].toFixed(2)}</text>
        <text x="${padL - 5}" y="${padT + 8}" fill="#a3a9b5" font-size="10" font-family="CascadiaMonoLocal, monospace" text-anchor="end">0.8</text>
        <text x="${padL - 5}" y="${padT + ph}" fill="#a3a9b5" font-size="10" font-family="CascadiaMonoLocal, monospace" text-anchor="end">0.0</text>
        <text x="${padL}" y="${H - 3}" fill="#a3a9b5" font-size="10">${T('第 0 步', 'Step 0')}</text>
        <text x="${W - padR}" y="${H - 3}" fill="#a3a9b5" font-size="10" text-anchor="end">${T('第 16 步', 'Step 16')}</text>
      </svg>
      <div class="bar-list" style="margin-top:8px">
        <div style="font-size:12px;color:var(--fg-mid)">${T('场地图层置换重要性（全深度，其余 12 层 −0.002 至 0.002）', 'Permutation importance (all depths; other 12 layers −0.002 to 0.002)')}</div>
        ${top3}
      </div>
    `;
  }

  // -----------------------------------------------------------------------
  // 11. Faithful Figure 3(d) Section A–A' (True -12.2 m to +2.7 m Depth Axis!)
  // -----------------------------------------------------------------------
  function renderSectionSVG() {
    const svg = document.getElementById('section-svg');
    const rulesGrid = document.getElementById('sec-rules-grid');
    if (!svg || !rulesGrid) return;

    document.getElementById('sec-title').textContent = T(
      '剖面 A–A′：穿过历史回填范围边界（图 3d）',
      'Section A–A′ Across the Boundary of Mapped Infill (Fig. 3d)'
    );
    document.getElementById('sec-note').textContent = T(
      `东西向，北坐标 ${D.section.northing.toFixed(1)} m（两侧 20 m 内 12 个钻孔投影） · 竖向放大 5 倍 · 编号轮廓为示意`,
      `West–east at N ${D.section.northing.toFixed(1)} m (12 holes within ±20 m) · 5× vertical exaggeration · Numbered items indicative`
    );

    const S = D.section;
    const W = 920;
    const xL = 94, xR = 880;
    const xOf = (xm) => xL + (xm / S.length_m) * (xR - xL);

    // Top 3 Plan & 15-Split Share Strips (matching render_figures.py lines 865-887)
    const segFill = ['#7d8490', '#df9f3c', '#35b597'];
    const segLabels = [
      T('历史回填范围外 (0–215 m)', 'Outside mapped infill (0–215 m)'),
      T('Breach 分区边缘 (215–230 m)', 'Breach margin (215–230 m)'),
      T('历史回填范围 (230–295 m)', 'Mapped historical infill (230–295 m)'),
    ];

    let topStrips = '';
    S.segments.forEach((sg) => {
      const sx0 = xOf(sg.x0), sx1 = xOf(sg.x1), xm = (sx0 + sx1) / 2;
      topStrips += `<rect x="${sx0.toFixed(1)}" y="24" width="${(sx1 - sx0).toFixed(1)}" height="11" fill="${segFill[sg.cls]}" />`;
      if (sg.cls === 1) {
        topStrips += `<line x1="${xm.toFixed(1)}" y1="14" x2="${xm.toFixed(1)}" y2="24" stroke="#df9f3c" stroke-width="1" />`;
        topStrips += `<text x="${xm.toFixed(1)}" y="11" fill="#df9f3c" font-size="11" text-anchor="end">${segLabels[1]}</text>`;
      } else {
        const anchor = sg.cls === 2 ? 'end' : 'middle';
        const tx = sg.cls === 2 ? sx1 : xm;
        topStrips += `<text x="${tx.toFixed(1)}" y="19" fill="#eceae4" font-size="11" text-anchor="${anchor}">${segLabels[sg.cls]}</text>`;
      }
    });

    const cellW = (xR - xL) / S.freq_shallow.length;
    for (let k = 0; k < S.freq_shallow.length; k++) {
      const cx = xL + k * cellW;
      const cSh = ncaBlueRGB(S.freq_shallow[k], 0, 1.0);
      const cDp = ncaBlueRGB(S.freq_deep[k], 0, 1.0);
      topStrips += `<rect x="${cx.toFixed(1)}" y="40" width="${(cellW + 0.2).toFixed(1)}" height="12" fill="rgb(${Math.round(cSh[0]*255)},${Math.round(cSh[1]*255)},${Math.round(cSh[2]*255)})" />`;
      topStrips += `<rect x="${cx.toFixed(1)}" y="56" width="${(cellW + 0.2).toFixed(1)}" height="12" fill="rgb(${Math.round(cDp[0]*255)},${Math.round(cDp[1]*255)},${Math.round(cDp[2]*255)})" />`;
    }
    topStrips += `
      <text x="${xL - 8}" y="33" fill="#b2becd" font-size="11" text-anchor="end">${T('平面范围', 'Plan extent')}</text>
      <text x="${xL - 8}" y="50" fill="#b2becd" font-size="11" text-anchor="end">${T('上部 0–1.0 m', 'Upper 0–1.0 m')}</text>
      <text x="${xL - 8}" y="66" fill="#b2becd" font-size="11" text-anchor="end">${T('1.0 m 以下', 'Below 1.0 m')}</text>
    `;

    // True Depth Section: z_top = +2.7 m to z_bot = -12.2 m (68 px clear vertical band y=68..136 for rotated borehole IDs!)
    const zTop = 2.7, zBot = -12.2;
    const ySecTop = 136, ySecBot = 322;
    const yOfZ = (z) => ySecTop + ((zTop - z) / (zTop - zBot)) * (ySecBot - ySecTop);

    const y0 = yOfZ(0.0);
    const yCov = yOfZ(0.6);
    const yM1 = yOfZ(-1.0);

    // Vertical boundary guides at 215 m and 230 m
    let guides = '';
    S.segments.slice(1).forEach((sg) => {
      const gx = xOf(sg.x0);
      guides += `<line x1="${gx.toFixed(1)}" y1="${yCov.toFixed(1)}" x2="${gx.toFixed(1)}" y2="${ySecBot}" stroke="rgba(238,243,248,0.28)" stroke-dasharray="2,3" />`;
    });

    // Depth axis ticks: 0, 1, 5, 10 m below existing ground (render_figures.py line 894)
    let depthTicks = `<line x1="${xL}" y1="${y0.toFixed(1)}" x2="${xL}" y2="${ySecBot}" stroke="rgba(238,243,248,0.55)" />`;
    [0, 1, 5, 10].forEach((dm) => {
      const y = yOfZ(-dm);
      depthTicks += `<line x1="${xL - 5}" y1="${y.toFixed(1)}" x2="${xR}" y2="${y.toFixed(1)}" stroke="${dm === 1 ? 'rgba(238,243,248,0.42)' : 'rgba(238,243,248,0.10)'}" stroke-dasharray="${dm === 1 ? '5,3' : '1,3'}" />`;
      depthTicks += `<text x="${xL - 9}" y="${(y + 4).toFixed(1)}" fill="#eef3f8" font-size="11" font-family="monospace" text-anchor="end">${dm}</text>`;
    });
    for (let xm = 0; xm <= 295; xm += 50) {
      const xx = xOf(xm);
      depthTicks += `<line x1="${xx.toFixed(1)}" y1="${ySecBot}" x2="${xx.toFixed(1)}" y2="${ySecBot + 5}" stroke="rgba(238,243,248,0.5)" />`;
      depthTicks += `<text x="${xx.toFixed(1)}" y="${ySecBot + 17}" fill="#b2becd" font-size="11" font-family="monospace" text-anchor="middle">${xm} m</text>`;
    }

    // Indicative earthwork profile (exact coordinates from render_figures.py lines 910-924)
    const pitPts = [[152, 0.6], [160, -1.6], [178, -1.6], [186, 0.6]]
      .map(([xm, zm]) => `${xOf(xm).toFixed(1)},${yOfZ(zm).toFixed(1)}`)
      .join(' ');
    const aIn = S.segments[2].x0; // 230 m
    const moundPts = [];
    const ramp = (u) => 0.5 * (1.0 - Math.cos(Math.PI * clamp01(u)));
    for (let xm = aIn + 2; xm <= S.length_m; xm += 2) {
      const zm = 0.6 + 1.5 * ramp((xm - aIn - 2) / 20.0) * ramp((S.length_m - xm) / 12.0);
      moundPts.push(`${xOf(xm).toFixed(1)},${yOfZ(zm).toFixed(1)}`);
    }
    const xProbe = S.segments[1].x0 + 4.5;

    // 12 Projected Boreholes at exact true depths (with minimum 16px horizontal label spacing so BH064 & BH029 never crowd!)
    const holeLabelX = S.holes.map((h) => xOf(h.x_m));
    for (let k = 1; k < holeLabelX.length; k++) {
      if (holeLabelX[k] - holeLabelX[k - 1] < 16.0) {
        const mid = 0.5 * (holeLabelX[k] + holeLabelX[k - 1]);
        holeLabelX[k - 1] = mid - 8.0;
        holeLabelX[k] = mid + 8.0;
      }
    }
    let holesSvg = '';
    S.holes.forEach((h, idx) => {
      const hx = xOf(h.x_m);
      const lx = holeLabelX[idx];
      let maxD = h.natural_m !== null ? h.natural_m : 0.5;
      h.samples.forEach((sp) => { if (sp.depth_m > maxD) maxD = sp.depth_m; });
      holesSvg += `<line x1="${hx.toFixed(1)}" y1="${y0.toFixed(1)}" x2="${hx.toFixed(1)}" y2="${yOfZ(-maxD).toFixed(1)}" stroke="rgba(236,234,228,0.48)" stroke-width="1.0" />`;
      if (h.natural_m !== null) {
        const yn = yOfZ(-h.natural_m);
        holesSvg += `<path d="M${(hx - 2.8).toFixed(1)},${(yn - 2.8).toFixed(1)} L${(hx + 2.8).toFixed(1)},${(yn + 2.8).toFixed(1)} M${(hx + 2.8).toFixed(1)},${(yn - 2.8).toFixed(1)} L${(hx - 2.8).toFixed(1)},${(yn + 2.8).toFixed(1)}" stroke="#a3a9b5" stroke-width="1.15" />`;
      }
      h.samples.forEach((sp) => {
        const ys = yOfZ(-sp.depth_m);
        holesSvg += `<circle cx="${hx.toFixed(1)}" cy="${ys.toFixed(1)}" r="${sp.exc ? 3.8 : 3.2}" fill="${sp.exc ? '#d84a62' : '#eceae4'}" stroke="#090b0f" stroke-width="0.85" />`;
      });
      const yLbl = ySecTop - 8;
      holesSvg += `<polyline points="${lx.toFixed(1)},${(ySecTop - 6).toFixed(1)} ${hx.toFixed(1)},${(ySecTop - 1).toFixed(1)} ${hx.toFixed(1)},${y0.toFixed(1)}" fill="none" stroke="rgba(236,234,228,0.22)" stroke-width="0.75" />`;
      holesSvg += `<text x="${(lx + 3.2).toFixed(1)}" y="${yLbl}" fill="#a3a9b5" font-size="9.5" font-family="CascadiaMonoLocal, monospace" text-anchor="start" transform="rotate(-90 ${lx.toFixed(1)} ${yLbl})">${h.name}</text>`;
    });

    // Numbered callout circles (1, 2, 3, 4)
    const badgeCircle = (xm, zm, num) => {
      const cx = xOf(xm).toFixed(1), cy = yOfZ(zm).toFixed(1);
      return `<circle cx="${cx}" cy="${cy}" r="8.5" fill="#eceae4" stroke="#090b0f" stroke-width="1" /><text x="${cx}" y="${(Number(cy) + 4).toFixed(1)}" fill="#090b0f" font-size="11" font-weight="700" text-anchor="middle">${num}</text>`;
    };

    svg.innerHTML = `
      <defs>
        <pattern id="cover-hatch" width="7" height="7" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">
          <line x1="0" y1="0" x2="0" y2="7" stroke="rgba(236,234,228,0.34)" stroke-width="1" />
        </pattern>
        <linearGradient id="sec-blue-grad" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#0b182c" />
          <stop offset="28%" stop-color="#163b70" />
          <stop offset="56%" stop-color="#2b6ec2" />
          <stop offset="80%" stop-color="#6db0f2" />
          <stop offset="100%" stop-color="#eaf5ff" />
        </linearGradient>
      </defs>
      ${topStrips}
      ${guides}
      ${depthTicks}
      <!-- 600 mm clean cover band with architectural diagonal line-hatching (Fig. 3d) -->
      <rect x="${xL}" y="${yCov.toFixed(1)}" width="${xR - xL}" height="${(y0 - yCov).toFixed(1)}" fill="rgba(236,234,228,0.08)" />
      <rect x="${xL}" y="${yCov.toFixed(1)}" width="${xR - xL}" height="${(y0 - yCov).toFixed(1)}" fill="url(#cover-hatch)" />
      <line x1="${xL}" y1="${yCov.toFixed(1)}" x2="${xR}" y2="${yCov.toFixed(1)}" stroke="#eceae4" stroke-width="1.05" />
      <line x1="${xL}" y1="${y0.toFixed(1)}" x2="${xR}" y2="${y0.toFixed(1)}" stroke="#eceae4" stroke-width="1.05" />

      <!-- Indicative swale excavation pit outside infill & raised landform over mapped infill (unified 1.25px hairline weight) -->
      <polygon points="${pitPts}" fill="#0d1016" />
      <polyline points="${pitPts}" fill="none" stroke="#eceae4" stroke-width="1.25" stroke-dasharray="5,3" />
      <polyline points="${moundPts.join(' ')}" fill="none" stroke="#35b597" stroke-width="1.35" stroke-dasharray="5,3" />

      <!-- Additional borehole in Breach margin (215–230 m) -->
      <line x1="${xOf(xProbe).toFixed(1)}" y1="${yCov.toFixed(1)}" x2="${xOf(xProbe).toFixed(1)}" y2="${yOfZ(-5.0).toFixed(1)}" stroke="#df9f3c" stroke-width="1.25" stroke-dasharray="2.5,2.5" />
      <polygon points="${xOf(xProbe).toFixed(1)},${(yCov - 2).toFixed(1)} ${(xOf(xProbe) - 4).toFixed(1)},${(yCov - 9).toFixed(1)} ${(xOf(xProbe) + 4).toFixed(1)},${(yCov - 9).toFixed(1)}" fill="#df9f3c" />

      ${holesSvg}
      ${badgeCircle(80, 1.65, 1)}
      ${badgeCircle(169, -0.55, 2)}
      ${badgeCircle(xProbe - 10, 1.65, 3)}
      ${badgeCircle((aIn + S.length_m) / 2 + 4, 1.45, 4)}

      <text x="${xL - 16}" y="${ySecTop - 6}" fill="#eceae4" font-size="13" font-weight="600" text-anchor="end">A</text>
      <text x="${xR + 18}" y="${ySecTop - 6}" fill="#eceae4" font-size="13" font-weight="600">A′</text>
      <text x="18" y="${((y0 + ySecBot) / 2).toFixed(1)}" fill="#a3a9b5" font-size="11.5" text-anchor="middle" transform="rotate(-90 18 ${((y0 + ySecBot) / 2).toFixed(1)})">${T('现状地面以下深度 (m)', 'Depth below ground (m)')}</text>

      <!-- Complete Bottom Architectural Key + Strip Colorbar (Spacious 3-Row Corridor, Zero Top Crowding!) -->
      <g transform="translate(${xL}, 358)" font-size="11" fill="#a3a9b5">
        <circle cx="5" cy="-4" r="4" fill="#d84a62" /><text x="14" y="0">${T('超公园 C4SL 填土样品', 'Made-ground sample exceeding park C4SL')}</text>
        <circle cx="268" cy="-4" r="3.5" fill="#eceae4" /><text x="277" y="0">${T('低于 C4SL 填土样品', 'Made-ground sample below park C4SL')}</text>
        <path d="M532,-7 L538,-1 M538,-7 L532,-1" stroke="#a3a9b5" stroke-width="1.3" /><text x="544" y="0">${T('天然地层最浅样品', 'Shallowest sample in natural strata')}</text>

        <rect x="0" y="10" width="18" height="8" fill="rgba(236,234,228,0.10)" stroke="rgba(236,234,228,0.4)" stroke-width="0.7" />
        <rect x="0" y="10" width="18" height="8" fill="url(#cover-hatch)" />
        <text x="24" y="18">${T('600 mm 洁净覆土', '600 mm clean cover')}</text>
        <line x1="264" y1="14" x2="286" y2="14" stroke="#eceae4" stroke-width="1.35" stroke-dasharray="5,3" /><text x="292" y="18">${T('示意竖向轮廓（未经设计）', 'Indicative profile (not designed)')}</text>
        <line x1="530" y1="14" x2="552" y2="14" stroke="rgba(236,234,228,0.52)" stroke-width="1.2" stroke-dasharray="5,3" /><text x="558" y="18">${T('现状地面以下 1.0 m', '1.0 m below existing ground')}</text>

        <text x="0" y="36" fill="#666d7a" font-size="10" font-family="CascadiaMonoLocal, monospace">0%</text>
        <rect x="20" y="29" width="112" height="7" rx="1.5" fill="url(#sec-blue-grad)" stroke="rgba(236,234,228,0.30)" stroke-width="0.7" />
        <text x="137" y="36" fill="#666d7a" font-size="10" font-family="CascadiaMonoLocal, monospace">100%</text>
        <text x="174" y="36" fill="#a3a9b5" font-size="10.8">${T('上方两条蓝白色带：15 次交叉验证划分中该 5 m 元胞被划入的比例（越浅白越高）', 'Upper two blue-white strips: share of 15 CV splits delineating each 5 m cell (lighter = higher)')}</text>
      </g>
    `;

    rulesGrid.innerHTML = `
      <div class="rule-col" style="border-left-color:var(--nca-ice)"><div class="rk">① ${T('600 mm 洁净覆土', '600 mm Clean Cover')}</div><div class="rd">${T('上部 0–1.0 m 超标位置零散分布，具体覆土范围由浅层取样核实。', 'Local clean-cover extent confirmed by shallow sampling across 0–1.0 m.')}</div></div>
      <div class="rule-col" style="border-left-color:var(--fg)"><div class="rk">② ${T('深于 1.0 m 的开挖', 'Excavation Below 1.0 m')}</div><div class="rd">${T('植草沟、树穴与管线布置在历史回填范围外，并经局部取样核验。', 'Swales, tree pits, and utilities sited outside mapped infill and verified locally.')}</div></div>
      <div class="rule-col" style="border-left-color:var(--margin)"><div class="rk">③ ${T('回填边缘补充钻孔', 'Breach Margin Boreholes')}</div><div class="rd">${T('划定开挖边界前，在 0.53 公顷 Breach 分区边缘补充钻孔。', 'Targeted boreholes in the 0.53 ha Breach margin before excavation limits are set.')}</div></div>
      <div class="rule-col" style="border-left-color:var(--infill)"><div class="rk">④ ${T('保持或抬升地形', 'Maintained or Raised Landform')}</div><div class="rd">${T('历史回填范围上保持或抬升标高，使深部人工填土原位留用。', 'Maintain or raise levels on mapped infill to retain deeper made ground in situ.')}</div></div>
    `;
  }

  // -----------------------------------------------------------------------
  // 12. Dynamic HUD & 3D Frame Updates
  // -----------------------------------------------------------------------
  const dummyObj = new THREE.Object3D();
  const projVec = new THREE.Vector3();

  function refreshDynamicHUD() {
    const P = PAGES[state.page];
    const u = clamp01(state.t / P.dur);
    scrubberFill.style.width = `${(u * 100).toFixed(2)}%`;
    scrubberHead.style.left = `${(u * 100).toFixed(2)}%`;
    timeReadout.textContent = `${state.t.toFixed(1).padStart(4, '0')} / ${P.dur.toFixed(1)}s`;

    if (state.page === 0) {
      elTopTelemetry.innerHTML =
        `<div><strong>${T('17.07 公顷非封闭公园情景', '17.07 ha unsealed park scenario')}</strong></div>` +
        `<div>${T('6,828 个土体元胞 · 98.1% 无取样记录', '6,828 soil cells · 98.1% unsampled')}</div>`;
    } else if (state.page === 1) {
      if (state.p1Layer < 0) {
        elTopTelemetry.innerHTML =
          `<div><strong>${T('15 个档案与地形图层（23 个输入通道）', '15 archival & terrain layers (23 channels)')}</strong></div>` +
          `<div>${T('历史回填范围：1,179 个元胞（Arup, 2019）', 'Mapped historical infill: 1,179 cells')}</div>`;
      } else {
        const L = D.layers[state.p1Layer];
        const cat = LAYER_CATALOG[L.key];
        elTopTelemetry.innerHTML =
          `<div><strong>${String(state.p1Layer + 1).padStart(2, '0')} · ${state.lang === 'zh' ? L.zh : L.en}</strong></div>` +
          `<div>${state.lang === 'zh' ? cat.srcZh : cat.srcEn} · ${T('置换重要性', 'Importance')} <strong>${L.imp_str}</strong></div>`;
      }
    } else if (state.page === 2) {
      elTopTelemetry.innerHTML =
        `<div><strong>${T('133 个取样位置（208 份人工填土样品）', '133 sampled locations (208 MG samples)')}</strong></div>` +
        `<div>${T('1.0 m 以下超标率：回填内 69.2% · 回填外 14.0%', 'Below 1.0 m exceedance: 69.2% inside · 14.0% outside')}</div>`;
    } else if (state.page === 3) {
      syncAutoCATimeline(state.t);
      updatePage3Widgets();
    } else if (state.page === 4) {
      const showSec = state.t >= 7.8;
      elSectionDrawer.classList.toggle('visible', showSec);
      elRightStage.style.opacity = showSec ? '0' : '1';
      elRightStage.style.pointerEvents = showSec ? 'none' : 'auto';
      const hLbl = state.lang === 'zh' ? HORIZON_LABEL[state.p4Horizon].zh : HORIZON_LABEL[state.p4Horizon].en;
      const dec = D.decision[state.p4Horizon];
      elTopTelemetry.innerHTML =
        `<div><strong>${hLbl}</strong> · ${T('折外 90% 召回率标定', '90% held-out recall target')}</div>` +
        `<div>${T('平均划定面积', 'Mean delineated area')}: <strong>${dec.ha.toFixed(2)} ${T('公顷', 'ha')}</strong> (${dec.ha_min.toFixed(2)}–${dec.ha_max.toFixed(2)})</div>`;
    }

    if (state.page !== 4) {
      elSectionDrawer.classList.remove('visible');
      elRightStage.style.opacity = '1';
      elRightStage.style.pointerEvents = 'auto';
    }
  }

  function update3DScene(nowMs) {
    const p = state.page;
    const t = state.t;
    const wave = nowMs * 0.0018;

    explodedGroup.visible = false;
    boreholeGroup.visible = false;
    stencil3D.visible = false;
    section3DBar.group.visible = false;
    sliceSheetFrame.visible = false;
    Object.values(seedMarkersByHorizon).forEach((m) => (m.visible = false));
    alignmentStems.material.opacity = 0;
    upperRectFrame.material.opacity = 0;

    let showUpperTray = true;
    let showDeepTray = false;
    let upperY = 0;
    let deepY = 0;

    if (p === 0) {
      // Page 00: Direct 1:1 Map-to-Legend Colouring (Fig. 1a: Teal Infill, Amber Breach Margin, Dark-Slate Outside, Light-Pewter Structures, Zone Boundaries)
      setUpperContourDatum(2.14);
      upperInfillLine.userData.setOpacity(0.92);
      upperMarginLine.userData.setOpacity(0.86);
      upperZones.material.opacity = 0.58;
      for (let i = 0; i < N; i++) {
        if (G.soil[i] === 0) {
          dummyObj.position.set(wx[i], 0, wz[i]);
          dummyObj.scale.set(0.001, 0.001, 0.001);
        } else {
          const elevNorm = G.dtm[i] / 255;
          const scan = 0.5 + 0.5 * Math.sin(wx[i] * 0.09 - wave * 1.1);
          const shade = 0.78 + elevNorm * 0.28 + Math.pow(scan, 8) * 0.06;
          dummyObj.position.set(wx[i], 0, wz[i]);
          dummyObj.scale.set(1, 0.30 + elevNorm * 1.75, 1);

          if (G.infill[i] === 1) {
            tmpColor.setRGB(0.208 * shade, 0.710 * shade, 0.592 * shade); // Mineral Verdigris Teal
          } else if (G.margin[i] === 1) {
            tmpColor.setRGB(0.875 * shade, 0.624 * shade, 0.235 * shade); // Champagne Ochre Amber
          } else {
            const lum = 0.20 + elevNorm * 0.14 + Math.pow(scan, 8) * 0.04;
            tmpColor.setRGB(lum * 0.88, lum * 0.94, lum * 1.08);           // Dark Architectural Slate
          }
          trayUpper.setColorAt(i, tmpColor);
        }
        dummyObj.updateMatrix();
        trayUpper.setMatrixAt(i, dummyObj.matrix);
      }
    } else if (p === 1) {
      if (state.p1Layer >= 0) {
        // Interactive Individual Layer Inspection Mode (01..15 directly mapped onto the 6,828 cells!)
        const L = D.layers[state.p1Layer];
        const cat = LAYER_CATALOG[L.key];
        const arr = layerVals[state.p1Layer];
        explodedGroup.visible = false;
        alignmentStems.material.opacity = 0;
        const p1Datum = cat.kind === 'zone' ? 1.50 : cat.kind === 'infill' ? 2.50 : cat.kind === 'binary' ? 2.70 : 3.54;
        setUpperContourDatum(p1Datum);
        upperZones.material.opacity = cat.kind === 'zone' ? 0.68 : 0.26;
        upperInfillLine.userData.setOpacity(cat.kind === 'infill' ? 0.96 : 0.35);
        upperMarginLine.userData.setOpacity(cat.kind === 'infill' ? 0.80 : 0.18);

        for (let i = 0; i < N; i++) {
          if (G.soil[i] === 0) {
            dummyObj.scale.set(0.001, 0.001, 0.001);
            dummyObj.position.set(wx[i], 0, wz[i]);
          } else {
            const v = arr[i] / 255.0;
            dummyObj.position.set(wx[i], 0, wz[i]);
            if (cat.kind === 'zone') {
              const zc = ZONE_P1_RGB[G.zone[i]];
              const sh = 0.84 + (G.dtm[i] / 255) * 0.24;
              dummyObj.scale.set(1, 0.36 + G.zone[i] * 0.35, 1);
              tmpColor.setRGB(zc[0] * sh, zc[1] * sh, zc[2] * sh);
            } else if (cat.kind === 'infill') {
              const on = arr[i] > 127;
              dummyObj.scale.set(1, on ? 2.4 : 0.28, 1);
              if (on) tmpColor.setRGB(0.21, 0.71, 0.59);
              else tmpColor.setRGB(0.14, 0.17, 0.21);
            } else if (cat.kind === 'binary') {
              const on = arr[i] > 127;
              dummyObj.scale.set(1, on ? 2.6 : 0.26, 1);
              if (on) tmpColor.setRGB(0.92, 0.82, 0.61); // Warm Archival Gold-Ivory
              else tmpColor.setRGB(0.13, 0.15, 0.19);
            } else {
              dummyObj.scale.set(1, 0.26 + v * 3.2, 1);
              // Warm Sandstone-Ivory continuous ramp (#1c222c -> #787266 -> #f2e4c6)
              const r = v < 0.5 ? lerp(0.11, 0.47, v * 2) : lerp(0.47, 0.95, (v - 0.5) * 2);
              const g = v < 0.5 ? lerp(0.13, 0.45, v * 2) : lerp(0.45, 0.89, (v - 0.5) * 2);
              const b = v < 0.5 ? lerp(0.17, 0.40, v * 2) : lerp(0.40, 0.78, (v - 0.5) * 2);
              tmpColor.setRGB(r, g, b);
            }
            trayUpper.setColorAt(i, tmpColor);
          }
          dummyObj.updateMatrix();
          trayUpper.setMatrixAt(i, dummyObj.matrix);
        }
      } else {
        upperZones.material.opacity = 0.22;
        explodedGroup.visible = true;
        const collapseK = smoothstep(5.6, 9.2, t);
        const stemTop = lerp(39.0, 0.5, collapseK);
        alignmentStems.position.y = 0;
        alignmentStems.scale.set(1, Math.max(0.01, stemTop * smoothstep(0.0, 1.4, t)), 1);
        alignmentStems.material.opacity = (1 - collapseK * 0.85) * 0.34;

        strataPlanes.forEach((sp, idx) => {
          const appear = smoothstep(idx * 0.82, idx * 0.82 + 1.1, t);
          sp.group.visible = appear > 0.01 && collapseK < 0.995;
          sp.group.position.y = lerp(sp.def.yTarget * appear, 0.35, collapseK);
          const alpha = appear * (1 - collapseK * 0.92);
          sp.frame.material.opacity = 0.40 * alpha;
          sp.perim.material.opacity = 0.14 * alpha;
          sp.featContour.material.opacity = 0.88 * alpha;
          sp.pts.material.opacity = 0.90 * alpha;
        });

        setUpperContourDatum(1.50 + 1.12 * collapseK);
        upperInfillLine.userData.setOpacity(0.18 + 0.80 * collapseK);
        upperMarginLine.userData.setOpacity(0.78 * smoothstep(8.0, 10.2, t));

        for (let i = 0; i < N; i++) {
          if (G.soil[i] === 0) {
            dummyObj.scale.set(0.001, 0.001, 0.001);
            dummyObj.position.set(wx[i], 0, wz[i]);
          } else {
            const elevNorm = G.dtm[i] / 255;
            const isInf = G.infill[i] === 1, isMrg = G.margin[i] === 1;
            dummyObj.position.set(wx[i], 0, wz[i]);
            dummyObj.scale.set(1, 0.22 + elevNorm * 1.2 + (isInf ? collapseK * 1.1 : 0), 1);

            const baseLum = 0.16 + elevNorm * 0.26;
            if (isInf && collapseK > 0.01) {
              tmpColor.setRGB(lerp(baseLum, 0.21, collapseK), lerp(baseLum, 0.71, collapseK), lerp(baseLum, 0.59, collapseK));
            } else if (isMrg && collapseK > 0.3) {
              const mk = smoothstep(0.3, 1.0, collapseK);
              tmpColor.setRGB(lerp(baseLum, 0.87, mk), lerp(baseLum, 0.62, mk), lerp(baseLum, 0.24, mk));
            } else {
              tmpColor.setRGB(baseLum * 0.96, baseLum * 0.98, baseLum * 1.04);
            }
            trayUpper.setColorAt(i, tmpColor);
          }
          dummyObj.updateMatrix();
          trayUpper.setMatrixAt(i, dummyObj.matrix);
        }
      }
    } else if (p === 2) {
      boreholeGroup.visible = true;
      const holeAppear = smoothstep(0.2, 2.0, t);
      const sliceFlash = smoothstep(5.0, 5.8, t) * (1 - smoothstep(6.4, 7.4, t));
      const splitK = smoothstep(5.8, 8.6, t);

      if (sliceFlash > 0.01) {
        sliceSheetFrame.visible = true;
        sliceSheetFrame.position.y = -1.0 * DEPTH_SCALE;
        sliceSheetFrame.material.opacity = sliceFlash * 0.9;
      }

      showDeepTray = splitK > 0.02;
      upperY = lerp(0, 14.5, splitK);
      deepY = lerp(-0.5, -13.5, splitK);

      upperRectFrame.material.opacity = splitK * 0.22;
      alignmentStems.position.y = deepY;
      alignmentStems.scale.set(1, Math.max(0.01, upperY - deepY), 1);
      alignmentStems.material.opacity = splitK * 0.22;
      setUpperContourDatum(0.70);
      setDeepContourDatum(0.84);
      upperZones.material.opacity = 0.22;
      upperInfillLine.userData.setOpacity(0.74);
      upperMarginLine.userData.setOpacity(0.50);
      deepInfillLine.userData.setOpacity(0.78);
      deepMarginLine.userData.setOpacity(0.54);

      for (let h = 0; h < holeStems.length; h++) {
        const hs = holeStems[h];
        const x = wx[hs.ci], z = wz[hs.ci];
        const yTop = upperY + 0.3;
        const yEnd = splitK > 0.05 && hs.maxD > 1.0
          ? deepY - (hs.maxD - 1.0) * DEPTH_SCALE * holeAppear
          : upperY - hs.maxD * DEPTH_SCALE * holeAppear;
        const idx6 = h * 6;
        stemPositions[idx6] = x; stemPositions[idx6 + 1] = yTop; stemPositions[idx6 + 2] = z;
        stemPositions[idx6 + 3] = x; stemPositions[idx6 + 4] = yEnd; stemPositions[idx6 + 5] = z;
      }
      stemLineGeo.attributes.position.needsUpdate = true;

      for (let k = 0; k < D.samples.length; k++) {
        const s = D.samples[k];
        const ci = s[0], dm = s[3], isExc = s[4] === 1;
        const sy = dm <= 1.0
          ? upperY + 0.25 - dm * DEPTH_SCALE * holeAppear
          : lerp(upperY - 1.0 * DEPTH_SCALE, deepY, splitK) - (dm - 1.0) * DEPTH_SCALE * holeAppear;
        const sc = holeAppear * (isExc ? 1.18 : 0.88);
        dummyObj.position.set(wx[ci], sy, wz[ci]);
        dummyObj.scale.set(sc, sc, sc);
        dummyObj.updateMatrix();
        sampleNodesMesh.setMatrixAt(k, dummyObj.matrix);
      }
      sampleNodesMesh.instanceMatrix.needsUpdate = true;

      for (let i = 0; i < N; i++) {
        if (G.soil[i] === 0) {
          dummyObj.position.set(wx[i], 0, wz[i]);
          dummyObj.scale.set(0.001, 0.001, 0.001);
          dummyObj.updateMatrix();
          trayUpper.setMatrixAt(i, dummyObj.matrix);
          trayDeep.setMatrixAt(i, dummyObj.matrix);
          continue;
        }
        const loc = locByCell.get(i);
        const isSmp = G.sampled[i] === 1;
        const shState = loc && loc.shallow_0_1m !== undefined ? loc.shallow_0_1m : -1;

        dummyObj.position.set(wx[i], 0, wz[i]);
        dummyObj.scale.set(1, isSmp ? 0.6 : 0.16, 1);
        dummyObj.updateMatrix();
        trayUpper.setMatrixAt(i, dummyObj.matrix);

        if (splitK < 0.2 && isSmp) tmpColor.setHex(loc && loc.all_depths === 1 ? 0xd84a62 : 0xeceae4);
        else if (shState === 1) tmpColor.setHex(0xd84a62);
        else if (shState === 0) tmpColor.setHex(0xeceae4);
        else tmpColor.setRGB(0.11, 0.13, 0.16);
        trayUpper.setColorAt(i, tmpColor);

        if (showDeepTray) {
          const dpState = loc && loc.deep_gt_1m !== undefined ? loc.deep_gt_1m : -1;
          dummyObj.scale.set(1, dpState >= 0 ? 0.75 : 0.18, 1);
          dummyObj.updateMatrix();
          trayDeep.setMatrixAt(i, dummyObj.matrix);
          if (dpState === 1) tmpColor.setHex(0xd84a62);
          else if (dpState === 0) tmpColor.setHex(0xeceae4);
          else tmpColor.setRGB(0.11, 0.13, 0.16);
          trayDeep.setColorAt(i, tmpColor);
        }
      }
    } else if (p === 3) {
      // Page 03: Single Unoccluded Grid Centered Cleanly at Y = 0; Strictly Monochromatic Blue RD-NCA Output!
      syncAutoCATimeline(t);
      showUpperTray = false;
      showDeepTray = true;
      deepY = 0.0;

      setDeepContourDatum(state.ca.topView ? 1.84 : 2.86);
      deepInfillLine.userData.setOpacity(0.96);
      deepMarginLine.userData.setOpacity(0.88);

      const hz = state.ca.horizon;
      if (state.ca.variant !== 'nca_layers') {
        seedMarkersByHorizon[hz].visible = true;
      }

      const sim = getCASimulation(hz, state.ca.variant);
      const sAnim = Math.max(0, Math.min(sim.totalSteps, state.ca.animStep));
      const s0 = Math.floor(sAnim);
      const s1 = Math.min(sim.totalSteps, s0 + 1);
      const frac = sAnim - s0;
      const kInt = Math.min(state.ca.step, sim.totalSteps);
      const kPrev = Math.max(0, kInt - 1);
      const j = OUTCOME_META[state.ca.outcome].j;

      const flashDecay = Math.max(0, 1.0 - (nowMs - state.ca.stepFlashMs) / 400.0);
      const maxBarH = state.ca.topView ? 1.4 : 15.5;
      const lPulse = state.ca.layerPulse;

      stencil3D.visible = true;
      stencil3D.position.set(wx[state.focusCell], deepY + 0.5, wz[state.focusCell]);

      const off0 = s0 * N * NT, off1 = s1 * N * NT;
      const curOff = kInt * N * NT, prevOff = kPrev * N * NT;

      for (let i = 0; i < N; i++) {
        if (G.soil[i] === 0) {
          dummyObj.position.set(wx[i], 0, wz[i]);
          dummyObj.scale.set(0.001, 0.001, 0.001);
          dummyObj.updateMatrix();
          trayDeep.setMatrixAt(i, dummyObj.matrix);
          continue;
        }

        const v = lerp(sim.readout[off0 + i * NT + j], sim.readout[off1 + i * NT + j], frac);
        const d = kInt > 0 ? Math.abs(sim.readout[curOff + i * NT + j] - sim.readout[prevOff + i * NT + j]) : 0;
        const norm = clamp01(v);
        const pulse = Math.min(1, d * 7.0) * flashDecay;

        const h = 0.30 + Math.pow(norm, 1.30) * maxBarH + pulse * 1.1;
        dummyObj.position.set(wx[i], 0, wz[i]);
        dummyObj.scale.set(1, h, 1);
        dummyObj.updateMatrix();
        trayDeep.setMatrixAt(i, dummyObj.matrix);

        const rgb = ncaBlueRGB(norm, pulse, 1.0);
        // Phase 1 (0 - 4.5s): subtly illuminate the Mapped Historical Infill cells in teal & Margin in amber
        // so the audience visually sees Page 01's fill-history layers entering the cells before Step 1!
        if (lPulse > 0.01) {
          if (G.infill[i] === 1) {
            rgb[0] = lerp(rgb[0], 0.21, lPulse * 0.72);
            rgb[1] = lerp(rgb[1], 0.71, lPulse * 0.72);
            rgb[2] = lerp(rgb[2], 0.59, lPulse * 0.72);
          } else if (G.margin[i] === 1) {
            rgb[0] = lerp(rgb[0], 0.87, lPulse * 0.58);
            rgb[1] = lerp(rgb[1], 0.62, lPulse * 0.58);
            rgb[2] = lerp(rgb[2], 0.24, lPulse * 0.58);
          }
        }
        tmpColor.setRGB(rgb[0], rgb[1], rgb[2], THREE.SRGBColorSpace);
        trayDeep.setColorAt(i, tmpColor);
      }
      if (seedMarkersByHorizon[hz].visible) {
        syncSampledMarkerHeights(seedMarkersByHorizon[hz], trayDeep.instanceMatrix.array);
      }
      stencil3D.position.set(
        wx[state.focusCell],
        deepY + Math.max(0.5, trayDeep.instanceMatrix.array[state.focusCell * 16 + 5] - 0.34),
        wz[state.focusCell]
      );
    } else if (p === 4) {
      // Page 04: 15-Split Share Map in Strictly Monochromatic Blue Ramp + Teal Infill Boundary + Section A–A'
      const secK = smoothstep(7.2, 9.2, t);
      showUpperTray = true;
      showDeepTray = false;
      upperY = 0.0;

      setUpperContourDatum(2.74);
      upperZones.material.opacity = 0.20;
      upperInfillLine.userData.setOpacity(0.94);
      upperMarginLine.userData.setOpacity(0.88);
      // Always display the Section A–A' cut line on Page 04 across all three depth horizons!
      section3DBar.group.visible = true;

      const fArr = COVER_FREQ[state.p4Horizon];
      for (let i = 0; i < N; i++) {
        if (G.soil[i] === 0) {
          dummyObj.position.set(wx[i], 0, wz[i]);
          dummyObj.scale.set(0.001, 0.001, 0.001);
          dummyObj.updateMatrix();
          trayUpper.setMatrixAt(i, dummyObj.matrix);
          continue;
        }
        const inSec = secSet.has(i);
        const dim = secK > 0.01 ? (inSec ? 1.15 : lerp(1.0, 0.25, secK)) : 1.0;
        const fu = fArr[i] / 255;
        const hUp = inSec && secK > 0.1
          ? lerp(0.28 + fu * 2.4, 2.8 + fu * 2.0, secK)
          : (0.26 + fu * 2.4) * lerp(1.0, 0.4, inSec ? 0 : secK);

        dummyObj.position.set(wx[i], 0, wz[i]);
        dummyObj.scale.set(1, hUp, 1);
        dummyObj.updateMatrix();
        trayUpper.setMatrixAt(i, dummyObj.matrix);

        if (inSec && secK > 0.35) {
          if (G.infill[i] === 1) tmpColor.setHex(0x35b597);
          else if (G.margin[i] === 1) tmpColor.setHex(0xdf9f3c);
          else tmpColor.setHex(0x88909c);
        } else {
          const rgb = ncaBlueRGB(fu, 0, dim);
          tmpColor.setRGB(rgb[0], rgb[1], rgb[2], THREE.SRGBColorSpace);
        }
        trayUpper.setColorAt(i, tmpColor);
      }
    }

    trayUpperGroup.position.y = upperY;
    trayDeepGroup.position.y = deepY;
    trayUpperGroup.visible = showUpperTray;
    trayDeepGroup.visible = showDeepTray;

    if (showUpperTray) {
      trayUpper.instanceMatrix.needsUpdate = true;
      if (trayUpper.instanceColor) trayUpper.instanceColor.needsUpdate = true;
    }
    if (showDeepTray) {
      trayDeep.instanceMatrix.needsUpdate = true;
      if (trayDeep.instanceColor) trayDeep.instanceColor.needsUpdate = true;
    }
  }

  function projectToScreen(x, y, z) {
    projVec.set(x, y, z).project(camera);
    return {
      x: (projVec.x * 0.5 + 0.5) * window.innerWidth,
      y: (-projVec.y * 0.5 + 0.5) * window.innerHeight,
      vis: projVec.z < 1.0,
    };
  }

  function updateScreenProjections() {
    let linesHtml = '';
    const leftRect = document.getElementById('left-stage').getBoundingClientRect();
    const rightRect = elRightStage.getBoundingClientRect();
    const safeL = leftRect.right + 14;
    const safeR = (elSectionDrawer.classList.contains('visible')
      ? elSectionDrawer.getBoundingClientRect().left
      : rightRect.left) - 14;

    const bUp = document.getElementById('badge-tray-up');
    const bDp = document.getElementById('badge-tray-dp');
    if (bUp && bDp) {
      const bothVisible = trayUpperGroup.visible && trayDeepGroup.visible;
      if (bothVisible) {
        const sU = projectToScreen(fx0 - 1.5, trayUpperGroup.position.y, -16);
        const sD = projectToScreen(fx0 - 1.5, trayDeepGroup.position.y, -16);
        bUp.style.left = `${Math.max(safeL + 160, sU.x).toFixed(1)}px`;
        bUp.style.top = `${sU.y.toFixed(1)}px`;
        bUp.style.opacity = sU.vis ? '0.95' : '0';
        bDp.style.left = `${Math.max(safeL + 160, sD.x).toFixed(1)}px`;
        bDp.style.top = `${sD.y.toFixed(1)}px`;
        bDp.style.opacity = sD.vis ? '0.95' : '0';
      } else {
        bUp.style.opacity = '0';
        bDp.style.opacity = '0';
      }
    }

    function placeReticleClamped(rObj, sc, stroke) {
      const card = rObj.el.querySelector('.reticle-card');
      const cardW = card ? Math.max(220, card.offsetWidth || 244) : 244;
      let ox = rObj.ox;
      if (sc.x + ox + cardW > safeR) ox = Math.min(-cardW - 14, safeR - cardW - sc.x);
      if (sc.x + ox < safeL) ox = safeL - sc.x;
      if (card) card.style.left = `${ox.toFixed(1)}px`;
      rObj.el.style.left = `${sc.x.toFixed(1)}px`;
      rObj.el.style.top = `${sc.y.toFixed(1)}px`;
      rObj.el.style.opacity = sc.vis ? '1' : '0';
      if (sc.vis) {
        const anchorX = ox >= 0 ? sc.x + ox : sc.x + ox + cardW;
        linesHtml += `<line x1="${sc.x.toFixed(1)}" y1="${sc.y.toFixed(1)}" x2="${anchorX.toFixed(1)}" y2="${(sc.y + rObj.oy + 14).toFixed(1)}" stroke="${stroke}" stroke-width="1" />`;
      }
    }

    if (state.page === 0) {
      zoneCentroids.forEach((zc) => {
        const elZ = document.getElementById(`zlbl-${zc.zId}`);
        if (!elZ) return;
        const sc = projectToScreen(zc.x, 2.2, zc.z);
        elZ.style.left = `${sc.x.toFixed(1)}px`;
        elZ.style.top = `${sc.y.toFixed(1)}px`;
        elZ.style.opacity = sc.vis ? '0.96' : '0';
      });
    } else if (state.page === 1) {
      if (state.p1Layer === -1) {
        const collapseK = smoothstep(5.6, 9.2, state.t);
        let prevBadgeY = Infinity;
        strataPlanes.forEach((sp, idx) => {
          const sb = document.getElementById(`sbadge-${idx}`);
          if (!sb) return;
          const show = sp.group.visible && collapseK < 0.78;
          if (!show) {
            sb.style.opacity = '0';
            return;
          }
          const sc = projectToScreen(fx1 + 1.2, sp.group.position.y, 0);
          const bx = Math.min(safeR - 36, sc.x + 10);
          const by = Math.min(prevBadgeY - 21, sc.y);
          prevBadgeY = by;
          sb.style.left = `${bx.toFixed(1)}px`;
          sb.style.top = `${by.toFixed(1)}px`;
          sb.style.opacity = sc.vis ? String((1 - collapseK / 0.78).toFixed(2)) : '0';
          if (sc.vis) {
            linesHtml += `<line x1="${sc.x.toFixed(1)}" y1="${sc.y.toFixed(1)}" x2="${bx.toFixed(1)}" y2="${by.toFixed(1)}" stroke="${sp.def.hex}" stroke-opacity="0.55" stroke-width="1" />`;
          }
        });
      } else if (D.layers[state.p1Layer].key === 'zone') {
        zoneCentroids.forEach((zc) => {
          const elZ = document.getElementById(`zlbl-${zc.zId}`);
          if (!elZ) return;
          const sc = projectToScreen(zc.x, 2.2, zc.z);
          elZ.style.left = `${sc.x.toFixed(1)}px`;
          elZ.style.top = `${sc.y.toFixed(1)}px`;
          elZ.style.opacity = sc.vis ? '0.96' : '0';
        });
      }
    } else if (state.page === 2) {
      const splitK = smoothstep(5.8, 8.6, state.t);
      const yAnchor = lerp(0, -13.5, splitK);
      [
        ['tp052', D.profiles.TP052.cell_idx, 'rgba(214,40,73,0.8)'],
        ['bh037', D.profiles.BH037.cell_idx, 'rgba(238,243,248,0.75)'],
      ].forEach(([key, ci, stroke]) => {
        const rObj = activeReticles[key];
        if (!rObj) return;
        placeReticleClamped(rObj, projectToScreen(wx[ci], yAnchor, wz[ci]), stroke);
      });
    } else if (state.page === 3) {
      const ci = state.focusCell;
      const scFocus = projectToScreen(wx[ci], 2.0, wz[ci]);
      const nmEl = document.getElementById('num-matrix-grid');
      if (scFocus.vis && nmEl) {
        const rect = nmEl.getBoundingClientRect();
        linesHtml += `<line x1="${scFocus.x.toFixed(1)}" y1="${scFocus.y.toFixed(1)}" x2="${rect.left.toFixed(1)}" y2="${(rect.top + rect.height * 0.5).toFixed(1)}" stroke="rgba(203,229,255,0.55)" stroke-width="1" stroke-dasharray="3,3" />`;
      }

      const gauges = [
        ['infill', anchorInfill, 14.5, 'rgba(53,181,151,0.78)'],
        ['margin', anchorMargin, 7.5, 'rgba(223,159,60,0.78)'],
      ];
      gauges.forEach(([gk, aIdx, liftY, stroke]) => {
        const gEl = document.getElementById(`zg-${gk}`);
        if (!gEl) return;
        const p3d = projectToScreen(wx[aIdx], 0.5, wz[aIdx]);
        const pTag = projectToScreen(wx[aIdx], liftY, wz[aIdx]);
        const cx = Math.max(safeL + 98, Math.min(safeR - 98, pTag.x));
        const cy = Math.max(90, Math.min(window.innerHeight - 86, pTag.y));
        gEl.style.left = `${cx.toFixed(1)}px`;
        gEl.style.top = `${cy.toFixed(1)}px`;
        gEl.style.opacity = p3d.vis ? '0.96' : '0';
        if (p3d.vis) {
          linesHtml += `<line x1="${p3d.x.toFixed(1)}" y1="${p3d.y.toFixed(1)}" x2="${cx.toFixed(1)}" y2="${cy.toFixed(1)}" stroke="${stroke}" stroke-width="1" />`;
          linesHtml += `<circle cx="${p3d.x.toFixed(1)}" cy="${p3d.y.toFixed(1)}" r="2.5" fill="${stroke}" />`;
        }
      });
    } else if (state.page === 4) {
      const bA = document.getElementById('sec-end-a');
      const bAp = document.getElementById('sec-end-ap');
      const secOpen = elSectionDrawer.classList.contains('visible');
      if (bA && bAp) {
        if (secOpen) {
          bA.style.opacity = '0';
          bAp.style.opacity = '0';
          bA.style.pointerEvents = 'none';
          bAp.style.pointerEvents = 'none';
        } else {
          const pW = projectToScreen(section3DBar.x0, 2.8, section3DBar.zSec);
          const pE = projectToScreen(section3DBar.x1, 2.8, section3DBar.zSec);
          const vis = pW.vis && pE.vis;
          const dx = pE.x - pW.x, dy = pE.y - pW.y;
          const len = Math.max(1, Math.hypot(dx, dy));
          const ux = dx / len, uy = dy / len;
          const nx = -uy, ny = ux;

          if (vis) {
            // Precision 1.25px architectural dash-dot section cut line with soft translucent contrast whisper & fine perpendicular ticks
            const tHalf = 5.5;
            const wx0 = pW.x, wy0 = pW.y, ex0 = pE.x, ey0 = pE.y;
            const lxW = wx0 - ux * 7, lyW = wy0 - uy * 7;
            const lxE = ex0 + ux * 7, lyE = ey0 + uy * 7;
            linesHtml +=
              // Subtle soft obsidian contrast whisper (never looks like a thick black outline, keeps crisp legibility over pale blue cells)
              `<line x1="${wx0.toFixed(1)}" y1="${wy0.toFixed(1)}" x2="${ex0.toFixed(1)}" y2="${ey0.toFixed(1)}" stroke="rgba(9,11,15,0.56)" stroke-width="2.8" stroke-linecap="round" />` +
              `<line x1="${(wx0 - nx * tHalf).toFixed(1)}" y1="${(wy0 - ny * tHalf).toFixed(1)}" x2="${(wx0 + nx * tHalf).toFixed(1)}" y2="${(wy0 + ny * tHalf).toFixed(1)}" stroke="rgba(9,11,15,0.56)" stroke-width="2.6" />` +
              `<line x1="${(ex0 - nx * tHalf).toFixed(1)}" y1="${(ey0 - ny * tHalf).toFixed(1)}" x2="${(ex0 + nx * tHalf).toFixed(1)}" y2="${(ey0 + ny * tHalf).toFixed(1)}" stroke="rgba(9,11,15,0.56)" stroke-width="2.6" />` +
              // Fine 1.25px warm-ivory architectural center-section line + end-ticks + 1px leader ticks to frosted A / A' pills
              `<line x1="${wx0.toFixed(1)}" y1="${wy0.toFixed(1)}" x2="${ex0.toFixed(1)}" y2="${ey0.toFixed(1)}" stroke="#eceae4" stroke-width="1.25" stroke-dasharray="7,2.5,1.5,2.5" />` +
              `<line x1="${(wx0 - nx * tHalf).toFixed(1)}" y1="${(wy0 - ny * tHalf).toFixed(1)}" x2="${(wx0 + nx * tHalf).toFixed(1)}" y2="${(wy0 + ny * tHalf).toFixed(1)}" stroke="#eceae4" stroke-width="1.25" />` +
              `<line x1="${(ex0 - nx * tHalf).toFixed(1)}" y1="${(ey0 - ny * tHalf).toFixed(1)}" x2="${(ex0 + nx * tHalf).toFixed(1)}" y2="${(ey0 + ny * tHalf).toFixed(1)}" stroke="#eceae4" stroke-width="1.25" />` +
              `<line x1="${wx0.toFixed(1)}" y1="${wy0.toFixed(1)}" x2="${lxW.toFixed(1)}" y2="${lyW.toFixed(1)}" stroke="rgba(236,234,228,0.42)" stroke-width="1" />` +
              `<line x1="${ex0.toFixed(1)}" y1="${ey0.toFixed(1)}" x2="${lxE.toFixed(1)}" y2="${lyE.toFixed(1)}" stroke="rgba(236,234,228,0.42)" stroke-width="1" />`;
          }

          bA.style.left = `${(pW.x - ux * 19).toFixed(1)}px`;
          bA.style.top = `${(pW.y - uy * 19).toFixed(1)}px`;
          bA.style.opacity = vis ? '0.96' : '0';
          bA.style.pointerEvents = vis ? 'auto' : 'none';

          bAp.style.left = `${(pE.x + ux * 21).toFixed(1)}px`;
          bAp.style.top = `${(pE.y + uy * 21).toFixed(1)}px`;
          bAp.style.opacity = vis ? '0.96' : '0';
          bAp.style.pointerEvents = vis ? 'auto' : 'none';
        }
      }
    }

    elLeaderSvg.innerHTML = linesHtml;
  }

  // -----------------------------------------------------------------------
  // 13. Main Loop & Boot
  // -----------------------------------------------------------------------
  let hudTickAcc = 0;

  function tick(nowMs) {
    requestAnimationFrame(tick);
    const dt = Math.min(0.08, (nowMs - state.lastFrameMs) / 1000);
    state.lastFrameMs = nowMs;

    if (state.playing && !isScrubbing && !(state.page === 3 && state.ca.manual)) {
      const dur = PAGES[state.page].dur;
      if (state.t < dur) {
        state.t = Math.min(dur, state.t + dt);
        if (state.t >= dur && state.autoNext && !state.autoAdvanceTimer) {
          state.autoAdvanceTimer = setTimeout(() => {
            state.autoAdvanceTimer = null;
            if (state.playing && state.autoNext && !(state.page === 3 && state.ca.manual)) {
              goToPage((state.page + 1) % PAGES.length, 0);
            }
          }, 1800);
        }
      }
    }

    if (state.page === 3) {
      const diffS = state.ca.step - state.ca.animStep;
      if (Math.abs(diffS) > 0.002) state.ca.animStep += diffS * Math.min(1.0, dt * 10.0);
      else state.ca.animStep = state.ca.step;
    }

    applyCamera();
    update3DScene(nowMs);
    renderer.render(scene, camera);
    updateScreenProjections();

    hudTickAcc += dt;
    if (hudTickAcc >= 0.08) {
      hudTickAcc = 0;
      refreshDynamicHUD();
    }
  }

  window.addEventListener('resize', () => {
    camera.aspect = container.clientWidth / container.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(container.clientWidth, container.clientHeight);
  });

  document.documentElement.lang = state.lang === 'zh' ? 'zh-CN' : 'en';
  getCASimulation('deep_gt_1m', 'nca');
  getCASimulation('shallow_0_1m', 'nca');
  updateSwitchLabels();
  refreshStaticHUD();
  refreshDynamicHUD();
  requestAnimationFrame(tick);
})();
