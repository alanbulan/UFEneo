#!/usr/bin/env node
/**
 * Deterministic offline composition of the vendored PixelFX modules (`third_party/pixelfx`).
 *
 * node tools/art/bake_pixelfx.mjs --all --write
 * node tools/art/bake_pixelfx.mjs --all --check
 * node tools/art/bake_pixelfx.mjs --recipe ultraman_fx_slash_flight --write
 *
 * Rich multi-hue 1x1 native Tokusatsu RGB pixel art using third_party/pixelfx particle simulations,
 * volumetric FBM plasma turbulence, fire tongues/sparks, lightning forks, beams, bolts, impacts,
 * crystals, and 8x8 Bayer ordered binary alpha {0, 255}.
 */
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { inflateSync } from 'node:zlib';
import {
  Rng, TAU, WHITE, bolt, clearFrame, composite, createFrame, crystal, fit, flare,
  forks, hex, mix, painterFor, rand, sparkle,
} from '../../third_party/pixelfx/src/core/index.js';
import { ember, firePuff, flameBlade, hotFirst, spark } from '../../third_party/pixelfx/src/fx/fire/_lib.js';
import { edgeFade, loadEffect, renderFrames } from '../../third_party/pixelfx/tools/lib/fxlib.mjs';
import { encodePNG } from '../../third_party/pixelfx/tools/lib/png.mjs';

const TOOL = fileURLToPath(import.meta.url);
const ROOT = realpathSync(resolve(dirname(TOOL), '../..'));
const REGISTRY = join(ROOT, 'content/presentation/phase3_projectiles.json');
const IMPACT_REGISTRY = join(ROOT, 'content/presentation/impact_effects.json');
const OUTPUT = join(ROOT, 'assets/fx/phase3');

// Chromatic luminance-ordered base arrays (passed as recipe.palette so fit()/flare()/crystal()/source() stay luminance-ordered)
const ICE = ['#0a163c', '#102f5e', '#175288', '#2278b4', '#38a0d8', '#68cef0', '#a4effa', '#dbfaff', '#ffffff'];
const ZAP = ['#071638', '#0c3066', '#12549e', '#1c80d0', '#2cb0eb', '#64deff', '#b4f6ff', '#e8fdff', '#ffffff'];
const ZAP_GOLD = ['#160b42', '#2c1882', '#3c40cc', '#527cf5', '#7ec2ff', '#c0eeff', '#fff0a4', '#ffffff'];
const M87_SOLAR = ['#120b40', '#1e2080', '#264ad0', '#3884f8', '#6cc4ff', '#bceeff', '#fff4b4', '#ffffff'];
const RECHARGE_GOLD = ['#2c1206', '#5e2608', '#9c480c', '#d87e12', '#ffb424', '#ffe058', '#fff5b0', '#ffffff'];
const SPECIUM = ['#081036', '#0e2872', '#144cb4', '#1c7ce6', '#30b0ff', '#62e4ff', '#a8f6ff', '#dffeff', '#ffffff'];
const WATER = ['#071e3a', '#0c3e6c', '#146aa0', '#209cd0', '#44ccee', '#8aefff', '#d4fcff', '#ffffff'];
const TELE = ['#1a0b44', '#361886', '#5e2cc4', '#8e4eed', '#bd86ff', '#7ed8ff', '#d4f6ff', '#ffffff'];
const FIRE = ['#2c070a', '#640c0c', '#ac1a0c', '#e03a0e', '#f86c14', '#ffa422', '#ffd440', '#fff49c', '#ffffff'];
const GUARD_CYAN = ['#081642', '#143486', '#2062cc', '#38a4f4', '#72e0ff', '#bcf6ff', '#e8fdff', '#ffffff'];
const IMPACT_WARM = ['#2e0808', '#74140a', '#c42c0c', '#f45c14', '#ff9222', '#ffca3c', '#fff28c', '#ffffff'];
const RING_GOLD = ['#301406', '#6a2c08', '#a8520c', '#e28a14', '#ffbc28', '#ffe464', '#fff7ba', '#ffffff'];

// Rich 22-28 color multi-hue RGB specs (primary chromatic ramp + secondary contrasting hue accents + hot core)
const RICH_SPECS = [
  {
    key: ICE,
    main: ['#0a163c', '#0f2958', '#144478', '#1c64a0', '#2c88c4', '#48aee0', '#74d4f2', '#a8effa', '#d8faff', '#f2feff', '#ffffff'],
    alt: ['#1d1e5c', '#363b8a', '#5a62b8', '#8c96e4', '#bfc8f8', '#78f0e8', '#c6fff8'],
    hot: ['#2c88c4', '#68cef0', '#b4f6ff', '#e8fdff', '#ffffff'],
  },
  {
    key: ZAP,
    main: ['#071638', '#0b2a5c', '#104488', '#1666b8', '#228ee0', '#3ab8f5', '#6ee0ff', '#b0f5ff', '#e0fcff', '#ffffff'],
    alt: ['#181c62', '#2c3ca8', '#4e6cf0', '#8ea8ff', '#1c8896', '#46d8c4', '#9cffec', '#ffe888'],
    hot: ['#1c80d0', '#50ccff', '#a8f2ff', '#fff4b0', '#ffffff'],
  },
  {
    key: ZAP_GOLD,
    main: ['#160b42', '#261472', '#342ea8', '#4252dc', '#5886fa', '#84beff', '#bee8ff', '#eaf8ff', '#ffffff'],
    alt: ['#38105c', '#7420a8', '#b84cf0', '#7a3408', '#c4640e', '#f89c1c', '#ffd43c', '#fff08c', '#fffbe0'],
    hot: ['#d88212', '#ffbe28', '#ffe86e', '#fff8c4', '#ffffff'],
  },
  {
    key: M87_SOLAR,
    main: ['#120b40', '#1a1a6c', '#2236b0', '#2c5ee0', '#4094ff', '#72c8ff', '#b4ecff', '#e4faff', '#ffffff'],
    alt: ['#3c0c38', '#7e1a10', '#c84210', '#f4781a', '#ffae2e', '#ffe062', '#fff4aa', '#fffce0', '#5830b8'],
    hot: ['#c84410', '#f8861e', '#ffc83c', '#fff098', '#ffffff'],
  },
  {
    key: RECHARGE_GOLD,
    main: ['#2c1206', '#562208', '#8c3c0a', '#c4640e', '#f09418', '#ffc02c', '#ffe260', '#fff4a8', '#fffce0', '#ffffff'],
    alt: ['#4a0c16', '#8c1814', '#cf3812', '#ff701c', '#2a4a8c', '#5eb8ff', '#b8f4ff'],
    hot: ['#f09418', '#ffc834', '#ffec84', '#fffad2', '#ffffff'],
  },
  {
    key: SPECIUM,
    main: ['#081036', '#0c205e', '#103892', '#1658cc', '#2082f0', '#38b4ff', '#70e4ff', '#b0f6ff', '#e2fdff', '#ffffff'],
    alt: ['#261466', '#4626a4', '#7044dc', '#a46cf8', '#187c9e', '#52f0dc', '#ffd868', '#fff4b8'],
    hot: ['#2082f0', '#5ce2ff', '#b4f8ff', '#fff6cc', '#ffffff'],
  },
  {
    key: WATER,
    main: ['#071e3a', '#0a325c', '#105088', '#1672b4', '#229cd8', '#42c4ec', '#7ee6fa', '#bcf6ff', '#e6fdff', '#ffffff'],
    alt: ['#10265e', '#1e4294', '#386cc4', '#0e6672', '#20a8a4', '#64ecd8', '#b8fff2'],
    hot: ['#229cd8', '#68dcf8', '#bef8ff', '#f0feff', '#ffffff'],
  },
  {
    key: TELE,
    main: ['#1a0b44', '#2e1472', '#4c20a8', '#7234d8', '#9a54f2', '#c284ff', '#e2bcff', '#ffffff'],
    alt: ['#0c2668', '#164ea8', '#2684e8', '#50c4ff', '#98ecff', '#d8f8ff', '#b42c8c', '#f45cc4'],
    hot: ['#9a54f2', '#cc96ff', '#92e2ff', '#e8fbff', '#ffffff'],
  },
  {
    key: FIRE,
    main: ['#2c070a', '#580a0c', '#8e120c', '#c6240c', '#f04610', '#ff7618', '#ffa828', '#ffd448', '#fff090', '#fffad4', '#ffffff'],
    alt: ['#460a2c', '#7e144a', '#b82868', '#3e1e36', '#66344c', '#9ecfff', '#ffe074'],
    hot: ['#f04610', '#ff9820', '#ffdc58', '#fff8b8', '#ffffff'],
  },
  {
    key: GUARD_CYAN,
    main: ['#081642', '#102c72', '#1848aa', '#246ee0', '#389ef8', '#64d2ff', '#a8f0ff', '#dafcff', '#ffffff'],
    alt: ['#261868', '#462ea8', '#7256dc', '#0e5c78', '#229ea8', '#62e8dc', '#ffe68c'],
    hot: ['#389ef8', '#7ee6ff', '#ccfaff', '#fff8d4', '#ffffff'],
  },
  {
    key: IMPACT_WARM,
    main: ['#2e0808', '#62100a', '#9c1e0c', '#d8380e', '#fa6616', '#ff9c24', '#ffcd40', '#fff08c', '#fffad4', '#ffffff'],
    alt: ['#3e1634', '#722650', '#b44268', '#244890', '#60b8ff', '#bfefff'],
    hot: ['#fa6616', '#ffb42e', '#ffe874', '#fff9c8', '#ffffff'],
  },
  {
    key: RING_GOLD,
    main: ['#301406', '#5e2608', '#94420a', '#cc6e10', '#f89e1c', '#ffc836', '#ffe66e', '#fff6b8', '#ffffff'],
    alt: ['#54120c', '#982010', '#dc4616', '#ff7c24', '#264c98', '#74ccff', '#d4f6ff'],
    hot: ['#f89e1c', '#ffd248', '#fff098', '#fffbe0', '#ffffff'],
  },
];

const PAL_MAP = new Map(RICH_SPECS.map(spec => [spec.key, {
  core: fit(spec.key, 7),
  main: spec.main.map(hex),
  alt: spec.alt.map(hex),
  hot: spec.hot.map(hex),
  quant: [...new Set([...spec.main, ...spec.alt, ...spec.hot, '#ffffff'])],
}]));
function getPal(palette) {
  return PAL_MAP.get(palette) ?? {
    core: fit(palette, 7),
    main: palette.map(hex),
    alt: fit(palette, 7),
    hot: [fit(palette, 7)[4], fit(palette, 7)[5], fit(palette, 7)[6], WHITE],
    quant: [...new Set([...palette, '#ffffff'])],
  };
}

const Q_CONTOURS = {"ultraman":{"w":208,"h":208,"anc":[104,198],"policy_anc":[0,0],"zdist":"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"},"zoffy":{"w":208,"h":208,"anc":[104,198],"policy_anc":[-25,0],"zdist":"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"},"zetton":{"w":256,"h":256,"anc":[128,248],"policy_anc":[0,0],"zdist":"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"}};
const distCache = new Map();
function getQDist(fighter) {
  if (distCache.has(fighter)) return distCache.get(fighter);
  const spec = Q_CONTOURS[fighter];
  const raw = inflateSync(Buffer.from(spec.zdist, 'base64'));
  distCache.set(fighter, { w: spec.w, h: spec.h, data: raw });
  return distCache.get(fighter);
}

const BAYER = [
  0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26,
  12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22,
  3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25,
  15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21,
];

const cache = new Map();
const hash = data => createHash('sha256').update(data).digest('hex');
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const fract = x => x - Math.floor(x);
const cIn = (v, lim, pad = 6) => clamp(v, pad, lim - 1 - pad);
const palette8 = pal => { const C = fit(pal, 7); return [...C.slice(0, 6), C[6], WHITE]; };
const sampleRamp = (ramp, t) => ramp[clamp(Math.floor(clamp(t, 0, 0.9999) * ramp.length), 0, ramp.length - 1)];

// Deterministic 2D value noise & 3-octave FBM for organic plasma/flame/fog turbulence
function hash2(ix, iy, seed) {
  let n = (Math.imul(ix, 374761393) + Math.imul(iy, 668265263) + Math.imul(seed, 1442695041)) | 0;
  n = (n ^ (n >>> 13)) | 0;
  n = Math.imul(n, 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
}
function vnoise2(x, y, seed) {
  const ix = Math.floor(x), iy = Math.floor(y);
  const fx = x - ix, fy = y - iy;
  const u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
  const a = hash2(ix, iy, seed), b = hash2(ix + 1, iy, seed);
  const c = hash2(ix, iy + 1, seed), d = hash2(ix + 1, iy + 1, seed);
  return (a + (b - a) * u) + ((c + (d - c) * u) - (a + (b - a) * u)) * v;
}
function fbm2(x, y, seed) {
  return 0.56 * vnoise2(x, y, seed)
    + 0.30 * vnoise2(x * 2.03 + 11.3, y * 2.07 + 7.1, seed + 17)
    + 0.14 * vnoise2(x * 4.11 + 23.7, y * 4.17 + 19.3, seed + 53);
}

function insideRoot(path) {
  const rel = relative(ROOT, resolve(path));
  if (rel === '..' || rel.startsWith(`..${sep}`) || rel.startsWith(sep)) {
    throw new Error(`Output is outside repository: ${path}`);
  }
  let parent = existsSync(path) ? path : dirname(path);
  while (!existsSync(parent)) parent = dirname(parent);
  const real = relative(ROOT, realpathSync(parent));
  if (real === '..' || real.startsWith(`..${sep}`) || real.startsWith(sep)) {
    throw new Error(`Output parent resolves outside repository: ${path}`);
  }
  return path;
}

function hexColor(text) {
  return [1, 3, 5].map(o => Number.parseInt(text.slice(o, o + 2), 16));
}

function blank(width, height) {
  return { width, height, data: new Uint8ClampedArray(width * height * 4) };
}

function over(target, x, y, color, opacity = 1) {
  x = Math.round(x); y = Math.round(y);
  if (x < 0 || y < 0 || x >= target.width || y >= target.height) return;
  const a = clamp(color[3] / 255 * opacity, 0, 1);
  if (a <= 0) return;
  const i = (y * target.width + x) * 4, old = target.data[i + 3] / 255;
  const next = a + old * (1 - a);
  for (let c = 0; c < 3; c++) {
    target.data[i + c] = (color[c] * a + target.data[i + c] * old * (1 - a)) / next;
  }
  target.data[i + 3] = 255 * next;
}

function clearMargins(rgbaObj, margin = 2, maxX = null) {
  const { width: w, height: h, data } = rgbaObj;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (x < margin || x >= w - margin || y < margin || y >= h - margin || (maxX !== null && x > maxX)) {
        data.fill(0, (y * w + x) * 4, (y * w + x) * 4 + 4);
      }
    }
  }
  return rgbaObj;
}

async function source(id, seed, palette, mode = 'full') {
  const key = JSON.stringify([id, seed, palette, mode]);
  if (cache.has(key)) return cache.get(key);
  const fx = await loadEffect(id);
  let mod = fx.mod;
  if (mode === 'softOnly') {
    if (id !== 'impacts/bullet-impact') throw new Error('Only impacts/bullet-impact supports softOnly.');
    const orig = fx.mod;
    mod = {
      meta: orig.meta,
      create(options) {
        const live = orig.create(options);
        return { update: dt => live.update(dt), draw: painter => live.drawBack(painter) };
      },
    };
  }
  const rendered = renderFrames({ ...fx, mod }, {
    fps: 60, seed, actor: false, bg: 'none',
    options: { palette: mode === 'full8' ? palette8(palette) : fit(palette, 8), stone: '#89b9cc', height: 24, seed },
  });
  cache.set(key, rendered);
  return rendered;
}

function frameAt(rendered, seconds) {
  return rendered.frames[clamp(Math.round(seconds * rendered.fps), 0, rendered.n - 1)].clear;
}

function placeMist(target, rendered, seconds, at, scale, opacity, mask) {
  const pixels = frameAt(rendered, seconds);
  const x0 = 116, y0 = 60;
  const left = Math.max(2, Math.floor(at[0]));
  const right = Math.min(target.width - 3, Math.ceil(at[0] + 72 * scale[0]));
  const top = Math.max(2, Math.floor(at[1] - 38 * scale[1]));
  const bottom = Math.min(target.height - 3, Math.ceil(at[1] + 30 * scale[1]));
  for (let y = top; y <= bottom; y++) {
    for (let x = left; x <= right; x++) {
      const sx = Math.round(x0 - (x - at[0]) / scale[0]);
      const sy = Math.round(y0 + (y - at[1]) / scale[1]);
      if (sx < 36 || sx > 113 || sy < 20 || sy > 88) continue;
      const i = (sy * rendered.w + sx) * 4;
      if (!pixels[i + 3]) continue;
      const w = mask ? mask(x, y) : 1;
      if (w > 0) over(target, x, y, pixels.subarray(i, i + 4), opacity * w);
    }
  }
}

function renderCanvas(width, height, fn, fadeEdge = 4, borderMargin = 2) {
  const frame = createFrame(width, height);
  clearFrame(frame);
  const painter = painterFor(frame);
  fn(painter, frame);
  if (fadeEdge > 0) edgeFade(frame, fadeEdge);
  const out = { width, height, data: composite(frame, new Uint8ClampedArray(width * height * 4), null) };
  if (borderMargin > 0) clearMargins(out, borderMargin);
  return out;
}

// Draw thick shaded volumetric polygon arc (multi-layer RGB lightning / energy ribbon)
function drawRibbon(p, pts, P, halfW = 1.6, alpha = 1.0) {
  for (let i = 1; i < pts.length; i++) {
    const [x0, y0] = pts[i - 1], [x1, y1] = pts[i];
    const w = halfW * 2;
    p.beam(x0, y0, x1, y1, w, (u, v) => {
      if (v < 0.25) return WHITE;
      if (v < 0.48) return P.hot[Math.max(0, P.hot.length - 3)];
      if (v < 0.76) return P.alt[Math.min(P.alt.length - 1, Math.floor(P.alt.length * 0.6))];
      return P.main[Math.min(P.main.length - 1, 2)];
    }, alpha);
  }
}

function drawBoltShaded(p, pts, P, wGlow = 3.2, alpha = 1.0, branch = false) {
  const rimCol = branch ? P.main[1] : P.alt[Math.min(P.alt.length - 1, 1)];
  const midCol = branch ? P.alt[Math.min(P.alt.length - 1, 4)] : P.hot[Math.max(0, P.hot.length - 4)];
  const coreCol = branch ? P.hot[Math.max(0, P.hot.length - 2)] : WHITE;
  for (let i = 1; i < pts.length; i++) {
    const [x0, y0] = pts[i - 1], [x1, y1] = pts[i];
    if (!branch) p.glowLine(x0, y0, x1, y1, wGlow * 1.6, midCol, 0.22 * alpha);
    p.line(x0, y0 + 1, x1, y1 + 1, rimCol, 0.9 * alpha);
    p.line(x0 + 1, y0, x1 + 1, y1, rimCol, 0.72 * alpha);
    p.line(x0, y0, x1, y1, midCol, alpha);
    if (!branch || i % 2 === 0) p.line(x0, y0, x1, y1, coreCol, alpha);
  }
}

// Rich faceted diamond ice / energy crystal with dark outline, lavender prism bounce & glint
function facetedCrystal(p, cx, cy, rx, ry, palette, phase = 0) {
  const P = getPal(palette);
  const M = P.main, A = P.alt;
  for (let py = Math.floor(-ry - 1); py <= Math.ceil(ry + 1); py++) {
    for (let px = Math.floor(-rx - 1); px <= Math.ceil(rx + 1); px++) {
      const d = Math.abs(px) / rx + Math.abs(py) / ry;
      if (d > 1.28) continue;
      if (d > 1.0) {
        p.dot(cx + px, cy + py, M[0], 0.96);
        continue;
      }
      const uLit = (Math.abs(d - phase) < 0.16) || (d < 0.22);
      if (uLit && px <= 1 && py <= 1) { p.dot(cx + px, cy + py, WHITE, 1); continue; }
      if (px <= 0 && py <= 0) p.dot(cx + px, cy + py, M[M.length - 2], 1);
      else if (py <= 0) p.dot(cx + px, cy + py, A[Math.min(A.length - 1, 4)], 1);
      else if (px <= 0) p.dot(cx + px, cy + py, M[Math.max(2, Math.floor(M.length * 0.65))], 1);
      else p.dot(cx + px, cy + py, M[Math.max(1, Math.floor(M.length * 0.35))], 1);
    }
  }
}

// Crisp volumetric Tokusatsu flare star (dark contrast outline -> saturated glow -> bright hot cross -> white core)
function drawTokusatsuFlare(p, cx, cy, rad, k, palette, seed = 7, rays = 8, cross = true) {
  const P = getPal(palette);
  const M = P.main, A = P.alt, H = P.hot;
  p.glow(cx, cy, rad * 1.45, A[Math.min(A.length - 1, 4)], 0.55 * k);
  p.disc(cx, cy, rad * 0.92, M[2], dd => 0.55 * k * (1 - dd * dd));
  p.disc(cx, cy, rad * 0.56, M[Math.min(M.length - 2, 5)], dd => 0.85 * k * (1 - dd));
  for (let i = 0; i < rays; i++) {
    const ang = (i / rays) * TAU + (cross ? 0 : Math.PI / rays);
    const len = rad * (i % 2 === 0 ? 1.12 : 0.72);
    const ca = Math.cos(ang), sa = Math.sin(ang);
    const nx = -sa, ny = ca;
    const x1 = cx + ca * len, y1 = cy + sa * len;
    const baseW = Math.max(1.2, rad * 0.18 * (i % 2 === 0 ? 1 : 0.7));
    p.poly(
      [[cx + nx * baseW, cy + ny * baseW], [x1, y1], [cx - nx * baseW, cy - ny * baseW]],
      (lx, ly) => {
        const u = Math.hypot(lx - cx, ly - cy) / Math.max(1, len);
        if (u < 0.28) return WHITE;
        if (u < 0.55) return sampleRamp(H, 1 - u * 0.6);
        return u < 0.82 ? A[Math.min(A.length - 1, Math.floor(A.length * 0.5))] : M[1];
      },
      k * 0.96,
    );
  }
  flare(p, cx, cy, Math.max(5, rad * 0.85), k, palette);
  p.circle(cx, cy, Math.max(2, rad * 0.28), (d) => d < 0.55 ? WHITE : H[H.length - 2], k);
  if (cross) {
    const rx = rad * 1.28, ry = rad * 1.15;
    p.line(cx - rx, cy, cx + rx, cy, u => Math.abs(u - 0.5) < 0.3 ? WHITE : sampleRamp(H, 0.7), k);
    p.line(cx, cy - ry, cx, cy + ry, u => Math.abs(u - 0.5) < 0.3 ? WHITE : sampleRamp(H, 0.7), k);
  }
  sparkle(p, cx, cy, Math.max(2, Math.round(rad * 0.36)), WHITE, M[Math.max(1, M.length - 3)], k);
}

