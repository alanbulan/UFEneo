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
const ICE = ['#102e47', '#225574', '#397d9b', '#62adc6', '#a1dce6', '#d9f5f3', '#ffffff'];
const ZAP = ['#09294b', '#145585', '#237faa', '#50bdd6', '#9beaf2', '#dbfbfa', '#ffffff'];
const RECIPES = {
  fx_status_chill: {
    kind: 'status_chill', folder: 'shared', dedicated_to: null, seed: 605160,
    cell: [112, 156], anchor: [56, 148], frames: 8, ticks: 4, loop: true, palette: ICE,
    description: 'Looping pixel frost crystals at the ankles plus drifting ice shards and cold vapor around chilled fighters.',
  },
  zoffy_fx_pulse_flight: {
    kind: 'pulse_bolt', seed: 605161, cell: [64, 40], anchor: [18, 20],
    frames: 6, ticks: 2, loop: true, palette: ZAP, length: 28,
    description: 'Compact forward-projecting Tokusatsu energy bolt; nose sits well ahead of spawn anchor so the wake never pierces back through Zoffy arm.',
  },
  zoffy_fx_pulse_start: {
    kind: 'muzzle_flare', seed: 605162, cell: [48, 48], anchor: [24, 24],
    frames: 4, ticks: 1, loop: false, palette: ZAP, radius: 14, rays: 6,
    description: 'Brief palm muzzle ring and ray burst on palm-shot launch.',
  },
  zoffy_fx_specium_start: {
    kind: 'muzzle_flare', seed: 605163, cell: [64, 64], anchor: [32, 32],
    frames: 4, ticks: 1, loop: false, palette: ZAP, radius: 22, rays: 8, cross: true,
    description: 'Sharp vertical-horizontal Tokusatsu Specium cross-star flare aligned with the upright right palm edge.',
  },
  zoffy_fx_specium_ray: {
    kind: 'specium_beam', seed: 605164, cell: [384, 88], anchor: [14, 44],
    frames: 10, ticks: 1, loop: false, palette: ZAP, length: 340,
    description: 'Tokusatsu Specium Ray: dazzling white core, ice-blue rim, cross flare at hand blade, and dense crackling vertical/diagonal Specium spark shower.',
  },
  zoffy_fx_zap_beam: {
    kind: 'zap_lightning_beam', seed: 605165, cell: [384, 112], anchor: [14, 56],
    frames: 26, ticks: 1, loop: false, palette: ZAP, length: 360,
    description: 'High-voltage Z-Ray branching electric arcs and spark discharge from dual forward palms; exact 26 pose-clock phases.',
  },
  zoffy_fx_frost_flight: {
    kind: 'mist_projectile', seed: 605166, cell: [112, 80], anchor: [56, 40],
    frames: 8, ticks: 3, loop: true, palette: ICE,
    description: 'Dense swirling cryogenic blizzard vortex embedded with faceted diamond ice crystals and frost motes.',
  },
  zoffy_fx_frost_cone: {
    kind: 'dual_frost_cone', seed: 605167, cell: [160, 96], anchor: [10, 42],
    frames: 12, ticks: 2, loop: false, palette: ICE, max_reach: 146,
    description: 'Twin-stream cryogenic frost blast erupting simultaneously from Zoffy upper and lower palms, billowing forward with ice crystals.',
  },
  zoffy_fx_frost_hit: {
    kind: 'frost_impact', seed: 605168, cell: [96, 96], anchor: [48, 48],
    frames: 8, ticks: 2, loop: false, palette: ICE,
    description: 'Shattering cryogenic crystal burst and freezing cold vapor on Ultra Frost hit.',
  },
  zoffy_fx_air_zap_beam: {
    kind: 'diagonal_beam', seed: 605154, cell: [272, 168], anchor: [16, 24],
    frames: 8, ticks: 1, loop: false, palette: ZAP,
    length: 260, direction: [2, 1], half_width: 11,
    description: 'Airborne Z electric beam, authored diagonally down-right; 260 native pixels along its axis.',
  },
  zoffy_fx_m87_beam: {
    kind: 'native_reach', seed: null, cell: [592, 120], anchor: [18, 60],
    frames: 36, ticks: 1, loop: false,
    source_atlas: 'art/fighters/zoffy/fx/m87_beam-source.png',
    source_sha256: 'bf204cbc1268cfd494fc097d72662d9c4ef9f182a77d89e770d133c53d95cf74',
    source_cell: [640, 120], source_columns: 4, cut_columns: [160, 48], max_reach: 560,
    description: 'Preserve every original PixelFX material pixel except 48 columns of common straight shaft; never resize, repaint, or change timing.',
  },
  zoffy_fx_barrier: {
    kind: 'barrier', seed: 605155, cell: [90, 128], anchor: [8, 64],
    frames: 8, ticks: 2, loop: true, palette: ZAP,
    visible_bounds: [0, -56, 74, 112],
    description: 'Six existing PixelFX electric-beam strips form a forward hexagonal wall, matching the existing interception box; no Q aura.',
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

function muzzleFlareFrame(recipe, index) {
  const [w, h] = recipe.cell, [ax, ay] = recipe.anchor;
  const C = fit(recipe.palette, 7);
  const k = 1 - index / recipe.frames;
  return renderCanvas(w, h, p => {
    const r = recipe.radius * (0.45 + 0.55 * (index / Math.max(1, recipe.frames - 1)));
    p.ring(ax, ay, r, Math.max(1.5, 3 * k), index === 0 ? WHITE : C[4], k * 0.95);
    flare(p, ax, ay, recipe.radius * (0.65 + 0.45 * k), k, recipe.palette);
    if (recipe.cross) {
      const arm = recipe.radius * (0.75 + 0.25 * Math.sin(index * 1.1));
      p.line(ax - arm * 0.8, ay, ax + arm * 1.25, ay, u => Math.abs(u - 0.4) < 0.3 ? WHITE : C[5], k);
      p.line(ax, ay - arm * 1.15, ax, ay + arm * 1.15, u => Math.abs(u - 0.5) < 0.35 ? WHITE : C[5], k);
      p.line(ax - arm * 0.55, ay - arm * 0.55, ax + arm * 0.55, ay + arm * 0.55, C[4], k * 0.7);
      p.line(ax - arm * 0.55, ay + arm * 0.55, ax + arm * 0.55, ay - arm * 0.55, C[4], k * 0.7);
    }
    p.circle(ax, ay, Math.max(1.5, 5.5 * k), WHITE, 1);
    sparkle(p, ax, ay, Math.max(2, Math.round(6 * k)), WHITE, C[4], 0.8 * k);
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
  const fade = index < 2 ? 0.9 : index > 21 ? clamp((26 - index) / 4.5, 0.25, 1) : 1.0;
  const reach = index === 0 ? 190 : index === 1 ? 315 : recipe.length;
  const r = new Rng(recipe.seed + Math.floor(index / 2) * 131 + (index % 2) * 17);
  return renderCanvas(w, h, p => {
    // Punchy high-voltage plasma spine (visible weight matching M87 scale tier)
    p.beam(ax, ay, ax + reach, ay, 9.5 * fade, (u, v) => {
      const taper = 1 - Math.max(0, u - 0.92) * 8;
      if (v > taper) return 0;
      return v < 0.36 ? WHITE : v < 0.65 ? C[5] : v < 0.86 ? C[4] : C[3];
    }, fade);
    // Bold braided jagged lightning paths with sharp high-voltage forks
    for (const off of [-8, 0, 8]) {
      const mainPts = bolt(r, ax + 2, ay + off * 0.5, ax + reach, ay + off * 0.35, { jag: 0.055, depth: 5 })
        .map(([px, py]) => [clamp(px, 6, w - 7), clamp(py, 10, h - 11)]);
      drawArcPoly(p, mainPts, [off === 0 ? WHITE : C[5], C[3]], 2);
      const branchPaths = forks(r, mainPts, { count: 5, len: 28, jag: 0.3, spread: 0.9 })
        .map(path => path.map(([px, py]) => [clamp(px, 6, w - 7), clamp(py, 8, h - 9)]));
      for (const br of branchPaths) drawArcPoly(p, br, [C[5], C[3]], 1);
    }
    // Electric discharge bursts along the beam and twin-palm root flare
    for (let s = 0; s < 18; s++) {
      const sx = ax + r.range(10, reach - 8);
      const sy = clamp(ay + r.range(-20, 20), 10, h - 11);
      sparkle(p, sx, sy, r.chance(0.4) ? 3 : 2, s % 2 === 0 ? WHITE : C[5], C[3], 0.85 * fade);
    }
    flare(p, ax + 2, ay, 10 * fade + 3, fade, recipe.palette);
    p.circle(ax + 2, ay, 4.5 * fade, WHITE, 1);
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
  const target = blank(...recipe.cell);
  const beam = await source('arcane/arcane-beam', recipe.seed, recipe.palette);
  const pixels = frameAt(beam, index / recipe.frames * 1.2);
  // Placement of module strips, not newly drawn polygon pixels. The outer
  // bounds deliberately coincide with the unchanged simulation rectangle.
  const vertices = [[37, -56], [73, -32], [73, 31], [37, 55], [0, 31], [0, -32]];
  for (let y = 0; y < target.height; y++) {
    for (let x = 0; x < target.width; x++) {
      const px = x - recipe.anchor[0], py = y - recipe.anchor[1];
      const [bx, by, bw, bh] = recipe.visible_bounds;
      if (px < bx || px >= bx + bw || py < by || py >= by + bh) continue;
      for (let edge = 0; edge < vertices.length; edge++) {
        const a = vertices[edge], b = vertices[(edge + 1) % vertices.length];
        const dx = b[0] - a[0], dy = b[1] - a[1], length = Math.hypot(dx, dy);
        const along = ((px - a[0]) * dx + (py - a[1]) * dy) / length;
        const across = (-(px - a[0]) * dy + (py - a[1]) * dx) / length;
        if (along < -1 || along > length + 1 || Math.abs(across) > 2.6) continue;
        const sx = 41 + 12 + ((Math.round(along) + edge * 19 + 144) % 144);
        const sy = clamp(Math.round(60 + across / 0.35), 0, beam.h - 1);
        const i = (sy * beam.w + sx) * 4;
        over(target, x, y, pixels.subarray(i, i + 4));
      }
    }
  }
  return target;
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
    muzzle_flare: ['impacts/bullet-impact'],
    pulse_bolt: ['projectiles/laser-bolt'],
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
    case 'muzzle_flare': return muzzleFlareFrame(recipe, index);
    case 'specium_beam': return speciumBeamFrame(recipe, index);
    case 'zap_lightning_beam': return zapLightningBeamFrame(recipe, index);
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
  const path = insideRoot(join(OUTPUT, folder, `${fileBase}.png`));
  return {
    path, png,
    entry: {
      id, texture: `res://${relative(ROOT, path).split(sep).join('/')}`, rects,
      anchor: recipe.anchor, ticks: recipe.ticks, loop: recipe.loop,
      visual_scale: 1, display_scale: [1, 1], alpha_binary: true,
      color_parameter: true, source_kind: 'pixelfx_code_baked', license: 'MIT',
      ...(recipe.dedicated_to !== null ? { dedicated_to: recipe.dedicated_to ?? 'zoffy' } : {}),
      orientation: 'authored',
      ...(['diagonal_beam', 'native_reach', 'specium_beam', 'zap_lightning_beam'].includes(recipe.kind) ? { full_frame: true, emission_anchor: true } : {}),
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
