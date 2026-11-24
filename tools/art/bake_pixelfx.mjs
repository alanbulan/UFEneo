#!/usr/bin/env node
/**
 * Deterministic offline composition of the vendored PixelFX modules (`third_party/pixelfx`).
 *
 * node tools/art/bake_pixelfx.mjs --all --write
 * node tools/art/bake_pixelfx.mjs --all --check
 * node tools/art/bake_pixelfx.mjs --recipe ultraman_fx_slash_flight --write
 *
 * Pure 1x1 native pixel art using third_party/pixelfx particle simulations,
 * beams, bolts, impacts, flares, crystals, and 8x8 Bayer ordered binary alpha.
 */
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { inflateSync } from 'node:zlib';
import {
  Rng, TAU, WHITE, bolt, clearFrame, composite, createFrame, crystal, fit, flare,
  fly, forks, hex, painterFor, rand, sparkle, star,
} from '../../third_party/pixelfx/src/core/index.js';
import { edgeFade, loadEffect, renderFrames } from '../../third_party/pixelfx/tools/lib/fxlib.mjs';
import { encodePNG } from '../../third_party/pixelfx/tools/lib/png.mjs';

const TOOL = fileURLToPath(import.meta.url);
const ROOT = realpathSync(resolve(dirname(TOOL), '../..'));
const REGISTRY = join(ROOT, 'content/presentation/phase3_projectiles.json');
const IMPACT_REGISTRY = join(ROOT, 'content/presentation/impact_effects.json');
const OUTPUT = join(ROOT, 'assets/fx/phase3');

// Authentic 7-stop dark-to-white Tokusatsu PixelFX palettes (1x1 crisp shading)
const ICE = ['#0b2840', '#184e6e', '#2d82a6', '#5ec0db', '#9ee6f2', '#ddf9fc', '#ffffff'];
const ZAP = ['#09294b', '#145585', '#237faa', '#50bdd6', '#9beaf2', '#dbfbfa', '#ffffff'];
const ZAP_GOLD = ['#1b1248', '#2f2d8c', '#4b65d6', '#74a8ff', '#b8e2ff', '#fff0a8', '#ffffff'];
const M87_SOLAR = ['#1b1b5e', '#2649b8', '#3c8cf5', '#82d4ff', '#d6f7ff', '#fff4b8', '#ffffff'];
const RECHARGE_GOLD = ['#242008', '#5c4b10', '#a68218', '#e3ba30', '#ffe36e', '#fff6bd', '#ffffff'];
const SPECIUM = ['#0b234d', '#114a8c', '#1882c8', '#3cc6f0', '#96f0ff', '#dffcff', '#ffffff'];
const WATER = ['#0c2b48', '#14507a', '#1d82b0', '#48bae0', '#94ecff', '#dcfbff', '#ffffff'];
const TELE = ['#1e184e', '#323498', '#3c68d8', '#4cb0f8', '#9ee4ff', '#e0f8ff', '#ffffff'];
const FIRE = ['#3d0d08', '#8a1c08', '#d4420a', '#f57c18', '#fcbd38', '#fff09c', '#ffffff'];
const GUARD_CYAN = ['#0b2448', '#144c88', '#2284c8', '#56ccf2', '#a8f2ff', '#e4fcff', '#ffffff'];
const IMPACT_WARM = ['#38100a', '#8c2010', '#d84812', '#f88622', '#ffd24c', '#fff3a8', '#ffffff'];
const RING_GOLD = ['#3c2408', '#7e480a', '#c67c10', '#f4b428', '#ffe46c', '#fff7be', '#ffffff'];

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
    options: { palette: mode === 'full8' ? palette8(palette) : palette, stone: '#89b9cc', height: 24, seed },
  });
  cache.set(key, rendered);
  return rendered;
}

function frameAt(rendered, seconds) {
  return rendered.frames[clamp(Math.round(seconds * rendered.fps), 0, rendered.n - 1)].clear;
}

function copyRegion(dst, src, srcW, srcH, srcX0, srcY0, srcX1, srcY1, dstX0, dstY0, opacity = 1, scaleX = 1, scaleY = 1, flipX = false) {
  const rw = Math.ceil((srcX1 - srcX0) * scaleX), rh = Math.ceil((srcY1 - srcY0) * scaleY);
  for (let dy = 0; dy < rh; dy++) {
    const sy = Math.round(srcY0 + dy / scaleY);
    if (sy < 0 || sy >= srcH) continue;
    for (let dx = 0; dx < rw; dx++) {
      const rx = flipX ? (rw - 1 - dx) : dx;
      const sx = Math.round(srcX0 + rx / scaleX);
      if (sx < 0 || sx >= srcW) continue;
      const i = (sy * srcW + sx) * 4;
      if (src[i + 3]) over(dst, dstX0 + dx, dstY0 + dy, src.subarray(i, i + 4), opacity);
    }
  }
}

function placeMist(target, rendered, seconds, at, scale, opacity, mask) {
  const pixels = frameAt(rendered, seconds);
  const x0 = 116, y0 = 60;
  const left = Math.max(0, Math.floor(at[0]));
  const right = Math.min(target.width - 1, Math.ceil(at[0] + 72 * scale[0]));
  const top = Math.max(0, Math.floor(at[1] - 38 * scale[1]));
  const bottom = Math.min(target.height - 1, Math.ceil(at[1] + 30 * scale[1]));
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

function renderCanvas(width, height, fn, fadeEdge = 4) {
  const frame = createFrame(width, height);
  clearFrame(frame);
  const painter = painterFor(frame);
  fn(painter, frame);
  if (fadeEdge > 0) edgeFade(frame, fadeEdge);
  return { width, height, data: composite(frame, new Uint8ClampedArray(width * height * 4), null) };
}

function drawArcPoly(p, pts, colors, width = 1) {
  for (let i = 1; i < pts.length; i++) {
    const [x0, y0] = pts[i - 1], [x1, y1] = pts[i];
    if (width >= 2) p.line(x0, y0 + 1, x1, y1 + 1, colors[1], 0.85);
    p.line(x0, y0, x1, y1, colors[0], 1);
  }
}

function diamondCrystal(p, cx, cy, rx, ry, ramp, phase = 0) {
  const R = ramp.map(hex), n = R.length;
  for (let py = Math.floor(-ry - 1); py <= Math.ceil(ry + 1); py++) {
    for (let px = Math.floor(-rx - 1); px <= Math.ceil(rx + 1); px++) {
      const d = Math.abs(px) / rx + Math.abs(py) / ry;
      if (d > 1.25) continue;
      if (d > 1.0) p.dot(cx + px, cy + py, R[0], 0.9);
      else {
        const lit = px <= 0 && py <= 0 ? WHITE : (px <= 0 || py <= 0) ? R[Math.max(0, n - 2)] : R[Math.max(1, n - 4)];
        p.dot(cx + px, cy + py, Math.abs(d - phase) < 0.18 ? WHITE : lit, 1);
      }
    }
  }
}

function drawPolygonBorder(target, pts, radius, C, phase, seed) {
  // Subtle crisp helper for arcane beam rim traces
}

// =========================================================================
// 1. ULTRA-SLASH (八分光轮) — Side-perspective HOLLOW spinning sawtooth halo
// Matching original assets/effects/slash/atlas.png + slash_charge quality!
// =========================================================================
function drawSawtoothHalo(p, cx, cy, rx, ry, rotPhase, palette, opts = {}) {
  const C = fit(palette, 7);
  const teeth = opts.teeth ?? 11;
  const ringIn = opts.ringIn ?? 0.72;
  const ringOut = opts.ringOut ?? 0.98;
  const toothLen = opts.toothLen ?? 0.42;
  const scale = opts.scale ?? 1.0;
  const alphaK = opts.alpha ?? 1.0;
  const curRx = rx * scale, curRy = ry * scale;
  const padX = Math.ceil(curRx * (1 + toothLen) + 4);
  const padY = Math.ceil(curRy * (1 + toothLen) + 5);

  p.shade(cx - padX, cy - padY, cx + padX, cy + padY, (x, y, out) => {
    const dx = x - cx, dy = y - cy;
    const rn = Math.hypot(dx / curRx, dy / curRy);
    if (rn < ringIn || rn > ringOut + toothLen) return;
    const ang = Math.atan2(dy / curRy, dx / curRx);
    // Tangential swept-back buzzsaw spiral so blades hook sharply like ORIG slash
    const swirl = Math.max(0, rn - ringOut * 0.88) * 1.45;
    const spin = fract((ang - rotPhase - swirl) / TAU * teeth);
    // Sharp asymmetric razor scythe blade: broad base tapering to a 1px curved tip
    const bladeReach = spin < 0.62 ? (ringOut + toothLen * Math.pow(1.0 - spin / 0.62, 1.5)) : ringOut * 0.94;
    const inBody = rn >= ringIn && rn <= ringOut;
    const inTooth = rn >= ringOut * 0.90 && rn <= bladeReach && spin < 0.60;
    if (!inBody && !inTooth) return;
    out.a = alphaK;
    if (inTooth && rn > ringOut) {
      out.k = 0.25; out.l = C[4];
      return spin < 0.14 ? WHITE : spin < 0.34 ? C[5] : C[4];
    }
    const mid = (ringIn + ringOut) * 0.5;
    const distRim = Math.abs(rn - mid) / ((ringOut - ringIn) * 0.5);
    out.k = 0.22 * (1 - distRim); out.l = C[4];
    if (distRim < 0.40) return WHITE;
    if (distRim < 0.72) return C[5];
    return C[4];
  });
}

function sawtoothDiscFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const phase = index / recipe.frames;
  const C = fit(recipe.palette, 7);
  return renderCanvas(w, h, p => {
    if (recipe.kind === 'sawtooth_charge') {
      const s = 0.46 + 0.54 * (index / Math.max(1, recipe.frames - 1));
      drawSawtoothHalo(p, ax, ay, 21, 6.4, -phase * TAU, recipe.palette, { scale: s, teeth: 11, ringIn: 0.72, ringOut: 0.96, toothLen: 0.38 });
      // Crisp 1px orbital rim glints (outside hollow hole)
      for (let i = 0; i < 4; i++) {
        const a = (i / 4) * TAU - phase * TAU;
        const r = 21 * s * 1.15;
        p.dot(cIn(ax + Math.cos(a) * r, w), cIn(ay + Math.sin(a) * 6.4 * s * 1.15, h), WHITE, 1.0);
      }
    } else if (recipe.kind === 'twin_sawtooth_disc') {
      drawSawtoothHalo(p, ax + 17, ay - 11, 20, 6.2, -phase * TAU, recipe.palette, { teeth: 11, ringIn: 0.72, ringOut: 0.96, toothLen: 0.40 });
      drawSawtoothHalo(p, ax - 15, ay + 11, 20, 6.2, -phase * TAU + 1.0, recipe.palette, { teeth: 11, ringIn: 0.72, ringOut: 0.96, toothLen: 0.40 });
      for (const [cx, cy] of [[ax + 17, ay - 11], [ax - 15, ay + 11]]) {
        p.line(cx - 28, cy, cx - 21, cy, C[5], 1.0);
        p.line(cx - 25, cy + 2, cx - 19, cy + 2, C[3], 1.0);
      }
    } else if (recipe.kind === 'slash_trail') {
      for (let i = 0; i < 4; i++) {
        const u = ((i / 4) + phase) % 1;
        const tx = ax + 8 - u * 24;
        const ty = ay + Math.sin(u * TAU + i) * 4;
        p.line(cIn(tx - 9, w), cIn(ty, h), cIn(tx, w), cIn(ty, h), i % 2 === 0 ? C[5] : C[3], 1.0 - u * 0.4);
      }
    } else {
      drawSawtoothHalo(p, ax, ay, 22, 6.6, -phase * TAU, recipe.palette, { teeth: 11, ringIn: 0.72, ringOut: 0.96, toothLen: 0.44 });
    }
  });
}

// =========================================================================
// 2. PROJECTILES — laser-bolt / catch_ring / air_catch / rise_spiral / plasma_orb
// =========================================================================
async function laserBoltCompositeFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const rendered = await source('projectiles/laser-bolt', recipe.seed, recipe.palette, 'full8');
  const t = ((index / recipe.frames) * 0.45) % 0.49;
  const px = frameAt(rendered, t);
  const target = blank(w, h);
  if (recipe.variant === 'multi3') {
    const offsets = [[6, -18, 0.95], [14, 0, 1.0], [2, 18, 0.95]];
    for (const [ox, oy, op] of offsets) {
      copyRegion(target, px, rendered.w, rendered.h, 52, 6, 118, 27, Math.max(6, ax - 30 + ox), Math.round(ay - 10 + oy), op, 1, 1);
    }
  } else if (recipe.variant === 'diag_down') {
    // Diagonal airborne bolt using clean PixelFX canvas rotation
    const C = fit(recipe.palette, 7);
    const rotFrame = renderCanvas(w, h, p => {
      const ang = recipe.angle ?? 0.65;
      p.place(ax, ay, false, ang);
      p.beam(-16, 0, 16, 0, 5.5, (u, v) => v < 0.35 ? WHITE : v < 0.7 ? C[5] : C[3], u => 0.35 + 0.65 * u);
      p.ellipse(12, 0, 8, 3.2, WHITE, 1);
      sparkle(p, 16, 0, 3, WHITE, C[4], 0.9);
      p.reset();
    });
    return rotFrame;
  } else {
    const scX = recipe.scaleX ?? 1.0, scY = recipe.scaleY ?? 1.0;
    const nose = Math.round(108 * scX);
    const dstX = Math.max(5, ax - nose + (recipe.shiftX ?? 12));
    const dstY = Math.round(ay - 16 * scY);
    copyRegion(target, px, rendered.w, rendered.h, 36, 3, 124, 29, dstX, dstY, 1.0, scX, scY);
  }
  return target;
}

function catchRingFlightFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const phase = index / recipe.frames;
  const C = fit(recipe.palette, 7);
  return renderCanvas(w, h, p => {
    const rx = 38, ry = 22;
    p.shade(ax - rx - 8, ay - ry - 8, ax + rx + 8, ay + ry + 8, (x, y, out) => {
      const d = Math.hypot((x - ax) / rx, (y - ay) / ry);
      if (d < 0.72 || d > 1.18) return;
      const band = Math.abs(d - 0.95) / 0.22;
      const pulse = 0.85 + 0.15 * Math.sin(Math.atan2(y - ay, x - ax) * 4 - phase * TAU * 2);
      out.a = clamp((1 - band * band * 0.7) * pulse, 0, 1);
      return band < 0.32 ? WHITE : band < 0.6 ? C[5] : band < 0.85 ? C[4] : C[2];
    });
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * TAU + phase * TAU;
      sparkle(p, cIn(ax + Math.cos(a) * rx * 0.95, w), cIn(ay + Math.sin(a) * ry * 0.95, h), i % 2 === 0 ? 3 : 2, WHITE, C[4], 0.92);
    }
  });
}

function catchRingHalfFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const prog = index / Math.max(1, recipe.frames - 1);
  const C = fit(recipe.palette, 7);
  const isFront = recipe.variant === 'front';
  const yCenter = ay - 16 - prog * 68;
  const rx = 36, ry = 10;
  return renderCanvas(w, h, p => {
    p.shade(ax - rx - 6, yCenter - ry - 6, ax + rx + 6, yCenter + ry + 6, (x, y, out) => {
      const dy = y - yCenter;
      if (isFront ? dy < -1 : dy > 1) return;
      const d = Math.hypot((x - ax) / rx, dy / ry);
      if (d < 0.72 || d > 1.15) return;
      const band = Math.abs(d - 0.94) / 0.21;
      out.a = clamp(1 - band * 0.75, 0, 1);
      return band < 0.32 ? WHITE : band < 0.65 ? C[5] : C[4];
    });
    for (let k = 0; k < 4; k++) {
      const ang = (isFront ? 0.18 : -0.18) * Math.PI + (k / 3) * (isFront ? 0.64 : -0.64) * Math.PI;
      sparkle(p, cIn(ax + Math.cos(ang) * rx, w), cIn(yCenter + Math.sin(ang) * ry, h), 2, WHITE, C[4], 0.9);
    }
  });
}

function airCatchFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const prog = index / Math.max(1, recipe.frames - 1);
  const C = fit(recipe.palette, 7);
  const reach = 75 + prog * 285;
  const fade = index > recipe.frames - 3 ? 0.5 : 1.0;
  return renderCanvas(w, h, p => {
    // Twin telekinetic sine waves + catching crescent arcs racing forward
    for (const dir of [-1, 1]) {
      const pts = [];
      for (let s = 0; s <= 32; s++) {
        const u = s / 32;
        const x = clamp(ax + u * reach, 6, w - 7);
        const amp = (8 + u * 18) * fade;
        const y = cIn(ay + dir * Math.sin(u * 11 - index * 0.75) * amp, h);
        pts.push([x, y]);
      }
      drawArcPoly(p, pts, [dir > 0 ? WHITE : C[5], C[3]], 2);
    }
    const frontX = clamp(ax + reach - 14, ax + 16, w - 16);
    p.ring(frontX, ay, 24 + prog * 10, 3.0, C[5], 0.92 * fade);
    p.ring(frontX - 18, ay, 18, 2.0, C[4], 0.72 * fade);
    for (let k = 0; k < 10; k++) {
      const fx = clamp(ax + 12 + ((k / 10) * reach), 8, w - 9);
      const fy = cIn(ay + Math.sin(k * 2.1 + index * 0.8) * 20, h);
      sparkle(p, fx, fy, k % 2 === 0 ? 3 : 2, WHITE, C[4], 0.88 * fade);
    }
    flare(p, ax + 3, ay, 12, fade, recipe.palette);
  });
}

function riseSpiralFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const phase = index / recipe.frames;
  const C = fit(recipe.palette, 7);
  const x1 = Math.min(w - 10, ax + 58), y1 = Math.max(10, ay - 56);
  const dx = x1 - ax, dy = y1 - ay, L = Math.hypot(dx, dy);
  const nx = -dy / L, ny = dx / L;
  return renderCanvas(w, h, p => {
    p.beam(ax, ay, x1, y1, 6.5, (u, v) => v < 0.35 ? WHITE : v < 0.7 ? C[5] : C[3], u => 0.5 + 0.5 * (1 - u * 0.3));
    for (const sgn of [-1, 1]) {
      const pts = [];
      for (let s = 0; s <= 24; s++) {
        const u = s / 24;
        const amp = Math.sin(u * 14 - phase * TAU * 2) * 8.5 * sgn;
        pts.push([cIn(ax + dx * u + nx * amp, w), cIn(ay + dy * u + ny * amp, h)]);
      }
      drawArcPoly(p, pts, [sgn > 0 ? WHITE : C[5], C[4]], 1);
    }
    flare(p, ax, ay, 9, 0.9, recipe.palette);
    sparkle(p, x1, y1, 3, WHITE, C[5], 0.95);
  });
}

// =========================================================================
// 3. BEAMS — Specium, Water Stream, Zetton Wave Beam, Zoffy M87/Zap/Frost/Orb
// =========================================================================
async function waterStreamFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const beam = await source('arcane/arcane-beam', recipe.seed, recipe.palette);
  const pixels = frameAt(beam, (index / recipe.frames) * 1.15);
  const env = index < 3 ? 0.55 + index * 0.16 : index > recipe.frames - 5 ? clamp((recipe.frames - index) / 4.5, 0.25, 1) : 1.0;
  const reach = index === 0 ? 185 : index === 1 ? 305 : recipe.length;
  const target = blank(w, h);
  for (let y = 6; y < h - 6; y++) {
    for (let x = ax - 6; x <= ax + reach + 10 && x < w - 5; x++) {
      const dx = x - ax, dy = y - ay;
      if (Math.abs(dy) > 13 * env + 3) continue;
      const waveOff = Math.sin(dx * 0.08 - index * 0.85) * 2.5 * env;
      const u = dx < 12 ? dx : dx > reach - 12 ? 168 - (reach - dx) : 12 + ((dx - 12) % 144);
      const sx = clamp(Math.round(41 + u), 0, beam.w - 1);
      const sy = clamp(Math.round(60 + (dy - waveOff) / Math.max(0.4, 0.95 * env)), 0, beam.h - 1);
      const i = (sy * beam.w + sx) * 4;
      if (pixels[i + 3]) over(target, x, y, pixels.subarray(i, i + 4), env);
    }
  }
  const layer = renderCanvas(w, h, p => {
    const r = new Rng(recipe.seed + index * 53);
    p.beam(ax, ay, ax + reach, ay, 8 * env, (u, v) => v < 0.3 ? WHITE : v < 0.65 ? C[5] : C[4], env);
    for (let k = 0; k < 24; k++) {
      const px = clamp(ax + r.range(6, reach - 6), 8, w - 9);
      const py = cIn(ay + r.range(-22, 22), h);
      if (k % 3 === 0) p.disc(px, py, r.range(2.5, 5.2), C[4], dd => 0.55 * (1 - dd * dd));
      else sparkle(p, px, py, k % 2 ? 2 : 1, WHITE, C[5], 0.88 * env);
    }
    flare(p, ax + 2, ay, 14 * env, env, recipe.palette);
  });
  for (let y = 4; y < h - 4; y++) {
    for (let x = 4; x < w - 4; x++) {
      const i = (y * w + x) * 4;
      if (layer.data[i + 3]) over(target, x, y, layer.data.subarray(i, i + 4), 1);
    }
  }
  return target;
}

async function waveBeamFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const beam = await source('arcane/arcane-beam', recipe.seed, recipe.palette);
  const pixels = frameAt(beam, (index / recipe.frames) * 1.15);
  const env = index < 2 ? 0.65 + index * 0.18 : index > recipe.frames - 5 ? clamp((recipe.frames - index) / 4.5, 0.25, 1) : 1.0;
  const reach = index === 0 ? 210 : Math.min(recipe.length, w - ax - 8);
  const target = blank(w, h);
  for (let y = 6; y < h - 6; y++) {
    for (let x = ax - 6; x <= ax + reach + 8 && x < w - 5; x++) {
      const dx = x - ax, dy = y - ay;
      if (Math.abs(dy) > 9 * env + 2) continue;
      const u = dx < 12 ? dx : dx > reach - 12 ? 168 - (reach - dx) : 12 + ((dx - 12) % 144);
      const sx = clamp(Math.round(41 + u), 0, beam.w - 1);
      const sy = clamp(Math.round(60 + dy / Math.max(0.35, 0.85 * env)), 0, beam.h - 1);
      const i = (sy * beam.w + sx) * 4;
      if (pixels[i + 3]) over(target, x, y, pixels.subarray(i, i + 4), env * 0.9);
    }
  }
  const layer = renderCanvas(w, h, p => {
    for (const sgn of [-1, 1]) {
      const pts = [];
      for (let s = 0; s <= 40; s++) {
        const u = s / 40;
        const px = clamp(ax + u * reach, 6, w - 7);
        const py = cIn(ay + sgn * Math.sin(u * 18 - index * 0.85) * 16 * env, h);
        pts.push([px, py]);
      }
      drawArcPoly(p, pts, [sgn > 0 ? WHITE : C[5], C[4]], 2);
    }
    const r = new Rng(recipe.seed + index * 31);
    for (let k = 0; k < 20; k++) {
      sparkle(p, clamp(ax + r.range(8, reach - 8), 8, w - 9), cIn(ay + r.range(-22, 22), h), k % 3 === 0 ? 3 : 2, WHITE, C[4], 0.9 * env);
    }
    flare(p, ax + 2, ay, 14 * env, env, recipe.palette);
  });
  for (let y = 4; y < h - 4; y++) {
    for (let x = 4; x < w - 4; x++) {
      const i = (y * w + x) * 4;
      if (layer.data[i + 3]) over(target, x, y, layer.data.subarray(i, i + 4), 1);
    }
  }
  return target;
}