// Reusable volumetric forward-pointing plasma/energy spearhead/bolt along any direction `angle`
function drawPlasmaBolt(p, ax, ay, angle, fwdLen, backLen, halfW, palette, phase, seed, opts = {}) {
  const P = getPal(palette);
  const M = P.main, A = P.alt, H = P.hot;
  const ca = Math.cos(angle), sa = Math.sin(angle);
  const nx = -sa, ny = ca;
  const xMin = Math.min(-backLen - 8, fwdLen * ca - halfW * 2) - 8;
  const xMax = Math.max(fwdLen + 8, backLen * -ca + halfW * 2) + 8;
  const padY = halfW * 2.2 + 8;

  p.place(ax, ay, false, angle);
  p.glowLine(-backLen * 0.8, 0, fwdLen * 0.85, 0, halfW * 1.8, A[Math.min(A.length - 1, 3)], 0.55);
  p.glow(fwdLen * 0.35, 0, halfW * 2.2, H[H.length - 2], 0.5);

  p.shade(-backLen - 6, -padY, fwdLen + 6, padY, (x, y, out) => {
    const turb = fbm2(x * 0.19 - phase * 6.5, y * 0.24, seed) - 0.5;
    const total = fwdLen + backLen;
    if (x > fwdLen + 2 || x < -backLen - 3) return;
    // Aerodynamic spearhead/comet profile: rounded sharp nose at +fwdLen, widest around +0.25*fwdLen, tapering flame tail to -backLen
    let prof;
    if (x >= 0) {
      const u = clamp(x / fwdLen, 0, 1);
      prof = u > 0.72 ? Math.sqrt(Math.max(0, 1 - Math.pow((u - 0.72) / 0.28, 1.8))) : 1.0 - 0.14 * (0.72 - u);
    } else {
      const uTail = clamp(-x / Math.max(1, backLen), 0, 1);
      prof = Math.pow(1 - uTail, 0.78) * (0.88 + 0.18 * Math.sin(uTail * 10 - phase * TAU * 2));
    }
    if (opts.arrowFins && x < fwdLen * 0.38 && x > -backLen * 0.55) {
      const finU = clamp((fwdLen * 0.38 - x) / (fwdLen * 0.38 + backLen * 0.55), 0, 1);
      const wing = halfW * (1.0 + 0.75 * Math.sin(finU * Math.PI) * (1 - finU * 0.35));
      prof = Math.max(prof * halfW, wing) / halfW;
    }
    const maxR = Math.max(0.6, halfW * prof + turb * (x < 0 ? 2.6 : 1.4));
    const v = Math.abs(y - turb * (x < 0 ? 2.2 : 0.8)) / maxR;
    if (v > 1.22) return;
    const uFwd = clamp((x + backLen) / total, 0, 1);
    if (v > 1.0) {
      // Crisp contrasted outer pixel-art rim + tiny tail ember fade
      out.a = v <= 1.08 ? (uFwd > 0.12 ? 1.0 : clamp(uFwd / 0.12, 0.4, 1)) : clamp((1.22 - v) / 0.14 * (0.35 + 0.65 * uFwd), 0, 1);
      return (v > 1.10 || turb > 0.15) ? A[Math.min(A.length - 1, 1)] : M[1];
    }
    const coreBias = clamp(1 - v - (1 - uFwd) * 0.32 + Math.abs(turb) * 0.22, 0, 1);
    const bandWave = 0.5 + 0.5 * Math.sin(x * 0.34 - phase * TAU * 3);
    out.a = 1.0;
    if (coreBias > 0.74) return WHITE;
    if (coreBias > 0.58) return sampleRamp(H, 0.45 + 0.5 * bandWave);
    if (v > 0.70 && (turb > 0.08 || bandWave > 0.6)) return sampleRamp(A, 0.35 + 0.45 * uFwd);
    return sampleRamp(M, clamp(0.18 + coreBias * 0.85, 0, 0.95));
  });

  // Swirling plasma ribbons & crackling tail sparks along the bolt
  for (let s = 0; s < 2; s++) {
    const pts = [];
    for (let i = 0; i <= 14; i++) {
      const u = i / 14;
      const lx = -backLen * 0.85 + u * (backLen * 0.85 + fwdLen * 0.75);
      const amp = halfW * 0.72 * (0.35 + 0.65 * Math.sin(u * Math.PI));
      const ly = Math.sin(u * 9 - phase * TAU * 2 + s * Math.PI) * amp;
      pts.push([lx, ly]);
    }
    drawBoltShaded(p, pts, P, 1.8, 0.88, s === 1);
  }
  const R = new Rng(seed + Math.round(phase * 100));
  for (let k = 0; k < 6; k++) {
    const frac = (phase + k * 0.19) % 1;
    const tx = -backLen * (0.15 + 0.85 * frac);
    const ty = (k % 2 ? 1 : -1) * halfW * 0.48 * Math.sin(frac * Math.PI + k);
    spark(p, tx, ty, -80 - k * 25, (ty > 0 ? 18 : -18), 1 - frac * 0.7, [WHITE, ...H.slice(1).reverse(), M[2]]);
  }
  if (opts.arrowFins) {
    // Glowing energy arrow chevrons along the forward shoulders
    p.line(fwdLen * 0.08, -halfW * 1.45, fwdLen * 0.96, 0, WHITE, 0.95);
    p.line(fwdLen * 0.08, halfW * 1.45, fwdLen * 0.96, 0, WHITE, 0.95);
    p.line(-2, -halfW * 1.55, fwdLen * 0.78, -2, A[Math.min(A.length - 1, 4)], 0.88);
    p.line(-2, halfW * 1.55, fwdLen * 0.78, 2, A[Math.min(A.length - 1, 4)], 0.88);
  }
  sparkle(p, fwdLen * 0.88, 0, 3, WHITE, A[Math.min(A.length - 1, 4)], 0.95);
  p.reset();
  void xMin; void xMax;
}

// =========================================================================
// 1. ULTRA-SLASH (八分光轮) — Hollow spinning sawtooth halo with rich multi-hue bevels
// =========================================================================
function drawSawtoothHalo(p, cx, cy, rx, ry, rotPhase, palette, opts = {}) {
  const P = getPal(palette);
  const M = P.main, A = P.alt, H = P.hot;
  const teeth = opts.teeth ?? 11;
  const ringIn = opts.ringIn ?? 0.72;
  const ringOut = opts.ringOut ?? 0.98;
  const toothLen = opts.toothLen ?? 0.42;
  const scale = opts.scale ?? 1.0;
  const alphaK = opts.alpha ?? 1.0;
  const curRx = rx * scale, curRy = ry * scale;
  const padX = Math.ceil(curRx * (1 + toothLen) + 6);
  const padY = Math.ceil(curRy * (1 + toothLen) + 8);

  // Pure crisp pixel-art hollow sawtooth halo (no soft Bayer glow clouds)
  p.shade(cx - padX, cy - padY, cx + padX, cy + padY, (x, y, out) => {
    const dx = x - cx, dy = y - cy;
    const rn = Math.hypot(dx / curRx, dy / curRy);
    if (rn < ringIn || rn > ringOut + toothLen) return;
    const ang = Math.atan2(dy / curRy, dx / curRx);
    const swirl = Math.max(0, rn - ringOut * 0.88) * 1.48;
    const spin = fract((ang - rotPhase - swirl) / TAU * teeth);
    const bladeReach = spin < 0.64 ? (ringOut + toothLen * Math.pow(1.0 - spin / 0.64, 1.45)) : ringOut * 0.93;
    const inBody = rn >= ringIn && rn <= ringOut;
    const inTooth = rn >= ringOut * 0.88 && rn <= bladeReach && spin < 0.62;
    if (!inBody && !inTooth) return;
    // Keep 100% solid pixel coverage across full 360-degree halo (hue-shift far side instead of Bayer perforating it)
    out.a = alphaK;
    const sheen = 0.5 + 0.5 * Math.cos(ang - rotPhase * 2);
    if (inTooth && rn > ringOut) {
      out.k = 0.25; out.l = A[Math.min(A.length - 1, 3)];
      if (spin < 0.14) return WHITE;
      if (spin < 0.27) return sampleRamp(H, 0.45 + 0.5 * sheen);
      if (spin < 0.41) return sampleRamp(M, 0.55 + 0.35 * sheen);
      return spin < 0.54 ? sampleRamp(A, 0.35 + 0.45 * sheen) : M[1];
    }
    const mid = (ringIn + ringOut) * 0.5;
    const distRim = Math.abs(rn - mid) / ((ringOut - ringIn) * 0.5);
    out.k = 0.22 * (1 - distRim); out.l = M[Math.max(1, M.length - 4)];
    if (distRim < 0.32) return dy >= 0 ? WHITE : sampleRamp(H, 0.55 + 0.4 * sheen);
    if (distRim < 0.58) return dy >= 0 ? sampleRamp(H, 0.5 + 0.45 * sheen) : sampleRamp(M, 0.45 + 0.45 * sheen);
    if (distRim < 0.78) return sampleRamp(M, 0.35 + 0.4 * sheen);
    if (dy < 0) return A[Math.min(A.length - 1, 1)];
    return M[1];
  });
}

function sawtoothDiscFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const phase = index / recipe.frames;
  return renderCanvas(w, h, p => {
    if (recipe.kind === 'sawtooth_charge') {
      const s = 0.58 + 0.42 * (index / Math.max(1, recipe.frames - 1));
      drawSawtoothHalo(p, ax, ay, 21, 6.4, -phase * TAU, recipe.palette, { scale: s, teeth: 11, ringIn: 0.72, ringOut: 0.96, toothLen: 0.40 });
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * TAU - phase * TAU;
        const cs = Math.cos(a), sn = Math.sin(a);
        const rIn = Math.max(1.38, 1.32);
        const x0 = Math.round(ax + cs * 21 * s * (rIn + 0.22));
        const y0 = ay + Math.round(sn * Math.max(5.5, 6.4 * s * (rIn + 0.22)));
        const x1 = Math.round(ax + cs * 21 * s * rIn);
        const y1 = ay + Math.round(sn * Math.max(4.5, 6.4 * s * rIn));
        if (Math.hypot((x1 - ax) / (21 * s * 0.85), (y1 - ay) / (6.4 * s * 0.85)) >= 1.15) {
          p.line(cIn(x0, w), cIn(y0, h), cIn(x1, w), cIn(y1, h), i % 2 ? WHITE : P.hot[P.hot.length - 2], 1.0);
        }
      }
    } else if (recipe.kind === 'twin_sawtooth_disc') {
      drawSawtoothHalo(p, ax + 17, ay - 11, 20, 6.2, -phase * TAU, recipe.palette, { teeth: 11, ringIn: 0.72, ringOut: 0.96, toothLen: 0.42 });
      drawSawtoothHalo(p, ax - 15, ay + 11, 20, 6.2, -phase * TAU + 1.0, recipe.palette, { teeth: 11, ringIn: 0.72, ringOut: 0.96, toothLen: 0.42 });
      for (const [cx, cy] of [[ax + 17, ay - 11], [ax - 15, ay + 11]]) {
        p.line(cx - 32, cy - 1, cx - 22, cy - 1, P.alt[2], 1.0);
        p.line(cx - 30, cy, cx - 21, cy, WHITE, 1.0);
        p.line(cx - 26, cy + 2, cx - 20, cy + 2, P.main[5], 1.0);
      }
    } else if (recipe.kind === 'slash_trail') {
      for (let i = 0; i < 6; i++) {
        const u = ((i / 6) + phase) % 1;
        const tx = ax + 8 - u * 26;
        const ty = ay + Math.sin(u * TAU + i) * 6;
        const tailCol = i % 3 === 0 ? P.hot[P.hot.length - 2] : i % 3 === 1 ? P.alt[3] : P.main[3];
        p.line(cIn(tx - 11, w), cIn(ty, h), cIn(tx, w), cIn(ty, h), WHITE, 1.0 - u * 0.35);
        p.line(cIn(tx - 9, w), cIn(ty + (i % 2 ? 1 : -1), h), cIn(tx - 1, w), cIn(ty + (i % 2 ? 1 : -1), h), tailCol, 0.95 - u * 0.4);
      }
    } else {
      drawSawtoothHalo(p, ax, ay, 22, 6.6, -phase * TAU, recipe.palette, { teeth: 11, ringIn: 0.72, ringOut: 0.96, toothLen: 0.44 });
      for (let k = 0; k < 4; k++) {
        const a = -phase * TAU + k * Math.PI * 0.5;
        const sx = Math.round(ax + Math.cos(a) * 29);
        const sy = Math.round(ay + Math.sin(a) * 10);
        const tx = Math.round(-Math.sin(a) * 2), ty = Math.round(Math.cos(a));
        p.line(cIn(sx, w), cIn(sy, h), cIn(sx + tx, w), cIn(sy + ty, h), k % 2 ? WHITE : P.hot[P.hot.length - 2], 1.0);
      }
    }
  });
}

// =========================================================================
// 2. PROJECTILES — Forward bolts, catch rings, air catch, rise spiral, orbs
// =========================================================================
async function laserBoltCompositeFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const phase = index / recipe.frames;
  return renderCanvas(w, h, p => {
    if (recipe.variant === 'multi3') {
      // Three staggered roaring magma-orange/crimson/gold fire-bolts shooting RIGHT from chest emitters
      const offsets = [
        [ax + 18, ay - 22, 34, 15, 6.2],
        [ax + 38, ay, 42, 18, 7.2],
        [ax + 12, ay + 22, 32, 14, 6.0],
      ];
      for (let k = 0; k < offsets.length; k++) {
        const [bx, by, fl, bl, hw] = offsets[k];
        drawPlasmaBolt(p, bx, by, 0, fl, bl, hw, recipe.palette, (phase + k * 0.25) % 1, recipe.seed + k * 71, { arrowFins: true });
      }
      return;
    }
    if (recipe.variant === 'diag_down') {
      const ang = recipe.angle ?? 0.66;
      drawPlasmaBolt(p, ax, ay, ang, recipe.fwd ?? 36, recipe.back ?? 14, recipe.halfW ?? 7.2, recipe.palette, phase, recipe.seed, {});
      return;
    }
    const isArrow = recipe.arrowFins ?? (recipe.id?.includes('arrow') || recipe.seed === 605311 || recipe.seed === 605510);
    const fwd = recipe.fwd ?? (isArrow ? 50 : 32);
    const back = recipe.back ?? (isArrow ? 16 : 14);
    const hw = recipe.halfW ?? (isArrow ? 6.8 : 6.2);
    drawPlasmaBolt(p, ax, ay, 0, fwd, back, hw, recipe.palette, phase, recipe.seed, { arrowFins: isArrow });
  });
}

function catchRingFlightFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const phase = index / recipe.frames;
  // Project center forward of spawn palm (ax+16) so it launches cleanly out of outstretched hands!
  const cx = ax + 16, cy = ay;
  const rx = 38, ry = 22;
  return renderCanvas(w, h, p => {
    p.glowRing(cx, cy, (rx + ry) * 0.5, 6, A[3], 0.12);
    p.shade(cx - rx - 10, cy - ry - 10, cx + rx + 10, cy + ry + 10, (x, y, out) => {
      const d = Math.hypot((x - cx) / rx, (y - cy) / ry);
      if (d < 0.66 || d > 1.24) return;
      const band = Math.abs(d - 0.95) / 0.29;
      const ang = Math.atan2(y - cy, x - cx);
      const wave = 0.5 + 0.5 * Math.sin(ang * 5 - phase * TAU * 2);
      const turb = fbm2(x * 0.22 - phase * 6, y * 0.22, recipe.seed);
      out.a = band < 0.84 ? 1.0 : clamp((1.06 - band) / 0.22 * (0.72 + 0.28 * wave), 0, 1);
      if (band > 0.78) return (x < cx && wave < 0.5) ? A[0] : M[1];
      if (band < 0.26) return WHITE;
      if (band < 0.48) return sampleRamp(H, 0.5 + 0.4 * wave);
      if (turb > 0.62) return A[Math.min(A.length - 1, 5)];
      return sampleRamp(M, clamp(1 - band * 0.85, 0.2, 0.9));
    });
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * TAU + phase * TAU;
      sparkle(p, cIn(cx + Math.cos(a) * rx * 0.95, w), cIn(cy + Math.sin(a) * ry * 0.95, h), i % 2 === 0 ? 3 : 2, WHITE, A[3], 0.95);
    }
    for (let k = 0; k < 5; k++) {
      const sy = cy + (k - 2) * 8;
      p.line(cIn(ax - 24, w), sy, cIn(cx - rx * 0.6, w), sy, k % 2 ? M[4] : A[2], 0.78);
    }
  });
}

function catchRingHalfFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const prog = index / Math.max(1, recipe.frames - 1);
  const isFront = recipe.variant === 'front';
  // Fixed height: sweep upward around torso/hands height (y = 44 -> 102) instead of down at ankles!
  const yCenter = ay - 44 - prog * 58;
  const rx = 38, ry = 11;
  return renderCanvas(w, h, p => {
    p.glow(ax, yCenter, 34, M[4], 0.42);
    p.shade(ax - rx - 8, yCenter - ry - 8, ax + rx + 8, yCenter + ry + 8, (x, y, out) => {
      const dy = y - yCenter;
      if (isFront ? dy < -1 : dy > 1) return;
      const d = Math.hypot((x - ax) / rx, dy / ry);
      if (d < 0.66 || d > 1.22) return;
      const band = Math.abs(d - 0.94) / 0.28;
      const wave = 0.5 + 0.5 * Math.cos((x - ax) * 0.14 - prog * 5);
      out.a = band < 0.84 ? 1.0 : clamp((1.06 - band) / 0.22, 0, 1);
      if (band > 0.78) return A[1];
      if (band < 0.28) return WHITE;
      if (band < 0.52) return sampleRamp(H, 0.4 + 0.5 * wave);
      return sampleRamp(M, clamp(1 - band * 0.82, 0.25, 0.9));
    });
    for (let k = 0; k < 5; k++) {
      const ang = (isFront ? 0.14 : -0.14) * Math.PI + (k / 4) * (isFront ? 0.72 : -0.72) * Math.PI;
      sparkle(p, cIn(ax + Math.cos(ang) * rx * 0.94, w), cIn(yCenter + Math.sin(ang) * ry * 0.94, h), k % 2 ? 3 : 2, WHITE, A[3], 0.95);
    }
  });
}

function airCatchFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const prog = index / Math.max(1, recipe.frames - 1);
  const fade = index === recipe.frames - 1 ? 0.86 : 1.0;
  const reach = clamp(95 + prog * 305, 80, w - ax - 10);
  return renderCanvas(w, h, p => {
    p.glowLine(ax, ay, ax + reach, ay, 18, M[3], 0.12 * fade);
    // Volumetric swirling twin psychic wave streams + crisp central energy spine
    p.shade(ax - 6, 8, ax + reach + 10, h - 9, (x, y, out) => {
      const dx = x - ax;
      if (dx < -4 || dx > reach) return;
      const u = dx / reach;
      const amp = (9 + u * 20) * (1 - Math.max(0, u - 0.9) * 4);
      const y1 = Math.sin(u * 11 - index * 0.78) * amp;
      const y2 = -y1;
      const dy = y - ay;
      const dWave = Math.min(Math.abs(dy - y1), Math.abs(dy - y2));
      const dSpine = Math.abs(dy) * 1.45;
      const dist = Math.min(dWave, dSpine);
      const bandW = 7.2 + 2.4 * (1 - u * 0.3);
      if (dist > bandW * 1.28) return;
      const v = dist / bandW;
      const turb = fbm2(x * 0.14 - index * 0.4, y * 0.16, recipe.seed);
      out.a = (v <= 0.96 ? 1.0 : clamp((1.24 - v) / 0.28, 0, 1)) * fade;
      if (v > 0.98) return M[1];
      if (v < 0.28 || (dSpine < 2.2 && turb > 0.32)) return WHITE;
      if (v < 0.52) return sampleRamp(H, 0.55 + 0.35 * Math.sin(u * 8));
      return (Math.abs(dy - y1) < Math.abs(dy - y2)) ? sampleRamp(M, 1 - v * 0.68) : sampleRamp(A, 0.32 + (1 - v) * 0.55);
    });
    // Volumetric shaded catching wave crest at leading edge
    const frontX = clamp(ax + reach - 16, ax + 18, w - 18);
    p.shade(frontX - 30, ay - 36, frontX + 20, ay + 36, (x, y, out) => {
      const dx = x - frontX, dy = y - ay;
      const d = Math.hypot(dx / 18, dy / (26 + prog * 10));
      if (d < 0.58 || d > 1.15 || dx < -8) return;
      const band = Math.abs(d - 0.86) / 0.29;
      out.a = (band < 0.78 ? 1.0 : clamp((1.06 - band) / 0.28, 0, 1)) * fade;
      if (band < 0.28) return WHITE;
      if (band < 0.55) return A[4];
      return M[3];
    });
    for (let k = 0; k < 14; k++) {
      const u = (k / 14 + prog * 0.35) % 1;
      const fx = clamp(ax + 10 + u * (reach - 16), 8, w - 9);
      const fy = cIn(ay + Math.sin(u * 11 - index * 0.78) * (10 + u * 20) * (k % 2 ? 1 : -1), h);
      sparkle(p, fx, fy, k % 3 === 0 ? 3 : 2, WHITE, A[4], 0.92 * fade);
    }
    drawTokusatsuFlare(p, ax + 2, ay, 14, fade, recipe.palette, recipe.seed, 8, true);
  });
}

