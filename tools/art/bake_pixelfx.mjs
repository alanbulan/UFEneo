#!/usr/bin/env node
/**
 * Deterministic offline composition of the vendored PixelFX modules.
 *
 * node tools/art/bake_pixelfx.mjs --all --write
 * node tools/art/bake_pixelfx.mjs --all --check
 * node tools/art/bake_pixelfx.mjs --recipe zoffy_fx_frost_cone --write
 *
 * No Godot, actors, generated character art, runtime scaling, or credentials.
 * Recipes and source hashes live with each registry entry; PNGs stay local.
 * All visible shapes originate in the existing PixelFX modules. Composition
 * only selects their particle layers, places/crops them, and quantizes alpha.
 */
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { inflateSync } from 'node:zlib';
import {
  Rng, TAU, WHITE, bolt, clearFrame, composite, createFrame, crystal, fit, flare, forks, hex,
  painterFor, sparkle,
} from '../../third_party/pixelfx/src/core/index.js';
import { edgeFade, loadEffect, renderFrames } from '../../third_party/pixelfx/tools/lib/fxlib.mjs';
import { encodePNG } from '../../third_party/pixelfx/tools/lib/png.mjs';

const TOOL = fileURLToPath(import.meta.url);
const ROOT = realpathSync(resolve(dirname(TOOL), '../..'));
const REGISTRY = join(ROOT, 'content/presentation/phase3_projectiles.json');
const OUTPUT = join(ROOT, 'assets/fx/phase3');
const ICE = ['#0b2840', '#184e6e', '#2d82a6', '#5ec0db', '#9ee6f2', '#ddf9fc', '#ffffff'];
const ZAP = ['#09294b', '#145585', '#237faa', '#50bdd6', '#9beaf2', '#dbfbfa', '#ffffff'];
const ZAP_GOLD = ['#1b1248', '#2f2d8c', '#4b65d6', '#74a8ff', '#b8e2ff', '#fff0a8', '#ffffff'];
const M87_SOLAR = ['#1b1b5e', '#2649b8', '#3c8cf5', '#82d4ff', '#d6f7ff', '#fff4b8', '#ffffff'];
const RECHARGE_GOLD = ['#242008', '#5c4b10', '#a68218', '#e3ba30', '#ffe36e', '#fff6bd', '#ffffff'];
const RECIPES = {
  fx_status_chill: {
    kind: 'status_chill', folder: 'shared', dedicated_to: null, seed: 605160,
    cell: [112, 156], anchor: [56, 148], frames: 8, ticks: 4, loop: true, palette: ICE,
    description: 'Looping pixel frost crystals at the ankles plus drifting ice shards and cold vapor around chilled fighters.',
  },
};
const cache = new Map();
const hash = data => createHash('sha256').update(data).digest('hex');
const clamp = (value, low, high) => Math.max(low, Math.min(high, value));
const BAYER = [0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26,
  12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22,
  3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25,
  15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21];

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
  return [1, 3, 5].map(offset => Number.parseInt(text.slice(offset, offset + 2), 16));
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
  for (let channel = 0; channel < 3; channel++) {
    target.data[i + channel] = (color[channel] * a + target.data[i + channel] * old * (1 - a)) / next;
  }
  target.data[i + 3] = 255 * next;
}

async function source(id, seed, palette, softOnly = false) {
  const key = JSON.stringify([id, seed, palette, softOnly]);
  if (cache.has(key)) return cache.get(key);
  const fx = await loadEffect(id);
  let mod = fx.mod;
  if (softOnly) {
    if (id !== 'impacts/bullet-impact') throw new Error('Only the impact module exports soft particle layers.');
    const original = fx.mod;
    mod = {
      meta: original.meta,
      create(options) {
        const live = original.create(options);
        return { update: dt => live.update(dt), draw: painter => live.drawBack(painter) };
      },
    };
  }
  const rendered = renderFrames({ ...fx, mod }, {
    fps: 60, seed, actor: false, bg: 'none',
    options: { palette, stone: '#89b9cc', height: 24, seed },
  });
  cache.set(key, rendered);
  return rendered;
}

function frameAt(rendered, seconds) {
  return rendered.frames[clamp(Math.round(seconds * rendered.fps), 0, rendered.n - 1)].clear;
}

/** Mirror only PixelFX's emitted particles; exclude its wall scar and impact star. */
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
      const weight = mask ? mask(x, y) : 1;
      if (weight > 0) over(target, x, y, pixels.subarray(i, i + 4), opacity * weight);
    }
  }
}

function renderCanvas(width, height, fn) {
  const frame = createFrame(width, height);
  clearFrame(frame);
  const painter = painterFor(frame);
  fn(painter, frame);
  edgeFade(frame, 4);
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
      if (d > 1.0) {
        p.dot(cx + px, cy + py, R[0], 0.9);
      } else {
        const lit = px <= 0 && py <= 0 ? WHITE : (px <= 0 || py <= 0) ? R[Math.max(0, n - 2)] : R[Math.max(1, n - 4)];
        const glint = Math.abs(d - phase) < 0.18 ? WHITE : lit;
        p.dot(cx + px, cy + py, glint, 1);
      }
    }
  }
}

async function statusChillFrame(recipe, index) {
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

function airPulseBoltFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const phase = index / recipe.frames;
  const C = fit(recipe.palette, 7);
  const R = new Rng(recipe.seed + index * 23);
  const ux = 9 / Math.hypot(9, 7), uy = 7 / Math.hypot(9, 7);
  const px = -uy, py = ux;
  return renderCanvas(w, h, p => {
    const cx = ax + ux * 11, cy = ay + uy * 11;
    // Tapered diagonal tail trailing up-left (-ux, -uy) and solid teardrop plasma nose down-right
    p.beam(ax - ux * 10, ay - uy * 10, ax + ux * 17, ay + uy * 17, 10.5, (u, v) => {
      const taper = 0.28 + 0.72 * Math.sin(clamp(u, 0, 1) * Math.PI * 0.78);
      if (v > taper) return 0;
      return v < 0.36 ? WHITE : v < 0.68 ? C[4] : C[2];
    }, u => 0.55 + 0.45 * u);
    p.disc(cx, cy, 8.5, C[3], dd => 0.85 * (1 - dd * dd * 0.55));
    p.disc(cx + ux * 3, cy + uy * 3, 5.5, C[5], dd => 0.96 * (1 - dd * dd * 0.4));
    p.circle(ax + ux * 15, ay + uy * 15, 2.8, WHITE, 1);
    for (let k = 0; k < 5; k++) {
      const frac = (phase + k * 0.21) % 1;
      const dist = 3 - frac * 14;
      const off = (k - 2) * 2.6;
      const x0 = clamp(ax + ux * dist + px * off, 6, w - 7);
      const y0 = clamp(ay + uy * dist + py * off, 6, h - 7);
      const x1 = clamp(x0 - ux * (4 + R.range(0, 4)), 6, w - 7);
      const y1 = clamp(y0 - uy * (4 + R.range(0, 4)), 6, h - 7);
      p.line(x0, y0, x1, y1, k % 2 === 0 ? C[5] : C[3], 0.95 - frac * 0.5);
    }
    sparkle(p, clamp(ax + ux * 19, 6, w - 7), clamp(ay + uy * 19, 6, h - 7), 2 + (index % 2), WHITE, C[4], 0.92);
  });
}

function muzzleFlareFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const prog = index / Math.max(1, recipe.frames - 1);
  const k = 1 - index / recipe.frames;
  const maxR = Math.min(recipe.radius ?? 22, Math.min(ax, w - ax, ay, h - ay) - 7);
  const r = new Rng(recipe.seed + index * 29);
  const cX = x => clamp(x, 6, w - 7);
  const cY = y => clamp(y, 6, h - 7);
  return renderCanvas(w, h, p => {
    const coreR = Math.max(3.2, maxR * (0.48 - 0.14 * prog));
    // Solid luminous plasma core (no empty thin wireframes)
    p.disc(ax, ay, coreR * 1.45, C[3], dd => 0.78 * k * (1 - dd * dd * 0.5));
    p.disc(ax, ay, coreR * 0.95, C[5], dd => 0.95 * k * (1 - dd * dd * 0.4));
    p.circle(ax, ay, Math.max(2.0, coreR * 0.5 * k + 1.2), index === 0 ? WHITE : C[5], Math.min(1, 0.75 + 0.25 * k));

    const drawTaperedWedge = (ang, len, baseW) => {
      const ex = cX(ax + Math.cos(ang) * len), ey = cY(ay + Math.sin(ang) * len);
      p.beam(ax, ay, ex, ey, baseW * (0.65 + 0.35 * k), (u, v) => {
        if (v > (1 - u * 0.78)) return 0;
        return (u < 0.45 && v < 0.45) ? WHITE : v < 0.65 ? C[5] : C[3];
      }, Math.min(1, 0.7 + 0.3 * k));
    };

    if (recipe.variant === 'hex_deploy') {
      const hr = maxR * (0.45 + 0.52 * prog);
      const sides = 6;
      for (let e = 0; e < sides; e++) {
        const a0 = (e / sides) * TAU - Math.PI / 6, a1 = ((e + 1) / sides) * TAU - Math.PI / 6;
        p.beam(cX(ax + Math.cos(a0) * hr), cY(ay + Math.sin(a0) * hr),
          cX(ax + Math.cos(a1) * hr), cY(ay + Math.sin(a1) * hr),
          Math.max(2.0, 3.8 * k), (u, v) => v < 0.4 ? WHITE : C[4], k);
        drawTaperedWedge(a0, hr * 0.9, 3.2);
      }
      return;
    }

    if (recipe.variant === 'diag_down_zap') {
      const ux = 2 / Math.hypot(2, 1), uy = 1 / Math.hypot(2, 1);
      drawTaperedWedge(Math.atan2(uy, ux), maxR * (0.85 + 0.2 * Math.sin(prog * Math.PI)), 7.5);
      drawTaperedWedge(Math.atan2(uy, ux) - 0.55, maxR * 0.72, 4.5);
      drawTaperedWedge(Math.atan2(uy, ux) + 0.55, maxR * 0.72, 4.5);
      for (let b = 0; b < 3; b++) {
        const ang = Math.atan2(uy, ux) + (b - 1) * 0.45;
        const pts = bolt(r, ax, ay, cX(ax + Math.cos(ang) * maxR * 0.92), cY(ay + Math.sin(ang) * maxR * 0.92), { jag: 0.24, depth: 3 })
          .map(([px, py]) => [cX(px), cY(py)]);
        drawArcPoly(p, pts, [WHITE, C[4]], 2);
      }
      return;
    }

    if (recipe.variant === 'rise_diag') {
      const ux = 12 / Math.hypot(12, 8), uy = -8 / Math.hypot(12, 8);
      drawTaperedWedge(Math.atan2(uy, ux), maxR * 0.95, 7.0);
      drawTaperedWedge(Math.atan2(uy, ux) - 0.5, maxR * 0.72, 4.2);
      drawTaperedWedge(Math.atan2(uy, ux) + 0.5, maxR * 0.72, 4.2);
      drawTaperedWedge(Math.atan2(-uy, -ux) + 0.35, maxR * 0.45, 3.5);
      drawTaperedWedge(Math.atan2(-uy, -ux) - 0.35, maxR * 0.45, 3.5);
      return;
    }

    if (recipe.variant === 'specium_cross') {
      drawTaperedWedge(0, maxR * 1.15, 7.2);
      drawTaperedWedge(-Math.PI / 2, maxR * 0.95, 5.4);
      drawTaperedWedge(Math.PI / 2, maxR * 0.95, 5.4);
      drawTaperedWedge(Math.PI, maxR * 0.62, 4.2);
      for (const dAng of [-0.55, 0.55, -2.5, 2.5]) drawTaperedWedge(dAng, maxR * 0.65, 3.4);
      sparkle(p, ax, ay, Math.max(2, Math.round(5 * k)), WHITE, C[5], k);
      return;
    }

    // palm_cone / gold_cone / plasma_bloom: asymmetric forward directional cone + back spray
    const rays = recipe.variant === 'plasma_bloom' ? 8 : 6;
    const baseAngle = recipe.variant === 'plasma_bloom' ? index * 0.25 : 0;
    if (recipe.variant === 'palm_cone' || recipe.variant === 'gold_cone') {
      drawTaperedWedge(0, maxR * (0.95 + 0.15 * k), 7.5);
      for (const spread of [-0.52, 0.52, -0.95, 0.95]) {
        drawTaperedWedge(spread, maxR * 0.76, 4.6);
      }
      drawTaperedWedge(Math.PI, maxR * 0.42, 3.8);
    } else {
      for (let i = 0; i < rays; i++) {
        const a = baseAngle + (i / rays) * TAU;
        const len = maxR * (i % 2 === 0 ? 0.92 : 0.68) * (0.7 + 0.3 * k);
        drawTaperedWedge(a, len, i % 2 === 0 ? 5.2 : 3.6);
      }
    }
    for (let s = 0; s < 5; s++) {
      const a = (s / 5) * TAU + prog * 1.4;
      const dist = maxR * (0.45 + 0.45 * prog);
      sparkle(p, cX(ax + Math.cos(a) * dist), cY(ay + Math.sin(a) * dist), Math.max(1, Math.round(2.5 * k)), WHITE, C[4], k);
    }
  });
}