// =========================================================================
// 4. Q-CHARGE CONTOUR OUTLINE (0px runtime overlap guaranteed via Q_CONTOURS)
// =========================================================================
function qOutlineFrame(recipe, index) {
  const qd = getQDist(recipe.fighter);
  const w = qd.w, h = qd.h;
  const phase = index / recipe.frames;
  const stage = recipe.stage; // 'start' | 'loop' | 'stop'
  const env = stage === 'start'
    ? clamp((index + 1) / recipe.frames, 0.2, 1.0)
    : stage === 'stop'
      ? clamp((recipe.frames - index) / recipe.frames, 0.15, 0.95)
      : 1.0;
  const C = fit(recipe.palette, 7);

  const frame = renderCanvas(w, h, p => {
    const pad = 6;
    p.shade(pad, pad, w - pad - 1, h - pad - 1, (x, y, out) => {
      const ix = Math.floor(x), iy = Math.floor(y);
      const qVal = qd.data[iy * w + ix];
      if (qVal === 0) return; // strictly zero overlap with ANY charge sprite pixel!
      const dist = qVal / 4.0;
      const maxReach = 9.0 + env * 5.0;
      if (dist > maxReach) return;
      // Rising energy band modulation along silhouette
      const ripple = 0.5 + 0.5 * Math.sin(iy * 0.24 + phase * TAU * 2 + ix * 0.11);
      const sweepY = stage === 'start'
        ? clamp(1.0 - Math.max(0, (h - iy) / h - env * 1.15) * 4, 0, 1)
        : 1.0;
      if (sweepY <= 0.05) return;
      const rim = Math.exp(-Math.pow((dist - 3.0) / (2.2 + ripple * 1.8), 2));
      const a = rim * env * sweepY * (0.45 + 0.55 * ripple);
      if (a < 0.14) return;
      out.a = clamp(a, 0, 1);
      if (dist < 3.6 && ripple > 0.65) return WHITE;
      if (dist < 4.8) return C[5];
      if (dist < 7.2) return C[4];
      return C[3];
    });

    // Crisp ascending PixelFX energy wisps & glints ONLY in qVal >= 12 zone (dist >= 3px)
    const r = new Rng(recipe.seed + index * 29);
    const sparkTargets = [];
    for (let y = pad + 4; y < h - pad - 4; y += 3) {
      for (let x = pad + 4; x < w - pad - 4; x += 3) {
        const d = qd.data[y * w + x];
        if (d >= 12 && d <= 36) sparkTargets.push([x, y]);
      }
    }
    if (sparkTargets.length > 0) {
      for (let s = 0; s < Math.round(18 * env); s++) {
        const pick = sparkTargets[(Math.floor(r.next() * sparkTargets.length) + index * 7) % sparkTargets.length];
        const sx = pick[0], sy = pick[1];
        if (qd.data[sy * w + sx] >= 12) {
          sparkle(p, sx, sy, s % 3 === 0 ? 2 : 1, s % 2 === 0 ? WHITE : C[5], C[4], 0.9 * env);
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
// 5. IMPACT / EXPLOSION COMPOSITOR (using third_party/pixelfx bullet-impact)
// =========================================================================
async function bulletImpactNovaFrame(recipe, index) {
  const baseNova = impactNovaFrame(recipe, index);
  if (recipe.noBulletOverlay) return baseNova;
  const imp = await source('impacts/bullet-impact', recipe.seed, recipe.palette, 'softOnly');
  const sec = 0.02 + (index / Math.max(1, recipe.frames - 1)) * 0.24;
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  placeMist(baseNova, imp, sec, [ax - 34, ay], [0.95, 0.95], 0.65 * (1 - index / recipe.frames));
  return baseNova;
}

const RECIPES = {
  fx_status_chill: {
    kind: 'status_chill', folder: 'shared', dedicated_to: null, seed: 605160,
    cell: [112, 156], anchor: [56, 148], frames: 8, ticks: 4, loop: true, palette: ICE,
    description: 'Looping pixel frost crystals at the ankles plus drifting ice shards and cold vapor around chilled fighters.',
  },
  zoffy_fx_pulse_flight: {
    kind: 'pulse_bolt', seed: 605161, cell: [80, 48], anchor: [32, 24],
    frames: 6, ticks: 2, loop: true, palette: ZAP, length: 28,
    description: 'Compact forward-projecting Tokusatsu energy bolt; nose sits well ahead of spawn anchor so the wake never pierces back through Zoffy arm.',
  },
  zoffy_fx_pulse_start: {
    kind: 'muzzle_flare', seed: 605162, cell: [64, 56], anchor: [24, 28],
    frames: 4, ticks: 1, loop: false, palette: ZAP, radius: 14, rays: 6,
    description: 'Brief palm muzzle ring and ray burst on palm-shot launch.',
  },
  zoffy_fx_pulse_trail: {
    kind: 'trail_motes', seed: 605170, cell: [72, 44], anchor: [40, 22],
    frames: 4, ticks: 2, loop: true, palette: ZAP, radius: 11, shards: 5,
    description: 'Soft dispersing cyan energy motes trailing behind Zoffy palm bolt.',
  },
  zoffy_fx_pulse_hit: {
    kind: 'impact_nova', seed: 605171, cell: [96, 96], anchor: [48, 48],
    frames: 6, ticks: 2, loop: false, palette: ZAP, radius: 28, rings: 2,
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
    description: 'Tokusatsu Specium Ray: dazzling white core, ice-blue rim, cross flare at hand blade, and dense crackling vertical/diagonal Specium spark shower.',
  },
  zoffy_fx_specium_hit: {
    kind: 'impact_nova', seed: 605172, cell: [128, 128], color_parameter: false, cell: [136, 136], anchor: [68, 68],
    frames: 8, ticks: 2, loop: false, palette: ZAP, radius: 44, rings: 3, cross: true,
    description: 'Crackling Specium Ray cross-flare impact explosion and electric shower.',
  },
  zoffy_fx_zap_charge_start: {
    kind: 'charge_vortex', variant: 'lightning', seed: 605173, cell: [120, 120], anchor: [60, 60],
    frames: 8, ticks: 2, loop: true, palette: ZAP_GOLD, radius: 36,
    description: 'S1 Z-Ray startup high-voltage cobalt-gold Tesla arcs converging between both palms.',
  },
  zoffy_fx_zap_beam: {
    kind: 'zap_lightning_beam', seed: 605165, cell: [400, 112], anchor: [16, 56],
    frames: 26, ticks: 1, loop: false, palette: ZAP_GOLD, length: 360,
    description: 'S1 Z-Ray high-voltage golden-white and cobalt-violet braided jagged lightning beam with Tesla forks and voltage rings.',
  },
  zoffy_fx_zap_hit: {
    kind: 'impact_nova', variant: 'lightning', seed: 605174, cell: [136, 136], anchor: [68, 68],
    frames: 8, ticks: 2, loop: false, palette: ZAP_GOLD, radius: 46, rings: 2, bolts: 6,
    description: 'S1 Z-Ray jagged high-voltage electrical arc detonation.',
  },
  zoffy_fx_frost_charge_start: {
    kind: 'charge_vortex', variant: 'frost', seed: 605175, cell: [136, 136], anchor: [68, 68],
    frames: 8, ticks: 2, loop: true, palette: ICE, radius: 40,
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
    frames: 12, ticks: 2, loop: true, palette: M87_SOLAR, radius: 48,
    description: 'S3 M87 Beam 870,000-degree imploding solar-sapphire thermal core with radiating shock rings.',
  },
  zoffy_fx_m87_beam: {
    kind: 'm87_super_beam', seed: 605178, cell: [608, 128], anchor: [18, 64],
    frames: 36, ticks: 1, loop: false, palette: M87_SOLAR, length: 560, max_reach: 560,
    description: 'S3 M87 Beam A-Type: colossal blinding white-gold thermal core, blazing azure plasma sheath, rushing concentric heat-shock rings across 560px, and solar cross flare.',
  },
  zoffy_fx_m87_hit: {
    kind: 'impact_nova', variant: 'solar', seed: 605179, cell: [160, 160], anchor: [80, 80],
    frames: 10, ticks: 2, loop: false, palette: M87_SOLAR, radius: 60, rings: 4, cross: true,
    description: 'S3 M87 Beam devastating white-gold supernova explosion with concentric thermal shockwaves.',
  },
  zoffy_fx_orb_start: {
    kind: 'muzzle_flare', seed: 605180, cell: [80, 80], anchor: [34, 40],
    frames: 4, ticks: 1, loop: false, palette: ZAP, radius: 18, rays: 8,
    description: 'Dual-palm plasma orb muzzle flare.',
  },
  zoffy_fx_orb_flight: {
    kind: 'plasma_orb', seed: 605181, cell: [112, 72], anchor: [68, 36],
    frames: 8, ticks: 2, loop: true, palette: ZAP, radius: 17, comet: true,
    description: 'Twin-palm swirling cyan-white comet plasma orb with forward corona and wake.',
  },
  zoffy_fx_orb_trail: {
    kind: 'trail_motes', seed: 605182, cell: [88, 56], anchor: [48, 28],
    frames: 6, ticks: 2, loop: true, palette: ZAP, radius: 16, shards: 6,
    description: 'Swirling plasma orb wake sparks.',
  },
  zoffy_fx_orb_hit: {
    kind: 'impact_nova', seed: 605183, cell: [112, 112], anchor: [56, 56],
    frames: 8, ticks: 2, loop: false, palette: ZAP, radius: 38, rings: 2,
    description: 'Twin-palm plasma orb radial detonation.',
  },
  zoffy_fx_rise_start: {
    kind: 'muzzle_flare', seed: 605184, cell: [88, 88], anchor: [44, 44],
    frames: 4, ticks: 1, loop: false, palette: ZAP_GOLD, radius: 22, rays: 8, cross: true,
    description: 'Anti-air rising lance upward-diagonal muzzle burst.',
  },
  zoffy_fx_rise_ray_flight: {
    kind: 'rise_lance', seed: 605185, cell: [128, 112], anchor: [72, 48],
    frames: 8, ticks: 2, loop: true, palette: ZAP_GOLD, length: 48,
    description: 'Upward-right piercing skyward plasma arrow with electric trailing fins.',
  },
  zoffy_fx_rise_trail: {
    kind: 'trail_motes', seed: 605186, cell: [96, 96], anchor: [48, 48],
    frames: 6, ticks: 2, loop: true, palette: ZAP_GOLD, radius: 20, shards: 7,
    description: 'Golden-blue sparks trailing behind rising anti-air lance.',
  },
  zoffy_fx_rise_hit: {
    kind: 'impact_nova', variant: 'lightning', seed: 605187, cell: [128, 128], anchor: [64, 64],
    frames: 8, ticks: 2, loop: false, palette: ZAP_GOLD, radius: 44, rings: 2, bolts: 4,
    description: 'Anti-air rising lance electric impact burst.',
  },
  zoffy_fx_absorb_vortex: {
    kind: 'charge_vortex', variant: 'absorb', seed: 605188, cell: [128, 128], anchor: [64, 64],
    frames: 8, ticks: 2, loop: true, color_parameter: false, palette: RECHARGE_GOLD, radius: 44,
    description: 'Ultra-Converter energy-absorption golden prism & inward drawing cyclone ahead of Zoffy palms.',
  },
  zoffy_fx_recharge_counter_flight: {
    kind: 'plasma_orb', variant: 'lance', seed: 605189, cell: [128, 80], anchor: [80, 40],
    frames: 8, ticks: 2, loop: true, palette: RECHARGE_GOLD, radius: 20, comet: true,
    description: 'Refined golden energy return lance released after projectile absorption.',
  },
  zoffy_fx_recharge_counter_trail: {
    kind: 'trail_motes', seed: 605190, cell: [96, 64], color_parameter: false, anchor: [52, 32],
    frames: 6, ticks: 2, loop: true, palette: RECHARGE_GOLD, radius: 18, shards: 7,
    description: 'Luminous golden counter-beam spark trail.',
  },
  zoffy_fx_recharge_counter_hit: {
    kind: 'impact_nova', variant: 'solar', seed: 605191, cell: [128, 128], anchor: [64, 64],
    frames: 8, ticks: 2, loop: false, palette: RECHARGE_GOLD, radius: 46, rings: 3, cross: true,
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
    description: 'Luminous honeycomb hexagonal energy wall with internal energy lattice and crackling electric arcs matching the interception bounds.',
  },
  zoffy_fx_heavy_orb_start: {
    kind: 'charge_vortex', variant: 'solar', seed: 605193, cell: [96, 96], anchor: [48, 48],
    frames: 6, ticks: 2, loop: false, palette: RECHARGE_GOLD, radius: 32,
    description: 'Heavy twin-palm charged energy buildup between braced hands.',
  },
  zoffy_fx_heavy_orb_flight: {
    kind: 'plasma_orb', variant: 'heavy', seed: 605194, cell: [128, 96], anchor: [74, 48],
    frames: 8, ticks: 2, loop: true, palette: RECHARGE_GOLD, radius: 22, comet: true,
    description: 'Heavy multi-ring golden-white explosive plasma sphere with blazing corona.',
  },
  zoffy_fx_heavy_orb_trail: {
    kind: 'trail_motes', seed: 605195, cell: [96, 72], anchor: [52, 36],
    frames: 6, ticks: 2, loop: true, palette: RECHARGE_GOLD, radius: 20, shards: 8,
    description: 'Golden-white plasma sparks trailing behind heavy charged orb.',
  },
  zoffy_fx_heavy_orb_hit: {
    kind: 'impact_nova', variant: 'solar', seed: 605196, cell: [144, 144], anchor: [72, 72],
    frames: 8, ticks: 2, loop: false, palette: RECHARGE_GOLD, radius: 52, rings: 3, cross: true,
    description: 'Heavy explosive shockwave detonation for I+↖ charged blast.',
  },
  zoffy_fx_burst_wave: {
    kind: 'burst_wave', seed: 605197, cell: [192, 192], anchor: [96, 104],
    frames: 8, ticks: 2, loop: false, palette: RECHARGE_GOLD, radius: 74,
    description: 'Symmetrical golden-white radial escape shockwave burst on U+Q burst release (not a Q charge aura).',
  },

  zoffy_fx_air_pulse_flight: {
    kind: "laser_bolt", output_path: "assets/fx/phase3/zoffy/air_pulse_flight.png", seed: 605201, cell: [72, 64], anchor: [36, 32], frames: 6, ticks: 2, loop: true, palette: ZAP, dedicated_to: "zoffy", color_parameter: true, variant: "diag_down", angle: 0.65,
  },
  zoffy_fx_air_pulse_trail: {
    kind: "trail_motes", output_path: "assets/fx/phase3/zoffy/air_pulse_trail.png", seed: 605202, cell: [64, 56], anchor: [32, 28], frames: 4, ticks: 2, loop: true, palette: ZAP, dedicated_to: "zoffy", color_parameter: true, radius: 14, shards: 6,
  },
  zoffy_fx_air_zap_start: {
    kind: "muzzle_flare", output_path: "assets/fx/phase3/zoffy/air_zap_start.png", seed: 605203, cell: [88, 88], anchor: [44, 44], frames: 4, ticks: 1, loop: false, palette: ZAP_GOLD, dedicated_to: "zoffy", color_parameter: true, radius: 24, rays: 8, cross: true,
  },
  zoffy_fx_absorb_guard: {
    kind: "impact_nova", output_path: "assets/fx/phase3/zoffy/absorb_guard.png", seed: 605204, cell: [104, 104], anchor: [52, 52], frames: 6, ticks: 1, loop: false, palette: RECHARGE_GOLD, dedicated_to: "zoffy", color_parameter: true, variant: "absorb_flash", radius: 34,
  },
  zoffy_fx_recharge_counter_start: {
    kind: "muzzle_flare", output_path: "assets/fx/phase3/zoffy/recharge_counter_start.png", seed: 605205, cell: [80, 80], anchor: [32, 40], frames: 4, ticks: 1, loop: false, palette: RECHARGE_GOLD, dedicated_to: "zoffy", color_parameter: false, radius: 22, rays: 8, cross: true,
  },
  zoffy_fx_crush_charge: {
    kind: "charge_vortex", output_path: "assets/fx/phase3/zoffy/crush_charge.png", seed: 605206, cell: [48, 48], anchor: [24, 24], frames: 4, ticks: 2, loop: false, palette: M87_SOLAR, dedicated_to: "zoffy", color_parameter: true, variant: "solar", radius: 15,
  },
  zoffy_fx_crush_wave: {
    kind: "crush_wave", output_path: "assets/fx/phase3/zoffy/crush_wave.png", seed: 605207, cell: [128, 104], anchor: [12, 52], frames: 6, ticks: [2, 2, 2, 2, 2, 2], loop: false, palette: ZAP, dedicated_to: "zoffy", color_parameter: false,
  },
  zoffy_hit_light: {
    kind: "bullet_impact_nova", output_path: "assets/effects/zoffy/zoffy_hit_light/atlas.png", seed: 605208, cell: [72, 72], anchor: [36, 36], frames: 5, ticks: [1, 2, 2, 1, 1], loop: false, palette: ZAP, dedicated_to: "zoffy", color_parameter: false, ordinary_melee_only: true, radius: 24, rings: 1,
  },
  zoffy_hit_medium: {
    kind: "bullet_impact_nova", output_path: "assets/effects/zoffy/zoffy_hit_medium/atlas.png", seed: 605209, cell: [96, 96], anchor: [48, 48], frames: 6, ticks: [1, 2, 2, 2, 1, 1], loop: false, palette: ZAP_GOLD, dedicated_to: "zoffy", color_parameter: false, ordinary_melee_only: true, radius: 34, rings: 2, bolts: 4,
  },
  zoffy_hit_heavy: {
    kind: "bullet_impact_nova", output_path: "assets/effects/zoffy/zoffy_hit_heavy/atlas.png", seed: 605210, cell: [128, 128], anchor: [64, 64], frames: 8, ticks: [1, 2, 2, 2, 2, 1, 1, 1], loop: false, palette: M87_SOLAR, dedicated_to: "zoffy", color_parameter: false, ordinary_melee_only: true, variant: "solar", radius: 46, cross: true, rings: 3,
  },
  zoffy_hit_guard: {
    kind: "guard_hex", output_path: "assets/effects/zoffy/zoffy_hit_guard/atlas.png", seed: 605211, cell: [80, 80], anchor: [40, 40], frames: 5, ticks: [1, 2, 2, 1, 1], loop: false, palette: GUARD_CYAN, dedicated_to: "zoffy", color_parameter: false, ordinary_melee_only: true, radius: 30, sides: 6,
  },
  zoffy_fx_q_charge_start: {
    kind: "q_outline", output_path: "assets/effects/zoffy/q_charge_192_start/atlas.png", seed: 605212, cell: [208, 208], anchor: [104, 198], frames: 9, ticks: 1, loop: false, palette: ZAP, dedicated_to: "zoffy", color_parameter: true, full_frame: true, fighter: "zoffy", stage: "start",
  },
  zoffy_fx_q_charge: {
    kind: "q_outline", output_path: "assets/effects/zoffy/q_charge_192/atlas.png", seed: 605213, cell: [208, 208], anchor: [104, 198], frames: 12, ticks: 2, loop: true, palette: ZAP, dedicated_to: "zoffy", color_parameter: true, full_frame: true, fighter: "zoffy", stage: "loop",
  },
  zoffy_fx_q_charge_stop: {
    kind: "q_outline", output_path: "assets/effects/zoffy/q_charge_192_stop/atlas.png", seed: 605214, cell: [208, 208], anchor: [104, 198], frames: 9, ticks: 1, loop: false, palette: ZAP, dedicated_to: "zoffy", color_parameter: true, full_frame: true, fighter: "zoffy", stage: "stop",
  },
  ultraman_fx_slash_flight: {
    kind: "sawtooth_disc", output_path: "assets/fx/phase3/ultraman/ultraman_fx_slash_flight.png", seed: 605301, cell: [72, 72], anchor: [36, 36], frames: 4, ticks: 3, loop: true, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: false, emission_anchor: true,
  },
  ultraman_fx_slash_charge: {
    kind: "sawtooth_charge", output_path: "assets/fx/phase3/ultraman/ultraman_fx_slash_charge.png", seed: 605302, cell: [64, 64], anchor: [32, 32], frames: 4, ticks: 2, loop: true, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: false,
  },
  ultraman_fx_slash_trail: {
    kind: "slash_trail", output_path: "assets/fx/phase3/ultraman/ultraman_fx_slash_trail.png", seed: 605303, cell: [64, 56], anchor: [32, 28], frames: 4, ticks: 2, loop: true, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: false,
  },
  ultraman_fx_twin_slash: {
    kind: "twin_sawtooth_disc", output_path: "assets/fx/phase3/ultraman/ultraman_fx_twin_slash.png", seed: 605304, cell: [112, 80], anchor: [56, 40], frames: 4, ticks: 2, loop: true, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: true,
  },
  ultraman_fx_spacium_beam: {
    kind: "specium_beam", output_path: "assets/fx/phase3/ultraman/ultraman_fx_spacium_beam.png", seed: 605305, cell: [448, 96], anchor: [18, 48], frames: 48, ticks: 1, loop: false, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: true, full_frame: true, emission_anchor: true, length: 415,
  },
  ultraman_fx_water_stream: {
    kind: "water_stream", output_path: "assets/fx/phase3/ultraman/ultraman_fx_water_stream.png", seed: 605306, cell: [400, 112], anchor: [16, 56], frames: 32, ticks: 1, loop: false, palette: WATER, dedicated_to: "ultraman", color_parameter: true, full_frame: true, emission_anchor: true, length: 368,
  },
  ultraman_fx_pulse_start: {
    kind: "muzzle_flare", output_path: "assets/fx/phase3/ultraman/ultraman_fx_pulse_start.png", seed: 605307, cell: [64, 56], anchor: [20, 28], frames: 4, ticks: 1, loop: false, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: false, radius: 15, rays: 6,
  },
  ultraman_fx_pulse_flight: {
    kind: "laser_bolt", output_path: "assets/fx/phase3/ultraman/ultraman_fx_pulse_flight.png", seed: 605308, cell: [72, 48], anchor: [42, 24], frames: 6, ticks: 2, loop: true, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: false, emission_anchor: true, authored_orientation: false, scaleX: 0.56, scaleY: 1.1, shiftX: 4,
  },
  ultraman_fx_pulse_trail: {
    kind: "trail_motes", output_path: "assets/fx/phase3/ultraman/ultraman_fx_pulse_trail.png", seed: 605309, cell: [64, 44], anchor: [36, 22], frames: 4, ticks: 2, loop: true, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: false, radius: 12, shards: 5,
  },
  ultraman_fx_arrow_start: {
    kind: "muzzle_flare", output_path: "assets/fx/phase3/ultraman/ultraman_fx_arrow_start.png", seed: 605310, cell: [64, 56], anchor: [20, 28], frames: 4, ticks: 1, loop: false, palette: TELE, dedicated_to: "ultraman", color_parameter: false, radius: 16, rays: 6, cross: true,
  },
  ultraman_fx_arrow_flight: {
    kind: "laser_bolt", output_path: "assets/fx/phase3/ultraman/ultraman_fx_arrow_flight.png", seed: 605311, cell: [80, 48], anchor: [50, 24], frames: 6, ticks: 2, loop: true, palette: TELE, dedicated_to: "ultraman", color_parameter: false, emission_anchor: true, scaleX: 0.64, scaleY: 0.95, shiftX: 5,
  },
  ultraman_fx_arrow_trail: {
    kind: "trail_motes", output_path: "assets/fx/phase3/ultraman/ultraman_fx_arrow_trail.png", seed: 605312, cell: [72, 40], anchor: [42, 20], frames: 4, ticks: 2, loop: true, palette: TELE, dedicated_to: "ultraman", color_parameter: false, radius: 14, shards: 6,
  },
  ultraman_fx_rise_spiral: {
    kind: "rise_spiral", output_path: "assets/fx/phase3/ultraman/ultraman_fx_rise_spiral.png", seed: 605313, cell: [96, 96], anchor: [20, 76], frames: 6, ticks: 3, loop: true, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: false, emission_anchor: true,
  },
  ultraman_fx_catch_ring_flight: {
    kind: "catch_ring_flight", output_path: "assets/fx/phase3/ultraman/ultraman_fx_catch_ring_flight.png", seed: 605314, cell: [128, 128], anchor: [64, 64], frames: 4, ticks: 3, loop: true, palette: RING_GOLD, dedicated_to: "ultraman", color_parameter: false, emission_anchor: true,
  },
  ultraman_catch_ring_form_back: {
    kind: "catch_ring_half", output_path: "assets/effects/ultraman/catch_ring_form_back/atlas.png", seed: 605315, cell: [128, 128], anchor: [64, 125], frames: 4, ticks: 3, loop: false, palette: RING_GOLD, dedicated_to: "ultraman", color_parameter: true, variant: "back",
  },
  ultraman_catch_ring_form_front: {
    kind: "catch_ring_half", output_path: "assets/effects/ultraman/catch_ring_form_front/atlas.png", seed: 605316, cell: [128, 128], anchor: [64, 125], frames: 4, ticks: 3, loop: false, palette: RING_GOLD, dedicated_to: "ultraman", color_parameter: true, variant: "front",
  },
  ultraman_fx_air_catch: {
    kind: "air_catch", output_path: "assets/fx/phase3/ultraman/ultraman_fx_air_catch.png", seed: 605317, cell: [400, 112], anchor: [16, 56], frames: 12, ticks: 1, loop: false, palette: TELE, dedicated_to: "ultraman", color_parameter: true, full_frame: true, emission_anchor: true,
  },
  ultraman_fx_barrier: {
    kind: "barrier", output_path: "assets/fx/phase3/ultraman/ultraman_fx_barrier.png", seed: 605318, cell: [160, 160], anchor: [80, 80], frames: 4, ticks: 3, loop: true, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: false, visible_bounds: [-56, -56, 112, 112], centered_hex: true,
  },
  ultraman_fx_burst_wave: {
    kind: "burst_wave", output_path: "assets/fx/phase3/ultraman/ultraman_fx_burst_wave.png", seed: 605319, cell: [192, 192], anchor: [96, 104], frames: 8, ticks: 2, loop: false, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: false, radius: 74,
  },
  ultraman_fx_crush_charge: {
    kind: "charge_vortex", output_path: "assets/fx/phase3/ultraman/ultraman_fx_crush_charge.png", seed: 605320, cell: [48, 48], anchor: [24, 24], frames: 4, ticks: 2, loop: false, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: true, variant: "solar", radius: 15,
  },
  ultraman_fx_crush_wave: {
    kind: "crush_wave", output_path: "assets/fx/phase3/ultraman/ultraman_fx_crush_wave.png", seed: 605321, cell: [128, 104], anchor: [12, 52], frames: 6, ticks: [2, 2, 2, 2, 2, 2], loop: false, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: false,
  },
  ultraman_hit_light: {
    kind: "bullet_impact_nova", output_path: "assets/fx/phase3/ultraman/ultraman_hit_light.png", seed: 605322, cell: [72, 72], anchor: [36, 36], frames: 5, ticks: [1, 2, 2, 1, 1], loop: false, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: false, ordinary_melee_only: true, radius: 24, rings: 1,
  },
  ultraman_hit_medium: {
    kind: "bullet_impact_nova", output_path: "assets/fx/phase3/ultraman/ultraman_hit_medium.png", seed: 605323, cell: [96, 96], anchor: [48, 48], frames: 6, ticks: [1, 2, 2, 2, 1, 1], loop: false, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: false, ordinary_melee_only: true, radius: 34, rings: 2, bolts: 4,
  },
  ultraman_hit_heavy: {
    kind: "bullet_impact_nova", output_path: "assets/fx/phase3/ultraman/ultraman_hit_heavy.png", seed: 605324, cell: [128, 128], anchor: [64, 64], frames: 8, ticks: [1, 2, 2, 2, 2, 1, 1, 1], loop: false, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: false, ordinary_melee_only: true, variant: "solar", radius: 46, cross: true, rings: 3,
  },
  ultraman_hit_guard: {
    kind: "guard_hex", output_path: "assets/fx/phase3/ultraman/ultraman_hit_guard.png", seed: 605325, cell: [80, 80], anchor: [40, 40], frames: 5, ticks: [1, 2, 2, 1, 1], loop: false, palette: GUARD_CYAN, dedicated_to: "ultraman", color_parameter: false, ordinary_melee_only: true, radius: 30, sides: 8,
  },
  ultraman_fx_q_charge_start: {
    kind: "q_outline", output_path: "assets/fx/phase3/ultraman/ultraman_fx_q_charge_start.png", seed: 605326, cell: [208, 208], anchor: [104, 198], frames: 9, ticks: 1, loop: false, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: true, full_frame: true, fighter: "ultraman", stage: "start",
  },
  ultraman_fx_q_charge: {
    kind: "q_outline", output_path: "assets/fx/phase3/ultraman/ultraman_fx_q_charge.png", seed: 605327, cell: [208, 208], anchor: [104, 198], frames: 12, ticks: 2, loop: true, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: true, full_frame: true, fighter: "ultraman", stage: "loop",
  },
  ultraman_fx_q_charge_stop: {
    kind: "q_outline", output_path: "assets/fx/phase3/ultraman/ultraman_fx_q_charge_stop.png", seed: 605328, cell: [208, 208], anchor: [104, 198], frames: 9, ticks: 1, loop: false, palette: SPECIUM, dedicated_to: "ultraman", color_parameter: true, full_frame: true, fighter: "ultraman", stage: "stop",
  },
  zetton_fx_super1_orb: {
    kind: "plasma_orb", output_path: "assets/fx/phase3/zetton/zetton_fx_super1_orb.png", seed: 605401, cell: [128, 128], anchor: [64, 64], frames: 8, ticks: 2, loop: true, palette: FIRE, dedicated_to: "zetton", color_parameter: true, emission_anchor: true, variant: "heavy", radius: 28, comet: true,
  },
  zetton_fx_wave_beam: {
    kind: "wave_beam", output_path: "assets/fx/phase3/zetton/zetton_fx_wave_beam.png", seed: 605402, cell: [448, 112], anchor: [22, 56], frames: 28, ticks: 1, loop: false, palette: FIRE, dedicated_to: "zetton", color_parameter: true, full_frame: true, emission_anchor: true, length: 410,
  },
  zetton_fx_barrier_wave: {
    kind: "barrier", output_path: "assets/fx/phase3/zetton/zetton_fx_barrier_wave.png", seed: 605403, cell: [112, 160], anchor: [24, 80], frames: 8, ticks: 2, loop: false, palette: FIRE, dedicated_to: "zetton", color_parameter: true, visible_bounds: [-8, -60, 88, 120],
  },
  zetton_fx_absorb_barrier: {
    kind: "charge_vortex", output_path: "assets/fx/phase3/zetton/zetton_fx_absorb_barrier.png", seed: 605404, cell: [160, 160], anchor: [80, 80], frames: 4, ticks: 3, loop: true, palette: FIRE, dedicated_to: "zetton", color_parameter: false, variant: "absorb", radius: 54,
  },
  zetton_shield_push: {
    kind: "shield_push", output_path: "assets/effects/zetton/shield_push/atlas.png", seed: 605405, cell: [96, 96], anchor: [48, 48], frames: 4, ticks: 3, loop: false, palette: FIRE, dedicated_to: "zetton", color_parameter: true,
  },
  zetton_fx_multi_bolt: {
    kind: "laser_bolt", output_path: "assets/fx/phase3/zetton/zetton_fx_multi_bolt.png", seed: 605406, cell: [160, 96], anchor: [36, 48], frames: 8, ticks: 2, loop: true, palette: FIRE, dedicated_to: "zetton", color_parameter: true, emission_anchor: true, variant: "multi3",
  },
  zetton_fx_burst_wave: {
    kind: "burst_wave", output_path: "assets/fx/phase3/zetton/zetton_fx_burst_wave.png", seed: 605407, cell: [192, 192], anchor: [96, 104], frames: 8, ticks: 2, loop: false, palette: FIRE, dedicated_to: "zetton", color_parameter: true, radius: 74,
  },
  zetton_fx_crush_charge: {
    kind: "charge_vortex", output_path: "assets/fx/phase3/zetton/zetton_fx_crush_charge.png", seed: 605408, cell: [56, 56], anchor: [28, 28], frames: 4, ticks: 2, loop: false, palette: FIRE, dedicated_to: "zetton", color_parameter: true, variant: "solar", radius: 18,
  },
  zetton_fx_crush_wave: {
    kind: "crush_wave", output_path: "assets/fx/phase3/zetton/zetton_fx_crush_wave.png", seed: 605409, cell: [144, 120], anchor: [18, 60], frames: 6, ticks: [2, 2, 2, 2, 2, 2], loop: false, palette: FIRE, dedicated_to: "zetton", color_parameter: false,
  },
  zetton_hit_light: {
    kind: "bullet_impact_nova", output_path: "assets/fx/phase3/zetton/zetton_hit_light.png", seed: 605410, cell: [72, 72], anchor: [36, 36], frames: 5, ticks: [1, 2, 2, 1, 1], loop: false, palette: FIRE, dedicated_to: "zetton", color_parameter: false, ordinary_melee_only: true, radius: 24, rings: 1,
  },
  zetton_hit_medium: {
    kind: "bullet_impact_nova", output_path: "assets/fx/phase3/zetton/zetton_hit_medium.png", seed: 605411, cell: [96, 96], anchor: [48, 48], frames: 6, ticks: [1, 2, 2, 2, 1, 1], loop: false, palette: FIRE, dedicated_to: "zetton", color_parameter: false, ordinary_melee_only: true, radius: 34, rings: 2, bolts: 4,
  },
  zetton_hit_heavy: {
    kind: "bullet_impact_nova", output_path: "assets/fx/phase3/zetton/zetton_hit_heavy.png", seed: 605412, cell: [128, 128], anchor: [64, 64], frames: 8, ticks: [1, 2, 2, 2, 2, 1, 1, 1], loop: false, palette: FIRE, dedicated_to: "zetton", color_parameter: false, ordinary_melee_only: true, variant: "solar", radius: 46, cross: true, rings: 3,
  },
  zetton_hit_guard: {
    kind: "guard_hex", output_path: "assets/fx/phase3/zetton/zetton_hit_guard.png", seed: 605413, cell: [80, 80], anchor: [40, 40], frames: 5, ticks: [1, 2, 2, 1, 1], loop: false, palette: RING_GOLD, dedicated_to: "zetton", color_parameter: false, ordinary_melee_only: true, radius: 30, sides: 6,
  },
  zetton_fx_q_charge_start: {
    kind: "q_outline", output_path: "assets/fx/phase3/zetton/zetton_fx_q_charge_start.png", seed: 605414, cell: [256, 256], anchor: [128, 248], frames: 9, ticks: 1, loop: false, palette: FIRE, dedicated_to: "zetton", color_parameter: true, full_frame: true, fighter: "zetton", stage: "start",
  },
  zetton_fx_q_charge: {
    kind: "q_outline", output_path: "assets/fx/phase3/zetton/zetton_fx_q_charge.png", seed: 605415, cell: [256, 256], anchor: [128, 248], frames: 12, ticks: 2, loop: true, palette: FIRE, dedicated_to: "zetton", color_parameter: true, full_frame: true, fighter: "zetton", stage: "loop",
  },
  zetton_fx_q_charge_stop: {
    kind: "q_outline", output_path: "assets/fx/phase3/zetton/zetton_fx_q_charge_stop.png", seed: 605416, cell: [256, 256], anchor: [128, 248], frames: 9, ticks: 1, loop: false, palette: FIRE, dedicated_to: "zetton", color_parameter: true, full_frame: true, fighter: "zetton", stage: "stop",
  },
  impact_light: {
    kind: "bullet_impact_nova", output_path: "assets/effects/shared/impact_light/sprite-sheet-alpha.png", seed: 605501, cell: [128, 128], anchor: [64, 64], frames: 3, ticks: 2, loop: false, palette: IMPACT_WARM, dedicated_to: null, color_parameter: true, radius: 38, rings: 2,
  },
  impact_heavy: {
    kind: "bullet_impact_nova", output_path: "assets/effects/shared/impact_heavy/sprite-sheet-alpha.png", seed: 605502, cell: [128, 128], anchor: [64, 64], frames: 3, ticks: 2, loop: false, palette: IMPACT_WARM, dedicated_to: null, color_parameter: true, variant: "solar", radius: 50, cross: true, rings: 3,
  },
  impact_guard: {
    kind: "guard_hex", output_path: "assets/effects/shared/impact_light/variants/guard.png", seed: 605503, cell: [128, 128], anchor: [64, 64], frames: 3, ticks: 2, loop: false, palette: GUARD_CYAN, dedicated_to: null, color_parameter: true, radius: 44, sides: 6,
  },
  impact_feedback_light: {
    kind: "bullet_impact_nova", output_path: "assets/effects/shared/impact_feedback_light/atlas.png", seed: 605504, cell: [64, 64], anchor: [32, 32], frames: 4, ticks: [1, 2, 1, 1], loop: false, palette: IMPACT_WARM, dedicated_to: null, color_parameter: false, ordinary_melee_only: true, radius: 22, rings: 1,
  },
  impact_feedback_heavy: {
    kind: "bullet_impact_nova", output_path: "assets/effects/shared/impact_feedback_heavy/atlas.png", seed: 605505, cell: [64, 64], anchor: [32, 32], frames: 4, ticks: [1, 2, 2, 1], loop: false, palette: IMPACT_WARM, dedicated_to: null, color_parameter: false, ordinary_melee_only: true, variant: "solar", radius: 24, cross: true, rings: 2,
  },
  impact_feedback_crush: {
    kind: "bullet_impact_nova", output_path: "assets/effects/shared/impact_feedback_crush/atlas.png", seed: 605506, cell: [64, 64], anchor: [32, 32], frames: 4, ticks: [1, 2, 2, 2], loop: false, palette: FIRE, dedicated_to: null, color_parameter: false, ordinary_melee_only: true, variant: "supernova", radius: 25, cross: true, rings: 2,
  },
  beam_start: {
    kind: "muzzle_flare", output_path: "assets/effects/shared/beam_start/sprite-sheet-alpha.png", seed: 605507, cell: [128, 128], anchor: [46, 64], frames: 4, ticks: 4, loop: false, palette: SPECIUM, dedicated_to: null, color_parameter: true, radius: 34, rays: 8, cross: true,
  },
  beam_hit: {
    kind: "bullet_impact_nova", output_path: "assets/effects/shared/beam_hit/sprite-sheet-alpha.png", seed: 605508, cell: [64, 64], anchor: [36, 32], frames: 4, ticks: 4, loop: false, palette: IMPACT_WARM, dedicated_to: null, color_parameter: true, radius: 24, rings: 2,
  },
  crush_charge_pulse: {
    kind: "charge_vortex", output_path: "assets/effects/shared/crush_charge_pulse/atlas.png", seed: 605509, cell: [64, 64], anchor: [32, 32], frames: 4, ticks: [1, 2, 2, 2], loop: false, palette: IMPACT_WARM, dedicated_to: null, color_parameter: true, variant: "solar", radius: 22,
  },
  special_arrow: {
    kind: "laser_bolt", output_path: "assets/effects/shared/arrow/atlas.png", seed: 605510, cell: [64, 64], anchor: [32, 32], frames: 4, ticks: 3, loop: true, palette: ZAP, dedicated_to: null, color_parameter: true, scaleX: 0.5, scaleY: 0.9, shiftX: 4,
  },
  special_spiral: {
    kind: "charge_vortex", output_path: "assets/effects/shared/spiral/atlas.png", seed: 605511, cell: [96, 96], anchor: [48, 48], frames: 4, ticks: 3, loop: true, palette: ZAP, dedicated_to: null, color_parameter: true, variant: "absorb", radius: 34,
  },
  special_rings: {
    kind: "rings_orbit", output_path: "assets/effects/shared/rings/atlas.png", seed: 605512, cell: [128, 128], anchor: [64, 64], frames: 4, ticks: 3, loop: true, palette: RING_GOLD, dedicated_to: null, color_parameter: true,
  },
  special_barrier: {
    kind: "barrier", output_path: "assets/effects/shared/barrier/atlas.png", seed: 605513, cell: [160, 160], anchor: [80, 80], frames: 4, ticks: 3, loop: true, palette: ZAP, dedicated_to: null, color_parameter: true, visible_bounds: [-56, -56, 112, 112], centered_hex: true,
  },
  special_teleport: {
    kind: "teleport", output_path: "assets/effects/shared/teleport/atlas.png", seed: 605514, cell: [192, 192], anchor: [96, 96], frames: 4, ticks: 3, loop: false, palette: TELE, dedicated_to: null, color_parameter: true,
  },
};

function statusChillFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const phase = index / recipe.frames;
  const target = blank(w, h);
  const layer = renderCanvas(w, h, p => {
    const C = fit(recipe.palette, 7);
    const R = new Rng(recipe.seed);
    // Soft continuous cold vapor hugging feet & lower legs
    for (let m = 0; m < 10; m++) {
      const a = phase * TAU + m * 0.7;
      const mx = ax + Math.cos(a) * R.range(6, 22);
      const my = ay - 8 + Math.sin(a * 2) * 3 - (m % 3) * 4;
      p.disc(clamp(mx, 16, w - 17), clamp(my, 20, ay - 5), R.range(5, 9), C[3 + (m % 2)], (dd) => 0.34 * (1 - dd * dd));
    }
    const spikes = [
      [ax - 24, ay - 4, 15, 5, -4], [ax - 12, ay - 3, 21, 6, -2],
      [ax + 12, ay - 3, 22, 6, 2], [ax + 24, ay - 4, 14, 5, 4],
    ];
    spikes.forEach(([sx, sy, sh, sw, lean], i) => {
      crystal(p, sx, sy, sh, sw, lean, recipe.palette, { a: 0.94, glint: (phase + i * 0.23) % 1 });
    });
    for (let k = 0; k < 12; k++) {
      const baseA = R.range(0, TAU), radX = R.range(15, 29);
      const ang = baseA + phase * TAU, rise = ((phase + k * 0.11) % 1) * 32;
      const sx = clamp(ax + Math.cos(ang) * radX, 14, w - 15);
      const sy = clamp(ay - 20 - (k % 6) * 19 - rise * 0.4, 16, ay - 12);
      const arm = k % 3 === 0 ? 3 : 2;
      sparkle(p, sx, sy, arm, k % 2 === 0 ? WHITE : C[5], C[3], 0.75);
    }
  });
  for (let y = 5; y < h - 5; y++) {
    for (let x = 5; x < w - 5; x++) {
      const i = (y * w + x) * 4;
      if (layer.data[i + 3]) over(target, x, y, layer.data.subarray(i, i + 4), 1);
    }
  }
  return target;
}

function pulseBoltFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const phase = index / recipe.frames;
  const C = fit(recipe.palette, 7);
  const R = new Rng(recipe.seed + index * 19);
  return renderCanvas(w, h, p => {
    // Crisp forward-facing energy core (nose around ax+24, compact flickering tail stopping near ax-10)
    p.ellipse(ax + 12, ay, 18, 7.5, C[2], 0.7);
    p.ellipse(ax + 14, ay, 15, 6.0, C[4], 0.92);
    p.ellipse(ax + 17, ay, 11, 4.2, C[5], 0.98);
    p.ellipse(ax + 19, ay, 7, 2.6, WHITE, 1);
    p.beam(ax - 7, ay, ax + 16, ay, 4.5, (u, v) => v < 0.35 ? WHITE : C[4], u => 0.35 + 0.65 * u);
    // Shimmering wake streaks tapering backward without blocky right-side edge artifacts
    for (let k = 0; k < 5; k++) {
      const frac = (phase + k * 0.23) % 1;
      const tx = ax + 6 - frac * 14;
      const ty = ay + (k - 2) * 2.2;
      const len = 4 + R.range(0, 4);
      p.line(tx - len, ty, tx, ty, k % 2 === 0 ? C[5] : C[3], 1 - frac * 0.7);
    }
    sparkle(p, ax + 22, ay, 3 + (index % 2), WHITE, C[4], 0.85);
  });
}

function muzzleFlareFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const k = 1 - index / recipe.frames;
  const radCap = Math.min(recipe.radius, Math.min(ax, w - ax, ay, h - ay) - 7);
  const fx = Math.max(radCap + 8, ax), fy = clamp(ay, radCap + 8, h - radCap - 8);
  return renderCanvas(w, h, p => {
    const r = Math.min(recipe.radius, Math.min(fx, w - fx, fy, h - fy) - 6) * (0.45 + 0.55 * (index / Math.max(1, recipe.frames - 1)));
    p.ring(fx, fy, Math.max(4, r), Math.max(1.5, 3 * k), index === 0 ? WHITE : C[4], k * 0.95);
    flare(p, fx, fy, Math.max(6, Math.min(recipe.radius * (0.65 + 0.45 * k), fx - 7, w - fx - 8, fy - 7, h - fy - 7)), k, recipe.palette);
    if (recipe.cross) {
      const arm = Math.min(recipe.radius, Math.min(fx, w - fx, fy, h - fy) - 8) * (0.75 + 0.25 * Math.sin(index * 1.1));
      p.line(cIn(fx - arm * 0.8, w), fy, cIn(fx + arm * 1.25, w), fy, u => Math.abs(u - 0.4) < 0.3 ? WHITE : C[5], k);
      p.line(fx, cIn(fy - arm * 1.15, h), fx, cIn(fy + arm * 1.15, h), u => Math.abs(u - 0.5) < 0.35 ? WHITE : C[5], k);
      p.line(cIn(fx - arm * 0.55, w), cIn(fy - arm * 0.55, h), cIn(fx + arm * 0.55, w), cIn(fy + arm * 0.55, h), C[4], k * 0.7);
      p.line(cIn(fx - arm * 0.55, w), cIn(fy + arm * 0.55, h), cIn(fx + arm * 0.55, w), cIn(fy - arm * 0.55, h), C[4], k * 0.7);
    }
    p.circle(fx, fy, Math.max(1.5, 5.5 * k), WHITE, 1);
    sparkle(p, fx, fy, Math.max(2, Math.round(6 * k)), WHITE, C[4], 0.8 * k);
  });
}

async function speciumBeamFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const beam = await source('arcane/arcane-beam', recipe.seed, recipe.palette);
  const pixels = frameAt(beam, (index / recipe.frames) * 1.1);
  const env = [0.75, 1.0, 1.05, 1.0, 1.0, 0.96, 0.92, 0.84, 0.58, 0.32][index] ?? 0.5;
  const reach = index === 0 ? Math.min(195, recipe.length) : Math.min(recipe.length, w - ax - 10);
  const target = blank(w, h);
  for (let y = 6; y < h - 6; y++) {
    for (let x = ax - 8; x <= ax + reach + 10 && x < w - 5; x++) {
      const dx = x - ax, dy = y - ay;
      if (Math.abs(dy) > 10 * env + 3) continue;
      let u = dx < 12 ? dx : dx > reach - 12 ? 168 - (reach - dx) : 12 + ((dx - 12) % 144);
      const sx = clamp(Math.round(41 + u), 0, beam.w - 1);
      const sy = clamp(Math.round(60 + dy / Math.max(0.35, 0.95 * env)), 0, beam.h - 1);
      const i = (sy * beam.w + sx) * 4;
      if (pixels[i + 3]) over(target, x, y, pixels.subarray(i, i + 4), env);
    }
  }
  const tokusatsu = renderCanvas(w, h, p => {
    const coreH = Math.max(2, 9.5 * env);
    p.beam(ax, ay, ax + reach, ay, coreH, (u, v) => {
      if (v < 0.34) return WHITE;
      if (v < 0.62) return C[5];
      if (v < 0.86) return C[4];
      return C[3];
    }, env);
    // Dazzling Tokusatsu vertical/diagonal Specium crackling sparks & cross-stars along shaft
    const r = new Rng(recipe.seed + index * 97);
    const sparkCount = Math.round(32 * env);
    for (let s = 0; s < sparkCount; s++) {
      const sx = ax + r.range(4, reach - 6);
      const side = r.chance(0.5) ? 1 : -1;
      const baseY = ay + side * r.range(2, 6 * env);
      const dx = r.range(-3, 5);
      const dy = side * r.range(7, 22 * env + 4);
      p.line(sx, baseY, sx + dx, clamp(ay + dy, 8, h - 9), s % 3 === 0 ? WHITE : C[5], 0.95);
      if (s % 5 === 0) sparkle(p, sx + dx * 0.4, clamp(ay + dy * 0.65, 10, h - 11), 2, WHITE, C[4], 0.65);
    }
    // Signature vertical Specium cross-star at the upright knife-edge hand
    flare(p, ax + 1, ay, 16 * env + 4, env, recipe.palette);
    p.line(ax + 1, ay - 24 * env, ax + 1, ay + 24 * env, u => Math.abs(u - 0.5) < 0.3 ? WHITE : C[5], env);
    p.circle(ax + 1, ay, 4.5 * env, WHITE, 1);
    sparkle(p, ax + reach, ay, Math.max(2, Math.round(6 * env)), WHITE, C[4], 0.8 * env);
  });
  for (let y = 4; y < h - 4; y++) {
    for (let x = 4; x < w - 4; x++) {
      const i = (y * w + x) * 4;
      if (tokusatsu.data[i + 3]) over(target, x, y, tokusatsu.data.subarray(i, i + 4), 1);
    }
  }
  return target;
}

function zapLightningBeamFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const fade = index < 2 ? 0.92 : index > 21 ? clamp((26 - index) / 4.5, 0.25, 1) : 1.0;
  const reach = index === 0 ? 190 : index === 1 ? 315 : Math.min(recipe.length, w - ax - 8);
  const r = new Rng(recipe.seed + Math.floor(index / 2) * 131 + (index % 2) * 17);
  return renderCanvas(w, h, p => {
    // High-voltage cobalt-violet outer aura & bright golden-white plasma core (unmistakably Z-Lightning)
    p.beam(ax, ay, ax + reach - 12, ay, 11.5 * fade, (u, v) => {
      const taper = 1 - Math.max(0, u - 0.92) * 8;
      if (v > taper) return 0;
      return v < 0.34 ? WHITE : v < 0.62 ? C[5] : v < 0.84 ? C[4] : C[2];
    }, fade);
    // Pulsing electric voltage shock rings snapping down the discharge axis
    const step = 62;
    const offset = (index * 15) % step;
    for (let rx = ax + 24 + offset; rx < ax + reach - 14; rx += step) {
      const ry = 13 + ((Math.round(rx) + index * 3) % 5);
      p.ellipse(rx, ay, 4.5, ry * fade, C[4], 0.36 * fade);
      p.ring(rx, ay, ry * 0.72 * fade, 1.5, index % 2 === 0 ? C[5] : C[3], 0.78 * fade);
    }
    // Bold braided jagged lightning paths with sharp high-voltage forks
    for (const off of [-10, 0, 10]) {
      const mainPts = bolt(r, ax + 2, ay + off * 0.55, ax + reach - 2, ay + off * 0.35, { jag: 0.065, depth: 5 })
        .map(([px, py]) => [clamp(px, 6, w - 7), clamp(py, 10, h - 11)]);
      drawArcPoly(p, mainPts, [off === 0 ? WHITE : C[5], C[3]], off === 0 ? 2 : 1);
      const branchPaths = forks(r, mainPts, { count: 6, len: 30, jag: 0.32, spread: 0.95 })
        .map(path => path.map(([px, py]) => [clamp(px, 6, w - 7), clamp(py, 8, h - 9)]));
      for (const br of branchPaths) drawArcPoly(p, br, [C[5], C[2]], 1);
    }
    for (let s = 0; s < 20; s++) {
      const sx = clamp(ax + r.range(10, reach - 8), 8, w - 9);
      const sy = clamp(ay + r.range(-24, 24), 10, h - 11);
      sparkle(p, sx, sy, r.chance(0.42) ? 3 : 2, s % 2 === 0 ? WHITE : C[5], C[3], 0.88 * fade);
    }
    flare(p, ax + 2, ay, 13 * fade, fade, recipe.palette);
    p.circle(ax + 2, ay, 5 * fade, WHITE, 1);
  });
}

function mistFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const phase = index / recipe.frames;
  if (recipe.kind === 'mist_projectile') {
    const C = fit(recipe.palette, 7);
    const R = new Rng(recipe.seed);
    return renderCanvas(w, h, p => {
      // Swirling dense cryogenic blizzard vortex + diamond ice crystals (zero stripes, zero grounded tents)
      for (let i = 0; i < 22; i++) {
        const ang = (i / 22) * TAU + phase * TAU * (i % 2 === 0 ? 1 : -0.5);
        const rx = 10 + (i % 4) * 6, ry = 7 + (i % 3) * 4;
        const cx = ax - 2 + Math.cos(ang) * rx;
        const cy = ay + Math.sin(ang) * ry;
        const rad = 7 + (i % 3) * 3.5;
        p.disc(cx, cy, rad, i % 3 === 0 ? C[5] : i % 3 === 1 ? C[4] : C[3], (dd) => 0.42 * (1 - dd * dd));
      }
      p.disc(ax + 3, ay, 14, WHITE, (dd) => 0.48 * (1 - dd * dd));
      for (let k = 0; k < 7; k++) {
        const a = (k / 7) * TAU + phase * TAU;
        const cx = clamp(ax + Math.cos(a) * R.range(9, 25), 14, w - 15);
        const cy = clamp(ay + Math.sin(a) * R.range(7, 17), 12, h - 13);
        diamondCrystal(p, cx, cy, 4 + (k % 2), 6 + (k % 2), recipe.palette, (phase + k * 0.2) % 1);
        sparkle(p, cx - 2, cy - 2, 2, WHITE, C[4], 0.8);
      }
    });
  }
  // Dual-palm Ultra Frost billowing cryogenic jet pouring smoothly from upper (ax, ay-12) and lower (ax+8, ay+15) palms
  const C = fit(recipe.palette, 7);
  const env = [0.48, 0.78, 1.0, 1.0, 1.0, 1.0, 1.0, 0.96, 0.88, 0.72, 0.54, 0.36][index] ?? 0.5;
  const maxDx = Math.min(recipe.max_reach - 22, 118 * env + 8);
  return renderCanvas(w, h, p => {
    const streams = [
      { ox: 0, oy: -12, tilt: 0.08 },
      { ox: 7, oy: 15, tilt: -0.04 },
    ];
    // Continuous dense overlapping cloud plumes (26 steps along jet) eliminating vertical striping
    const plumes = 26;
    for (const st of streams) {
      for (let i = 0; i < plumes; i++) {
        const u = ((i / plumes) + phase) % 1;
        const dx = st.ox + u * maxDx;
        const spreadY = 3.5 + u * 16;
        const wobble = Math.sin(u * TAU * 2 + st.oy) * 3.5;
        const cy = ay + st.oy * (1 - u * 0.45) + u * st.tilt * 24 + wobble;
        const cx = clamp(ax + dx, 10, w - 12);
        const rad = 6 + u * 13 * env;
        const fadeU = clamp((1 - Math.max(0, u - 0.78) / 0.22) * (0.65 + 0.35 * Math.min(1, u * 5)), 0, 1);
        for (const laneOff of [-0.55, 0, 0.55]) {
          const py = clamp(cy + laneOff * spreadY, 10, h - 11);
          const col = u < 0.28 ? C[5] : laneOff === 0 ? C[4] : C[3];
          p.disc(cx, py, rad * (laneOff === 0 ? 1.05 : 0.8), col, (dd) => 0.36 * fadeU * env * (1 - dd * dd));
        }
      }
      // Bright cryogenic jet core from each palm
      p.beam(ax + st.ox, ay + st.oy, ax + Math.min(maxDx, 52 * env), ay + st.oy * 0.7, 7.5 * env,
        (u, v) => v < 0.4 ? WHITE : v < 0.75 ? C[5] : C[4],
        u => (1 - u * 0.65) * env);
    }
    // Streaming ice shards, freezing needles & sparkles surging forward from both palms
    const R = new Rng(recipe.seed + index * 43);
    for (let s = 0; s < 24; s++) {
      const isUpper = s % 2 === 0;
      const frac = ((s * 0.13 + phase) % 1);
      const sx = clamp(ax + 4 + frac * Math.max(20, maxDx - 10), 10, w - 14);
      const startY = isUpper ? ay - 12 : ay + 15;
      const spreadY = (isUpper ? -1 : 1) * frac * 14 + R.range(-10, 10) * frac;
      const sy = clamp(startY * (1 - frac * 0.45) + ay * frac * 0.45 + spreadY, 10, h - 11);
      if (s % 4 === 0) {
        diamondCrystal(p, sx, sy, 4.5, 2.8, recipe.palette, (frac + phase) % 1);
      } else {
        const len = R.range(5, 11);
        p.line(sx, sy, Math.min(w - 10, sx + len), sy + R.range(-1.5, 1.5), s % 3 === 0 ? WHITE : C[5], 0.95 * env);
        if (s % 3 === 0) sparkle(p, sx + len * 0.4, sy, 2, WHITE, C[4], 0.75 * env);
      }
    }
  });
}

function frostImpactFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const k = 1 - index / recipe.frames;
  const C = fit(recipe.palette, 7);
  const R = new Rng(recipe.seed);
  return renderCanvas(w, h, p => {
    const prog = index / Math.max(1, recipe.frames - 1);
    for (let m = 0; m < 8; m++) {
      const a = (m / 8) * TAU + prog * 1.4;
      const dist = 4 + prog * 18;
      p.disc(clamp(ax + Math.cos(a) * dist, 14, w - 15), clamp(ay + Math.sin(a) * dist, 14, h - 15), 11 * k + 4, m % 2 ? C[4] : C[3], (dd) => 0.42 * k * (1 - dd * dd));
    }
    if (index < 5) p.ring(ax, ay, 8 + prog * 28, Math.max(1.5, 3.2 * k), index < 2 ? WHITE : C[4], k);
    for (let i = 0; i < 12; i++) {
      const ang = (i / 12) * TAU + R.range(-0.12, 0.12);
      const dist = 5 + prog * R.range(18, 30);
      const cx = clamp(ax + Math.cos(ang) * dist, 12, w - 13);
      const cy = clamp(ay + Math.sin(ang) * dist, 12, h - 13);
      if (i % 2 === 0) diamondCrystal(p, cx, cy, 4 * k + 2, 5 * k + 2, recipe.palette, prog);
      else sparkle(p, cx, cy, Math.max(1, Math.round(3 * k)), WHITE, C[5], k);
    }
  });
}