function riseSpiralFrame(recipe, index) {
  // Re-authored HORIZONTAL (+x) matching ultraman/motion_623.json speed=8, vy=0!
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const phase = index / recipe.frames;
  const fwd = 78, back = 6;
  return renderCanvas(w, h, p => {
    p.glowLine(ax - back + 2, ay, ax + fwd, ay, 16, M[5], 0.52);
    p.shade(ax - back - 6, 6, ax + fwd + 8, h - 7, (x, y, out) => {
      const dx = x - ax, dy = y - ay;
      if (dx < -back - 1 || dx > fwd + 2) return;
      const u = clamp((dx + back) / (fwd + back), 0, 1);
      const taper = u > 0.82 ? clamp((1 - u) / 0.18, 0.18, 1) : (0.58 + 0.42 * Math.min(1, u * 4));
      const turb = fbm2(x * 0.2 - phase * 6, y * 0.2, recipe.seed) - 0.5;
      // Central beam core
      const coreR = 7.4 * taper + turb * 1.3;
      const dvCore = Math.abs(dy) / Math.max(0.8, coreR);
      // Twin tight helical plasma corkscrews around the beam
      const waveA = Math.sin(dx * 0.17 - phase * TAU * 2) * (12.0 * taper + 2);
      const waveB = -waveA;
      const dvHelix = Math.min(Math.abs(dy - waveA), Math.abs(dy - waveB)) / 3.2;
      const dBest = Math.min(dvCore, dvHelix);
      if (dBest > 1.20) return;
      out.a = dBest <= 0.98 ? 1.0 : clamp((1.20 - dBest) / 0.22, 0, 1);
      if (dBest > 0.96) return A[0];
      if (dvCore < 0.36) return WHITE;
      if (dvHelix < 0.40) return WHITE;
      if (dvHelix < 0.86) return (Math.abs(dy - waveA) < Math.abs(dy - waveB)) ? sampleRamp(H, 0.65) : A[4];
      return sampleRamp(M, clamp(1 - dvCore * 0.72, 0.2, 0.9));
    });
    // Vertical foreshortened 3D oval plasma coils + trailing sparkles along the horizontal spiral shaft
    for (let i = 0; i < 4; i++) {
      const u = ((i * 0.27 + phase) % 1);
      const rx = ax + 12 + u * (fwd - 22);
      const coilScale = 1 - u * 0.22;
      const xRad = 4.4 * coilScale;
      const yRad = 13.5 * coilScale;
      p.shade(rx - xRad - 3, ay - yRad - 3, rx + xRad + 3, ay + yRad + 3, (px, py, out) => {
        const d = Math.hypot((px - rx) / xRad, (py - ay) / yRad);
        if (d < 0.68 || d > 1.16) return;
        const band = Math.abs(d - 0.92) / 0.24;
        out.a = band < 0.80 ? 1.0 : clamp((1.06 - band) / 0.26, 0, 1);
        if (band < 0.30) return WHITE;
        if (band < 0.60) return i % 2 ? H[H.length - 2] : A[4];
        return px > rx ? M[Math.max(2, M.length - 4)] : A[1];
      });
      sparkle(p, clamp(rx + 2, 8, w - 9), cIn(ay + Math.sin(u * 12 + i) * 12, h), 2, WHITE, A[3], 0.9);
    }
    drawTokusatsuFlare(p, ax + 5, ay, 9, 0.95, recipe.palette, recipe.seed, 6, true);
    sparkle(p, ax + fwd - 2, ay, 3, WHITE, M[6], 0.96);
  });
}

function riseLanceFrame(recipe, index) {
  // Anchor [24, 82] sits at rear-tail; whole 98px lightning lance shoots OUT along v=(12, -8)!
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const ang = Math.atan2(-8, 12); // -0.588 rad matching speed=12, vy=+8 (up-right in image y-down)
  const phase = index / recipe.frames;
  const P = getPal(recipe.palette);
  const r = new Rng(recipe.seed + index * 31);
  return renderCanvas(w, h, p => {
    drawPlasmaBolt(p, ax, ay, ang, 78, 14, 9.2, recipe.palette, phase, recipe.seed, { arrowFins: true });
    // Extra jagged high-voltage lightning bolts & trailing fins along the climb vector
    const ca = Math.cos(ang), sa = Math.sin(ang);
    const x0 = ax - ca * 10, y0 = ay - sa * 10;
    const x1 = ax + ca * 76, y1 = ay + sa * 76;
    const pts = bolt(r, x0, y0, x1, y1, { jag: 0.14, depth: 4 })
      .map(([px, py]) => [clamp(px, 6, w - 7), clamp(py, 6, h - 7)]);
    drawBoltShaded(p, pts, P, 2.4, 0.96, false);
    for (const br of forks(r, pts, { count: 4, len: 18, jag: 0.28, spread: 0.8 })) {
      drawBoltShaded(p, br.map(([px, py]) => [clamp(px, 6, w - 7), clamp(py, 6, h - 7)]), P, 1.5, 0.85, true);
    }
    drawTokusatsuFlare(p, ax + ca * 64, ay + sa * 64, 13, 0.95, recipe.palette, recipe.seed, 8, false);
  });
}

function plasmaOrbFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const phase = index / recipe.frames;
  if (recipe.variant === 'lance') {
    // Golden Ultra-Converter spearhead counter lance, anchor [36, 40] -> 75% in front!
    return renderCanvas(w, h, p => {
      drawPlasmaBolt(p, ax, ay, 0, 68, 22, 9.5, recipe.palette, phase, recipe.seed, { arrowFins: true });
      drawTokusatsuFlare(p, ax + 14, ay, 11, 0.9, recipe.palette, recipe.seed, 8, true);
    });
  }
  // Swirling volumetric comet plasma fireball orb shifted forward of anchor (`cx = ax + forwardOff`)
  const rad = Math.min(recipe.radius ?? 18, Math.floor(h / 2) - 10);
  const cx = ax + (recipe.forwardOff ?? Math.round(rad * 0.95));
  const cy = ay;
  const tailX = Math.max(8, ax - Math.round(rad * 1.15));
  const HF = hotFirst(fit(recipe.palette, 8));
  const r = new Rng(recipe.seed + index * 13);
  return renderCanvas(w, h, p => {
    p.glow(cx, cy, rad * 1.25, A[Math.min(A.length - 1, 3)], 0.12);
    // Roaring comet tail sweeping leftward (-x) with crisp dark outline & zero Bayer haze
    p.shade(tailX - 4, cy - rad - 6, cx + rad + 6, cy + rad + 6, (x, y, out) => {
      const dx = x - cx, dy = y - cy;
      const turb = fbm2(x * 0.16 - phase * 7, y * 0.19, recipe.seed) - 0.5;
      // Circular/oval swirling orb around (cx, cy) + tapered tail back to tailX
      let dist = Infinity;
      if (dx >= -2) {
        dist = Math.hypot(dx / (rad * 1.06), dy / rad) + turb * 0.22;
      } else {
        const uTail = clamp((cx - x) / Math.max(1, cx - tailX), 0, 1);
        const wTail = rad * Math.pow(1 - uTail * 0.85, 0.85) * (0.9 + 0.15 * Math.sin(uTail * 8 - phase * TAU));
        const dOrb = Math.hypot(dx / (rad * 1.06), dy / rad);
        const dTail = Math.abs(dy - turb * 4.5) / Math.max(1, wTail) + uTail * 0.42;
        dist = Math.min(dOrb, dTail) + turb * 0.20;
      }
      if (dist > 1.16) return;
      out.a = dist <= 0.98 ? 1.0 : clamp((1.16 - dist) / 0.18, 0, 1);
      if (dist > 0.96) return (turb > 0) ? A[0] : M[1];
      if (dist < 0.28) return WHITE;
      if (dist < 0.52) return sampleRamp(H, 0.45 + 0.5 * (0.5 + turb));
      if (dist < 0.80 && Math.sin(Math.atan2(dy, dx) * 3 - phase * TAU) > 0.28) return A[Math.min(A.length - 1, 4)];
      return sampleRamp(M, clamp(1 - dist * 0.78, 0.18, 0.92));
    });
    // Swept flame licks & fast sparks off upper/lower shoulders (crisp pixels, zero fog blobs)
    for (let side of [-1, 1]) {
      flameBlade(p, cx + rad * 0.18, cy + side * rad * 0.55, -1, side * 0.18, rad * 1.05, 3.8, 2.2, (u, _) => u > 0.7 ? 0.55 : 0.95, index + (side > 0 ? 1 : 0), HF);
    }
    for (let t = 0; t < 8; t++) {
      const frac = (phase + t * 0.15) % 1;
      const px = clamp(cx - 4 - frac * (cx - tailX + 4), 10, w - 11);
      const py = cIn(cy + Math.sin(t * 2.2 + phase * TAU) * rad * 0.62 * (1 - frac * 0.35), h);
      spark(p, px, py, -135, (t % 2 ? 1 : -1) * 24, 1 - frac * 0.45, [WHITE, ...H.slice(1).reverse(), A[1]]);
    }
    const orbCount = recipe.variant === 'heavy' ? 2 : 1;
    for (let o = 0; o < orbCount; o++) {
      for (let s = 0; s < 5; s++) {
        const a = phase * TAU + o * Math.PI * 0.45 + (s / 5) * TAU;
        sparkle(p, cIn(cx + Math.cos(a) * rad * 0.88, w), cIn(cy + Math.sin(a) * rad * 0.82, h), s === 0 ? 3 : 2, WHITE, A[4], 0.92);
      }
    }
    if (recipe.variant === 'heavy') drawTokusatsuFlare(p, cx + 2, cy, rad * 0.68, 0.95, recipe.palette, recipe.seed, 8, true);
    void r;
  });
}

function pulseBoltFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const phase = index / recipe.frames;
  return renderCanvas(w, h, p => {
    drawPlasmaBolt(p, ax, ay, 0, 36, 14, 7.0, recipe.palette, phase, recipe.seed, {});
  });
}

// =========================================================================
// 3. BEAMS — Specium, M87 Solar, Zap Lightning, Diagonal Air Zap, Water, Wave
// =========================================================================
async function speciumBeamFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const beam = await source('arcane/arcane-beam', recipe.seed, recipe.palette);
  const pixels = frameAt(beam, (index / recipe.frames) * 1.15);
  // Frame-count agnostic envelope (fixes 48-frame ultraman_fx_spacium_beam collapse at frame 10!)
  const env = index === 0 ? 0.68 : index === 1 ? 0.92 : index === 2 ? 1.06
    : index >= recipe.frames - 5 ? clamp((recipe.frames - index) / 5.2, 0.28, 0.95)
      : (1.0 + 0.06 * Math.sin(index * 0.72));
  const reach = index === 0 ? Math.min(Math.round(recipe.length * 0.36), recipe.length)
    : index === 1 ? Math.min(Math.round(recipe.length * 0.72), recipe.length)
      : Math.min(recipe.length, w - ax - 10);
  const target = blank(w, h);
  for (let y = 6; y < h - 6; y++) {
    for (let x = ax - 8; x <= ax + reach + 8 && x < w - 5; x++) {
      const dx = x - ax, dy = y - ay;
      if (Math.abs(dy) > 13 * env + 4) continue;
      const u = dx < 12 ? dx : dx > reach - 12 ? 168 - (reach - dx) : 12 + ((dx - 12) % 144);
      const sx = clamp(Math.round(41 + u), 0, beam.w - 1);
      const sy = clamp(Math.round(60 + dy / Math.max(0.35, 0.95 * env)), 0, beam.h - 1);
      const i = (sy * beam.w + sx) * 4;
      if (pixels[i + 3]) over(target, x, y, pixels.subarray(i, i + 4), env * 0.85);
    }
  }
  const layer = renderCanvas(w, h, p => {
    const coreH = clamp(Math.round(14.5 * env), 5, Math.floor(h / 2) - 10);
    p.glowLine(ax + 2, ay, ax + reach, ay, coreH * 1.85, M[4], 0.55 * env);
    p.shade(ax - 8, ay - coreH * 1.6, ax + reach + 10, ay + coreH * 1.6, (x, y, out) => {
      const dx = x - ax, dy = y - ay;
      if (dx < -4 || dx > reach + 2) return;
      const u = dx / Math.max(1, reach);
      const wave = 1 + 0.14 * Math.sin(dx * 0.09 - index * 0.9);
      const turb = fbm2(x * 0.14 - index * 0.55, y * 0.19, recipe.seed) - 0.5;
      const taper = u > 0.93 ? clamp((1 - u) / 0.07, 0.25, 1) : 1;
      const hw = coreH * wave * taper + turb * 4.2;
      const v = Math.abs(dy + turb * 2.5) / Math.max(1, hw);
      if (v > 1.24) return;
      const pulse = fract(dx * 0.014 - index * 0.14) < 0.18 ? 0.18 : 0;
      out.a = (v <= 0.96 ? 1.0 : clamp((1.24 - v) / 0.28, 0, 1)) * (env >= 0.85 ? 1.0 : env * 1.15);
      if (v > 1.0) return (turb > 0.1) ? A[Math.min(A.length - 1, 2)] : M[1];
      if (v < 0.28 + pulse * 0.4) return WHITE;
      if (v < 0.50 + pulse * 0.4) return sampleRamp(H, 0.5 + 0.4 * Math.sin(dx * 0.05));
      if (v > 0.78 && turb > 0.06) return sampleRamp(A, 0.35 + 0.4 * u);
      return sampleRamp(M, clamp(1 - v * 0.8 + pulse * 0.3, 0.15, 0.95));
    });
    // Twin chromatic energy helices spiraling down the Specium shaft
    for (let s = 0; s < 2; s++) {
      const pts = [];
      const steps = Math.max(24, Math.round(reach / 14));
      for (let i = 0; i <= steps; i++) {
        const u = i / steps;
        const sx = clamp(ax + u * (reach - 4), 6, w - 7);
        const sy = cIn(ay + Math.sin(u * 18 - index * 0.92 + s * Math.PI) * coreH * 0.82, h);
        pts.push([sx, sy]);
      }
      drawBoltShaded(p, pts, P, 2.2, 0.88 * env, s === 1);
    }
    // Signature crackling Specium forward-swept diagonal kinetic sparks & cross-star glints
    const r = new Rng(recipe.seed + index * 97);
    const sparkCount = Math.round(clamp(reach / 12, 22, 48) * env);
    for (let s = 0; s < sparkCount; s++) {
      const sx = clamp(ax + r.range(4, reach - 14), 8, w - 9);
      const side = r.chance(0.5) ? 1 : -1;
      const baseY = cIn(ay + side * r.range(1, Math.max(2, coreH * 0.45)), h);
      const dx = r.range(10, 24);
      const dy = side * r.range(5, coreH * 0.95 + 6);
      const tipX = clamp(sx + dx, 8, Math.min(w - 9, ax + reach));
      const tipY = cIn(ay + dy, h);
      const col = s % 4 === 0 ? WHITE : s % 4 === 1 ? H[H.length - 2] : s % 4 === 2 ? A[4] : M[5];
      p.line(sx, baseY, tipX, tipY, col, 0.96 * env);
      p.line(sx, baseY, cIn(sx + dx * 0.45, w), cIn(baseY + (tipY - baseY) * 0.45, h), WHITE, 0.92 * env);
      if (s % 4 === 0) sparkle(p, cIn(sx + dx * 0.5, w), cIn(ay + dy * 0.72, h), 2, WHITE, A[3], 0.86 * env);
    }
    drawTokusatsuFlare(p, ax + 2, ay, 18 * env + 4, env, recipe.palette, recipe.seed, 8, true);
    drawTokusatsuFlare(p, clamp(ax + reach - 2, ax + 20, w - 12), ay, 11 * env + 2, env * 0.9, recipe.palette, recipe.seed + 3, 6, false);
  });
  for (let y = 2; y < h - 2; y++) {
    for (let x = 2; x < w - 2; x++) {
      const i = (y * w + x) * 4;
      if (layer.data[i + 3]) over(target, x, y, layer.data.subarray(i, i + 4), 1);
    }
  }
  return clearMargins(target, 2, ax + recipe.length);
}

function m87SuperBeamFrame(recipe, index) {
  // Colossal 870,000-degree solar-gold & royal-azure M87 beam matching ZOF 5311 richness!
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const env = index === 0 ? 0.58 : index === 1 ? 0.88 : index < 27 ? 1.0 : clamp((36 - index) / 9.5, 0.28, 1.0);
  const reach = index === 0 ? 200 : index === 1 ? 355 : index === 2 ? 485 : Math.min(recipe.length, w - ax - 12);
  const r = new Rng(recipe.seed + Math.floor(index / 2) * 73 + (index % 2) * 19);
  const frame = renderCanvas(w, h, p => {
    const outerRadius = clamp(28 * env * (1 + 0.08 * Math.sin(index * 0.9)), 6, Math.floor(h / 2) - 12);
    p.glowLine(ax + 4, ay, ax + reach - 8, ay, outerRadius * 1.55, A[3], 0.58 * env);
    p.glowLine(ax + 4, ay, ax + reach - 8, ay, outerRadius * 0.85, H[H.length - 2], 0.52 * env);

    // Volumetric roaring thermal-sapphire + solar-gold plasma shaft
    p.shade(ax - 8, 6, Math.min(w - 6, ax + reach + 4), h - 7, (x, y, out) => {
      const dx = x - ax, dy = y - ay;
      if (dx < -4 || dx > reach) return;
      const u = dx / Math.max(1, reach);
      const tipTaper = u > 0.93 ? clamp((1 - u) / 0.07, 0.2, 1) : 1;
      const turb = fbm2(x * 0.11 - index * 0.58, y * 0.14, recipe.seed) - 0.5;
      const hw = outerRadius * tipTaper * (1 + 0.10 * Math.sin(dx * 0.06 - index * 0.7)) + turb * 6.5;
      const v = Math.abs(dy + turb * 3.0) / Math.max(1, hw);
      if (v > 1.22) return;
      const pulse = fract(dx * 0.012 - index * 0.18) < 0.18 ? 1 : 0;
      out.a = (v <= 0.96 ? 1.0 : clamp((1.22 - v) / 0.26, 0, 1)) * (env >= 0.85 ? 1.0 : env * 1.15);
      if (v > 0.98) return (turb > 0.05) ? A[0] : M[1];
      if (v < 0.24 + pulse * 0.08) return WHITE;
      if (v < 0.44 + pulse * 0.10) return sampleRamp(H, 0.45 + 0.45 * (0.5 + turb));
      if (v < 0.72) return sampleRamp(M, 0.48 + 0.42 * (1 - v));
      return (turb > 0.06 || pulse) ? sampleRamp(A, 0.4 + 0.4 * (1 - v)) : M[2];
    });

    // Twin swirling solar-gold + azure plasma helices
    for (let s = 0; s < 2; s++) {
      const pts = [];
      for (let i = 0; i <= 36; i++) {
        const u = i / 36;
        const sx = clamp(ax + u * (reach - 6), 6, ax + reach - 2);
        const sy = cIn(ay + Math.sin(u * 14 - index * 0.95 + s * Math.PI) * outerRadius * 0.74, h);
        pts.push([sx, sy]);
      }
      drawBoltShaded(p, pts, P, 2.8, 0.94 * env, s === 1);
    }

    // Swept aerodynamic rushing thermal shockwave chevrons across 560px reach
    const spacing = 84;
    const scroll = (index * 24) % spacing;
    for (let rx = ax + 34 + scroll; rx < ax + reach - 22; rx += spacing) {
      const ry = clamp((outerRadius + 8) * env, 9, Math.floor(h / 2) - 8);
      p.glow(rx + 2, ay, ry * 0.85, H[H.length - 2], 0.42 * env);
      p.shade(Math.max(ax + 4, rx - 14), ay - ry - 3, Math.min(ax + reach - 2, rx + 10), ay + ry + 3, (px, py, out) => {
        const uY = Math.abs(py - ay) / ry;
        if (uY > 1.0) return;
        const bowX = rx + 6 - uY * uY * 15;
        const dist = Math.abs(px - bowX) / 3.8;
        if (dist > 1.15) return;
        out.a = (dist < 0.80 ? 1.0 : clamp((1.15 - dist) / 0.35, 0, 1)) * (env >= 0.85 ? 1.0 : env * 1.15);
        if (dist < 0.28) return WHITE;
        if (dist < 0.62) return H[H.length - 2];
        return px > bowX ? A[4] : M[3];
      });
    }

    // High-energy crackling solar forks & tight forward plasma streaks along sheath
    for (let k = 0; k < 34; k++) {
      const sx = clamp(ax + r.range(8, Math.max(16, reach - 28)), 8, ax + reach - 24);
      const side = k % 2 === 0 ? -1 : 1;
      const sy = cIn(ay + side * r.range(outerRadius * 0.35, outerRadius + 8), h);
      spark(p, sx, sy, 185, side * 18, 0.88 * env, [WHITE, ...H.slice(1).reverse(), A[2]]);
      if (k % 3 === 0) sparkle(p, sx, sy, 2, WHITE, M[5], 0.92 * env);
    }
    drawTokusatsuFlare(p, ax + 2, ay, clamp(Math.round(30 * env), 9, Math.floor(h / 2) - 9), env, recipe.palette, recipe.seed, 8, true);
  });
  return clearMargins(frame, 4, ax + recipe.max_reach);
}