async function speciumBeamFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const beam = await source('arcane/arcane-beam', recipe.seed, recipe.palette);
  const pixels = frameAt(beam, (index / recipe.frames) * 1.1);
  const env = [0.75, 1.0, 1.05, 1.0, 1.0, 0.96, 0.92, 0.84, 0.58, 0.32][index] ?? 0.5;
  const reach = index === 0 ? 195 : recipe.length;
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
    const R = new Rng(recipe.seed + index * 17);
    return renderCanvas(w, h, p => {
      // Surging layered cryogenic blizzard wave + jagged forward ice spears matching frost_cone mass
      const env = 0.88 + 0.12 * Math.sin(phase * TAU);
      for (let i = 0; i < 28; i++) {
        const lane = (i % 5) - 2;
        const u = ((Math.floor(i / 5) / 6) + phase * 0.7) % 1;
        const cx = clamp(ax - 32 + u * 68, 12, w - 13);
        const cy = clamp(ay + lane * (8.5 + 3 * u) + Math.sin(u * TAU + lane) * 4, 12, h - 13);
        const rad = (9 + (i % 3) * 4) * env;
        p.disc(cx, cy, rad, i % 3 === 0 ? C[5] : i % 3 === 1 ? C[4] : C[3], dd => 0.62 * (1 - dd * dd * 0.65));
      }
      p.ellipse(clamp(ax + 6, 16, w - 17), ay, 30, 18, C[5], 0.88);
      p.disc(ax + 10, ay, 14, WHITE, dd => 0.78 * (1 - dd * dd * 0.5));
      // Surging jagged ice spears aligned horizontally (+x)
      for (let k = 0; k < 9; k++) {
        const row = (k % 5) - 2;
        const sx = clamp(ax - 18 + ((k * 0.23 + phase) % 1) * 48, 12, w - 18);
        const sy = clamp(ay + row * 9.5 + R.range(-2, 2), 12, h - 13);
        diamondCrystal(p, sx, sy, 8 + (k % 3) * 2, 4 + (k % 2), recipe.palette, (phase + k * 0.17) % 1);
        sparkle(p, sx + 5, sy, 2, WHITE, C[5], 0.9);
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
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const target = blank(w, h);
  const beam = await source('arcane/arcane-beam', recipe.seed, recipe.palette);
  const pixels = frameAt(beam, index / recipe.frames * 1.2);
  const norm = Math.hypot(...recipe.direction), cos = recipe.direction[0] / norm, sin = recipe.direction[1] / norm;
  const pxN = -sin, pyN = cos;
  const envelope = [0.55, 0.85, 1, 1, 1, 0.9, 0.65, 0.38][index] ?? 0.5;
  const reach = index === 0 ? Math.min(recipe.length, 195) : recipe.length;
  for (let y = 5; y < h - 5; y++) {
    for (let x = 5; x < w - 5; x++) {
      const dx = x - ax, dy = y - ay;
      const along = dx * cos + dy * sin, across = -dx * sin + dy * cos;
      if (along < -6 || along > reach || Math.abs(across) > recipe.half_width * envelope + 3) continue;
      let u;
      if (along < 12) u = along;
      else if (along > reach - 12) u = 168 - (reach - along);
      else u = 12 + ((Math.floor(along) - 12) % 144);
      const sx = clamp(Math.round(41 + u), 0, beam.w - 1);
      const sy = clamp(Math.round(60 + across / (1.1 * envelope)), 0, beam.h - 1);
      const i = (sy * beam.w + sx) * 4;
      const end = clamp((reach - along + 1) / 5, 0, 1);
      over(target, x, y, pixels.subarray(i, i + 4), end);
    }
  }
  // Layer authentic Z-Ray cobalt-gold plasma core, braided lightning bolts, and voltage rings diagonally
  const C = fit(recipe.palette, 7);
  const r = new Rng(recipe.seed + index * 47);
  const cX = x => clamp(x, 6, w - 7);
  const cY = y => clamp(y, 6, h - 7);
  const zap = renderCanvas(w, h, p => {
    const endX = cX(ax + reach * cos), endY = cY(ay + reach * sin);
    p.beam(ax, ay, endX, endY, 13 * envelope, (u, v) => {
      const taper = 1 - Math.max(0, u - 0.93) * 10;
      if (v > taper) return 0;
      return v < 0.36 ? WHITE : v < 0.66 ? C[5] : v < 0.88 ? C[4] : C[2];
    }, envelope);
    // Advancing voltage shock chevrons/ellipses perpendicular to the diagonal beam axis
    const step = 52;
    const scroll = (index * 16) % step;
    for (let aDist = 20 + scroll; aDist < reach - 12; aDist += step) {
      const mx = ax + aDist * cos, my = ay + aDist * sin;
      const hw = (11 + (Math.round(aDist) % 4)) * envelope;
      const sx0 = cX(mx - pxN * hw), sy0 = cY(my - pyN * hw);
      const sx1 = cX(mx + pxN * hw), sy1 = cY(my + pyN * hw);
      const tipX = cX(mx + cos * 6), tipY = cY(my + sin * 6);
      p.line(sx0, sy0, tipX, tipY, WHITE, 0.9 * envelope);
      p.line(tipX, tipY, sx1, sy1, C[5], 0.9 * envelope);
    }
    // Braided jagged lightning bolts & branching forks dancing along diagonal path
    for (const off of [-7, 0, 7]) {
      const bx0 = cX(ax + pxN * off * 0.6), by0 = cY(ay + pyN * off * 0.6);
      const bx1 = cX(endX + pxN * off * 0.4), by1 = cY(endY + pyN * off * 0.4);
      const pts = bolt(r, bx0, by0, bx1, by1, { jag: 0.065, depth: 5 }).map(([qx, qy]) => [cX(qx), cY(qy)]);
      drawArcPoly(p, pts, [off === 0 ? WHITE : C[5], C[3]], off === 0 ? 2 : 1);
      if (off === 0) {
        const brs = forks(r, pts, { count: 5, len: 24, jag: 0.28, spread: 0.85 })
          .map(path => path.map(([qx, qy]) => [cX(qx), cY(qy)]));
        for (const br of brs) drawArcPoly(p, br, [C[5], C[2]], 1);
      }
    }
    flare(p, cX(ax + 1), cY(ay + 1), 13 * envelope, envelope, recipe.palette);
    p.circle(cX(ax + 1), cY(ay + 1), Math.max(2, 4.5 * envelope), WHITE, 1);
    for (let s = 0; s < 14; s++) {
      const u = r.range(0.05, 0.96);
      const acrossOff = r.range(-15, 15) * envelope;
      const sx = cX(ax + u * reach * cos + pxN * acrossOff);
      const sy = cY(ay + u * reach * sin + pyN * acrossOff);
      sparkle(p, sx, sy, s % 3 === 0 ? 3 : 2, s % 2 ? WHITE : C[5], C[4], 0.9 * envelope);
    }
  });
  for (let y = 5; y < h - 5; y++) {
    for (let x = 5; x < w - 5; x++) {
      const i = (y * w + x) * 4;
      if (zap.data[i + 3]) over(target, x, y, zap.data.subarray(i, i + 4), 1);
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
  const R = Math.min(recipe.radius ?? 36, Math.min(ax, w - ax, ay, h - ay) - 7);
  const rng = new Rng(recipe.seed + index * 23);
  const cX = x => clamp(x, 6, w - 7);
  const cY = y => clamp(y, 6, h - 7);
  return renderCanvas(w, h, p => {
    const coreR = 5.5 + 3.2 * Math.sin(phase * TAU);
    p.disc(ax, ay, Math.min(R * 0.62, Math.floor(Math.min(w, h) / 2) - 10), C[3], dd => 0.72 * (1 - dd * dd * 0.6));
    if (recipe.variant === 'lightning') {
      p.disc(ax, ay, R * 0.42, C[5], dd => 0.85 * (1 - dd * dd));
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * TAU + phase * TAU;
        const sx = cX(ax + Math.cos(a) * R * 0.92), sy = cY(ay + Math.sin(a) * R * 0.92);
        const pts = bolt(rng, sx, sy, ax, ay, { jag: 0.2, depth: 3 }).map(([px, py]) => [cX(px), cY(py)]);
        drawArcPoly(p, pts, [WHITE, C[4]], 2);
      }
      for (let s = 0; s < 12; s++) {
        const u = (s / 12 + phase) % 1;
        const ang = u * TAU * 1.5 + s * 1.1;
        const rad = R * (1 - u * 0.72);
        p.disc(cX(ax + Math.cos(ang) * rad), cY(ay + Math.sin(ang) * rad), 3.2, C[5], dd => 0.85 * (1 - dd * dd));
        sparkle(p, cX(ax + Math.cos(ang) * rad), cY(ay + Math.sin(ang) * rad), s % 2 ? 2 : 3, WHITE, C[5], 0.95);
      }
    } else if (recipe.variant === 'frost') {
      for (let m = 0; m < 12; m++) {
        const ang = (m / 12) * TAU - phase * TAU;
        const rad = R * (0.42 + (m % 2) * 0.22);
        p.disc(cX(ax + Math.cos(ang) * rad), cY(ay + Math.sin(ang) * rad), 8.5, m % 2 ? C[4] : C[3], dd => 0.62 * (1 - dd * dd * 0.6));
      }
      for (let i = 0; i < 6; i++) {
        const u = (phase + i / 6) % 1;
        const ang = (i / 6) * TAU + phase * TAU;
        const rad = R * (0.28 + 0.62 * (1 - u));
        diamondCrystal(p, cX(ax + Math.cos(ang) * rad), cY(ay + Math.sin(ang) * rad), 5, 6.5, recipe.palette, u);
      }
    } else if (recipe.variant === 'absorb') {
      // Luminous translucent hexagonal prism shield panes + thick bevel + swirling inward streams
      const rr = R * (0.86 - 0.1 * Math.sin(phase * TAU));
      const verts = Array.from({ length: 6 }, (_, e) => {
        const a = (e / 6) * TAU - Math.PI / 6;
        return [cX(ax + Math.cos(a) * rr), cY(ay + Math.sin(a) * rr)];
      });
      for (let e = 0; e < 6; e++) {
        const a0 = verts[e], a1 = verts[(e + 1) % 6];
        const mx = (a0[0] + a1[0]) / 2, my = (a0[1] + a1[1]) / 2;
        p.disc((ax + mx) / 2, (ay + my) / 2, rr * 0.36, C[3], dd => 0.42 * (1 - dd * dd));
        p.beam(a0[0], a0[1], a1[0], a1[1], 3.2, (u, v) => v < 0.4 ? WHITE : C[5], 0.92);
        p.beam(ax + (a0[0] - ax) * 0.52, ay + (a0[1] - ay) * 0.52,
          ax + (a1[0] - ax) * 0.52, ay + (a1[1] - ay) * 0.52, 2.0, C[4], 0.78);
      }
      for (let s = 0; s < 10; s++) {
        const u = (s / 10 + phase) % 1;
        const a = (s / 10) * TAU + phase * TAU * 0.55;
        const r0 = rr * (0.95 - u * 0.72), r1 = Math.max(3, r0 - 11);
        p.beam(cX(ax + Math.cos(a) * r0), cY(ay + Math.sin(a) * r0),
          cX(ax + Math.cos(a) * r1), cY(ay + Math.sin(a) * r1), 3.4, (uu, v) => v < 0.4 ? WHITE : C[5], 0.92);
      }
    } else {
      // Solar / M87 thermal implosion: dense blazing plasma core + 8 inward tapered thermal ribbons
      p.disc(ax, ay, R * 0.54, C[4], dd => 0.85 * (1 - dd * dd * 0.45));
      for (let s = 0; s < 8; s++) {
        const u = (s / 8 + phase * 1.35) % 1;
        const a = (s / 8) * TAU + phase * 1.1;
        const radOuter = R * (0.96 - u * 0.58);
        const radInner = Math.max(4, radOuter - 15);
        const ax0 = cX(ax + Math.cos(a + 0.35) * radOuter), ay0 = cY(ay + Math.sin(a + 0.35) * radOuter);
        const ax1 = cX(ax + Math.cos(a) * radInner), ay1 = cY(ay + Math.sin(a) * radInner);
        p.beam(ax0, ay0, ax1, ay1, 5.2, (uu, v) => v < (0.4 + 0.35 * uu) ? (uu > 0.65 ? WHITE : C[5]) : C[3], uu => 0.55 + 0.45 * uu);
        sparkle(p, ax0, ay0, 2, WHITE, C[5], 0.9);
      }
      p.beam(ax - R * 0.72, ay, ax + R * 0.72, ay, 4.5, (u, v) => v < (1 - Math.abs(u - 0.5) * 1.6) ? WHITE : C[4], 0.92);
      p.beam(ax, ay - R * 0.72, ax, ay + R * 0.72, 4.5, (u, v) => v < (1 - Math.abs(u - 0.5) * 1.6) ? WHITE : C[4], 0.92);
    }
    flare(p, ax, ay, Math.max(11, R * 0.48), 0.98, recipe.palette);
    p.circle(ax, ay, coreR, WHITE, 1);
  });
}

function impactNovaFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const prog = index / Math.max(1, recipe.frames - 1);
  const k = 1 - index / recipe.frames;
  const maxR = Math.min(recipe.radius ?? 40, Math.floor(Math.min(w, h) / 2) - 7);
  const r = new Rng(recipe.seed + index * 37);
  const cX = x => clamp(x, 6, w - 7);
  const cY = y => clamp(y, 6, h - 7);
  return renderCanvas(w, h, p => {
    const drawPuffCluster = (count, spreadScale, puffSize, baseAlpha) => {
      for (let i = 0; i < count; i++) {
        const a = (i / count) * TAU + (i % 2) * 0.28 + prog * 0.35;
        const dist = maxR * spreadScale * (0.28 + 0.72 * prog) * (0.75 + (i % 3) * 0.15);
        const px = cX(ax + Math.cos(a) * dist), py = cY(ay + Math.sin(a) * dist);
        const pr = Math.max(3.5, maxR * puffSize * (0.45 + 0.55 * k));
        p.disc(px, py, pr, C[2], dd => 0.85 * baseAlpha * k * (1 - dd * dd * 0.55));
        p.disc(px, py, pr * 0.72, C[4], dd => 0.92 * baseAlpha * k * (1 - dd * dd * 0.5));
        p.disc(px, py, pr * 0.42, i < Math.ceil(count / 2) && index < 3 ? WHITE : C[5], dd => 0.95 * baseAlpha * k * (1 - dd * dd * 0.4));
      }
    };

    if (recipe.variant === 'absorb_flash') {
      const hr = maxR * (0.4 + 0.55 * prog);
      p.disc(ax, ay, hr * 0.7, C[4], dd => 0.85 * k * (1 - dd * dd * 0.4));
      for (let e = 0; e < 6; e++) {
        const a0 = (e / 6) * TAU - Math.PI / 6, a1 = ((e + 1) / 6) * TAU - Math.PI / 6;
        p.beam(cX(ax + Math.cos(a0) * hr), cY(ay + Math.sin(a0) * hr),
          cX(ax + Math.cos(a1) * hr), cY(ay + Math.sin(a1) * hr),
          Math.max(2.2, 5 * k), (u, v) => v < 0.45 ? WHITE : C[5], k);
        p.beam(cX(ax + Math.cos(a0) * hr), cY(ay + Math.sin(a0) * hr), ax, ay,
          Math.max(1.8, 3.6 * k), C[5], k * 0.9);
      }
      p.circle(ax, ay, Math.max(2, 6 * k), WHITE, 1);
      return;
    }

    // Core detonation fireball shared foundation
    const coreRad = Math.max(3, maxR * 0.54 * k + 1.5);
    p.disc(ax, ay, coreRad * 1.25, C[3], dd => 0.88 * k * (1 - dd * dd * 0.5));
    p.disc(ax, ay, coreRad * 0.85, index < 3 ? WHITE : C[5], dd => 0.98 * k * (1 - dd * dd * 0.4));

    if (recipe.variant === 'supernova') {
      // M87 S3 devastating multi-layer thermal supernova fireball
      drawPuffCluster(12, 0.78, 0.34, 1.0);
      for (let sp = 0; sp < 10; sp++) {
        const a = (sp / 10) * TAU + index * 0.06;
        const len = maxR * (0.55 + 0.45 * prog) * (sp % 2 === 0 ? 1.0 : 0.72);
        p.beam(ax, ay, cX(ax + Math.cos(a) * len), cY(ay + Math.sin(a) * len),
          Math.max(2.5, 9 * k), (u, v) => v > (1 - u * 0.85) ? 0 : (u < 0.5 && v < 0.45 ? WHITE : C[5]), Math.min(1, 0.8 + 0.2 * k));
      }
      p.ring(ax, ay, Math.max(6, maxR * (0.25 + 0.7 * prog)), Math.max(2.2, 5.5 * k), C[4], k * 0.92);
    } else if (recipe.variant === 'gold_blast') {
      // Heavy multi-cluster amber-gold thermal explosion
      drawPuffCluster(9, 0.72, 0.32, 0.96);
      for (let sp = 0; sp < 8; sp++) {
        const a = (sp / 8) * TAU + 0.2;
        const len = maxR * (0.5 + 0.48 * prog);
        p.beam(ax, ay, cX(ax + Math.cos(a) * len), cY(ay + Math.sin(a) * len),
          Math.max(2.0, 6.5 * k), (u, v) => v > (1 - u * 0.82) ? 0 : (v < 0.45 ? WHITE : C[4]), k);
      }
    } else if (recipe.variant === 'specium_burst') {
      // Tokusatsu Specium cross fireball + vertical-diagonal spark shower
      drawPuffCluster(8, 0.65, 0.28, 0.94);
      const arm = maxR * (0.45 + 0.5 * prog) * (0.55 + 0.45 * k);
      p.beam(cX(ax - arm), ay, cX(ax + arm), ay, Math.max(2.5, 8 * k), (u, v) => v < 0.45 ? WHITE : C[5], k);
      p.beam(ax, cY(ay - arm * 1.05), ax, cY(ay + arm * 1.05), Math.max(2.5, 8 * k), (u, v) => v < 0.45 ? WHITE : C[5], k);
      for (let s = 0; s < 10; s++) {
        const ang = (s / 10) * TAU + r.range(-0.2, 0.2);
        const rr = maxR * (0.35 + 0.6 * prog);
        p.line(ax, ay, cX(ax + Math.cos(ang) * rr), cY(ay + Math.sin(ang) * rr), s % 2 ? WHITE : C[4], k);
      }
    } else if (recipe.variant === 'lightning') {
      // High-voltage electric arc nova + dense plasma core
      drawPuffCluster(7, 0.58, 0.24, 0.92);
      const nb = recipe.bolts ?? 6;
      for (let b = 0; b < nb; b++) {
        const a = (b / nb) * TAU + r.range(-0.22, 0.22);
        const rr = maxR * (0.4 + 0.6 * prog);
        const pts = bolt(r, ax, ay, cX(ax + Math.cos(a) * rr), cY(ay + Math.sin(a) * rr), { jag: 0.24, depth: 3 })
          .map(([px, py]) => [cX(px), cY(py)]);
        drawArcPoly(p, pts, [index < 2 ? WHITE : C[5], C[3]], 2);
      }
    } else {
      // plasma_puff (pulse_hit / orb_hit): chunky expanding Tokusatsu cyan plasma puffs + wedges
      drawPuffCluster(7, 0.68, 0.30, 0.95);
      for (let sp = 0; sp < 6; sp++) {
        const a = (sp / 6) * TAU + prog * 0.4;
        const len = maxR * (0.45 + 0.45 * prog);
        p.beam(ax, ay, cX(ax + Math.cos(a) * len), cY(ay + Math.sin(a) * len),
          Math.max(1.8, 5.2 * k), (u, v) => v > (1 - u * 0.8) ? 0 : (v < 0.4 ? WHITE : C[5]), k);
      }
    }

    for (let s = 0; s < 12; s++) {
      const a = (s / 12) * TAU + (s % 2) * 0.15 + prog * 0.4;
      const dist = maxR * (0.25 + 0.72 * prog) * (0.72 + (s % 3) * 0.14);
      sparkle(p, cX(ax + Math.cos(a) * dist), cY(ay + Math.sin(a) * dist),
        Math.max(1, Math.round(3.2 * k)), s % 2 ? WHITE : C[5], C[4], Math.min(1, k * 1.1));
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
  const cX = x => clamp(x, 6, w - 7);
  const cY = y => clamp(y, 6, h - 7);
  let dxDir = -1, dyDir = 0;
  if (recipe.variant === 'diag_down') {
    dxDir = -9 / Math.hypot(9, 7); dyDir = -7 / Math.hypot(9, 7);
  } else if (recipe.variant === 'diag_up') {
    dxDir = -12 / Math.hypot(12, 8); dyDir = 8 / Math.hypot(12, 8);
  }
  return renderCanvas(w, h, p => {
    for (let s = 0; s < shards; s++) {
      const u = (s / shards + phase) % 1;
      const lateral = r.range(-rad * 0.55, rad * 0.55);
      const px = -dyDir, py = dxDir;
      const ox = cX(ax + dxDir * (u * rad * 1.15 - rad * 0.45) + px * lateral);
      const oy = cY(ay + dyDir * (u * rad * 1.15 - rad * 0.45) + py * lateral);
      const fade = Math.max(0.25, Math.sin(u * Math.PI));
      if (recipe.variant === 'frost' && s % 2 === 0) {
        diamondCrystal(p, ox, oy, 4, 5, recipe.palette, u);
      } else {
        const tx = cX(ox + dxDir * (5 + (s % 3) * 2)), ty = cY(oy + dyDir * (5 + (s % 3) * 2));
        p.beam(ox, oy, tx, ty, 3.6 - u * 1.8, (uu, v) => (uu < 0.4 && v < 0.5) ? WHITE : C[4], fade * 0.9);
        sparkle(p, ox, oy, s % 2 ? 2 : 1, WHITE, C[5], fade);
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
  const cX = x => clamp(x, 6, w - 7);
  const cY = y => clamp(y, 6, h - 7);
  return renderCanvas(w, h, p => {
    const outerR = Math.max(18, maxR * (0.34 + 0.66 * prog));
    const innerR = Math.max(10, outerR * 0.62);
    if (index < 3) p.disc(ax, ay, innerR * 0.9, C[5], dd => 0.72 * k * (1 - dd * dd * 0.5));
    // Thick volumetric energy shockwave shell + inner ring + radial kinetic wedges
    p.ring(ax, ay, outerR, Math.max(3.2, 8.5 * k), index < 2 ? WHITE : C[5], Math.min(1, 0.72 + 0.28 * k));
    p.ring(ax, ay, outerR - Math.max(1.5, 3.2 * k), Math.max(2.0, 4.5 * k), C[3], k * 0.92);
    p.ring(ax, ay, innerR, Math.max(2.0, 4.2 * k), C[4], k * 0.95);
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * TAU + index * 0.08;
      const r0 = outerR * 0.44;
      const r1 = outerR * (0.94 + (i % 2) * 0.14);
      p.beam(cX(ax + Math.cos(a) * r0), cY(ay + Math.sin(a) * r0),
        cX(ax + Math.cos(a) * r1), cY(ay + Math.sin(a) * r1),
        Math.max(1.8, (i % 2 === 0 ? 4.4 : 2.8) * k), (u, v) => v < 0.4 ? WHITE : C[4], k);
      if (i % 2 === 0) {
        sparkle(p, cX(ax + Math.cos(a) * outerR), cY(ay + Math.sin(a) * outerR),
          Math.max(1, Math.round(3 * k)), WHITE, C[5], Math.min(1, k * 1.1));
      }
    }
  });
}

function guardHexFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const prog = index / Math.max(1, recipe.frames - 1);
  const k = 1 - index / (recipe.frames + 0.5);
  const maxR = Math.min(recipe.radius ?? 28, Math.floor(Math.min(w, h) / 2) - 8);
  const hr = Math.max(10, maxR * (0.42 + 0.58 * prog));
  const cX = x => clamp(x, 6, w - 7);
  const cY = y => clamp(y, 6, h - 7);
  return renderCanvas(w, h, p => {
    const verts = Array.from({ length: 6 }, (_, e) => {
      const a = (e / 6) * TAU - Math.PI / 6;
      return [cX(ax + Math.cos(a) * hr), cY(ay + Math.sin(a) * hr)];
    });
    if (index < 3) {
      p.disc(ax, ay, hr * 0.68, C[4], dd => 0.72 * k * (1 - dd * dd * 0.5));
      p.circle(ax, ay, Math.max(2, 6.5 * k), WHITE, 1);
    }
    const edgeThick = index === 4 ? 1.8 : Math.max(2.2, 4.4 * k);
    for (let e = 0; e < 6; e++) {
      const a0 = verts[e], a1 = verts[(e + 1) % 6];
      if (index < 4) {
        p.beam(a0[0], a0[1], a1[0], a1[1], edgeThick, (u, v) => v < 0.4 ? WHITE : C[4], k);
      } else {
        // Final fade frame (index 4): bright dissipating corner sparkles + crisp corner arcs (NEVER empty!)
        const mx = (a0[0] + a1[0]) / 2, my = (a0[1] + a1[1]) / 2;
        p.line(a0[0], a0[1], (a0[0] + mx) / 2, (a0[1] + my) / 2, C[5], 0.85);
      }
      sparkle(p, a0[0], a0[1], index < 3 ? 3 : 2, index < 2 ? WHITE : C[5], C[4], Math.max(0.6, k));
    }
    if (index < 3) flare(p, ax, ay, hr * 0.65, k, recipe.palette);
  });
}

/** Read a SHA-pinned RGBA PNG without dependencies or a second script. */
function readNativeAtlas(recipe) {
  const key = `native:${recipe.source_atlas}`;
  if (cache.has(key)) return cache.get(key);
  const file = insideRoot(join(ROOT, recipe.source_atlas));
  const bytes = readFileSync(file);
  if (hash(bytes) !== recipe.source_sha256) throw new Error('Frozen native source SHA does not match the recipe.');
  if (bytes.subarray(0, 8).toString('hex') !== '89504e470d0a1a0a') throw new Error('Invalid PNG signature.');
  let width = 0, height = 0;
  const chunks = [];
  for (let offset = 8; offset < bytes.length;) {
    const length = bytes.readUInt32BE(offset), type = bytes.subarray(offset + 4, offset + 8).toString('ascii');
    const payload = bytes.subarray(offset + 8, offset + 8 + length);
    if (offset + length + 12 > bytes.length) throw new Error('Truncated source PNG.');
    if (type === 'IHDR') {
      width = payload.readUInt32BE(0); height = payload.readUInt32BE(4);
      if (payload[8] !== 8 || payload[9] !== 6 || payload[10] || payload[11] || payload[12]) {
        throw new Error('Native material must be a noninterlaced 8-bit RGBA PNG.');
      }
    } else if (type === 'IDAT') chunks.push(payload);
    offset += length + 12;
  }
  if (!width || !height || !chunks.length) throw new Error('Incomplete source PNG.');
  const raw = inflateSync(Buffer.concat(chunks)), stride = width * 4;
  if (raw.length !== (stride + 1) * height) throw new Error('Unexpected source PNG scanline length.');
  const result = blank(width, height);
  const paeth = (a, b, c) => {
    const p = a + b - c, aa = Math.abs(p - a), bb = Math.abs(p - b), cc = Math.abs(p - c);
    return aa <= bb && aa <= cc ? a : bb <= cc ? b : c;
  };
  for (let y = 0; y < height; y++) {
    const filter = raw[y * (stride + 1)];
    if (filter > 4) throw new Error('Unknown PNG row filter.');
    for (let x = 0; x < stride; x++) {
      const at = y * stride + x;
      const a = x >= 4 ? result.data[at - 4] : 0;
      const b = y ? result.data[at - stride] : 0;
      const c = x >= 4 && y ? result.data[at - stride - 4] : 0;
      const predictor = [0, a, b, Math.floor((a + b) / 2), paeth(a, b, c)][filter];
      result.data[at] = (raw[y * (stride + 1) + 1 + x] + predictor) & 255;
      if (x % 4 === 3 && result.data[at] !== 0 && result.data[at] !== 255) {
        throw new Error('Frozen material has nonbinary alpha.');
      }
    }
  }
  cache.set(key, result);
  return result;
}

function nativeFrame(recipe, index) {
  const source = readNativeAtlas(recipe), target = blank(...recipe.cell);
  const [sw, sh] = recipe.source_cell, [cut, removed] = recipe.cut_columns;
  if (sw - removed !== target.width || sh !== target.height || source.width !== sw * recipe.source_columns) {
    throw new Error('Native reach recipe dimensions do not match the frozen source.');
  }
  const ox = (index % recipe.source_columns) * sw, oy = Math.floor(index / recipe.source_columns) * sh;
  if (oy + sh > source.height || cut < 0 || cut + removed >= sw) throw new Error('Native source rectangle is out of range.');
  for (let y = 0; y < sh; y++) {
    const row = ((oy + y) * source.width + ox) * 4;
    target.data.set(source.data.subarray(row, row + cut * 4), y * target.width * 4);
    target.data.set(source.data.subarray(row + (cut + removed) * 4, row + sw * 4), (y * target.width + cut) * 4);
  }
  return target;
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
      for (const color of colors) {
        const delta = (color[0] - frame.data[i]) ** 2 + (color[1] - frame.data[i + 1]) ** 2 + (color[2] - frame.data[i + 2]) ** 2;
        if (delta < distance) { distance = delta; chosen = color; }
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
    throw new Error('PixelFX composition touches the cell edge; enlarge the recipe cell.');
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

function sourcesFor(recipe) {
  if (recipe.kind === 'native_reach') {
    return [{ path: recipe.source_atlas, sha256: recipe.source_sha256, operation: 'Lossless reflow of existing offline-baked PixelFX material; no palette remap.' }];
  }
  const map = {
    diagonal_beam: ['arcane/arcane-beam'],
    barrier: ['arcane/arcane-beam'],
    specium_beam: ['arcane/arcane-beam', 'impacts/bullet-impact'],
    zap_lightning_beam: ['arcane/arcane-beam'],
    m87_super_beam: ['arcane/arcane-beam', 'impacts/bullet-impact'],
    charge_vortex: ['impacts/bullet-impact'],
    impact_nova: ['impacts/bullet-impact'],
    trail_motes: ['impacts/bullet-impact'],
    plasma_orb: ['projectiles/laser-bolt'],
    rise_lance: ['projectiles/laser-bolt'],
    burst_wave: ['impacts/bullet-impact'],
    muzzle_flare: ['impacts/bullet-impact'],
    pulse_bolt: ['projectiles/laser-bolt'],
    air_pulse_bolt: ['projectiles/laser-bolt'],
    guard_hex: ['impacts/bullet-impact'],
    status_chill: ['impacts/bullet-impact'],
    dual_frost_cone: ['impacts/bullet-impact'],
    frost_impact: ['impacts/bullet-impact'],
  };
  const ids = map[recipe.kind] ?? ['impacts/bullet-impact'];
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
    case 'air_pulse_bolt': return airPulseBoltFrame(recipe, index);
    case 'muzzle_flare': return muzzleFlareFrame(recipe, index);
    case 'specium_beam': return speciumBeamFrame(recipe, index);
    case 'zap_lightning_beam': return zapLightningBeamFrame(recipe, index);
    case 'm87_super_beam': return m87SuperBeamFrame(recipe, index);
    case 'charge_vortex': return chargeVortexFrame(recipe, index);
    case 'impact_nova': return impactNovaFrame(recipe, index);
    case 'trail_motes': return trailMotesFrame(recipe, index);
    case 'plasma_orb': return plasmaOrbFrame(recipe, index);
    case 'rise_lance': return riseLanceFrame(recipe, index);
    case 'burst_wave': return burstWaveFrame(recipe, index);
    case 'guard_hex': return guardHexFrame(recipe, index);
    case 'frost_impact': return frostImpactFrame(recipe, index);
    default: return mistFrame(recipe, index);
  }
}

async function bake(id) {
  const recipe = RECIPES[id];
  const frames = [];
  for (let index = 0; index < recipe.frames; index++) {
    if (recipe.kind === 'native_reach') frames.push(nativeFrame(recipe, index));
    else frames.push(quantize(await renderRecipeFrame(recipe, index), recipe.palette));
  }
  const boxes = frames.map(frame => bounds(frame, recipe.anchor, recipe.kind === 'native_reach'));
  if (recipe.max_reach && boxes.some(value => value.box[0] + value.box[2] - 1 > recipe.max_reach)) {
    throw new Error(`${id}: visible material exceeds its native reach limit.`);
  }
  if (recipe.kind === 'barrier' && boxes.some(value => JSON.stringify(value.box) !== JSON.stringify(recipe.visible_bounds))) {
    throw new Error(`${id}: visible barrier does not match its unchanged interception bounds.`);
  }
  const { atlas, rects } = atlasFor(frames);
  const png = encodePNG(atlas.width, atlas.height, atlas.data);
  const folder = recipe.folder ?? 'zoffy';
  const fileBase = id.replace(/^(?:zoffy_)?fx_/, '');
  const path = insideRoot(recipe.output_path ? join(ROOT, recipe.output_path) : join(OUTPUT, folder, `${fileBase}.png`));
  return {
    path, png,
    entry: {
      id, texture: `res://${relative(ROOT, path).split(sep).join('/')}`, rects,
      anchor: recipe.anchor, ticks: recipe.ticks, loop: recipe.loop,
      visual_scale: 1, display_scale: [1, 1], alpha_binary: true,
      color_parameter: recipe.color_parameter ?? true, source_kind: 'pixelfx_code_baked', license: 'MIT',
      ...(recipe.dedicated_to !== null ? { dedicated_to: recipe.dedicated_to ?? 'zoffy' } : {}),
      ...(recipe.ordinary_melee_only ? { ordinary_melee_only: true } : {}),
      orientation: 'authored',
      ...(['diagonal_beam', 'native_reach', 'specium_beam', 'zap_lightning_beam', 'm87_super_beam'].includes(recipe.kind) ? { full_frame: true, emission_anchor: true } : {}),
      atlas_sha256: hash(png), frame_boxes: boxes.map(value => value.box),
      bake: {
        tool: 'res://tools/art/bake_pixelfx.mjs', tool_sha256: hash(readFileSync(TOOL)),
        recipe: JSON.parse(JSON.stringify(recipe)), sources: sourcesFor(recipe),
        pixel_operation: recipe.kind === 'native_reach'
          ? 'Lossless removal of the stated shaft columns from frozen PixelFX material; both ends, original palette, binary alpha, and per-phase timing remain unchanged.'
          : 'Existing PixelFX particle-layer / beam-frame composition, nearest-neighbour native raster, fixed Bayer alpha and shared seven-color quantization.',
        alpha_values: [0, 255], frame_rgba_sha256: frames.map(frame => hash(frame.data)),
        visible_pixels: boxes.map(value => value.count),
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
  for (const id of [...new Set(ids)]) {
    if (!RECIPES[id]) throw new Error(`Unknown recipe: ${id}`);
    const result = await bake(id);
    if (check) {
      if (!existsSync(result.path) || hash(readFileSync(result.path)) !== result.entry.atlas_sha256) {
        throw new Error(`${id}: installed PNG is not reproducible from this recipe.`);
      }
      if (JSON.stringify(registry[id]) !== JSON.stringify(result.entry)) throw new Error(`${id}: registry does not match baked data.`);
    } else {
      insideRoot(result.path);
      mkdirSync(dirname(result.path), { recursive: true });
      writeFileSync(result.path, result.png);
      text = replaceEntry(text, id, result.entry);
    }
    console.log(JSON.stringify({ id, mode: check ? 'check' : 'write', texture: result.entry.texture, frames: result.entry.rects.length, sha256: result.entry.atlas_sha256, frame_boxes: result.entry.frame_boxes }));
  }
  if (write) {
    JSON.parse(text);
    writeFileSync(REGISTRY, text);
  }
}

main().catch(error => { console.error(error.stack ?? error); process.exitCode = 1; });
