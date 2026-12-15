#!/usr/bin/env node
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { isDeepStrictEqual } from 'node:util';
import {
  Rng, TAU, WHITE, clearFrame, composite, createFrame, crystal, hex, painterFor, sparkle,
} from '../../third_party/pixelfx/src/core/index.js';
import { edgeFade } from '../../third_party/pixelfx/tools/lib/fxlib.mjs';
import { encodePNG } from '../../third_party/pixelfx/tools/lib/png.mjs';

const TOOL = fileURLToPath(import.meta.url);
const ROOT = realpathSync(resolve(dirname(TOOL), '../..'));
const REGISTRY = join(ROOT, 'content/presentation/phase3_projectiles.json');
const ID = 'fx_status_chill';
const TOOL_PATH = 'res://tools/art/bake_pixelfx.mjs';
const ICE = ['#0a163c', '#102f5e', '#175288', '#2278b4', '#38a0d8', '#68cef0', '#a4effa', '#dbfaff', '#ffffff'];
const COLORS = {
  main: ['#0a163c', '#0f2958', '#144478', '#1c64a0', '#2c88c4', '#48aee0', '#74d4f2', '#a8effa', '#d8faff', '#f2feff', '#ffffff'],
  alt: ['#1d1e5c', '#363b8a', '#5a62b8', '#8c96e4', '#bfc8f8', '#78f0e8', '#c6fff8'],
  hot: ['#2c88c4', '#68cef0', '#b4f6ff', '#e8fdff', '#ffffff'],
};
const RECIPE = {
  kind: 'status_chill', folder: 'shared', dedicated_to: null, seed: 605160,
  cell: [112, 156], anchor: [56, 148], frames: 8, ticks: 4, loop: true, palette: ICE,
  description: 'Looping pixel frost crystals at the ankles plus drifting ice shards and cold vapor around chilled fighters.',
};
const BAYER = [
  0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26,
  12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22,
  3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25,
  15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21,
];

const hash = data => createHash('sha256').update(data).digest('hex');
const clamp = (value, low, high) => Math.max(low, Math.min(high, value));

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

function blank(width, height) {
  return { width, height, data: new Uint8ClampedArray(width * height * 4) };
}