function zapLightningBeamFrame(recipe, index) {
  // High-voltage braided Z-Ray matching ZOF 5311 zap_beam richness!
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const fade = index < 2 ? 0.92 : index > 21 ? clamp((26 - index) / 4.5, 0.28, 1) : 1.0;
  const reach = index === 0 ? 195 : index === 1 ? 320 : Math.min(recipe.length, w - ax - 8);
  const r = new Rng(recipe.seed + Math.floor(index / 2) * 131 + (index % 2) * 17);
  return renderCanvas(w, h, p => {
    const coreW = 14.5 * fade;
    p.glowLine(ax + 2, ay, ax + reach - 6, ay, 18 * fade, A[4], 0.14 * fade);
    p.shade(ax - 6, 8, ax + reach + 4, h - 9, (x, y, out) => {
      const dx = x - ax, dy = y - ay;
      if (dx < -4 || dx > reach) return;
      const u = dx / Math.max(1, reach);
      const taper = 1 - Math.max(0, u - 0.91) * 7.5;
      const turb = fbm2(x * 0.16 - index * 0.6, y * 0.2, recipe.seed) - 0.5;
      const hw = coreW * taper + turb * 5.0;
      const v = Math.abs(dy + turb * 2.5) / Math.max(1, hw);
      if (v > 1.24) return;
      out.a = (v <= 0.96 ? 1.0 : clamp((1.24 - v) / 0.28, 0, 1)) * (fade >= 0.85 ? 1.0 : fade * 1.1);
      if (v > 0.98) return M[1];
      if (v < 0.26) return WHITE;
      if (v < 0.50) return sampleRamp(H, 0.5 + 0.4 * Math.sin(dx * 0.08));
      return v < 0.80 ? sampleRamp(M, 0.5 + 0.4 * (1 - v)) : A[3];
    });
    // Thick shaded pulsing electric voltage rings
    const step = 62;
    const offset = (index * 15) % step;
    for (let rx = ax + 24 + offset; rx < ax + reach - 14; rx += step) {
      const ry = clamp((15 + ((Math.round(rx) + index * 3) % 5)) * fade, 7, Math.floor(h / 2) - 9);
      const bowX = rx + 3;
      p.shade(Math.max(ax + 2, rx - 11), Math.max(6, ay - ry - 2), Math.min(w - 7, rx + 7), Math.min(h - 7, ay + ry + 2), (px, py, out) => {
        const uY = Math.abs(py - ay) / ry;
        if (uY > 1.0) return;
        const arcX = bowX - uY * uY * 10;
        const b = Math.abs(px - arcX) / 2.8;
        if (b > 1.15) return;
        out.a = (b < 0.78 ? 1.0 : clamp((1.15 - b) / 0.37, 0, 1)) * (fade >= 0.85 ? 1.0 : fade);
        return b < 0.3 ? WHITE : b < 0.62 ? H[2] : A[3];
      });
    }
    // 4 bold multi-layer jagged Tesla lightning bolts & forks
    for (const off of [-13, -4, 4, 13]) {
      const mainPts = bolt(r, ax + 2, ay + off * 0.45, ax + reach - 2, ay + off * 0.32, { jag: 0.072, depth: 5 })
        .map(([px, py]) => [clamp(px, 6, w - 7), cIn(py, h, 8)]);
      drawBoltShaded(p, mainPts, P, 2.8, fade, Math.abs(off) > 8);
      for (const br of forks(r, mainPts, { count: 7, len: 32, jag: 0.32, spread: 0.95 })) {
        drawBoltShaded(p, br.map(([px, py]) => [clamp(px, 6, w - 7), cIn(py, h, 7)]), P, 1.6, 0.86 * fade, true);
      }
    }
    for (let s = 0; s < 24; s++) {
      const sx = clamp(ax + r.range(8, reach - 8), 8, w - 9);
      const sy = cIn(ay + r.range(-20, 20), h, 8);
      sparkle(p, sx, sy, r.chance(0.42) ? 3 : 2, s % 2 === 0 ? WHITE : H[H.length - 2], A[4], 0.92 * fade);
    }
    drawTokusatsuFlare(p, ax + 2, ay, 16 * fade, fade, recipe.palette, recipe.seed, 8, true);
  });
}

async function waterStreamFrame(recipe, index) {
  // High-pressure churning Ultra Water Stream matching 400px move reach!
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const beam = await source('arcane/arcane-beam', recipe.seed, recipe.palette);
  const pixels = frameAt(beam, (index / recipe.frames) * 1.15);
  const env = index < 3 ? 0.62 + index * 0.14 : index > recipe.frames - 5 ? clamp((recipe.frames - index) / 4.5, 0.28, 1) : 1.0;
  const reach = index === 0 ? 190 : index === 1 ? 310 : Math.min(recipe.length, w - ax - 10);
  const target = blank(w, h);
  for (let y = 6; y < h - 6; y++) {
    for (let x = ax - 6; x <= ax + reach + 8 && x < w - 5; x++) {
      const dx = x - ax, dy = y - ay;
      if (Math.abs(dy) > 15 * env + 4) continue;
      const waveOff = Math.sin(dx * 0.08 - index * 0.85) * 3.0 * env;
      const u = dx < 12 ? dx : dx > reach - 12 ? 168 - (reach - dx) : 12 + ((dx - 12) % 144);
      const sx = clamp(Math.round(41 + u), 0, beam.w - 1);
      const sy = clamp(Math.round(60 + (dy - waveOff) / Math.max(0.4, 0.95 * env)), 0, beam.h - 1);
      const i = (sy * beam.w + sx) * 4;
      if (pixels[i + 3]) over(target, x, y, pixels.subarray(i, i + 4), env * 0.85);
    }
  }
  const layer = renderCanvas(w, h, p => {
    p.glowLine(ax, ay, ax + reach, ay, 22 * env, M[4], 0.48 * env);
    p.shade(ax - 8, 8, ax + reach + 10, h - 9, (x, y, out) => {
      const dx = x - ax, dy = y - ay;
      if (dx < -4 || dx > reach) return;
      const u = dx / Math.max(1, reach);
      const expand = 0.72 + 0.45 * Math.min(1, u * 1.4);
      const turb = fbm2(x * 0.13 - index * 0.62, y * 0.17, recipe.seed) - 0.5;
      const hw = 14 * env * expand + turb * 7.5;
      const waveCenter = Math.sin(dx * 0.075 - index * 0.85) * 3.5 * env;
      const v = Math.abs(dy - waveCenter) / Math.max(1, hw);
      if (v > 1.24) return;
      out.a = (v <= 0.96 ? 1.0 : clamp((1.24 - v) / 0.28, 0, 1)) * (env >= 0.85 ? 1.0 : env * 1.15);
      if (v > 0.98) return (dy > waveCenter) ? A[0] : M[1];
      // Frothy foam crests (bright white/mint) + deep marine shadows underneath
      const foamNoise = fbm2(x * 0.22 - index * 0.8, y * 0.22 + 5.1, recipe.seed + 31);
      if (v < 0.28 || (foamNoise > 0.70 && v < 0.85)) return WHITE;
      if (foamNoise > 0.58) return A[Math.min(A.length - 1, 5)];
      if (dy - waveCenter > hw * 0.38) return sampleRamp(A, 0.25 + (1 - v) * 0.4);
      return sampleRamp(M, clamp(1 - v * 0.75 + foamNoise * 0.22, 0.2, 0.92));
    });
    const r = new Rng(recipe.seed + index * 53);
    for (let k = 0; k < 32; k++) {
      const px = clamp(ax + r.range(8, reach - 6), 8, w - 9);
      const py = cIn(ay + r.range(-26, 26), h, 8);
      if (k % 3 === 0) {
        p.circle(px, py, r.range(2.2, 4.4), (d) => d < 0.4 ? WHITE : M[Math.min(M.length - 2, 5)], 0.85 * env);
      } else {
        p.line(px - 5, py, px + 4, py + (py > ay ? 2 : -2), k % 2 ? WHITE : H[3], 0.88 * env);
      }
    }
    drawTokusatsuFlare(p, ax + 2, ay, 15 * env, env, recipe.palette, recipe.seed, 6, true);
  });
  for (let y = 2; y < h - 2; y++) {
    for (let x = 2; x < w - 2; x++) {
      const i = (y * w + x) * 4;
      if (layer.data[i + 3]) over(target, x, y, layer.data.subarray(i, i + 4), 1);
    }
  }
  return clearMargins(target, 2, ax + recipe.length);
}

async function waveBeamFrame(recipe, index) {
  // Zetton 2-bar fiery wave beam matching 520px move reach!
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const HF = hotFirst(fit(recipe.palette, 9));
  const env = index < 2 ? 0.68 + index * 0.16 : index > recipe.frames - 5 ? clamp((recipe.frames - index) / 4.5, 0.28, 1) : 1.0;
  const reach = index === 0 ? 225 : index === 1 ? 390 : Math.min(recipe.length, w - ax - 10);
  const target = blank(w, h);
  const layer = renderCanvas(w, h, p => {
    p.glowLine(ax + 2, ay, ax + reach, ay, 24 * env, M[5], 0.58 * env);
    // Volumetric fiery double-wave beam (central magma shaft + two thick braided fire waves)
    p.shade(ax - 8, 8, ax + reach + 8, h - 9, (x, y, out) => {
      const dx = x - ax, dy = y - ay;
      if (dx < -4 || dx > reach) return;
      const u = dx / Math.max(1, reach);
      const taper = u > 0.92 ? clamp((1 - u) / 0.08, 0.2, 1) : 1;
      const turb = fbm2(x * 0.14 - index * 0.65, y * 0.18, recipe.seed) - 0.5;
      const amp = 19 * env * taper;
      const yA = Math.sin(dx * 0.055 - index * 0.85) * amp;
      const yB = -yA;
      const dCore = Math.abs(dy + turb * 3) / Math.max(1, 10.5 * env * taper + turb * 3);
      const dWaveA = Math.abs(dy - yA) / Math.max(1, 5.2 * env * taper);
      const dWaveB = Math.abs(dy - yB) / Math.max(1, 5.2 * env * taper);
      const dBest = Math.min(dCore, dWaveA, dWaveB);
      if (dBest > 1.24) return;
      out.a = (dBest <= 0.96 ? 1.0 : clamp((1.24 - dBest) / 0.28, 0, 1)) * (env >= 0.85 ? 1.0 : env * 1.15);
      if (dBest > 0.98) return (turb > 0.08) ? A[0] : M[1];
      if (dBest < 0.26) return WHITE;
      if (dBest < 0.52) return sampleRamp(H, 0.45 + 0.5 * (0.5 + turb));
      if (dCore > 0.74 && turb > 0.08) return A[Math.min(A.length - 1, 2)];
      return sampleRamp(M, clamp(1 - dBest * 0.78, 0.18, 0.92));
    });
    const r = new Rng(recipe.seed + index * 31);
    for (let k = 0; k < 28; k++) {
      const fx = clamp(ax + r.range(10, reach - 10), 10, w - 10);
      const fy = cIn(ay + r.range(-26, 26), h, 8);
      if (k % 3 === 0) firePuff(p, fx, fy, 0.75 * env, 4.2, k * 0.1, HF, 0.2, 1, 0);
      else spark(p, fx, fy, 160, (fy > ay ? 28 : -28), 0.9 * env, [WHITE, ...H.slice(1).reverse(), A[1]]);
    }
    drawTokusatsuFlare(p, ax + 2, ay, 17 * env, env, recipe.palette, recipe.seed, 8, true);
  });
  for (let y = 2; y < h - 2; y++) {
    for (let x = 2; x < w - 2; x++) {
      const i = (y * w + x) * 4;
      if (layer.data[i + 3]) over(target, x, y, layer.data.subarray(i, i + 4), 1);
    }
  }
  return clearMargins(target, 2, ax + recipe.length);
}

async function beamFrame(recipe, index) {
  // Diagonal aerial Z-Beam (zoffy_fx_air_zap_beam) keeping exact endpoint_from_emission [232, 116]
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const norm = Math.hypot(...recipe.direction), cos = recipe.direction[0] / norm, sin = recipe.direction[1] / norm;
  const envelope = [0.58, 0.85, 1.0, 1.0, 1.0, 0.88, 0.68, 0.42][index] ?? 0.6;
  const r = new Rng(recipe.seed + index * 47);
  return renderCanvas(w, h, p => {
    const xEnd = ax + cos * recipe.length, yEnd = ay + sin * recipe.length;
    p.glowLine(ax, ay, xEnd, yEnd, 20 * envelope, A[4], 0.58 * envelope);
    p.shade(4, 4, w - 5, h - 5, (x, y, out) => {
      const dx = x - ax, dy = y - ay;
      const along = dx * cos + dy * sin, across = -dx * sin + dy * cos;
      if (along < -6 || along > recipe.length) return;
      const u = along / recipe.length;
      const taper = u > 0.90 ? clamp((1 - u) / 0.10, 0.2, 1) : 1;
      const turb = fbm2(x * 0.16 - index * 0.55, y * 0.16, recipe.seed) - 0.5;
      const hw = recipe.half_width * envelope * taper + turb * 3.8;
      const v = Math.abs(across) / Math.max(1, hw);
      if (v > 1.24) return;
      out.a = (v <= 0.96 ? 1.0 : clamp((1.24 - v) / 0.28, 0, 1)) * (envelope >= 0.85 ? 1.0 : envelope * 1.15);
      if (v > 0.98) return M[1];
      if (v < 0.28) return WHITE;
      if (v < 0.55) return sampleRamp(H, 0.55 + 0.35 * Math.sin(along * 0.12));
      return sampleRamp(M, 0.4 + 0.5 * (1 - v));
    });
    for (const off of [-6, 0, 6]) {
      const pts = bolt(r, ax + (-sin) * off, ay + cos * off, xEnd + (-sin) * off, yEnd + cos * off, { jag: 0.08, depth: 4 })
        .map(([px, py]) => [clamp(px, 6, w - 7), clamp(py, 6, h - 7)]);
      drawBoltShaded(p, pts, P, 2.2, envelope, off !== 0);
    }
    for (let rx = 28; rx < recipe.length - 18; rx += 56) {
      const cx = ax + cos * rx, cy = ay + sin * rx;
      const rad = 14;
      p.shade(Math.max(6, cx - rad), Math.max(6, cy - rad), Math.min(w - 7, cx + rad), Math.min(h - 7, cy + rad), (px, py, out) => {
        const dx = px - cx, dy = py - cy;
        const alongC = dx * cos + dy * sin, acrossC = -dx * sin + dy * cos;
        const d = Math.hypot(alongC / (4.4 * Math.max(0.4, envelope)), acrossC / (12.5 * Math.max(0.4, envelope)));
        if (d < 0.68 || d > 1.16) return;
        const band = Math.abs(d - 0.92) / 0.24;
        out.a = (band < 0.80 ? 1.0 : clamp((1.08 - band) / 0.28, 0, 1)) * (envelope >= 0.85 ? 1.0 : envelope * 1.15);
        if (band < 0.32) return WHITE;
        return band < 0.65 ? H[H.length - 2] : A[4];
      });
    }
    drawTokusatsuFlare(p, ax, ay, 13 * envelope, envelope, recipe.palette, recipe.seed, 8, true);
  });
}

// =========================================================================
// 4. Q-CHARGE CONTOUR OUTLINE (Strict 0px body overlap guaranteed via Q_CONTOURS)
// =========================================================================
function qOutlineFrame(recipe, index) {
  const qd = getQDist(recipe.fighter);
  const w = qd.w, h = qd.h;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const phase = index / recipe.frames;
  const stage = recipe.stage;
  const env = stage === 'start'
    ? clamp((index + 1) / recipe.frames, 0.22, 1.0)
    : stage === 'stop'
      ? clamp((recipe.frames - index) / recipe.frames, 0.18, 0.95)
      : 1.0;

  const frame = renderCanvas(w, h, p => {
    const pad = 6;
    p.shade(pad, pad, w - pad - 1, h - pad - 1, (x, y, out) => {
      const ix = Math.floor(x), iy = Math.floor(y);
      const qVal = qd.data[iy * w + ix];
      if (qVal === 0) return; // 0px body overlap guarantee!
      const dist = qVal / 4.0;
      const sweepY = stage === 'start'
        ? clamp(1.0 - Math.max(0, (h - iy) / h - env * 1.18) * 4, 0, 1)
        : 1.0;
      if (sweepY <= 0.05) return;
      // Rising turbulent plasma flames wrapping around the outer silhouette
      const flameNoise = fbm2(ix * 0.13, iy * 0.11 + phase * 4.5, recipe.seed);
      const maxReach = (7.5 + env * 6.5) * (0.68 + 0.65 * flameNoise);
      if (dist > maxReach) return;
      const uOut = clamp((dist - 1.2) / Math.max(1, maxReach - 1.2), 0, 1);
      const ripple = 0.5 + 0.5 * Math.sin(iy * 0.25 + phase * TAU * 2 + ix * 0.11);
      const a = clamp((1.05 - uOut * 0.85) * env * sweepY * (0.55 + 0.45 * flameNoise), 0, 1);
      if (a < 0.12) return;
      out.a = a;
      if (dist < 3.4 && (flameNoise > 0.54 || ripple > 0.65)) { out.k = 0.25; out.l = H[H.length - 2]; return WHITE; }
      if (uOut < 0.28) return sampleRamp(H, 0.5 + 0.45 * ripple);
      if (uOut < 0.62) return sampleRamp(M, 0.45 + 0.45 * (1 - uOut));
      return (flameNoise > 0.52) ? sampleRamp(A, 0.25 + 0.55 * (1 - uOut)) : M[Math.max(0, Math.min(2, M.length - 1))];
    });

    // Crisp ascending PixelFX sparks ONLY in qVal >= 12 zone (dist >= 3px)
    const r = new Rng(recipe.seed + index * 29);
    const sparkTargets = [];
    for (let y = pad + 4; y < h - pad - 4; y += 3) {
      for (let x = pad + 4; x < w - pad - 4; x += 3) {
        const d = qd.data[y * w + x];
        if (d >= 12 && d <= 40) sparkTargets.push([x, y]);
      }
    }
    if (sparkTargets.length > 0) {
      for (let s = 0; s < Math.round(24 * env); s++) {
        const pick = sparkTargets[(Math.floor(r.next() * sparkTargets.length) + index * 7) % sparkTargets.length];
        const sx = pick[0], sy = pick[1];
        if (qd.data[sy * w + sx] >= 12) {
          sparkle(p, sx, sy, s % 3 === 0 ? 2 : 1, s % 2 === 0 ? WHITE : H[H.length - 2], A[3], 0.9 * env);
        }
      }
    }
  }, 5);

  // Hard mathematical 0px-overlap safety clamp
  for (let i = 0; i < w * h; i++) {
    if (qd.data[i] === 0) frame.data.fill(0, i * 4, i * 4 + 4);
  }
  return frame;
}

// =========================================================================
// 5. IMPACT / BARRIER / VORTEX / BURST / FROST / SHIELD / CHILL COMPOSITORS
// =========================================================================
function impactNovaFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const HF = hotFirst(fit(recipe.palette, 9));
  const prog = index / Math.max(1, recipe.frames - 1);
  const k = 1 - index / recipe.frames;
  const maxR = Math.min(recipe.radius ?? 40, Math.min(ax, w - ax, ay, h - ay) - 8);
  const r = new Rng(recipe.seed + index * 37);
  return renderCanvas(w, h, p => {
    p.glow(ax, ay, maxR * 0.95, H[H.length - 2], 0.14 * k);
    // Punchy shaded volumetric shockwave dome & turbulent flame/plasma blast billows
    p.shade(ax - maxR - 4, ay - maxR - 4, ax + maxR + 4, ay + maxR + 4, (x, y, out) => {
      const dx = x - ax, dy = y - ay;
      const dist = Math.hypot(dx, dy);
      const ang = Math.atan2(dy, dx);
      const starSpike = 0.72 + 0.34 * Math.pow(Math.abs(Math.cos(ang * (recipe.cross ? 2 : 4) + index * 0.25)), 2.2);
      const turb = fbm2(x * 0.16, y * 0.16 + index * 0.4, recipe.seed) - 0.5;
      const shockR = maxR * (0.28 + 0.72 * Math.sqrt(prog)) * starSpike + turb * 6.5;
      const u = dist / Math.max(1, shockR);
      if (u > 1.16) return;
      const ringDist = Math.abs(dist - shockR * 0.85) / (4.5 * k + 2.2);
      const isCore = u < (0.48 * k + 0.12);
      const isRing = ringDist < 1.15;
      if (!isCore && !isRing && turb < 0.08) return;
      out.a = ((isCore || ringDist < 0.78) ? 1.0 : clamp((1.16 - u) * 1.4, 0, 1)) * (index === 0 ? 1.0 : clamp(k * 1.35, 0.38, 1));
      if (u > 0.96 || (isRing && ringDist > 0.85)) return (turb > 0) ? A[0] : M[1];
      if (isCore && u < 0.22 * k + 0.08) return WHITE;
      if (isCore) return sampleRamp(H, clamp(1 - u * 1.5, 0.3, 0.95));
      if (ringDist < 0.32 && index < 3) return WHITE;
      return (turb > 0.12) ? sampleRamp(A, 0.35 + 0.45 * k) : sampleRamp(M, clamp(0.25 + k * 0.7, 0.2, 0.92));
    });
    // PixelFX crisp sparks & compact fire licks blasting radially outward (zero fog box)
    for (let b = 0; b < 8; b++) {
      const a = (b / 8) * TAU + index * 0.18 + r.range(-0.15, 0.15);
      const rr = maxR * (0.22 + 0.65 * prog);
      const bx = clamp(ax + Math.cos(a) * rr, 10, w - 11), by = clamp(ay + Math.sin(a) * rr, 10, h - 11);
      firePuff(p, bx, by, clamp(k * 1.05, 0.2, 1), 3.2 + k * 2.4, b * 0.12, HF, 0.04, Math.cos(a), Math.sin(a));
      spark(p, bx, by, Math.cos(a) * (160 + k * 140), Math.sin(a) * (160 + k * 140), k, [WHITE, ...H.slice(1).reverse(), M[2]]);
    }
    if (recipe.variant === 'lightning' || recipe.bolts) {
      const nb = recipe.bolts ?? 6;
      for (let b = 0; b < nb; b++) {
        const a = (b / nb) * TAU + r.range(-0.22, 0.22);
        const rr = maxR * (0.42 + 0.58 * prog);
        const pts = bolt(r, ax, ay, cIn(ax + Math.cos(a) * rr, w, 7), cIn(ay + Math.sin(a) * rr, h, 7), { jag: 0.22, depth: 3 })
          .map(([px, py]) => [cIn(px, w, 7), cIn(py, h, 7)]);
        drawBoltShaded(p, pts, P, 2.2, k, b % 2 === 1);
      }
    }
    drawTokusatsuFlare(p, ax, ay, Math.max(7, maxR * 0.58 * (0.55 + 0.45 * k)), k, recipe.palette, recipe.seed, 8, !!recipe.cross);
    for (let s = 0; s < 12; s++) {
      const a = (s / 12) * TAU + (s % 2) * 0.15;
      const dist = maxR * (0.28 + 0.72 * prog) * (0.72 + (s % 3) * 0.13);
      sparkle(p, cIn(ax + Math.cos(a) * dist, w), cIn(ay + Math.sin(a) * dist, h), Math.max(1, Math.round(3 * k)), s % 2 ? WHITE : H[H.length - 2], A[4], k);
    }
  });
}