async function beamFrame(recipe, index) {
  const target = blank(...recipe.cell);
  const beam = await source('arcane/arcane-beam', recipe.seed, recipe.palette);
  const pixels = frameAt(beam, index / recipe.frames * 1.2);
  const norm = Math.hypot(...recipe.direction), cos = recipe.direction[0] / norm, sin = recipe.direction[1] / norm;
  const envelope = [0.45, 0.75, 1, 1, 1, 0.85, 0.6, 0.35][index];
  for (let y = 0; y < target.height; y++) {
    for (let x = 0; x < target.width; x++) {
      const dx = x - recipe.anchor[0], dy = y - recipe.anchor[1];
      const along = dx * cos + dy * sin, across = -dx * sin + dy * cos;
      if (along < -8 || along > recipe.length || Math.abs(across) > recipe.half_width * envelope + 3) continue;
      // Native body tiles are composed offline; neither Godot nor the clip scales.
      let u;
      if (along < 12) u = along;
      else if (along > recipe.length - 12) u = 168 - (recipe.length - along);
      else u = 12 + ((Math.floor(along) - 12) % 144);
      const sx = clamp(Math.round(41 + u), 0, beam.w - 1);
      const sy = clamp(Math.round(60 + across / (1.1 * envelope)), 0, beam.h - 1);
      const i = (sy * beam.w + sx) * 4;
      const end = clamp((recipe.length - along + 1) / 5, 0, 1);
      over(target, x, y, pixels.subarray(i, i + 4), end);
    }
  }
  return target;
}