function clearMargins(rgbaObj, margin = 2) {
  const { width, height, data } = rgbaObj;
  for (let row = 0; row < height; row++) {
    for (let column = 0; column < width; column++) {
      if (column < margin || column >= width - margin || row < margin || row >= height - margin) {
        data.fill(0, (row * width + column) * 4, (row * width + column) * 4 + 4);
      }
    }
  }
  return rgbaObj;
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


function statusChillFrame(recipe, index) {
  const [width, height] = recipe.cell, [anchorX, anchorY] = recipe.anchor;
  const primary = COLORS.main.map(hex), accent = COLORS.alt.map(hex), hot = COLORS.hot.map(hex);
  const phase = index / recipe.frames;
  const random = new Rng(recipe.seed);
  return renderCanvas(width, height, painter => {
    for (let mist = 0; mist < 12; mist++) {
      const angle = phase * TAU + mist * 0.65;
      const mx = clamp(anchorX + Math.cos(angle) * random.range(6, 24), 16, width - 17);
      const my = clamp(anchorY - 8 + Math.sin(angle * 2) * 3 - (mist % 3) * 4, 20, anchorY - 5);
      painter.disc(mx, my, random.range(5, 9), mist % 3 ? primary[5] : accent[4], dd => 0.42 * (1 - dd * dd));
    }
    const spikes = [
      [anchorX - 24, anchorY - 4, 16, 5.5, -4], [anchorX - 12, anchorY - 3, 22, 6.5, -2],
      [anchorX + 12, anchorY - 3, 23, 6.5, 2], [anchorX + 24, anchorY - 4, 15, 5.5, 4],
    ];
    spikes.forEach(([sx, sy, sh, sw, lean], spike) => {
      crystal(painter, sx, sy, sh, sw, lean, recipe.palette, { a: 0.96, glint: (phase + spike * 0.23) % 1 });
    });
    for (let shard = 0; shard < 14; shard++) {
      const ang = random.range(0, TAU) + phase * TAU, radX = random.range(14, 30);
      const sx = clamp(anchorX + Math.cos(ang) * radX, 14, width - 15);
      const sy = clamp(anchorY - 20 - (shard % 6) * 19 - ((phase + shard * 0.11) % 1) * 12, 16, anchorY - 12);
      sparkle(painter, sx, sy, shard % 3 === 0 ? 3 : 2, shard % 2 === 0 ? WHITE : hot[3], accent[3], 0.85);
    }
  });
}

function quantize(frame) {
  const colors = [...new Set([...COLORS.main, ...COLORS.alt, ...COLORS.hot])].map(text =>
    [1, 3, 5].map(offset => Number.parseInt(text.slice(offset, offset + 2), 16)));
  for (let rowY = 0; rowY < frame.height; rowY++) {
    for (let columnX = 0; columnX < frame.width; columnX++) {
      const offset = (rowY * frame.width + columnX) * 4;
      const threshold = (BAYER[(rowY % 8) * 8 + (columnX % 8)] + 0.5) * 255 / 64;
      if (frame.data[offset + 3] < 24 || frame.data[offset + 3] < threshold) {
        frame.data.fill(0, offset, offset + 4);
        continue;
      }
      let chosen = colors[0], distance = Infinity;
      for (const color of colors) {
        const dr = color[0] - frame.data[offset];
        const dg = color[1] - frame.data[offset + 1];
        const db = color[2] - frame.data[offset + 2];
        const delta = dr * dr + dg * dg + db * db;
        if (delta < distance) { distance = delta; chosen = color; }
      }
      frame.data.set([...chosen, 255], offset);
    }
  }
  return frame;
}

function bounds(frame, anchor) {
  let x0 = frame.width, y0 = frame.height, x1 = -1, y1 = -1, count = 0;
  for (let rowY = 0; rowY < frame.height; rowY++) {
    for (let columnX = 0; columnX < frame.width; columnX++) {
      if (!frame.data[(rowY * frame.width + columnX) * 4 + 3]) continue;
      x0 = Math.min(x0, columnX); y0 = Math.min(y0, rowY); x1 = Math.max(x1, columnX); y1 = Math.max(y1, rowY); count++;
    }
  }
  if (!count) throw new Error('PixelFX composition produced an empty frame.');
  if (x0 === 0 || y0 === 0 || x1 === frame.width - 1 || y1 === frame.height - 1) {
    throw new Error(`PixelFX composition touches the cell edge (${frame.width}x${frame.height}: box [${x0},${y0},${x1},${y1}]); adjust margin.`);
  }
  return { box: [x0 - anchor[0], y0 - anchor[1], x1 - x0 + 1, y1 - y0 + 1], count };
}

function atlasFor(frames) {
  const columns = Math.min(4, frames.length), rows = Math.ceil(frames.length / columns);
  const [width, height] = [frames[0].width, frames[0].height];
  const atlas = blank(columns * width, rows * height), rects = [];
  for (let index = 0; index < frames.length; index++) {
    const columnX = (index % columns) * width, rowY = Math.floor(index / columns) * height;
    rects.push([columnX, rowY, width, height]);
    for (let row = 0; row < height; row++) {
      const start = row * width * 4;
      atlas.data.set(frames[index].data.subarray(start, start + width * 4), ((rowY + row) * atlas.width + columnX) * 4);
    }
  }
  return { atlas, rects };
}

function sources() {
  return [
    'src/core/index.js', 'src/core/math.js', 'src/core/color.js', 'src/core/sim.js',
    'src/core/fx.js', 'src/core/painter.js', 'tools/lib/fxlib.mjs', 'tools/lib/png.mjs',
  ].map(id => {
    const path = `third_party/pixelfx/${id}`;
    return { id, path: `res://${path}`, sha256: hash(readFileSync(join(ROOT, path))) };
  });
}

function bake(reviewStatus) {
  const frames = Array.from({ length: RECIPE.frames }, (_, index) => quantize(statusChillFrame(RECIPE, index)));
  const boxes = frames.map(frame => bounds(frame, RECIPE.anchor));
  const { atlas, rects } = atlasFor(frames);
  const png = encodePNG(atlas.width, atlas.height, atlas.data);
  return {
    png,
    entry: {
      id: ID,
      texture: `res://assets/fx/phase3/${RECIPE.folder}/status_chill.png`,
      rects,
      anchor: RECIPE.anchor,
      ticks: RECIPE.ticks,
      loop: RECIPE.loop,
      visual_scale: 1,
      display_scale: [1, 1],
      alpha_binary: true,
      color_parameter: true,
      source_kind: 'pixelfx_code_baked',
      license: 'MIT',
      orientation: 'authored',
      atlas_sha256: hash(png),
      frame_boxes: boxes.map(frame => frame.box),
      bake: {
        tool: TOOL_PATH,
        tool_sha256: hash(readFileSync(TOOL)),
        recipe: RECIPE,
        sources: sources(),
        pixel_operation: 'PixelFX crystal spikes, vapor and sparkles, ordered 8x8 Bayer binary alpha and ice palette quantization.',
        alpha_values: [0, 255],
        frame_rgba_sha256: frames.map(frame => hash(frame.data)),
        visible_pixels: boxes.map(frame => frame.count),
        review_status: reviewStatus,
      },
    },
  };
}

function main() {
  const args = process.argv.slice(2);
  const check = args.includes('--check');
  const mode = check ? '--check' : '--write';
  if (!args.includes(mode)) throw new Error('Choose --check or --write.');
  args.splice(args.indexOf(mode), 1);
  if (args.length === 2 && args[0] === '--recipe') {
    if (args[1] !== ID) throw new Error(`Unknown PixelFX recipe ${args[1]}. For curated FX use tools/art/install_flow_fx.py --id <id>.`);
  } else if (args.length !== 1 || args[0] !== '--all') {
    throw new Error(`Choose --all or --recipe ${ID} and exactly one of --write / --check.`);
  }
  const text = readFileSync(insideRoot(REGISTRY), 'utf8');
  const registry = JSON.parse(text);
  const installed = registry[ID];
  if (installed?.id !== ID || installed.source_kind !== 'pixelfx_code_baked' || installed.bake?.tool !== TOOL_PATH) {
    throw new Error(`${ID}: missing or owned by another installer.`);
  }
  const { png, entry } = bake(installed.bake.review_status);
  if (installed.texture !== entry.texture) throw new Error(`${ID}: unexpected registered texture.`);
  const path = insideRoot(join(ROOT, entry.texture.slice('res://'.length)));
  const identical = existsSync(path) && hash(readFileSync(path)) === entry.atlas_sha256;
  if (check) {
    if (!identical) throw new Error(`${ID}: installed PNG is not reproducible from this recipe.`);
    if (!isDeepStrictEqual(installed, entry)) throw new Error(`${ID}: registry does not match baked data.`);
  } else {
    if (installed.atlas_sha256 !== entry.atlas_sha256) entry.bake.review_status = 'pending_root_runtime_review';
    const format = value => JSON.stringify(value, null, 2).replaceAll('\n', '\n  ');
    const updated = text.replace(format(installed), () => format(entry));
    if (!isDeepStrictEqual(JSON.parse(updated), { ...registry, [ID]: entry })) throw new Error('Unexpected registry format.');
    if (!identical) {
      mkdirSync(dirname(path), { recursive: true });
      writeFileSync(path, png);
    }
    if (updated !== text) writeFileSync(REGISTRY, updated);
  }
  console.log(JSON.stringify({ id: ID, mode: mode.slice(2), frames: entry.rects.length, sha256: entry.atlas_sha256 }));
}

main();