async function bulletImpactNovaFrame(recipe, index) {
  const baseNova = impactNovaFrame(recipe, index);
  if (recipe.noBulletOverlay) return baseNova;
  const imp = await source('impacts/bullet-impact', recipe.seed, recipe.palette, 'softOnly');
  const sec = 0.02 + (index / Math.max(1, recipe.frames - 1)) * 0.24;
  const [, ] = recipe.cell, [ax, ay] = recipe.anchor;
  placeMist(baseNova, imp, sec, [ax - 34, ay], [0.95, 0.95], 0.55 * (1 - index / recipe.frames));
  return clearMargins(baseNova, 2);
}

async function barrierFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const beam = await source('arcane/arcane-beam', recipe.seed, recipe.palette);
  const pixels = frameAt(beam, index / recipe.frames * 1.2);
  // Forward hex for ultraman_fx_barrier & special_barrier (spanning ~88x120 ahead of hand); exact [0,-56,74,112] hex for zoffy & zetton
  const vertices = recipe.forward_hex
    ? [[38, -59], [81, -34], [81, 33], [38, 58], [-5, 33], [-5, -34]]
    : [[37, -56], [73, -32], [73, 31], [37, 55], [0, 31], [0, -32]];
  const insideHex = (px, py) => {
    for (let i = 0; i < vertices.length; i++) {
      const a = vertices[i], b = vertices[(i + 1) % vertices.length];
      if ((b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0]) < 0) return false;
    }
    return true;
  };
  const edgeDist = (px, py) => {
    let minD = Infinity;
    for (let i = 0; i < vertices.length; i++) {
      const a = vertices[i], b = vertices[(i + 1) % vertices.length];
      const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy);
      const u = clamp(((px - a[0]) * dx + (py - a[1]) * dy) / (L * L), 0, 1);
      minD = Math.min(minD, Math.hypot(px - (a[0] + dx * u), py - (a[1] + dy * u)));
    }
    return minD;
  };
  const target = blank(w, h);
  const phase = index / recipe.frames;
  const sweep = 52 - phase * 104;
  const inner = renderCanvas(w, h, p => {
    const r = new Rng(recipe.seed + index * 29);
    p.glow(ax + (recipe.centered_hex ? 0 : 36), ay, 54, M[5], 0.45);
    p.shade(4, 4, w - 5, h - 5, (x, y, out) => {
      const px = x - ax, py = y - ay;
      if (!insideHex(px, py)) return;
      const dEdge = edgeDist(px, py);
      // Honeycomb tiled distance inside shield prism
      const hx = (px + (Math.floor((py + 80) / 18) % 2) * 11) % 22;
      const hy = (py + 80) % 18;
      const cellRim = Math.min(Math.abs(hx - 11), Math.abs(hy - 9));
      const diagSheen = Math.abs(py + px * 0.25 - sweep);
      const plasma = fbm2(x * 0.14 - phase * 3, y * 0.14, recipe.seed);
      const onRim = dEdge < 4.8 || diagSheen < 5.5 || cellRim < 1.35;
      out.a = onRim ? 1.0 : (plasma > 0.64 ? 0.32 : 0.24);
      if (dEdge < 1.15) return M[1];
      if (dEdge < 2.5) return WHITE;
      if (dEdge < 3.7) return H[H.length - 2];
      if (dEdge < 4.8) return M[Math.max(2, M.length - 4)];
      if (diagSheen < 2.8) return WHITE;
      if (diagSheen < 5.5) return H[H.length - 2];
      if (cellRim < 1.35) return A[Math.min(A.length - 1, 4)];
      return plasma > 0.62 ? M[Math.max(3, M.length - 4)] : (plasma < 0.36 ? A[1] : M[2]);
    });
    const xL = ax + (recipe.centered_hex ? -36 : 8), xR = ax + (recipe.centered_hex ? 36 : 64);
    const arcPts = bolt(r, xL, ay - 26 + (index % 3) * 8, xR, ay + 24 - (index % 2) * 10, { jag: 0.16, depth: 3 })
      .map(([px, py]) => [clamp(px, 6, w - 7), clamp(py, 6, h - 7)]);
    drawBoltShaded(p, arcPts, P, 2.0, 0.92, false);
    for (let vi = 0; vi < vertices.length; vi++) {
      const [vx, vy] = vertices[vi];
      sparkle(p, clamp(ax + vx, 4, w - 5), clamp(ay + vy, 4, h - 5), vi === index % 6 ? 3 : 2, WHITE, A[4], 0.95);
    }
  });
  const [bx, by, bw, bh] = recipe.visible_bounds;
  for (let y = 0; y < target.height; y++) {
    for (let x = 0; x < target.width; x++) {
      const px = x - ax, py = y - ay;
      if (px < bx || px >= bx + bw || py < by || py >= by + bh) continue;
      if (insideHex(px, py)) {
        const ii = (y * w + x) * 4;
        if (inner.data[ii + 3]) over(target, x, y, inner.data.subarray(ii, ii + 4), 0.95);
      }
      for (let edge = 0; edge < vertices.length; edge++) {
        const a = vertices[edge], b = vertices[(edge + 1) % vertices.length];
        const dx = b[0] - a[0], dy = b[1] - a[1], length = Math.hypot(dx, dy);
        const along = ((px - a[0]) * dx + (py - a[1]) * dy) / length;
        const across = (-(px - a[0]) * dy + (py - a[1]) * dx) / length;
        if (along < -1 || along > length + 1 || Math.abs(across) > 2.8) continue;
        const sx = 41 + 12 + ((Math.round(along) + edge * 19 + 144) % 144);
        const sy = clamp(Math.round(60 + across / 0.35), 0, beam.h - 1);
        const i = (sy * beam.w + sx) * 4;
        over(target, x, y, pixels.subarray(i, i + 4));
      }
    }
  }
  // Guarantee outer hex rim boundary pixels stay strictly inside visible_bounds
  if (!recipe.centered_hex && bx === 0 && bw === 74) {
    // Re-touch extremes (37,-56), (73,-32), (37,55), (0,-32) with opaque highlight so bounds=[0,-56,74,112]
    const colHi = [220, 250, 255, 255];
    for (const [ex, ey] of [[37, -56], [73, -32], [73, 31], [37, 55], [0, 31], [0, -32]]) {
      const gx = ax + ex, gy = ay + ey;
      if (gx >= 0 && gx < w && gy >= 0 && gy < h) over(target, gx, gy, colHi, 1);
    }
  }
  return clearMargins(target, 2);
}

function chargeVortexFrame(recipe, index) {
  // Dense swirling volumetric FBM plasma/crystal/lightning vortex (replaces thin 1px wireframe!)
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const phase = index / recipe.frames;
  const R = Math.min(recipe.radius ?? 36, Math.min(ax, w - ax, ay, h - ay) - 8);
  const rng = new Rng(recipe.seed + index * 23);
  return renderCanvas(w, h, p => {
    p.glow(ax, ay, R * 1.25, M[5], 0.55);
    p.shade(ax - R - 4, ay - R - 4, ax + R + 4, ay + R + 4, (x, y, out) => {
      const dx = x - ax, dy = y - ay;
      const dist = Math.hypot(dx, dy);
      if (dist > R * 1.12) return;
      const u = dist / R;
      const ang = Math.atan2(dy, dx);
      // Swirling logarithmic spiral arms + FBM nebula turbulence
      const spiral = 0.5 + 0.5 * Math.sin(ang * 4 - dist * 0.24 - phase * TAU * 2);
      const turb = fbm2(x * 0.16 + Math.cos(phase * TAU) * 2, y * 0.16 - Math.sin(phase * TAU) * 2, recipe.seed);
      const implRing = 1 - ((phase * 1.5) % 1);
      const onImplRing = Math.abs(u - implRing) < 0.13;
      const hexRim = recipe.variant === 'absorb' ? Math.max(Math.abs(dx) * 0.866 + Math.abs(dy) * 0.5, Math.abs(dy)) / R : 0;
      const onHex = recipe.variant === 'absorb' && Math.abs(hexRim - 0.86) < 0.14;
      const density = (1 - u * 0.72) * (0.45 + 0.55 * spiral) * (0.55 + 0.65 * turb) + (onImplRing ? 0.45 : 0) + (onHex ? 0.55 : 0);
      if (density < 0.42 && u > 0.28) return;
      out.a = (density >= 0.56 || u < 0.22) ? 1.0 : clamp((density - 0.34) / 0.22, 0, 1);
      if (u < 0.22 || (onHex && Math.abs(hexRim - 0.86) < 0.05)) return WHITE;
      if (density > 0.82 || onImplRing) return sampleRamp(H, 0.5 + 0.45 * spiral);
      if (spiral > 0.65 && u > 0.35) return sampleRamp(A, 0.35 + 0.5 * (1 - u));
      return sampleRamp(M, clamp(density, 0.18, 0.92));
    });

    if (recipe.variant === 'lightning') {
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * TAU + phase * TAU;
        const sx = cIn(ax + Math.cos(a) * R * 0.96, w, 7), sy = cIn(ay + Math.sin(a) * R * 0.96, h, 7);
        const pts = bolt(rng, sx, sy, ax, ay, { jag: 0.18, depth: 3 }).map(([px, py]) => [cIn(px, w, 7), cIn(py, h, 7)]);
        drawBoltShaded(p, pts, P, 2.2, 0.95, i % 2 === 1);
      }
    } else if (recipe.variant === 'frost') {
      for (let i = 0; i < 7; i++) {
        const u = (phase + i / 7) % 1;
        const ang = (i / 7) * TAU + phase * TAU;
        const rad = R * (0.30 + 0.62 * (1 - u));
        facetedCrystal(p, cIn(ax + Math.cos(ang) * rad, w, 9), cIn(ay + Math.sin(ang) * rad, h, 9), 4.2, 5.4, recipe.palette, u);
      }
    } else {
      for (let s = 0; s < 10; s++) {
        const u = (s / 10 + phase * 1.5) % 1;
        const a = (s / 10) * TAU + phase * 1.2 + u * 1.1;
        const r0 = R * (1 - u * 0.72), r1 = Math.max(4, r0 - 11);
        p.beam(cIn(ax + Math.cos(a) * r0, w, 7), cIn(ay + Math.sin(a) * r0, h, 7),
          cIn(ax + Math.cos(a + 0.25) * r1, w, 7), cIn(ay + Math.sin(a + 0.25) * r1, h, 7),
          2.6, (_, v) => v < 0.35 ? WHITE : H[H.length - 2], 0.92);
      }
    }
    drawTokusatsuFlare(p, ax, ay, Math.max(9, R * 0.45), 0.96, recipe.palette, recipe.seed, 8, recipe.variant === 'solar');
  });
}

function burstWaveFrame(recipe, index) {
  // Dramatic Tokusatsu spherical burst shockwave (dense multi-hue volumetric ring + radial energy rays + fire sparks)
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const prog = index / Math.max(1, recipe.frames - 1);
  const k = 1 - index / recipe.frames;
  const maxR = Math.min(recipe.radius ?? 72, Math.min(ax, w - ax, ay, h - ay) - 8);
  const HF = hotFirst(fit(recipe.palette, 9));
  return renderCanvas(w, h, p => {
    const outerR = Math.max(24, maxR * (0.42 + 0.58 * Math.sqrt(prog)));
    const innerR = outerR * (0.58 + 0.14 * prog);
    p.glowRing(ax, ay, outerR * 0.85, 8, A[3], 0.12 * k);
    p.shade(Math.max(4, ax - outerR - 8), Math.max(4, ay - outerR - 8), Math.min(w - 5, ax + outerR + 8), Math.min(h - 5, ay + outerR + 8), (x, y, out) => {
      const dx = x - ax, dy = y - ay;
      const dist = Math.hypot(dx, dy);
      if (dist > outerR + 6) return;
      const ang = Math.atan2(dy, dx);
      const streakNoise = vnoise2(ang * 5.0, dist * 0.14 - prog * 4, recipe.seed);
      const spike = Math.pow(Math.abs(Math.cos(ang * 6 + index * 0.35)), 2.2) * (10 * k + 6) + Math.sin(ang * 16 - prog * 10) * 3.2;
      const jaggedOuter = Math.min(maxR + 4, outerR * 0.88 + spike * 0.68);
      const jaggedInner = Math.max(12, innerR * 0.90 + spike * 0.32);
      if (dist < jaggedInner * 0.72) return;
      const midR = (jaggedOuter + jaggedInner) * 0.5;
      const halfThick = Math.max(4.0, (jaggedOuter - jaggedInner) * 0.5 + 2.5);
      const band = Math.abs(dist - midR) / halfThick;
      const starRay = Math.pow(Math.abs(Math.sin(ang * 8 - index * 0.22)), 6.0) > 0.52 && dist >= jaggedInner * 0.72 && dist <= jaggedOuter + 4;
      if (band > 1.12 && !starRay) return;
      out.a = (band < 0.78 || starRay ? 1.0 : clamp((1.12 - band) / 0.34, 0, 1)) * Math.min(1, k * 1.45);
      if (band > 0.82 && !starRay) return A[0];
      if (band < 0.28 || starRay) return WHITE;
      if (band < 0.56) return sampleRamp(H, 0.5 + 0.4 * streakNoise);
      return (streakNoise > 0.56) ? A[4] : sampleRamp(M, 0.35 + 0.5 * k);
    });
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * TAU + index * 0.11;
      const rr = outerR * (0.74 + 0.24 * ((i % 3) * 0.2));
      const sx = cIn(ax + Math.cos(a) * rr, w, 8), sy = cIn(ay + Math.sin(a) * rr, h, 8);
      if (i % 2 === 0) firePuff(p, sx, sy, k, 3.2 + k * 2.0, i * 0.1, HF, 0.04, Math.cos(a), Math.sin(a));
      else spark(p, sx, sy, Math.cos(a) * 180, Math.sin(a) * 180, k, [WHITE, ...H.slice(1).reverse(), M[2]]);
    }
    if (index === 0) drawTokusatsuFlare(p, ax, ay, Math.max(10, outerR * 0.34), 1.0, recipe.palette, recipe.seed, 8, true);
  });
}

function guardHexFrame(recipe, index) {
  // Radiant beveled hexagonal barrier flash (no hollow wireframe!)
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const k = 1 - index / recipe.frames;
  const prog = index / Math.max(1, recipe.frames - 1);
  const maxR = Math.min(recipe.radius ?? 34, Math.min(ax, w - ax, ay, h - ay) - 7);
  const rad = maxR * (0.50 + 0.50 * prog);
  const sides = recipe.sides ?? 6;
  const verts = Array.from({ length: sides }, (_, i) => {
    const a = (i / sides) * TAU - Math.PI / 2;
    return [ax + Math.cos(a) * rad, ay + Math.sin(a) * rad];
  });
  return renderCanvas(w, h, p => {
    p.glow(ax, ay, rad * 1.2, M[5], 0.6 * k);
    p.poly(verts, (lx, ly) => {
      const d = Math.hypot(lx - ax, ly - ay) / Math.max(1, rad);
      if (d > 0.84) return d > 0.94 ? A[1] : WHITE;
      if (d < 0.35 && index < 2) return H[H.length - 2];
      return (lx + ly < ax + ay) ? M[Math.max(2, M.length - 4)] : A[Math.min(A.length - 1, 2)];
    }, 0.72 * k);
    for (let i = 0; i < sides; i++) {
      const [x0, y0] = verts[i], [x1, y1] = verts[(i + 1) % sides];
      p.beam(cIn(x0, w), cIn(y0, h), cIn(x1, w), cIn(y1, h), Math.max(2.6, 4.8 * k),
        (_, v) => v < 0.34 ? WHITE : v < 0.68 ? H[2] : A[1], Math.min(1, k * 1.15));
      sparkle(p, cIn(x0, w), cIn(y0, h), Math.max(1, Math.round(2.5 * k)), WHITE, A[4], k);
    }
    drawTokusatsuFlare(p, ax, ay, rad * 0.58 * (0.6 + 0.4 * k), k, recipe.palette, recipe.seed, 6, true);
  });
}

function mistFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const phase = index / recipe.frames;
  if (recipe.kind === 'mist_projectile') {
    const R = new Rng(recipe.seed);
    return renderCanvas(w, h, p => {
      // Swirling dense FBM blizzard storm + prism ice spears
      const rx = 38, ry = 26;
      p.glow(ax, ay, 42, M[5], 0.5);
      p.shade(ax - rx - 6, ay - ry - 6, ax + rx + 6, ay + ry + 6, (x, y, out) => {
        const dx = x - ax, dy = y - ay;
        const turb = fbm2(x * 0.14 - phase * 4.5, y * 0.16, recipe.seed);
        const d = Math.hypot(dx / rx, dy / ry) + (turb - 0.5) * 0.45;
        if (d > 1.16) return;
        out.a = clamp((1.16 - d) * 1.25, 0, 1);
        if (d > 0.94) return M[1];
        if (d < 0.32 || turb > 0.72) return WHITE;
        if (turb > 0.56) return A[4];
        return sampleRamp(M, clamp(1 - d * 0.72 + turb * 0.2, 0.2, 0.92));
      });
      for (let k = 0; k < 8; k++) {
        const a = (k / 8) * TAU + phase * TAU;
        const cx = cIn(ax + Math.cos(a) * R.range(10, 26), w, 12), cy = cIn(ay + Math.sin(a) * R.range(7, 17), h, 10);
        facetedCrystal(p, cx, cy, 4.5 + (k % 2), 6.2 + (k % 2), recipe.palette, (phase + k * 0.2) % 1);
        sparkle(p, cx - 2, cy - 2, 2, WHITE, A[4], 0.9);
      }
    });
  }
  const env = [0.54, 0.82, 1.0, 1.0, 1.0, 1.0, 1.0, 0.96, 0.88, 0.72, 0.54, 0.38][index] ?? 0.5;
  const maxDx = Math.min(recipe.max_reach - 16, Math.round(135 * env + 14));
  return clearMargins(renderCanvas(w, h, p => {
    const streams = [{ ox: 0, oy: -12, tilt: 0.08 }, { ox: 7, oy: 15, tilt: -0.04 }];
    p.glowLine(ax, ay, ax + maxDx, ay, 16 * env, M[5], 0.12 * env);
    p.shade(ax - 8, 8, ax + maxDx + 14, h - 9, (x, y, out) => {
      const dx = x - ax;
      if (dx < -4 || dx > maxDx + 10) return;
      const u = clamp(dx / Math.max(1, maxDx), 0, 1);
      const tipTaper = u > 0.78 ? clamp((1 - u) / 0.22, 0.22, 1) : 1.0;
      const turb = fbm2(x * 0.14 - phase * 6.5, y * 0.16, recipe.seed);
      let minV = 9;
      for (const st of streams) {
        const cy = ay + st.oy * (1 - u * 0.45) + u * st.tilt * 24;
        const hw = (7 + u * 18) * tipTaper * env + (turb - 0.5) * 6.5;
        minV = Math.min(minV, Math.abs(y - cy) / Math.max(1, hw));
      }
      if (minV > 1.18) return;
      out.a = (minV <= 0.96 ? 1.0 : clamp((1.18 - minV) / 0.22, 0, 1)) * (env >= 0.78 ? 1.0 : env * 1.15);
      if (minV > 0.95) return M[1];
      if (turb > 0.68 || minV < 0.24) return WHITE;
      if (turb > 0.54) return A[4];
      return sampleRamp(M, clamp(1 - minV * 0.7 + turb * 0.25, 0.2, 0.9));
    });
    const R = new Rng(recipe.seed + index * 43);
    for (let s = 0; s < 26; s++) {
      const isUpper = s % 2 === 0;
      const frac = ((s * 0.13 + phase) % 1);
      const sx = clamp(ax + 4 + frac * Math.max(20, maxDx - 12), 10, w - 14);
      const startY = isUpper ? ay - 12 : ay + 15;
      const sy = cIn(startY * (1 - frac * 0.45) + ay * frac * 0.45 + (isUpper ? -1 : 1) * frac * 14 + R.range(-10, 10) * frac, h, 10);
      if (s % 4 === 0) facetedCrystal(p, sx, sy, 4.5, 3.0, recipe.palette, (frac + phase) % 1);
      else p.line(sx, sy, Math.min(w - 10, sx + R.range(5, 11)), sy + R.range(-1.5, 1.5), s % 3 === 0 ? WHITE : H[3], 0.95 * env);
    }
  }), 2, ax + recipe.max_reach);
}

function frostImpactFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const k = 1 - index / recipe.frames;
  const prog = index / Math.max(1, recipe.frames - 1);
  const R = new Rng(recipe.seed);
  return renderCanvas(w, h, p => {
    const rad = 16 + prog * 34;
    p.glow(ax, ay, rad * 1.2, M[5], 0.55 * k);
    p.shade(ax - rad - 6, ay - rad - 6, ax + rad + 6, ay + rad + 6, (x, y, out) => {
      const turb = fbm2(x * 0.15, y * 0.15 + prog * 3, recipe.seed);
      const d = Math.hypot(x - ax, y - ay) / rad + (turb - 0.5) * 0.4;
      if (d > 1.15) return;
      out.a = clamp((1.15 - d) * k * 1.3, 0, 1);
      if (d > 0.95) return M[1];
      if (d < 0.28 && index < 3) return WHITE;
      return turb > 0.6 ? A[4] : sampleRamp(M, clamp(1 - d * 0.7, 0.2, 0.9));
    });
    for (let i = 0; i < 12; i++) {
      const ang = (i / 12) * TAU + R.range(-0.12, 0.12);
      const dist = 6 + prog * R.range(18, 32);
      const cx = cIn(ax + Math.cos(ang) * dist, w, 12), cy = cIn(ay + Math.sin(ang) * dist, h, 12);
      if (i % 2 === 0) facetedCrystal(p, cx, cy, 4 * k + 2.2, 5 * k + 2.4, recipe.palette, prog);
      else sparkle(p, cx, cy, Math.max(1, Math.round(3 * k)), WHITE, H[H.length - 2], k);
    }
  });
}

function statusChillFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const phase = index / recipe.frames;
  const R = new Rng(recipe.seed);
  return renderCanvas(w, h, p => {
    for (let m = 0; m < 12; m++) {
      const a = phase * TAU + m * 0.65;
      const mx = clamp(ax + Math.cos(a) * R.range(6, 24), 16, w - 17);
      const my = clamp(ay - 8 + Math.sin(a * 2) * 3 - (m % 3) * 4, 20, ay - 5);
      p.disc(mx, my, R.range(5, 9), m % 3 ? M[5] : A[4], dd => 0.42 * (1 - dd * dd));
    }
    const spikes = [
      [ax - 24, ay - 4, 16, 5.5, -4], [ax - 12, ay - 3, 22, 6.5, -2],
      [ax + 12, ay - 3, 23, 6.5, 2], [ax + 24, ay - 4, 15, 5.5, 4],
    ];
    spikes.forEach(([sx, sy, sh, sw, lean], i) => {
      crystal(p, sx, sy, sh, sw, lean, recipe.palette, { a: 0.96, glint: (phase + i * 0.23) % 1 });
    });
    for (let k = 0; k < 14; k++) {
      const ang = R.range(0, TAU) + phase * TAU, radX = R.range(14, 30);
      const sx = clamp(ax + Math.cos(ang) * radX, 14, w - 15);
      const sy = clamp(ay - 20 - (k % 6) * 19 - ((phase + k * 0.11) % 1) * 12, 16, ay - 12);
      sparkle(p, sx, sy, k % 3 === 0 ? 3 : 2, k % 2 === 0 ? WHITE : H[3], A[3], 0.85);
    }
  });
}

function muzzleFlareFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const k = 1 - index / recipe.frames;
  const radCap = Math.min(recipe.radius, Math.min(ax, w - ax, ay, h - ay) - 7);
  const fx = Math.max(radCap + 8, ax), fy = clamp(ay, radCap + 8, h - radCap - 8);
  return renderCanvas(w, h, p => {
    const r = Math.min(recipe.radius, Math.min(fx, w - fx, fy, h - fy) - 6) * (0.5 + 0.5 * (index / Math.max(1, recipe.frames - 1)));
    const P = getPal(recipe.palette);
    p.ring(fx, fy, Math.max(5, r), Math.max(2, 4.2 * k), (_, v) => v < 0.35 ? WHITE : P.main[4], k * 0.95);
    drawTokusatsuFlare(p, fx, fy, Math.max(7, Math.min(recipe.radius * (0.72 + 0.35 * k), fx - 7, w - fx - 8, fy - 7, h - fy - 7)), k, recipe.palette, recipe.seed, recipe.rays ?? 8, !!recipe.cross);
  });
}

function trailMotesFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const phase = index / recipe.frames;
  const rad = recipe.radius ?? 16;
  const shards = recipe.shards ?? 7;
  const r = new Rng(recipe.seed);
  return renderCanvas(w, h, p => {
    for (let s = 0; s < shards; s++) {
      const u = (s / shards + phase) % 1;
      const ox = clamp(ax + r.range(-rad * 0.9, rad * 0.7) - u * 6, 8, w - 9);
      const oy = clamp(ay + r.range(-rad * 0.65, rad * 0.65), 8, h - 9);
      const fade = Math.sin(u * Math.PI);
      if (recipe.variant === 'frost' && s % 2 === 0) {
        facetedCrystal(p, ox, oy, 3.6, 4.8, recipe.palette, u);
      } else {
        p.circle(ox, oy, 3.2 + (s % 2), d => d < 0.35 ? WHITE : d < 0.72 ? M[Math.max(2, M.length - 4)] : A[2], fade);
        sparkle(p, ox, oy, s % 2 ? 2 : 1, WHITE, H[H.length - 2], fade);
      }
    }
  });
}

function shieldPushFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const k = 1 - index / recipe.frames;
  const prog = index / Math.max(1, recipe.frames - 1);
  return renderCanvas(w, h, p => {
    const cx = ax - 6 + prog * 16, r = 24 + prog * 15;
    p.glow(cx + 10, ay, 36, M[5], 0.55 * k);
    p.shade(ax - 36, ay - 40, w - 6, ay + 40, (x, y, out) => {
      const dx = x - cx, dy = y - ay;
      if (dx < -4) return;
      const turb = fbm2(x * 0.16 - prog * 4, y * 0.16, recipe.seed) - 0.5;
      const dist = Math.hypot(dx / 0.82, dy) + turb * 3.5;
      if (Math.abs(dist - r) > 7.5) return;
      const band = Math.abs(dist - r) / 7.5;
      out.a = clamp((1.05 - band * 0.85) * k * 1.2, 0, 1);
      if (band > 0.78) return A[1];
      if (band < 0.28) return WHITE;
      if (band < 0.56) return H[H.length - 2];
      return sampleRamp(M, clamp(1 - band * 0.7, 0.2, 0.9));
    });
    for (let i = -2; i <= 2; i++) {
      const a = i * 0.36;
      sparkle(p, cIn(cx + Math.cos(a) * r * 0.85, w), cIn(ay + Math.sin(a) * r, h), 2, WHITE, A[4], k);
    }
  });
}

function crushWaveFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const HF = hotFirst(fit(recipe.palette, 9));
  const prog = index / Math.max(1, recipe.frames - 1);
  const k = 1 - index / recipe.frames * 0.55;
  const r = new Rng(recipe.seed + index * 41);
  return renderCanvas(w, h, p => {
    const xFront = ax + 28 + prog * (w - ax - 40);
    const ry = clamp(20 + prog * 24, 14, Math.floor(h / 2) - 8);
    p.glowLine(ax, ay, xFront, ay, ry * 0.72, M[5], 0.12 * k);
    p.shade(ax - 2, ay - ry - 6, w - 6, ay + ry + 6, (x, y, out) => {
      const dx = x - (xFront - 22), dy = y - ay;
      if (dx < -4) return;
      const curveX = 22 * (1 - (dy / ry) ** 2);
      const turb = fbm2(x * 0.18 - prog * 5, y * 0.18, recipe.seed) - 0.5;
      const dist = Math.abs(dx - curveX + turb * 4.5);
      const wRim = 11.5 * k + 3.5;
      if (Math.abs(dy) > ry || dist > wRim) return;
      const v = dist / wRim;
      out.a = (v < 0.78 ? 1.0 : clamp((1.05 - v) / 0.27, 0, 1)) * clamp(k * 1.25, 0.4, 1);
      if (v > 0.78) return A[0];
      if (v < 0.24) return WHITE;
      if (v < 0.52) return sampleRamp(H, 0.55);
      return sampleRamp(M, clamp(1 - v * 0.75, 0.25, 0.92));
    });
    for (let s = 0; s < 14; s++) {
      const sy = cIn(ay + r.range(-ry * 0.85, ry * 0.85), h, 8);
      const sx = clamp(ax + r.range(4, xFront - ax), ax + 2, w - 14);
      if (s % 3 === 0) flameBlade(p, sx, sy, -1, 0, 14, 3.2, 1.5, (_, _s) => 0.3, s, HF);
      else spark(p, sx, sy, -170, (sy - ay) * 1.5, k, [WHITE, ...H.slice(1).reverse(), M[2]]);
    }
    drawTokusatsuFlare(p, ax + 6, ay, 15 * k, k, recipe.palette, recipe.seed, 6, true);
  });
}

function teleportFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const prog = index / Math.max(1, recipe.frames - 1);
  const k = 1 - Math.abs(prog - 0.35) * 0.8;
  const r = new Rng(recipe.seed + index * 37);
  return renderCanvas(w, h, p => {
    p.glow(ax, ay, 60, A[3], 0.55 * k);
    p.shade(ax - 44, ay - 76, ax + 44, ay + 66, (x, y, out) => {
      const dx = (x - ax) / 28, dy = (y - ay) / 68;
      const turb = fbm2(x * 0.16, y * 0.08 - prog * 5, recipe.seed);
      const d = Math.hypot(dx, dy * 0.65) + (turb - 0.5) * 0.35;
      if (d > 1.1) return;
      const stripe = 0.5 + 0.5 * Math.sin(x * 0.55 + prog * TAU);
      if (stripe < 0.32 && d > 0.3) return;
      out.a = clamp((1.1 - d) * k * 1.1, 0, 1);
      if (d < 0.28 || stripe > 0.88) return WHITE;
      return stripe > 0.62 ? A[Math.min(A.length - 1, 5)] : sampleRamp(M, 0.3 + 0.6 * (1 - d));
    });
    p.ring(ax, ay + 24, 24 + prog * 34, 4.5, (_, v) => v < 0.35 ? WHITE : A[4], k);
    for (let i = 0; i < 20; i++) {
      const ox = cIn(ax + (i - 10) * 3.8 + r.range(-2, 2), w);
      const y0 = cIn(ay - 66 + r.range(0, 26), h);
      const y1 = cIn(ay + 58 - r.range(0, 26), h);
      p.line(ox, y0, ox, y1, i % 3 === 0 ? WHITE : i % 2 === 0 ? H[2] : A[4], 0.85 * k);
    }
    for (let s = 0; s < 16; s++) {
      sparkle(p, cIn(ax + r.range(-38, 38), w), cIn(ay + r.range(-64, 58), h), s % 3 === 0 ? 3 : 2, WHITE, A[4], k);
    }
  });
}

function ringsOrbitFrame(recipe, index) {
  // Twin crossed HOLLOW luminous orbital restraining rings (never a flat solid pancake!)
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const P = getPal(recipe.palette);
  const M = P.main, A = P.alt, H = P.hot;
  const phase = index / recipe.frames;
  return renderCanvas(w, h, p => {
    p.glowRing(ax, ay, 36, 6, M[4], 0.08);
    p.shade(ax - 52, ay - 44, ax + 52, ay + 44, (x, y, out) => {
      const dx = x - ax, dy = y - ay;
      const c1 = Math.cos(0.32), s1 = Math.sin(0.32);
      const x1 = dx * c1 + dy * s1, y1 = -dx * s1 + dy * c1;
      const d1 = Math.abs(Math.hypot(x1 / 42, y1 / 16) - 1.0);
      const x2 = dx * c1 - dy * s1, y2 = dx * s1 + dy * c1;
      const d2 = Math.abs(Math.hypot(x2 / 36, y2 / 22) - 1.0);
      const d = Math.min(d1, d2);
      if (d > 0.24) return;
      const v = d / 0.24;
      out.a = v < 0.78 ? 1.0 : clamp((1.06 - v) / 0.28, 0, 1);
      if (v > 0.76) return A[1];
      if (v < 0.28) return WHITE;
      if (v < 0.54) return H[H.length - 2];
      return sampleRamp(M, 0.35 + 0.55 * (1 - v));
    });
    for (let k = 0; k < 8; k++) {
      const ang = phase * TAU + (k / 8) * TAU;
      sparkle(p, cIn(ax + Math.cos(ang) * 40, w), cIn(ay + Math.sin(ang) * 18, h), k % 2 ? 3 : 2, WHITE, A[4], 0.95);
    }
  });
}