async function barrierFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const target = blank(w, h);
  const beam = await source('arcane/arcane-beam', recipe.seed, recipe.palette);
  const pixels = frameAt(beam, index / recipe.frames * 1.2);
  const vertices = [[37, -56], [73, -32], [73, 31], [37, 55], [0, 31], [0, -32]];
  const insideHex = (px, py) => {
    for (let i = 0; i < vertices.length; i++) {
      const a = vertices[i], b = vertices[(i + 1) % vertices.length];
      if ((b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0]) < 0) return false;
    }
    return true;
  };
  const C = fit(recipe.palette, 7);
  const phase = index / recipe.frames;
  const inner = renderCanvas(w, h, p => {
    const r = new Rng(recipe.seed + index * 29);
    // Translucent cyan energy field + hexagonal honeycomb sub-cells
    for (let cy = -40; cy <= 40; cy += 22) {
      for (let cx = 14; cx <= 60; cx += 20) {
        const jx = ax + cx + ((Math.round((cy + 40) / 22) % 2) ? 9 : 0);
        const jy = ay + cy;
        p.disc(jx, jy, 11, C[3], dd => 0.34 * (1 - dd * dd));
        for (let e = 0; e < 6; e++) {
          const a0 = (e / 6) * TAU, a1 = ((e + 1) / 6) * TAU;
          p.line(jx + Math.cos(a0) * 9, jy + Math.sin(a0) * 9, jx + Math.cos(a1) * 9, jy + Math.sin(a1) * 9, C[4], 0.72);
        }
      }
    }
    // Sweeping upward specular sheen band
    const sweepY = 50 - phase * 100;
    p.line(ax + 3, ay + sweepY, ax + 70, ay + sweepY - 12, WHITE, 0.9);
    p.line(ax + 3, ay + sweepY + 3, ax + 70, ay + sweepY - 9, C[5], 0.75);
    // Internal crackling arc & glowing rim nodes
    const arcPts = bolt(r, ax + 12, ay - 30 + (index % 3) * 8, ax + 62, ay + 24 - (index % 2) * 10, { jag: 0.14, depth: 3 })
      .map(([px, py]) => [clamp(px, ax + 5, ax + 68), clamp(py, ay - 46, ay + 46)]);
    drawArcPoly(p, arcPts, [WHITE, C[4]], 1);
    for (let vi = 0; vi < vertices.length; vi++) {
      const [vx, vy] = vertices[vi];
      sparkle(p, ax + vx, ay + vy, vi === index % 6 ? 3 : 2, WHITE, C[5], 0.9);
    }
  });
  const [bx, by, bw, bh] = recipe.visible_bounds;
  for (let y = 0; y < target.height; y++) {
    for (let x = 0; x < target.width; x++) {
      const px = x - ax, py = y - ay;
      if (px < bx || px >= bx + bw || py < by || py >= by + bh) continue;
      if (insideHex(px, py)) {
        const ii = (y * w + x) * 4;
        if (inner.data[ii + 3]) over(target, x, y, inner.data.subarray(ii, ii + 4), 0.92);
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
  return target;
}

function m87SuperBeamFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const env = index === 0 ? 0.55 : index === 1 ? 0.85 : index < 27 ? 1.0 : clamp((36 - index) / 9.5, 0.25, 1.0);
  const reach = index === 0 ? 190 : index === 1 ? 340 : index === 2 ? 470 : Math.min(recipe.length, w - ax - 12);
  const r = new Rng(recipe.seed + Math.floor(index / 2) * 73 + (index % 2) * 19);
  const frame = renderCanvas(w, h, p => {
    const pulse = 1 + 0.08 * Math.sin(index * 0.9);
    const outerRadius = clamp(25 * env * pulse, 5, Math.floor(h / 2) - 10);
    const xEnd = ax + Math.max(40, reach - Math.ceil(outerRadius) - 1);
    // Colossal azure/sapphire thermal sheath + blazing white-gold 870,000-degree core
    p.beam(ax + 4, ay, xEnd, ay, outerRadius, (u, v) => {
      const tipTaper = 1 - Math.max(0, u - 0.94) * 10;
      if (v > tipTaper) return 0;
      if (v < 0.30) return WHITE;
      if (v < 0.48) return C[5];
      if (v < 0.68) return C[4];
      if (v < 0.86) return C[3];
      return C[2];
    }, env);
    // Swirling golden-white & cyan helix ribbons racing down the beam body
    for (const dir of [-1, 1]) {
      const pts = [];
      for (let s = 0; s <= 28; s++) {
        const u = s / 28;
        const sx = clamp(ax + u * (reach - 4), 6, ax + reach);
        const sy = clamp(ay + dir * Math.sin(u * 14 - index * 0.95) * (outerRadius * 0.72), 8, h - 9);
        pts.push([sx, sy]);
      }
      drawArcPoly(p, pts, [dir > 0 ? WHITE : C[5], C[3]], 1);
    }
    // Rapidly advancing concentric elliptical shockwave rings across 560px reach
    const spacing = 84;
    const scroll = (index * 24) % spacing;
    for (let rx = ax + 24 + scroll; rx < ax + reach - 14; rx += spacing) {
      const ry = clamp((outerRadius + 8) * env, 8, Math.floor(h / 2) - 8);
      p.ellipse(rx, ay, 7.5, ry, C[4], 0.34 * env);
      p.line(rx, ay - ry, rx + 3, ay - ry * 0.45, WHITE, 0.88 * env);
      p.line(rx + 3, ay - ry * 0.45, rx + 3, ay + ry * 0.45, C[5], 0.92 * env);
      p.line(rx + 3, ay + ry * 0.45, rx, ay + ry, WHITE, 0.88 * env);
    }
    // Radiating thermal sparks along the boundary sheath (kept strictly <= ax + reach)
    for (let k = 0; k < 28; k++) {
      const sx = clamp(ax + r.range(6, reach - 8), 8, ax + reach - 2);
      const side = k % 2 === 0 ? -1 : 1;
      const sy = clamp(ay + side * r.range(outerRadius * 0.4, outerRadius + 10), 8, h - 9);
      sparkle(p, sx, sy, k % 3 === 0 ? 3 : 2, k % 2 === 0 ? WHITE : C[5], C[4], 0.85 * env);
    }
    // Signature vertical-horizontal solar flare cross at Zoffy right palm
    const flareR = clamp(Math.round(28 * env), 8, Math.floor(h / 2) - 8);
    flare(p, ax + 2, ay, flareR * 0.65, env, recipe.palette);
    p.line(ax + 2, clamp(ay - flareR * 1.15, 7, h - 8), ax + 2, clamp(ay + flareR * 1.15, 7, h - 8), u => Math.abs(u - 0.5) < 0.32 ? WHITE : C[5], env);
    p.circle(ax + 2, ay, Math.max(3, 8 * env), WHITE, 1);
  });
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (x < 5 || x >= w - 5 || y < 5 || y >= h - 5 || x > ax + recipe.length) {
        frame.data.fill(0, (y * w + x) * 4, (y * w + x) * 4 + 4);
      }
    }
  }
  return frame;
}

function chargeVortexFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const phase = index / recipe.frames;
  const R = recipe.radius ?? 36;
  const rng = new Rng(recipe.seed + index * 23);
  return renderCanvas(w, h, p => {
    const coreR = 5 + 3 * Math.sin(phase * TAU);
    p.disc(ax, ay, Math.min(R * 0.52, Math.floor(Math.min(w, h) / 2) - 10), C[3], dd => 0.48 * (1 - dd * dd));
    if (recipe.variant === 'lightning') {
      p.ring(ax, ay, R * (0.85 - 0.25 * phase), 2, C[4], 0.82);
      for (let i = 0; i < 4; i++) {
        const a = (i / 4) * TAU + phase * TAU;
        const sx = clamp(ax + Math.cos(a) * R * 0.9, 8, w - 9);
        const sy = clamp(ay + Math.sin(a) * R * 0.9, 8, h - 9);
        const pts = bolt(rng, sx, sy, ax, ay, { jag: 0.16, depth: 3 })
          .map(([px, py]) => [clamp(px, 8, w - 9), clamp(py, 8, h - 9)]);
        drawArcPoly(p, pts, [WHITE, C[4]], 1);
      }
      for (let s = 0; s < 10; s++) {
        const u = (s / 10 + phase) % 1;
        const ang = u * TAU * 1.5 + s * 1.1;
        const rad = R * (1 - u * 0.72);
        sparkle(p, clamp(ax + Math.cos(ang) * rad, 8, w - 9), clamp(ay + Math.sin(ang) * rad, 8, h - 9), s % 2 ? 2 : 3, WHITE, C[5], 0.9);
      }
    } else if (recipe.variant === 'frost') {
      for (let i = 0; i < 6; i++) {
        const u = (phase + i / 6) % 1;
        const ang = (i / 6) * TAU + phase * TAU;
        const rad = R * (0.28 + 0.62 * (1 - u));
        const cx = clamp(ax + Math.cos(ang) * rad, 10, w - 11);
        const cy = clamp(ay + Math.sin(ang) * rad, 10, h - 11);
        diamondCrystal(p, cx, cy, 4, 5, recipe.palette, u);
      }
      for (let m = 0; m < 10; m++) {
        const ang = (m / 10) * TAU - phase * TAU;
        const rad = R * 0.55;
        p.disc(clamp(ax + Math.cos(ang) * rad, 10, w - 11), clamp(ay + Math.sin(ang) * rad, 10, h - 11), 6, C[4], dd => 0.35 * (1 - dd * dd));
      }
    } else if (recipe.variant === 'absorb') {
      // Converging hexagonal prism barrier & inward energy streams into palms
      for (let e = 0; e < 6; e++) {
        const a0 = (e / 6) * TAU + phase * 0.35, a1 = ((e + 1) / 6) * TAU + phase * 0.35;
        const rr = R * (0.85 - 0.12 * Math.sin(phase * TAU));
        p.line(ax + Math.cos(a0) * rr, ay + Math.sin(a0) * rr, ax + Math.cos(a1) * rr, ay + Math.sin(a1) * rr, e % 2 ? C[5] : C[4], 0.92);
      }
      for (let s = 0; s < 12; s++) {
        const u = (s / 12 + phase) % 1;
        const a = (s / 12) * TAU + phase * TAU * 0.5;
        const r0 = R * (1 - u * 0.78), r1 = Math.max(4, r0 - 8);
        p.line(ax + Math.cos(a) * r0, ay + Math.sin(a) * r0, ax + Math.cos(a) * r1, ay + Math.sin(a) * r1, u > 0.6 ? WHITE : C[5], 0.9);
      }
    } else {
      // Solar / M87 thermal implosion & inward compression rings
      const implRing = R * (1.0 - (phase % 0.5) * 1.45);
      p.ring(ax, ay, Math.max(8, implRing), 2.2, C[5], 0.88);
      p.ring(ax, ay, R * 0.62, 1.8, C[4], 0.72);
      for (let s = 0; s < 12; s++) {
        const u = (s / 12 + phase * 1.5) % 1;
        const a = (s / 12) * TAU + phase * 0.8;
        const r0 = R * (1 - u * 0.82), r1 = Math.max(3, r0 - 9);
        p.line(clamp(ax + Math.cos(a) * r0, 7, w - 8), clamp(ay + Math.sin(a) * r0, 7, h - 8),
          clamp(ax + Math.cos(a) * r1, 7, w - 8), clamp(ay + Math.sin(a) * r1, 7, h - 8),
          s % 3 === 0 ? WHITE : C[5], 0.95);
      }
    }
    flare(p, ax, ay, Math.max(10, R * 0.42), 0.95, recipe.palette);
    p.circle(ax, ay, coreR, WHITE, 1);
  });
}

function impactNovaFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const prog = index / Math.max(1, recipe.frames - 1);
  const k = 1 - index / recipe.frames;
  const maxR = Math.min(recipe.radius ?? 40, Math.floor(Math.min(w, h) / 2) - 8);
  const r = new Rng(recipe.seed + index * 37);
  return renderCanvas(w, h, p => {
    if (index < 3) p.disc(ax, ay, maxR * 0.45 * k, WHITE, dd => 0.75 * (1 - dd * dd));
    const numRings = recipe.rings ?? 2;
    for (let ri = 0; ri < numRings; ri++) {
      const rp = clamp(prog * (1.0 - ri * 0.16) + 0.18, 0.15, 0.98);
      const rad = Math.max(4, maxR * rp);
      p.ring(ax, ay, rad, Math.max(1.5, 3.4 * k), ri === 0 && index < 2 ? WHITE : C[4 - (ri % 2)], k * 0.95);
    }
    if (recipe.cross) {
      const arm = maxR * (0.4 + 0.65 * Math.sin(Math.min(1, prog * 1.4) * Math.PI * 0.5)) * (0.45 + 0.55 * k);
      p.line(ax - arm, ay, ax + arm, ay, u => Math.abs(u - 0.5) < 0.28 ? WHITE : C[5], k);
      p.line(ax, ay - arm, ax, ay + arm, u => Math.abs(u - 0.5) < 0.28 ? WHITE : C[5], k);
    }
    if (recipe.variant === 'lightning') {
      const nb = recipe.bolts ?? 5;
      for (let b = 0; b < nb; b++) {
        const a = (b / nb) * TAU + r.range(-0.25, 0.25);
        const rr = maxR * (0.35 + 0.65 * prog);
        const pts = bolt(r, ax, ay, clamp(ax + Math.cos(a) * rr, 8, w - 9), clamp(ay + Math.sin(a) * rr, 8, h - 9), { jag: 0.2, depth: 3 })
          .map(([px, py]) => [clamp(px, 8, w - 9), clamp(py, 8, h - 9)]);
        drawArcPoly(p, pts, [index < 2 ? WHITE : C[5], C[3]], 1);
      }
    }
    flare(p, ax, ay, Math.max(6, maxR * 0.48 * k), k, recipe.palette);
    for (let s = 0; s < 12; s++) {
      const a = (s / 12) * TAU + (s % 2) * 0.15;
      const dist = maxR * (0.2 + 0.8 * prog) * (0.7 + (s % 3) * 0.15);
      const sx = clamp(ax + Math.cos(a) * dist, 8, w - 9);
      const sy = clamp(ay + Math.sin(a) * dist, 8, h - 9);
      sparkle(p, sx, sy, Math.max(1, Math.round(3 * k)), s % 2 ? WHITE : C[5], C[4], k);
    }
  });
}

function trailMotesFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const phase = index / recipe.frames;
  const rad = recipe.radius ?? 16;
  const shards = recipe.shards ?? 6;
  const r = new Rng(recipe.seed);
  return renderCanvas(w, h, p => {
    for (let s = 0; s < shards; s++) {
      const u = (s / shards + phase) % 1;
      const ox = clamp(ax + r.range(-rad * 0.9, rad * 0.7) - u * 6, 8, w - 9);
      const oy = clamp(ay + r.range(-rad * 0.65, rad * 0.65), 8, h - 9);
      const fade = Math.sin(u * Math.PI);
      if (recipe.variant === 'frost' && s % 2 === 0) {
        diamondCrystal(p, ox, oy, 3.2, 4.2, recipe.palette, u);
      } else {
        p.disc(ox, oy, 3.5 + (s % 3), s % 2 ? C[5] : C[3], dd => 0.55 * fade * (1 - dd * dd));
        sparkle(p, ox, oy, s % 2 ? 2 : 1, WHITE, C[4], fade);
      }
    }
  });
}

function plasmaOrbFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const phase = index / recipe.frames;
  const rad = Math.min(recipe.radius ?? 18, Math.floor(h / 2) - 8);
  const r = new Rng(recipe.seed + index * 13);
  return renderCanvas(w, h, p => {
    if (recipe.variant === 'lance') {
      // Golden Ultra-Converter spearhead energy bolt facing right (+x)
      const tipX = Math.min(w - 10, ax + 34);
      const tailX = Math.max(10, ax - 54);
      p.beam(tailX, ay, tipX - 6, ay, 8.5, (u, v) => v < 0.35 ? WHITE : v < 0.7 ? C[5] : C[3], u => 0.35 + 0.65 * u);
      p.ellipse(ax + 12, ay, 22, 8.5, C[4], 0.92);
      p.ellipse(ax + 16, ay, 14, 4.5, WHITE, 1);
      p.line(ax + 2, ay - 14, tipX, ay, WHITE, 0.95);
      p.line(ax + 2, ay + 14, tipX, ay, WHITE, 0.95);
      p.line(ax - 2, ay - 15, tipX - 4, ay, C[4], 0.8);
      p.line(ax - 2, ay + 15, tipX - 4, ay, C[4], 0.8);
      for (let k = 0; k < 6; k++) {
        const tx = clamp(ax - 4 - ((k * 0.19 + phase) % 1) * 42, 10, w - 11);
        const ty = clamp(ay + (k - 2.5) * 3.2, 8, h - 9);
        p.line(tx - 8, ty, tx, ty, k % 2 ? WHITE : C[5], 0.85);
      }
      sparkle(p, ax + 14, ay, 3, WHITE, C[5], 0.95);
      return;
    }
    // Sweeping plasma tail streaming leftward (-x) behind comet orb
    const tailLen = Math.min(ax - 12, rad * 2.5);
    p.beam(ax - tailLen, ay, ax + 4, ay, rad * 0.58, (u, v) => v < 0.35 ? WHITE : v < 0.72 ? C[4] : C[2], u => u * 0.9);
    for (let t = 0; t < 8; t++) {
      const frac = (phase + t * 0.14) % 1;
      const sx = clamp(ax - frac * tailLen, 10, w - 11);
      const sy = clamp(ay + Math.sin(t * 2.1 + phase * TAU) * rad * 0.55 * (1 - frac * 0.4), 8, h - 9);
      p.line(sx - 6, sy, sx + 2, sy, t % 2 ? C[5] : C[4], 0.9 * (1 - frac * 0.6));
    }
    // Swirling outer corona + bright core centered slightly forward of anchor
    p.disc(ax + 4, ay, rad, C[2], dd => 0.7 * (1 - dd * dd));
    p.disc(ax + 5, ay, rad * 0.78, C[4], dd => 0.88 * (1 - dd * dd));
    p.disc(ax + 6, ay, rad * 0.5, C[5], dd => 0.98 * (1 - dd * dd));
    p.disc(ax + 7, ay, rad * 0.3, WHITE, 1);
    const orbitCount = recipe.variant === 'heavy' ? 2 : 1;
    for (let o = 0; o < orbitCount; o++) {
      const a0 = phase * TAU + o * Math.PI * 0.5;
      for (let s = 0; s < 5; s++) {
        const a = a0 + (s / 5) * TAU;
        const ox = clamp(ax + 4 + Math.cos(a) * rad * 0.86, 8, w - 9);
        const oy = clamp(ay + Math.sin(a) * rad * 0.78, 8, h - 9);
        sparkle(p, ox, oy, s === 0 ? 3 : 2, WHITE, C[4], 0.9);
      }
    }
    if (recipe.variant === 'heavy') flare(p, ax + 6, ay, rad * 0.7, 0.92, recipe.palette);
    for (let j = 0; j < 2; j++) {
      const sx = clamp(ax + r.range(-rad, rad * 0.4), 8, w - 9);
      const sy = clamp(ay + r.range(-rad * 0.7, rad * 0.7), 8, h - 9);
      sparkle(p, sx, sy, 2, WHITE, C[5], 0.8);
    }
  });
}

function riseLanceFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const phase = index / recipe.frames;
  const r = new Rng(recipe.seed + index * 31);
  return renderCanvas(w, h, p => {
    const x0 = Math.max(10, ax - 42), y0 = Math.min(h - 10, ay + 28);
    const x1 = Math.min(w - 12, ax + 34), y1 = Math.max(10, ay - 24);
    p.beam(x0, y0, x1, y1, 9.5, (u, v) => v < 0.35 ? WHITE : v < 0.7 ? C[5] : C[3], u => 0.35 + 0.65 * u);
    // Crisp piercing arrowhead fins aligned with diagonal climb (+x, -y)
    p.line(x1 - 18, y1 + 2, x1, y1, WHITE, 1);
    p.line(x1 - 4, y1 + 16, x1, y1, WHITE, 1);
    p.line(x1 - 22, y1 + 5, x1 - 4, y1 - 1, C[4], 0.85);
    p.line(x1 - 7, y1 + 19, x1 + 1, y1 + 3, C[4], 0.85);
    // Braided diagonal electric bolt wrapping the shaft
    const pts = bolt(r, x0 + 4, y0 - 2, x1 - 4, y1 + 2, { jag: 0.14, depth: 3 })
      .map(([px, py]) => [clamp(px, 8, w - 9), clamp(py, 8, h - 9)]);
    drawArcPoly(p, pts, [WHITE, C[4]], 1);
    flare(p, x1 - 4, y1 + 3, 14, 0.95, recipe.palette);
    for (let k = 0; k < 6; k++) {
      const u = (phase + k * 0.17) % 1;
      const sx = clamp(x0 + (x1 - x0) * u + r.range(-5, 5), 8, w - 9);
      const sy = clamp(y0 + (y1 - y0) * u + r.range(-5, 5), 8, h - 9);
      sparkle(p, sx, sy, k % 2 ? 2 : 3, WHITE, C[5], 0.9);
    }
  });
}

function burstWaveFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const prog = index / Math.max(1, recipe.frames - 1);
  const k = 1 - index / recipe.frames;
  const maxR = Math.min(recipe.radius ?? 72, Math.min(ax, w - ax, ay, h - ay) - 8);
  return renderCanvas(w, h, p => {
    const outerR = Math.max(18, maxR * (0.34 + 0.66 * prog));
    const innerR = Math.max(10, outerR * 0.66);
    if (index < 3) p.disc(ax, ay, innerR * 0.85, C[5], dd => 0.46 * k * (1 - dd * dd));
    p.ring(ax, ay, outerR, Math.max(2, 5.2 * k), index < 2 ? WHITE : C[5], Math.min(1, k * 1.15));
    p.ring(ax, ay, innerR, Math.max(1.5, 3.2 * k), C[4], k * 0.9);
    // Radial kinetic knockback shock streaks (symmetrical outward burst, distinct from vertical Q rings)
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * TAU + index * 0.08;
      const r0 = outerR * 0.42;
      const r1 = outerR * (0.9 + (i % 2) * 0.14);
      p.line(clamp(ax + Math.cos(a) * r0, 8, w - 9), clamp(ay + Math.sin(a) * r0, 8, h - 9),
        clamp(ax + Math.cos(a) * r1, 8, w - 9), clamp(ay + Math.sin(a) * r1, 8, h - 9),
        i % 2 === 0 ? WHITE : C[5], k);
      if (i % 2 === 0) {
        sparkle(p, clamp(ax + Math.cos(a) * outerR, 8, w - 9), clamp(ay + Math.sin(a) * outerR, 8, h - 9),
          Math.max(1, Math.round(3 * k)), WHITE, C[4], k * 0.92);
      }
    }
  });
}



function guardHexFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const k = 1 - index / recipe.frames;
  const prog = index / Math.max(1, recipe.frames - 1);
  const maxR = Math.min(recipe.radius ?? 34, Math.min(ax, w - ax, ay, h - ay) - 7);
  return renderCanvas(w, h, p => {
    const sides = recipe.sides ?? 6;
    const rad = maxR * (0.48 + 0.52 * prog);
    const verts = Array.from({ length: sides }, (_, i) => {
      const a = (i / sides) * TAU - Math.PI / 2;
      return [cIn(ax + Math.cos(a) * rad, w), cIn(ay + Math.sin(a) * rad, h)];
    });
    for (let i = 0; i < sides; i++) {
      const [x0, y0] = verts[i], [x1, y1] = verts[(i + 1) % sides];
      p.beam(x0, y0, x1, y1, Math.max(1.8, 3.6 * k), (u, v) => v < 0.4 ? WHITE : C[5], k);
    }
    p.ring(ax, ay, rad * 0.65, Math.max(1.5, 2.8 * k), C[4], k * 0.9);
    flare(p, ax, ay, rad * 0.55, k, recipe.palette);
    for (const [vx, vy] of verts) sparkle(p, vx, vy, Math.max(1, Math.round(2 * k)), WHITE, C[5], k);
  });
}

function shieldPushFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const k = 1 - index / recipe.frames;
  const prog = index / Math.max(1, recipe.frames - 1);
  return renderCanvas(w, h, p => {
    const cx = ax - 8 + prog * 14, r = 24 + prog * 14;
    p.shade(ax - 36, ay - 38, w - 6, ay + 38, (x, y, out) => {
      const dx = x - cx, dy = y - ay;
      if (dx < -4) return;
      const dist = Math.hypot(dx / 0.82, dy);
      if (Math.abs(dist - r) > 5.5) return;
      const band = Math.abs(dist - r) / 5.5;
      out.a = clamp((1 - band) * k * 1.15, 0, 1);
      return band < 0.3 ? WHITE : band < 0.65 ? C[5] : C[3];
    });
    for (let i = -2; i <= 2; i++) {
      const a = i * 0.35;
      sparkle(p, cIn(cx + Math.cos(a) * r * 0.85, w), cIn(ay + Math.sin(a) * r, h), 2, WHITE, C[4], k);
    }
  });
}

function crushWaveFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const prog = index / Math.max(1, recipe.frames - 1);
  const k = 1 - index / recipe.frames * 0.65;
  const r = new Rng(recipe.seed + index * 41);
  return renderCanvas(w, h, p => {
    const xFront = ax + 24 + prog * (w - ax - 38);
    const ry = clamp(18 + prog * 24, 12, Math.floor(h / 2) - 8);
    // Crisp kinetic shockwave crescent cone pushing right
    p.shade(ax, ay - ry - 6, w - 6, ay + ry + 6, (x, y, out) => {
      const dx = x - (xFront - 18), dy = y - ay;
      if (dx < 0) return;
      const curveX = 18 * (1 - (dy / ry) ** 2);
      const dist = Math.abs(dx - curveX);
      if (Math.abs(dy) > ry || dist > 8.5 * k + 2) return;
      const v = dist / (8.5 * k + 2);
      out.a = clamp((1 - v * 0.85) * k, 0, 1);
      return v < 0.28 ? WHITE : v < 0.56 ? C[5] : v < 0.82 ? C[4] : C[3];
    });
    for (let s = 0; s < 14; s++) {
      const sy = cIn(ay + r.range(-ry * 0.85, ry * 0.85), h);
      const sx = clamp(ax + r.range(4, xFront - ax), ax + 2, w - 12);
      const len = r.range(6, 16);
      p.line(sx, sy, Math.min(w - 8, sx + len), sy + (sy - ay) * 0.12, s % 2 ? WHITE : C[5], 0.9 * k);
    }
    flare(p, ax + 4, ay, 14 * k, k, recipe.palette);
  });
}

function teleportFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const prog = index / Math.max(1, recipe.frames - 1);
  const k = 1 - Math.abs(prog - 0.35) * 0.9;
  const r = new Rng(recipe.seed + index * 37);
  return renderCanvas(w, h, p => {
    // Vertical dematerialization warp streaks & glowing shimmer column
    p.ring(ax, ay + 24, 24 + prog * 34, 2.5, C[5], k * 0.9);
    for (let i = 0; i < 22; i++) {
      const ox = cIn(ax + (i - 11) * 3.5 + r.range(-2, 2), w);
      const y0 = cIn(ay - 62 + r.range(0, 26), h);
      const y1 = cIn(ay + 56 - r.range(0, 26), h);
      p.line(ox, y0, ox, y1, i % 3 === 0 ? WHITE : i % 2 === 0 ? C[5] : C[3], 0.78 * k);
    }
    for (let s = 0; s < 14; s++) {
      sparkle(p, cIn(ax + r.range(-38, 38), w), cIn(ay + r.range(-64, 58), h), s % 3 === 0 ? 3 : 2, WHITE, C[4], k);
    }
  });
}

function ringsOrbitFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const phase = index / recipe.frames;
  const C = fit(recipe.palette, 7);
  return renderCanvas(w, h, p => {
    for (let k = 0; k < 2; k++) {
      const ang = phase * TAU + k * Math.PI * 0.35;
      p.ellipse(ax, ay, 40 - k * 10, 14 + k * 8, k === 0 ? C[5] : C[4], 0.85);
      p.ring(ax, ay, 24 + k * 14, 2.0, WHITE, 0.7);
      sparkle(p, cIn(ax + Math.cos(ang) * 38, w), cIn(ay + Math.sin(ang) * 16, h), 3, WHITE, C[5], 0.95);
    }
  });
}

function quantize(frame, palette) {
  const colors = palette.map(hexColor);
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
        const d = (c[0] - frame.data[i]) ** 2 + (c[1] - frame.data[i + 1]) ** 2 + (c[2] - frame.data[i + 2]) ** 2;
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
    frames.push(quantize(await renderRecipeFrame(recipe, index), recipe.palette));
  }
  const boxes = frames.map(frame => bounds(frame, recipe.anchor, recipe.kind === 'native_reach'));
  if (recipe.max_reach && boxes.some(v => v.box[0] + v.box[2] - 1 > recipe.max_reach)) {
    throw new Error(`${id}: visible material exceeds its native reach limit.`);
  }
  if (id === 'zoffy_fx_barrier' && recipe.visible_bounds && boxes.some(v => JSON.stringify(v.box) !== JSON.stringify(recipe.visible_bounds))) {
    throw new Error(`${id}: visible barrier does not match its unchanged interception bounds.`);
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
        pixel_operation: 'Pure third_party/pixelfx 1x1 native particle/beam/impact simulation, ordered 8x8 Bayer binary alpha, 7-stop palette quantization.',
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