const RECIPES = {
  fx_status_chill: {
    kind: 'status_chill', folder: 'shared', dedicated_to: null, seed: 605160,
    cell: [112, 156], anchor: [56, 148], frames: 8, ticks: 4, loop: true, palette: ICE,
    description: 'Looping pixel frost crystals at the ankles plus drifting ice shards and cold vapor around chilled fighters.',
  },
  zoffy_fx_pulse_flight: {
    kind: 'pulse_bolt', seed: 605161, cell: [84, 48], anchor: [26, 24],
    frames: 6, ticks: 2, loop: true, palette: ZAP, length: 36,
    description: 'Compact forward-projecting Tokusatsu energy bolt; anchor near rear-center so nose emerges cleanly ahead of Zoffy palm.',
  },
  zoffy_fx_pulse_start: {
    kind: 'muzzle_flare', seed: 605162, cell: [64, 56], anchor: [24, 28],
    frames: 4, ticks: 1, loop: false, palette: ZAP, radius: 15, rays: 6,
    description: 'Brief palm muzzle ring and ray burst on palm-shot launch.',
  },
  zoffy_fx_pulse_trail: {
    kind: 'trail_motes', seed: 605170, cell: [72, 44], anchor: [40, 22],
    frames: 4, ticks: 2, loop: true, palette: ZAP, radius: 12, shards: 6,
    description: 'Soft dispersing cyan energy motes trailing behind Zoffy palm bolt.',
  },
  zoffy_fx_pulse_hit: {
    kind: 'impact_nova', seed: 605171, cell: [96, 96], anchor: [48, 48],
    frames: 6, ticks: 2, loop: false, palette: ZAP, radius: 30, rings: 2,
    description: 'Crisp electric palm-shot impact star and dispersing spark ring.',
  },
  zoffy_fx_specium_start: {
    kind: 'muzzle_flare', seed: 605163, cell: [72, 72], anchor: [32, 36],
    frames: 4, ticks: 1, loop: false, palette: ZAP, radius: 22, rays: 8, cross: true,
    description: 'Sharp vertical-horizontal Tokusatsu Specium cross-star flare aligned with the upright right palm edge.',
  },
  zoffy_fx_specium_ray: {
    kind: 'specium_beam', seed: 605164, cell: [384, 88], anchor: [14, 44],
    frames: 10, ticks: 1, loop: false, palette: ZAP, length: 340,
    description: 'Tokusatsu Specium Ray: dazzling white core, cobalt-violet rim, cross flare at hand blade, and dense crackling Specium spark shower.',
  },
  zoffy_fx_specium_hit: {
    kind: 'impact_nova', seed: 605172, cell: [136, 136], anchor: [68, 68], color_parameter: false,
    frames: 8, ticks: 2, loop: false, palette: ZAP, radius: 46, rings: 3, cross: true,
    description: 'Crackling Specium Ray cross-flare impact explosion and electric shower.',
  },
  zoffy_fx_zap_charge_start: {
    kind: 'charge_vortex', variant: 'lightning', seed: 605173, cell: [120, 120], anchor: [60, 60],
    frames: 8, ticks: 2, loop: true, palette: ZAP_GOLD, radius: 38,
    description: 'S1 Z-Ray startup high-voltage cobalt-gold Tesla plasma vortex converging between both palms.',
  },
  zoffy_fx_zap_beam: {
    kind: 'zap_lightning_beam', seed: 605165, cell: [400, 112], anchor: [16, 56],
    frames: 26, ticks: 1, loop: false, palette: ZAP_GOLD, length: 360,
    description: 'S1 Z-Ray high-voltage golden-white and cobalt-violet braided jagged lightning beam with Tesla forks and voltage rings.',
  },
  zoffy_fx_zap_hit: {
    kind: 'impact_nova', variant: 'lightning', seed: 605174, cell: [136, 136], anchor: [68, 68],
    frames: 8, ticks: 2, loop: false, palette: ZAP_GOLD, radius: 48, rings: 2, bolts: 6,
    description: 'S1 Z-Ray jagged high-voltage electrical arc detonation.',
  },
  zoffy_fx_frost_charge_start: {
    kind: 'charge_vortex', variant: 'frost', seed: 605175, cell: [136, 136], anchor: [68, 68],
    frames: 8, ticks: 2, loop: true, palette: ICE, radius: 42,
    description: 'S2 Ultra Frost swirling sub-zero diamond ice-crystal gathering vortex.',
  },
  zoffy_fx_frost_flight: {
    kind: 'mist_projectile', seed: 605166, cell: [160, 112], anchor: [76, 56],
    frames: 8, ticks: 3, loop: true, palette: ICE,
    description: 'S2 Ultra Frost massive swirling cryogenic blizzard vortex embedded with faceted diamond ice spears.',
  },
  zoffy_fx_frost_cone: {
    kind: 'dual_frost_cone', seed: 605167, cell: [208, 120], anchor: [14, 60],
    frames: 12, ticks: 2, loop: false, palette: ICE, max_reach: 190,
    description: 'S2 Ultra Frost billowing twin-stream sub-zero mist blast packed with ice shards from cupped palms.',
  },
  zoffy_fx_frost_trail: {
    kind: 'trail_motes', variant: 'frost', seed: 605176, cell: [128, 96], anchor: [64, 48],
    frames: 6, ticks: 3, loop: true, palette: ICE, radius: 28, shards: 7,
    description: 'Drifting freezing mist plumes and glittering crystal shards.',
  },
  zoffy_fx_frost_hit: {
    kind: 'frost_impact', seed: 605168, cell: [136, 136], anchor: [68, 68],
    frames: 8, ticks: 2, loop: false, palette: ICE,
    description: 'S2 Ultra Frost shattering glacier crystal nova and sub-zero vapor cloud.',
  },
  zoffy_fx_air_zap_beam: {
    kind: 'diagonal_beam', seed: 605154, cell: [272, 168], anchor: [16, 24],
    frames: 8, ticks: 1, loop: false, palette: ZAP_GOLD,
    length: 260, direction: [2, 1], half_width: 11,
    description: 'Airborne Z electric beam, authored diagonally down-right; 260 native pixels along its axis.',
  },
  zoffy_fx_m87_charge_start: {
    kind: 'charge_vortex', variant: 'solar', seed: 605177, cell: [152, 152], anchor: [76, 76],
    frames: 12, ticks: 2, loop: true, palette: M87_SOLAR, radius: 50,
    description: 'S3 M87 Beam 870,000-degree imploding solar-sapphire thermal plasma vortex.',
  },
  zoffy_fx_m87_beam: {
    kind: 'm87_super_beam', seed: 605178, cell: [608, 128], anchor: [18, 64],
    frames: 36, ticks: 1, loop: false, palette: M87_SOLAR, length: 560, max_reach: 560,
    description: 'S3 M87 Beam A-Type: colossal blinding white-gold thermal core, blazing azure plasma sheath, rushing concentric heat-shock rings across 560px.',
  },
  zoffy_fx_m87_hit: {
    kind: 'impact_nova', variant: 'solar', seed: 605179, cell: [160, 160], anchor: [80, 80],
    frames: 10, ticks: 2, loop: false, palette: M87_SOLAR, radius: 62, rings: 4, cross: true,
    description: 'S3 M87 Beam devastating white-gold supernova explosion with concentric thermal shockwaves.',
  },
  zoffy_fx_orb_start: {
    kind: 'muzzle_flare', seed: 605180, cell: [80, 80], anchor: [34, 40],
    frames: 4, ticks: 1, loop: false, palette: ZAP, radius: 19, rays: 8,
    description: 'Dual-palm plasma orb muzzle flare.',
  },
  zoffy_fx_orb_flight: {
    kind: 'plasma_orb', seed: 605181, cell: [112, 76], anchor: [32, 38],
    frames: 8, ticks: 2, loop: true, palette: ZAP, radius: 17, comet: true, forwardOff: 22,
    description: 'Twin-palm swirling cyan-white comet plasma orb projected ahead of palm anchor.',
  },
  zoffy_fx_orb_trail: {
    kind: 'trail_motes', seed: 605182, cell: [88, 56], anchor: [48, 28],
    frames: 6, ticks: 2, loop: true, palette: ZAP, radius: 16, shards: 7,
    description: 'Swirling plasma orb wake sparks.',
  },
  zoffy_fx_orb_hit: {
    kind: 'impact_nova', seed: 605183, cell: [112, 112], anchor: [56, 56],
    frames: 8, ticks: 2, loop: false, palette: ZAP, radius: 40, rings: 2,
    description: 'Twin-palm plasma orb radial detonation.',
  },
  zoffy_fx_rise_start: {
    kind: 'muzzle_flare', seed: 605184, cell: [88, 88], anchor: [44, 44],
    frames: 4, ticks: 1, loop: false, palette: ZAP_GOLD, radius: 22, rays: 8, cross: true,
    description: 'Anti-air rising lance upward-diagonal muzzle burst.',
  },
  zoffy_fx_rise_ray_flight: {
    kind: 'rise_lance', seed: 605185, cell: [128, 112], anchor: [24, 82],
    frames: 8, ticks: 2, loop: true, palette: ZAP_GOLD, length: 82,
    description: 'Upward-right piercing skyward plasma arrow anchored at rear tail so full lance fires outward along v=(12, 8).',
  },
  zoffy_fx_rise_trail: {
    kind: 'trail_motes', seed: 605186, cell: [96, 96], anchor: [48, 48],
    frames: 6, ticks: 2, loop: true, palette: ZAP_GOLD, radius: 20, shards: 7,
    description: 'Golden-blue sparks trailing behind rising anti-air lance.',
  },
  zoffy_fx_rise_hit: {
    kind: 'impact_nova', variant: 'lightning', seed: 605187, cell: [128, 128], anchor: [64, 64],
    frames: 8, ticks: 2, loop: false, palette: ZAP_GOLD, radius: 46, rings: 2, bolts: 5,
    description: 'Anti-air rising lance electric impact burst.',
  },
  zoffy_fx_absorb_vortex: {
    kind: 'charge_vortex', variant: 'absorb', seed: 605188, cell: [128, 128], anchor: [64, 64],
    frames: 8, ticks: 2, loop: true, color_parameter: false, palette: RECHARGE_GOLD, radius: 46,
    description: 'Ultra-Converter energy-absorption golden prism & inward drawing cyclone ahead of Zoffy palms.',
  },
  zoffy_fx_recharge_counter_flight: {
    kind: 'plasma_orb', variant: 'lance', seed: 605189, cell: [128, 80], anchor: [36, 40],
    frames: 8, ticks: 2, loop: true, palette: RECHARGE_GOLD, radius: 20, comet: true,
    description: 'Refined golden energy return lance anchored near rear tail so full spear fires ahead.',
  },
  zoffy_fx_recharge_counter_trail: {
    kind: 'trail_motes', seed: 605190, cell: [96, 64], color_parameter: false, anchor: [52, 32],
    frames: 6, ticks: 2, loop: true, palette: RECHARGE_GOLD, radius: 18, shards: 7,
    description: 'Luminous golden counter-beam spark trail.',
  },
  zoffy_fx_recharge_counter_hit: {
    kind: 'impact_nova', variant: 'solar', seed: 605191, cell: [128, 128], anchor: [64, 64],
    frames: 8, ticks: 2, loop: false, palette: RECHARGE_GOLD, radius: 48, rings: 3, cross: true,
    description: 'Radiant golden Ultra-Converter counter detonation.',
  },
  zoffy_fx_barrier_start: {
    kind: 'muzzle_flare', seed: 605192, cell: [72, 112], anchor: [24, 56],
    frames: 6, ticks: 1, loop: false, palette: ZAP, radius: 28, rays: 6,
    description: 'Projection spark flash as twin palms deploy the energy barrier.',
  },
  zoffy_fx_barrier: {
    kind: 'barrier', seed: 605155, cell: [84, 128], anchor: [6, 64],
    frames: 8, ticks: 2, loop: true, palette: ZAP,
    visible_bounds: [0, -56, 74, 112],
    description: 'Luminous honeycomb hexagonal energy wall with internal energy lattice matching exact interception bounds.',
  },
  zoffy_fx_heavy_orb_start: {
    kind: 'charge_vortex', variant: 'solar', seed: 605193, cell: [96, 96], anchor: [48, 48],
    frames: 6, ticks: 2, loop: false, palette: RECHARGE_GOLD, radius: 34,
    description: 'Heavy twin-palm charged energy buildup between braced hands.',
  },
  zoffy_fx_heavy_orb_flight: {
    kind: 'plasma_orb', variant: 'heavy', seed: 605194, cell: [128, 96], anchor: [34, 48],
    frames: 8, ticks: 2, loop: true, palette: RECHARGE_GOLD, radius: 22, comet: true, forwardOff: 24,
    description: 'Heavy multi-ring golden-white explosive plasma sphere projected ahead of palm spawn.',
  },
  zoffy_fx_heavy_orb_trail: {
    kind: 'trail_motes', seed: 605195, cell: [96, 72], anchor: [52, 36],
    frames: 6, ticks: 2, loop: true, palette: RECHARGE_GOLD, radius: 20, shards: 8,
    description: 'Golden-white plasma sparks trailing behind heavy charged orb.',
  },
  zoffy_fx_heavy_orb_hit: {
    kind: 'impact_nova', variant: 'solar', seed: 605196, cell: [144, 144], anchor: [72, 72],
    frames: 8, ticks: 2, loop: false, palette: RECHARGE_GOLD, radius: 54, rings: 3, cross: true,
    description: 'Heavy explosive shockwave detonation for I+↖ charged blast.',
  },
  zoffy_fx_burst_wave: {
    kind: 'burst_wave', seed: 605197, cell: [192, 192], anchor: [96, 104],
    frames: 8, ticks: 2, loop: false, palette: RECHARGE_GOLD, radius: 74,
    description: 'Symmetrical golden-white radial escape shockwave burst on U+Q burst release (not a Q charge aura).',
  },
  zoffy_fx_air_pulse_flight: {
    kind: 'laser_bolt', output_path: 'assets/fx/phase3/zoffy/air_pulse_flight.png', seed: 605201, cell: [84, 72], anchor: [24, 22], frames: 6, ticks: 2, loop: true, palette: ZAP, dedicated_to: 'zoffy', color_parameter: true, variant: 'diag_down', angle: Math.atan2(7, 9), fwd: 36, back: 12, halfW: 7.0,
  },
  zoffy_fx_air_pulse_trail: {
    kind: 'trail_motes', output_path: 'assets/fx/phase3/zoffy/air_pulse_trail.png', seed: 605202, cell: [64, 56], anchor: [32, 28], frames: 4, ticks: 2, loop: true, palette: ZAP, dedicated_to: 'zoffy', color_parameter: true, radius: 14, shards: 6,
  },
  zoffy_fx_air_zap_start: {
    kind: 'muzzle_flare', output_path: 'assets/fx/phase3/zoffy/air_zap_start.png', seed: 605203, cell: [88, 88], anchor: [44, 44], frames: 4, ticks: 1, loop: false, palette: ZAP_GOLD, dedicated_to: 'zoffy', color_parameter: true, radius: 24, rays: 8, cross: true,
  },
  zoffy_fx_absorb_guard: {
    kind: 'impact_nova', output_path: 'assets/fx/phase3/zoffy/absorb_guard.png', seed: 605204, cell: [104, 104], anchor: [52, 52], frames: 6, ticks: 1, loop: false, palette: RECHARGE_GOLD, dedicated_to: 'zoffy', color_parameter: true, variant: 'absorb_flash', radius: 36,
  },
  zoffy_fx_recharge_counter_start: {
    kind: 'muzzle_flare', output_path: 'assets/fx/phase3/zoffy/recharge_counter_start.png', seed: 605205, cell: [80, 80], anchor: [32, 40], frames: 4, ticks: 1, loop: false, palette: RECHARGE_GOLD, dedicated_to: 'zoffy', color_parameter: false, radius: 22, rays: 8, cross: true,
  },
  zoffy_fx_crush_charge: {
    kind: 'charge_vortex', output_path: 'assets/fx/phase3/zoffy/crush_charge.png', seed: 605206, cell: [48, 48], anchor: [24, 24], frames: 4, ticks: 2, loop: false, palette: M87_SOLAR, dedicated_to: 'zoffy', color_parameter: true, variant: 'solar', radius: 15,
  },
  zoffy_fx_crush_wave: {
    kind: 'crush_wave', output_path: 'assets/fx/phase3/zoffy/crush_wave.png', seed: 605207, cell: [128, 104], anchor: [12, 52], frames: 6, ticks: [2, 2, 2, 2, 2, 2], loop: false, palette: ZAP, dedicated_to: 'zoffy', color_parameter: false,
  },
  zoffy_hit_light: {
    kind: 'bullet_impact_nova', output_path: 'assets/effects/zoffy/zoffy_hit_light/atlas.png', seed: 605208, cell: [72, 72], anchor: [36, 36], frames: 5, ticks: [1, 2, 2, 1, 1], loop: false, palette: ZAP, dedicated_to: 'zoffy', color_parameter: false, ordinary_melee_only: true, radius: 25, rings: 1,
  },
  zoffy_hit_medium: {
    kind: 'bullet_impact_nova', output_path: 'assets/effects/zoffy/zoffy_hit_medium/atlas.png', seed: 605209, cell: [96, 96], anchor: [48, 48], frames: 6, ticks: [1, 2, 2, 2, 1, 1], loop: false, palette: ZAP_GOLD, dedicated_to: 'zoffy', color_parameter: false, ordinary_melee_only: true, radius: 36, rings: 2, bolts: 4,
  },
  zoffy_hit_heavy: {
    kind: 'bullet_impact_nova', output_path: 'assets/effects/zoffy/zoffy_hit_heavy/atlas.png', seed: 605210, cell: [128, 128], anchor: [64, 64], frames: 8, ticks: [1, 2, 2, 2, 2, 1, 1, 1], loop: false, palette: M87_SOLAR, dedicated_to: 'zoffy', color_parameter: false, ordinary_melee_only: true, variant: 'solar', radius: 48, cross: true, rings: 3,
  },
  zoffy_hit_guard: {
    kind: 'guard_hex', output_path: 'assets/effects/zoffy/zoffy_hit_guard/atlas.png', seed: 605211, cell: [80, 80], anchor: [40, 40], frames: 5, ticks: [1, 2, 2, 1, 1], loop: false, palette: GUARD_CYAN, dedicated_to: 'zoffy', color_parameter: false, ordinary_melee_only: true, radius: 30, sides: 6,
  },
  zoffy_fx_q_charge_start: {
    kind: 'q_outline', output_path: 'assets/effects/zoffy/q_charge_192_start/atlas.png', seed: 605212, cell: [208, 208], anchor: [104, 198], frames: 9, ticks: 1, loop: false, palette: ZAP, dedicated_to: 'zoffy', color_parameter: true, full_frame: true, fighter: 'zoffy', stage: 'start',
  },
  zoffy_fx_q_charge: {
    kind: 'q_outline', output_path: 'assets/effects/zoffy/q_charge_192/atlas.png', seed: 605213, cell: [208, 208], anchor: [104, 198], frames: 12, ticks: 2, loop: true, palette: ZAP, dedicated_to: 'zoffy', color_parameter: true, full_frame: true, fighter: 'zoffy', stage: 'loop',
  },
  zoffy_fx_q_charge_stop: {
    kind: 'q_outline', output_path: 'assets/effects/zoffy/q_charge_192_stop/atlas.png', seed: 605214, cell: [208, 208], anchor: [104, 198], frames: 9, ticks: 1, loop: false, palette: ZAP, dedicated_to: 'zoffy', color_parameter: true, full_frame: true, fighter: 'zoffy', stage: 'stop',
  },
  ultraman_fx_slash_flight: {
    kind: 'sawtooth_disc', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_slash_flight.png', seed: 605301, cell: [72, 72], anchor: [36, 36], frames: 4, ticks: 3, loop: true, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false, emission_anchor: true,
  },
  ultraman_fx_slash_charge: {
    kind: 'sawtooth_charge', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_slash_charge.png', seed: 605302, cell: [64, 64], anchor: [32, 32], frames: 4, ticks: 2, loop: true, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false,
  },
  ultraman_fx_slash_trail: {
    kind: 'slash_trail', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_slash_trail.png', seed: 605303, cell: [64, 56], anchor: [32, 28], frames: 4, ticks: 2, loop: true, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false,
  },
  ultraman_fx_twin_slash: {
    kind: 'twin_sawtooth_disc', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_twin_slash.png', seed: 605304, cell: [112, 80], anchor: [56, 40], frames: 4, ticks: 2, loop: true, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: true,
  },
  ultraman_fx_spacium_beam: {
    kind: 'specium_beam', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_spacium_beam.png', seed: 605305, cell: [720, 128], anchor: [20, 64], frames: 48, ticks: 1, loop: false, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: true, full_frame: true, emission_anchor: true, length: 680,
  },
  ultraman_fx_water_stream: {
    kind: 'water_stream', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_water_stream.png', seed: 605306, cell: [432, 128], anchor: [18, 64], frames: 32, ticks: 1, loop: false, palette: WATER, dedicated_to: 'ultraman', color_parameter: true, full_frame: true, emission_anchor: true, length: 400,
  },
  ultraman_fx_pulse_start: {
    kind: 'muzzle_flare', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_pulse_start.png', seed: 605307, cell: [64, 56], anchor: [20, 28], frames: 4, ticks: 1, loop: false, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false, radius: 15, rays: 6,
  },
  ultraman_fx_pulse_flight: {
    kind: 'laser_bolt', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_pulse_flight.png', seed: 605308, cell: [80, 48], anchor: [24, 24], frames: 6, ticks: 2, loop: true, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false, emission_anchor: true, fwd: 34, back: 14, halfW: 6.5,
  },
  ultraman_fx_air_pulse_flight: {
    kind: 'laser_bolt', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_air_pulse_flight.png', seed: 605329, cell: [76, 84], anchor: [22, 22], frames: 6, ticks: 2, loop: true, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false, emission_anchor: true, variant: 'diag_down', angle: Math.atan2(10, 6), fwd: 34, back: 12, halfW: 6.8,
  },
  ultraman_fx_pulse_trail: {
    kind: 'trail_motes', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_pulse_trail.png', seed: 605309, cell: [64, 44], anchor: [36, 22], frames: 4, ticks: 2, loop: true, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false, radius: 12, shards: 6,
  },
  ultraman_fx_arrow_start: {
    kind: 'muzzle_flare', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_arrow_start.png', seed: 605310, cell: [64, 56], anchor: [20, 28], frames: 4, ticks: 1, loop: false, palette: TELE, dedicated_to: 'ultraman', color_parameter: false, radius: 16, rays: 6, cross: true,
  },
  ultraman_fx_arrow_flight: {
    kind: 'laser_bolt', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_arrow_flight.png', seed: 605311, cell: [96, 52], anchor: [26, 26], frames: 6, ticks: 2, loop: true, palette: TELE, dedicated_to: 'ultraman', color_parameter: false, emission_anchor: true, arrowFins: true, fwd: 52, back: 16, halfW: 6.8,
  },
  ultraman_fx_arrow_trail: {
    kind: 'trail_motes', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_arrow_trail.png', seed: 605312, cell: [72, 40], anchor: [42, 20], frames: 4, ticks: 2, loop: true, palette: TELE, dedicated_to: 'ultraman', color_parameter: false, radius: 14, shards: 6,
  },
  ultraman_fx_rise_spiral: {
    kind: 'rise_spiral', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_rise_spiral.png', seed: 605313, cell: [112, 80], anchor: [16, 40], frames: 6, ticks: 3, loop: true, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false, emission_anchor: true,
  },
  ultraman_fx_catch_ring_flight: {
    kind: 'catch_ring_flight', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_catch_ring_flight.png', seed: 605314, cell: [128, 128], anchor: [44, 64], frames: 4, ticks: 3, loop: true, palette: RING_GOLD, dedicated_to: 'ultraman', color_parameter: false, emission_anchor: true,
  },
  ultraman_catch_ring_form_back: {
    kind: 'catch_ring_half', output_path: 'assets/effects/ultraman/catch_ring_form_back/atlas.png', seed: 605315, cell: [128, 128], anchor: [64, 125], frames: 4, ticks: 3, loop: false, palette: RING_GOLD, dedicated_to: 'ultraman', color_parameter: true, variant: 'back',
  },
  ultraman_catch_ring_form_front: {
    kind: 'catch_ring_half', output_path: 'assets/effects/ultraman/catch_ring_form_front/atlas.png', seed: 605316, cell: [128, 128], anchor: [64, 125], frames: 4, ticks: 3, loop: false, palette: RING_GOLD, dedicated_to: 'ultraman', color_parameter: true, variant: 'front',
  },
  ultraman_fx_air_catch: {
    kind: 'air_catch', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_air_catch.png', seed: 605317, cell: [432, 128], anchor: [18, 64], frames: 12, ticks: 1, loop: false, palette: TELE, dedicated_to: 'ultraman', color_parameter: true, full_frame: true, emission_anchor: true,
  },
  ultraman_fx_barrier: {
    kind: 'barrier', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_barrier.png', seed: 605318, cell: [112, 160], anchor: [16, 80], frames: 4, ticks: 3, loop: true, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false, visible_bounds: [-6, -60, 88, 120], forward_hex: true,
  },
  ultraman_fx_burst_wave: {
    kind: 'burst_wave', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_burst_wave.png', seed: 605319, cell: [192, 192], anchor: [96, 104], frames: 8, ticks: 2, loop: false, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false, radius: 74,
  },
  ultraman_fx_crush_charge: {
    kind: 'charge_vortex', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_crush_charge.png', seed: 605320, cell: [48, 48], anchor: [24, 24], frames: 4, ticks: 2, loop: false, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: true, variant: 'solar', radius: 15,
  },
  ultraman_fx_crush_wave: {
    kind: 'crush_wave', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_crush_wave.png', seed: 605321, cell: [128, 104], anchor: [12, 52], frames: 6, ticks: [2, 2, 2, 2, 2, 2], loop: false, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false,
  },
  ultraman_hit_light: {
    kind: 'bullet_impact_nova', output_path: 'assets/fx/phase3/ultraman/ultraman_hit_light.png', seed: 605322, cell: [72, 72], anchor: [36, 36], frames: 5, ticks: [1, 2, 2, 1, 1], loop: false, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false, ordinary_melee_only: true, radius: 25, rings: 1,
  },
  ultraman_hit_medium: {
    kind: 'bullet_impact_nova', output_path: 'assets/fx/phase3/ultraman/ultraman_hit_medium.png', seed: 605323, cell: [96, 96], anchor: [48, 48], frames: 6, ticks: [1, 2, 2, 2, 1, 1], loop: false, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false, ordinary_melee_only: true, radius: 36, rings: 2, bolts: 4,
  },
  ultraman_hit_heavy: {
    kind: 'bullet_impact_nova', output_path: 'assets/fx/phase3/ultraman/ultraman_hit_heavy.png', seed: 605324, cell: [128, 128], anchor: [64, 64], frames: 8, ticks: [1, 2, 2, 2, 2, 1, 1, 1], loop: false, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: false, ordinary_melee_only: true, variant: 'solar', radius: 48, cross: true, rings: 3,
  },
  ultraman_hit_guard: {
    kind: 'guard_hex', output_path: 'assets/fx/phase3/ultraman/ultraman_hit_guard.png', seed: 605325, cell: [80, 80], anchor: [40, 40], frames: 5, ticks: [1, 2, 2, 1, 1], loop: false, palette: GUARD_CYAN, dedicated_to: 'ultraman', color_parameter: false, ordinary_melee_only: true, radius: 30, sides: 8,
  },
  ultraman_fx_q_charge_start: {
    kind: 'q_outline', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_q_charge_start.png', seed: 605326, cell: [208, 208], anchor: [104, 198], frames: 9, ticks: 1, loop: false, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: true, full_frame: true, fighter: 'ultraman', stage: 'start',
  },
  ultraman_fx_q_charge: {
    kind: 'q_outline', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_q_charge.png', seed: 605327, cell: [208, 208], anchor: [104, 198], frames: 12, ticks: 2, loop: true, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: true, full_frame: true, fighter: 'ultraman', stage: 'loop',
  },
  ultraman_fx_q_charge_stop: {
    kind: 'q_outline', output_path: 'assets/fx/phase3/ultraman/ultraman_fx_q_charge_stop.png', seed: 605328, cell: [208, 208], anchor: [104, 198], frames: 9, ticks: 1, loop: false, palette: SPECIUM, dedicated_to: 'ultraman', color_parameter: true, full_frame: true, fighter: 'ultraman', stage: 'stop',
  },
  zetton_fx_super1_orb: {
    kind: 'plasma_orb', output_path: 'assets/fx/phase3/zetton/zetton_fx_super1_orb.png', seed: 605401, cell: [128, 128], anchor: [32, 64], frames: 8, ticks: 2, loop: true, palette: FIRE, dedicated_to: 'zetton', color_parameter: true, emission_anchor: true, variant: 'heavy', radius: 26, comet: true, forwardOff: 26,
  },
  zetton_fx_wave_beam: {
    kind: 'wave_beam', output_path: 'assets/fx/phase3/zetton/zetton_fx_wave_beam.png', seed: 605402, cell: [560, 128], anchor: [22, 64], frames: 28, ticks: 1, loop: false, palette: FIRE, dedicated_to: 'zetton', color_parameter: true, full_frame: true, emission_anchor: true, length: 520,
  },
  zetton_fx_barrier_wave: {
    kind: 'barrier', output_path: 'assets/fx/phase3/zetton/zetton_fx_barrier_wave.png', seed: 605403, cell: [112, 160], anchor: [24, 80], frames: 8, ticks: 2, loop: false, palette: FIRE, dedicated_to: 'zetton', color_parameter: true, visible_bounds: [-8, -60, 88, 120],
  },
  zetton_fx_absorb_barrier: {
    kind: 'charge_vortex', output_path: 'assets/fx/phase3/zetton/zetton_fx_absorb_barrier.png', seed: 605404, cell: [160, 160], anchor: [80, 80], frames: 4, ticks: 3, loop: true, palette: FIRE, dedicated_to: 'zetton', color_parameter: false, variant: 'absorb', radius: 56,
  },
  zetton_shield_push: {
    kind: 'shield_push', output_path: 'assets/effects/zetton/shield_push/atlas.png', seed: 605405, cell: [96, 96], anchor: [48, 48], frames: 4, ticks: 3, loop: false, palette: FIRE, dedicated_to: 'zetton', color_parameter: true,
  },
  zetton_fx_multi_bolt: {
    kind: 'laser_bolt', output_path: 'assets/fx/phase3/zetton/zetton_fx_multi_bolt.png', seed: 605406, cell: [160, 96], anchor: [32, 48], frames: 8, ticks: 2, loop: true, palette: FIRE, dedicated_to: 'zetton', color_parameter: true, emission_anchor: true, variant: 'multi3',
  },
  zetton_fx_burst_wave: {
    kind: 'burst_wave', output_path: 'assets/fx/phase3/zetton/zetton_fx_burst_wave.png', seed: 605407, cell: [192, 192], anchor: [96, 104], frames: 8, ticks: 2, loop: false, palette: FIRE, dedicated_to: 'zetton', color_parameter: true, radius: 74,
  },
  zetton_fx_crush_charge: {
    kind: 'charge_vortex', output_path: 'assets/fx/phase3/zetton/zetton_fx_crush_charge.png', seed: 605408, cell: [56, 56], anchor: [28, 28], frames: 4, ticks: 2, loop: false, palette: FIRE, dedicated_to: 'zetton', color_parameter: true, variant: 'solar', radius: 18,
  },
  zetton_fx_crush_wave: {
    kind: 'crush_wave', output_path: 'assets/fx/phase3/zetton/zetton_fx_crush_wave.png', seed: 605409, cell: [144, 120], anchor: [18, 60], frames: 6, ticks: [2, 2, 2, 2, 2, 2], loop: false, palette: FIRE, dedicated_to: 'zetton', color_parameter: false,
  },
  zetton_hit_light: {
    kind: 'bullet_impact_nova', output_path: 'assets/fx/phase3/zetton/zetton_hit_light.png', seed: 605410, cell: [72, 72], anchor: [36, 36], frames: 5, ticks: [1, 2, 2, 1, 1], loop: false, palette: FIRE, dedicated_to: 'zetton', color_parameter: false, ordinary_melee_only: true, radius: 25, rings: 1,
  },
  zetton_hit_medium: {
    kind: 'bullet_impact_nova', output_path: 'assets/fx/phase3/zetton/zetton_hit_medium.png', seed: 605411, cell: [96, 96], anchor: [48, 48], frames: 6, ticks: [1, 2, 2, 2, 1, 1], loop: false, palette: FIRE, dedicated_to: 'zetton', color_parameter: false, ordinary_melee_only: true, radius: 36, rings: 2, bolts: 4,
  },
  zetton_hit_heavy: {
    kind: 'bullet_impact_nova', output_path: 'assets/fx/phase3/zetton/zetton_hit_heavy.png', seed: 605412, cell: [128, 128], anchor: [64, 64], frames: 8, ticks: [1, 2, 2, 2, 2, 1, 1, 1], loop: false, palette: FIRE, dedicated_to: 'zetton', color_parameter: false, ordinary_melee_only: true, variant: 'solar', radius: 48, cross: true, rings: 3,
  },
  zetton_hit_guard: {
    kind: 'guard_hex', output_path: 'assets/fx/phase3/zetton/zetton_hit_guard.png', seed: 605413, cell: [80, 80], anchor: [40, 40], frames: 5, ticks: [1, 2, 2, 1, 1], loop: false, palette: RING_GOLD, dedicated_to: 'zetton', color_parameter: false, ordinary_melee_only: true, radius: 30, sides: 6,
  },
  zetton_fx_q_charge_start: {
    kind: 'q_outline', output_path: 'assets/fx/phase3/zetton/zetton_fx_q_charge_start.png', seed: 605414, cell: [256, 256], anchor: [128, 248], frames: 9, ticks: 1, loop: false, palette: FIRE, dedicated_to: 'zetton', color_parameter: true, full_frame: true, fighter: 'zetton', stage: 'start',
  },
  zetton_fx_q_charge: {
    kind: 'q_outline', output_path: 'assets/fx/phase3/zetton/zetton_fx_q_charge.png', seed: 605415, cell: [256, 256], anchor: [128, 248], frames: 12, ticks: 2, loop: true, palette: FIRE, dedicated_to: 'zetton', color_parameter: true, full_frame: true, fighter: 'zetton', stage: 'loop',
  },
  zetton_fx_q_charge_stop: {
    kind: 'q_outline', output_path: 'assets/fx/phase3/zetton/zetton_fx_q_charge_stop.png', seed: 605416, cell: [256, 256], anchor: [128, 248], frames: 9, ticks: 1, loop: false, palette: FIRE, dedicated_to: 'zetton', color_parameter: true, full_frame: true, fighter: 'zetton', stage: 'stop',
  },
  impact_light: {
    kind: 'bullet_impact_nova', output_path: 'assets/effects/shared/impact_light/sprite-sheet-alpha.png', seed: 605501, cell: [128, 128], anchor: [64, 64], frames: 3, ticks: 2, loop: false, palette: IMPACT_WARM, dedicated_to: null, color_parameter: true, radius: 42, rings: 2,
  },
  impact_heavy: {
    kind: 'bullet_impact_nova', output_path: 'assets/effects/shared/impact_heavy/sprite-sheet-alpha.png', seed: 605502, cell: [128, 128], anchor: [64, 64], frames: 3, ticks: 2, loop: false, palette: IMPACT_WARM, dedicated_to: null, color_parameter: true, variant: 'solar', radius: 52, cross: true, rings: 3,
  },
  impact_guard: {
    kind: 'guard_hex', output_path: 'assets/effects/shared/impact_light/variants/guard.png', seed: 605503, cell: [128, 128], anchor: [64, 64], frames: 3, ticks: 2, loop: false, palette: GUARD_CYAN, dedicated_to: null, color_parameter: true, radius: 44, sides: 6,
  },
  impact_feedback_light: {
    kind: 'bullet_impact_nova', output_path: 'assets/effects/shared/impact_feedback_light/atlas.png', seed: 605504, cell: [64, 64], anchor: [32, 32], frames: 4, ticks: [1, 2, 1, 1], loop: false, palette: IMPACT_WARM, dedicated_to: null, color_parameter: false, ordinary_melee_only: true, radius: 24, rings: 1,
  },
  impact_feedback_heavy: {
    kind: 'bullet_impact_nova', output_path: 'assets/effects/shared/impact_feedback_heavy/atlas.png', seed: 605505, cell: [64, 64], anchor: [32, 32], frames: 4, ticks: [1, 2, 2, 1], loop: false, palette: IMPACT_WARM, dedicated_to: null, color_parameter: false, ordinary_melee_only: true, variant: 'solar', radius: 25, cross: true, rings: 2,
  },
  impact_feedback_crush: {
    kind: 'bullet_impact_nova', output_path: 'assets/effects/shared/impact_feedback_crush/atlas.png', seed: 605506, cell: [64, 64], anchor: [32, 32], frames: 4, ticks: [1, 2, 2, 2], loop: false, palette: FIRE, dedicated_to: null, color_parameter: false, ordinary_melee_only: true, variant: 'supernova', radius: 26, cross: true, rings: 2,
  },
  beam_start: {
    kind: 'muzzle_flare', output_path: 'assets/effects/shared/beam_start/sprite-sheet-alpha.png', seed: 605507, cell: [128, 128], anchor: [46, 64], frames: 4, ticks: 4, loop: false, palette: SPECIUM, dedicated_to: null, color_parameter: true, radius: 34, rays: 8, cross: true,
  },
  beam_hit: {
    kind: 'bullet_impact_nova', output_path: 'assets/effects/shared/beam_hit/sprite-sheet-alpha.png', seed: 605508, cell: [64, 64], anchor: [36, 32], frames: 4, ticks: 4, loop: false, palette: IMPACT_WARM, dedicated_to: null, color_parameter: true, radius: 24, rings: 2,
  },
  crush_charge_pulse: {
    kind: 'charge_vortex', output_path: 'assets/effects/shared/crush_charge_pulse/atlas.png', seed: 605509, cell: [64, 64], anchor: [32, 32], frames: 4, ticks: [1, 2, 2, 2], loop: false, palette: IMPACT_WARM, dedicated_to: null, color_parameter: true, variant: 'solar', radius: 24,
  },
  special_arrow: {
    kind: 'laser_bolt', output_path: 'assets/effects/shared/arrow/atlas.png', seed: 605510, cell: [80, 52], anchor: [24, 26], frames: 4, ticks: 3, loop: true, palette: ZAP, dedicated_to: null, color_parameter: true, arrowFins: true, fwd: 42, back: 14, halfW: 6.4,
  },
  special_spiral: {
    kind: 'charge_vortex', output_path: 'assets/effects/shared/spiral/atlas.png', seed: 605511, cell: [96, 96], anchor: [48, 48], frames: 4, ticks: 3, loop: true, palette: ZAP, dedicated_to: null, color_parameter: true, variant: 'absorb', radius: 36,
  },
  special_rings: {
    kind: 'rings_orbit', output_path: 'assets/effects/shared/rings/atlas.png', seed: 605512, cell: [128, 128], anchor: [64, 64], frames: 4, ticks: 3, loop: true, palette: RING_GOLD, dedicated_to: null, color_parameter: true,
  },
  special_barrier: {
    kind: 'barrier', output_path: 'assets/effects/shared/barrier/atlas.png', seed: 605513, cell: [112, 160], anchor: [16, 80], frames: 4, ticks: 3, loop: true, palette: ZAP, dedicated_to: null, color_parameter: true, visible_bounds: [-6, -60, 88, 120], forward_hex: true,
  },
  special_teleport: {
    kind: 'teleport', output_path: 'assets/effects/shared/teleport/atlas.png', seed: 605514, cell: [192, 192], anchor: [96, 96], frames: 4, ticks: 3, loop: false, palette: TELE, dedicated_to: null, color_parameter: true,
  },
};

function quantize(frame, palette) {
  const colors = getPal(palette).quant.map(hexColor);
  for (let y = 0; y < frame.height; y++) {
    for (let x = 0; x < frame.width; x++) {
      const i = (y * frame.width + x) * 4;
      const threshold = (BAYER[(y % 8) * 8 + (x % 8)] + 0.5) * 255 / 64;
      if (frame.data[i + 3] < 24 || frame.data[i + 3] < threshold) {
        frame.data.fill(0, i, i + 4);
        continue;
      }
      let chosen = colors[0], distance = Infinity;
      for (const c of colors) {
        const dr = c[0] - frame.data[i];
        const dg = c[1] - frame.data[i + 1];
        const db = c[2] - frame.data[i + 2];
        const d = dr * dr + dg * dg + db * db;
        if (d < distance) { distance = d; chosen = c; }
      }
      frame.data.set([...chosen, 255], i);
    }
  }
  return frame;
}

function bounds(frame, anchor, preserveLeftEdge = false) {
  let x0 = frame.width, y0 = frame.height, x1 = -1, y1 = -1, count = 0;
  for (let y = 0; y < frame.height; y++) {
    for (let x = 0; x < frame.width; x++) {
      if (!frame.data[(y * frame.width + x) * 4 + 3]) continue;
      x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); count++;
    }
  }
  if (!count) throw new Error('PixelFX composition produced an empty frame.');
  if ((!preserveLeftEdge && x0 === 0) || y0 === 0 || x1 === frame.width - 1 || y1 === frame.height - 1) {
    throw new Error(`PixelFX composition touches the cell edge (${frame.width}x${frame.height}: box [${x0},${y0},${x1},${y1}]); adjust margin.`);
  }
  return { box: [x0 - anchor[0], y0 - anchor[1], x1 - x0 + 1, y1 - y0 + 1], count };
}

function atlasFor(frames) {
  const columns = Math.min(4, frames.length), rows = Math.ceil(frames.length / columns);
  const [width, height] = [frames[0].width, frames[0].height];
  const atlas = blank(columns * width, rows * height), rects = [];
  for (let index = 0; index < frames.length; index++) {
    const x = (index % columns) * width, y = Math.floor(index / columns) * height;
    rects.push([x, y, width, height]);
    for (let row = 0; row < height; row++) {
      const start = row * width * 4;
      atlas.data.set(frames[index].data.subarray(start, start + width * 4), ((y + row) * atlas.width + x) * 4);
    }
  }
  return { atlas, rects };
}

const SOURCE_MAP = {
  diagonal_beam: ['arcane/arcane-beam'],
  barrier: ['arcane/arcane-beam'],
  specium_beam: ['arcane/arcane-beam', 'impacts/bullet-impact'],
  water_stream: ['arcane/arcane-beam', 'impacts/bullet-impact'],
  wave_beam: ['arcane/arcane-beam', 'impacts/bullet-impact'],
  zap_lightning_beam: ['arcane/arcane-beam'],
  m87_super_beam: ['arcane/arcane-beam', 'impacts/bullet-impact'],
  air_catch: ['arcane/arcane-beam'],
  laser_bolt: ['projectiles/laser-bolt'],
  plasma_orb: ['projectiles/laser-bolt'],
  rise_lance: ['projectiles/laser-bolt'],
  rise_spiral: ['projectiles/laser-bolt'],
  pulse_bolt: ['projectiles/laser-bolt'],
  sawtooth_disc: ['projectiles/laser-bolt'],
  sawtooth_charge: ['projectiles/laser-bolt'],
  twin_sawtooth_disc: ['projectiles/laser-bolt'],
  slash_trail: ['projectiles/laser-bolt'],
  catch_ring_flight: ['projectiles/laser-bolt'],
  catch_ring_half: ['projectiles/laser-bolt'],
  q_outline: ['impacts/bullet-impact'],
  guard_hex: ['impacts/bullet-impact'],
  shield_push: ['impacts/bullet-impact'],
  crush_wave: ['impacts/bullet-impact'],
  teleport: ['impacts/bullet-impact'],
  rings_orbit: ['impacts/bullet-impact'],
  impact_nova: ['impacts/bullet-impact'],
  bullet_impact_nova: ['impacts/bullet-impact'],
};

function sourcesFor(recipe) {
  const ids = SOURCE_MAP[recipe.kind] ?? ['impacts/bullet-impact'];
  return ids.map(id => ({
    id,
    path: `res://third_party/pixelfx/src/fx/${id}.js`,
    sha256: hash(readFileSync(join(ROOT, 'third_party/pixelfx/src/fx', `${id}.js`))),
  }));
}

async function renderRecipeFrame(recipe, index) {
  switch (recipe.kind) {
    case 'diagonal_beam': return beamFrame(recipe, index);
    case 'barrier': return barrierFrame(recipe, index);
    case 'status_chill': return statusChillFrame(recipe, index);
    case 'pulse_bolt': return pulseBoltFrame(recipe, index);
    case 'muzzle_flare': return muzzleFlareFrame(recipe, index);
    case 'specium_beam': return speciumBeamFrame(recipe, index);
    case 'water_stream': return waterStreamFrame(recipe, index);
    case 'wave_beam': return waveBeamFrame(recipe, index);
    case 'zap_lightning_beam': return zapLightningBeamFrame(recipe, index);
    case 'm87_super_beam': return m87SuperBeamFrame(recipe, index);
    case 'charge_vortex': return chargeVortexFrame(recipe, index);
    case 'impact_nova': return impactNovaFrame(recipe, index);
    case 'bullet_impact_nova': return bulletImpactNovaFrame(recipe, index);
    case 'trail_motes': return trailMotesFrame(recipe, index);
    case 'plasma_orb': return plasmaOrbFrame(recipe, index);
    case 'rise_lance': return riseLanceFrame(recipe, index);
    case 'rise_spiral': return riseSpiralFrame(recipe, index);
    case 'burst_wave': return burstWaveFrame(recipe, index);
    case 'guard_hex': return guardHexFrame(recipe, index);
    case 'shield_push': return shieldPushFrame(recipe, index);
    case 'crush_wave': return crushWaveFrame(recipe, index);
    case 'teleport': return teleportFrame(recipe, index);
    case 'rings_orbit': return ringsOrbitFrame(recipe, index);
    case 'frost_impact': return frostImpactFrame(recipe, index);
    case 'laser_bolt': return laserBoltCompositeFrame(recipe, index);
    case 'sawtooth_disc':
    case 'sawtooth_charge':
    case 'twin_sawtooth_disc':
    case 'slash_trail':
      return sawtoothDiscFrame(recipe, index);
    case 'catch_ring_flight': return catchRingFlightFrame(recipe, index);
    case 'catch_ring_half': return catchRingHalfFrame(recipe, index);
    case 'air_catch': return airCatchFrame(recipe, index);
    case 'q_outline': return qOutlineFrame(recipe, index);
    default: return mistFrame(recipe, index);
  }
}

async function bake(id) {
  const recipe = RECIPES[id];
  const frames = [];
  for (let index = 0; index < recipe.frames; index++) {
    frames.push(quantize(await renderRecipeFrame({ ...recipe, id }, index), recipe.palette));
  }
  const boxes = frames.map(frame => bounds(frame, recipe.anchor, recipe.kind === 'native_reach'));
  if (recipe.max_reach && boxes.some(v => v.box[0] + v.box[2] - 1 > recipe.max_reach)) {
    throw new Error(`${id}: visible material exceeds its native reach limit.`);
  }
  if (id === 'zoffy_fx_barrier' && recipe.visible_bounds && boxes.some(v => JSON.stringify(v.box) !== JSON.stringify(recipe.visible_bounds))) {
    throw new Error(`${id}: visible barrier does not match its unchanged interception bounds (${JSON.stringify(boxes[0].box)}).`);
  }
  const { atlas, rects } = atlasFor(frames);
  const png = encodePNG(atlas.width, atlas.height, atlas.data);
  const folder = recipe.folder ?? 'zoffy';
  const fileBase = id.replace(/^(?:zoffy_)?fx_/, '');
  const path = insideRoot(recipe.output_path ? join(ROOT, recipe.output_path) : join(OUTPUT, folder, `${fileBase}.png`));
  const isBeam = ['diagonal_beam', 'native_reach', 'specium_beam', 'zap_lightning_beam', 'm87_super_beam', 'water_stream', 'wave_beam', 'air_catch'].includes(recipe.kind);
  return {
    path, png,
    entry: {
      id,
      texture: `res://${relative(ROOT, path).split(sep).join('/')}`,
      rects,
      anchor: recipe.anchor,
      ticks: recipe.ticks,
      loop: recipe.loop,
      visual_scale: 1,
      display_scale: [1, 1],
      alpha_binary: true,
      color_parameter: recipe.color_parameter ?? true,
      source_kind: 'pixelfx_code_baked',
      license: 'MIT',
      ...(recipe.dedicated_to !== null ? { dedicated_to: recipe.dedicated_to ?? 'zoffy' } : {}),
      ...(recipe.ordinary_melee_only ? { ordinary_melee_only: true } : {}),
      ...(recipe.authored_orientation === false ? {} : { orientation: 'authored' }),
      ...(recipe.full_frame || isBeam ? { full_frame: true } : {}),
      ...(recipe.emission_anchor || isBeam ? { emission_anchor: true } : {}),
      atlas_sha256: hash(png),
      frame_boxes: boxes.map(v => v.box),
      bake: {
        tool: 'res://tools/art/bake_pixelfx.mjs',
        tool_sha256: hash(readFileSync(TOOL)),
        recipe: JSON.parse(JSON.stringify(recipe)),
        sources: sourcesFor(recipe),
        pixel_operation: 'Pure third_party/pixelfx 1x1 native volumetric plasma/fire/lightning/beam/impact simulation, ordered 8x8 Bayer binary alpha, multi-hue 24-color Tokusatsu RGB palette quantization.',
        alpha_values: [0, 255],
        frame_rgba_sha256: frames.map(f => hash(f.data)),
        visible_pixels: boxes.map(v => v.count),
        ...(recipe.kind === 'diagonal_beam' ? { endpoint_from_emission: [232, 116], coordinate_system: 'Image: +x right, +y down. Simulation endpoint: [232,-116].' } : {}),
        review_status: 'pending_root_runtime_review',
      },
    },
  };
}

function replaceEntry(text, id, entry) {
  const key = `  ${JSON.stringify(id)}: `;
  const start = text.indexOf(key);
  const formatted = JSON.stringify(entry, null, 2).split('\n').map((line, index) => index ? `  ${line}` : line).join('\n');
  if (start < 0) {
    const closing = text.lastIndexOf('\n}');
    if (closing < 0) throw new Error('Registry must be a formatted JSON object.');
    return `${text.slice(0, closing)},\n${key}${formatted}${text.slice(closing)}`;
  }
  let at = start + key.length, depth = 0, quoted = false, escaped = false;
  for (; at < text.length; at++) {
    const char = text[at];
    if (quoted) {
      if (escaped) escaped = false;
      else if (char === '\\') escaped = true;
      else if (char === '"') quoted = false;
    } else if (char === '"') quoted = true;
    else if (char === '{' || char === '[') depth++;
    else if (char === '}' || char === ']') {
      depth--;
      if (depth === 0) return text.slice(0, start + key.length) + formatted + text.slice(at + 1);
    }
  }
  throw new Error(`Unterminated registry entry: ${id}`);
}

async function main() {
  const args = process.argv.slice(2), ids = [];
  let write = false, check = false;
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--all') ids.push(...Object.keys(RECIPES));
    else if (args[i] === '--recipe') ids.push(args[++i]);
    else if (args[i] === '--write') write = true;
    else if (args[i] === '--check') check = true;
    else throw new Error(`Unknown argument: ${args[i]}`);
  }
  if (!ids.length || write === check) throw new Error('Choose --all or --recipe <id> and exactly one of --write / --check.');
  insideRoot(REGISTRY);
  if (!existsSync(join(ROOT, 'AGENTS.md')) || !existsSync(join(ROOT, 'third_party/pixelfx'))) {
    throw new Error('Tool is not inside the expected project root.');
  }
  let text = readFileSync(REGISTRY, 'utf8');
  const registry = JSON.parse(text);
  const impactObj = JSON.parse(readFileSync(IMPACT_REGISTRY, 'utf8'));
  let impactChanged = false;
  for (const id of [...new Set(ids)]) {
    if (!RECIPES[id]) throw new Error(`Unknown recipe: ${id}`);
    const result = await bake(id);
    if (check) {
      if (!existsSync(result.path) || hash(readFileSync(result.path)) !== result.entry.atlas_sha256) {
        throw new Error(`${id}: installed PNG is not reproducible from this recipe.`);
      }
      if (JSON.stringify(registry[id]) !== JSON.stringify(result.entry)) throw new Error(`${id}: registry does not match baked data.`);
      if (Object.hasOwn(impactObj, id)) {
        const ie = impactObj[id];
        if (ie.atlas_sha256 !== result.entry.atlas_sha256 || JSON.stringify(ie.rects) !== JSON.stringify(result.entry.rects) || Boolean(ie.color_parameter) !== Boolean(result.entry.color_parameter)) {
          throw new Error(`${id}: impact_effects.json does not match baked data.`);
        }
      }
    } else {
      insideRoot(result.path);
      mkdirSync(dirname(result.path), { recursive: true });
      writeFileSync(result.path, result.png);
      text = replaceEntry(text, id, result.entry);
      if (Object.hasOwn(impactObj, id)) {
        const prev = impactObj[id];
        const merged = {
          ...prev,
          texture: result.entry.texture,
          rects: result.entry.rects,
          ticks: result.entry.ticks,
          anchor: result.entry.anchor,
          loop: result.entry.loop,
          color_parameter: result.entry.color_parameter,
          display_scale: [1, 1],
          alpha_binary: true,
          atlas_sha256: result.entry.atlas_sha256,
          frame_boxes: result.entry.frame_boxes,
          art_source: 'third_party/pixelfx',
          source_kind: 'pixelfx_code_baked',
        };
        if (result.entry.ordinary_melee_only) merged.ordinary_melee_only = true;
        impactObj[id] = merged;
        impactChanged = true;
      }
    }
    if (ids.length <= 10 || !write) {
      console.log(JSON.stringify({ id, mode: check ? 'check' : 'write', texture: result.entry.texture, frames: result.entry.rects.length, sha256: result.entry.atlas_sha256 }));
    }
  }
  if (write) {
    JSON.parse(text);
    writeFileSync(REGISTRY, text);
    if (impactChanged) writeFileSync(IMPACT_REGISTRY, JSON.stringify(impactObj, null, 2) + '\n');
    console.log(JSON.stringify({ mode: 'write', count: [...new Set(ids)].length, impact_updated: impactChanged }));
  } else {
    console.log(JSON.stringify({ mode: 'check', count: [...new Set(ids)].length, status: 'PIXELFX_CHECK_PASS' }));
  }
}

main().catch(error => { console.error(error.stack ?? error); process.exitCode = 1; });
