"""Deterministic retro 2x2 RGB arcade pixel-art VFX baker and validator.

Replaces smooth LANCZOS/no-dither Flow FX, unquantized GPT impact specks,
cloned cones/clouds/trails, glass-door barriers, and plain crosses with
authentic 2x2 chunky pixel silhouettes, multi-hue RGB hue-shifted ramps
(<=24 colors/atlas), 4x4 Bayer ordered dithering, selective 1x1 RGB glints,
and strict binary Alpha {0, 255}.

Usage:
    .venv/bin/python tools/art/rgb_pixelfx_baker.py --prototype /abs/path/sheet.png
    .venv/bin/python tools/art/rgb_pixelfx_baker.py --all
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
PHASE3_JSON = ROOT / "content/presentation/phase3_projectiles.json"
IMPACT_JSON = ROOT / "content/presentation/impact_effects.json"
CHARGE_POLICY_JSON = ROOT / "content/presentation/charge_overlay_policy.json"
SEVEN_META_JSON = ROOT / "art/fighters/ultraseven/flow-20261124/staged/fx/metadata.json"

KEEP_LOCKED_IDS = frozenset({
    "beam_loop",
    "zetton_super_fire",
    "zetton_fireball",
    "zetton_beam",
    "dust",
    "explosion",
    "fx_status_chill",
    "charge_aura",
    "charge_aura_orange",
})

BAYER4 = np.array([
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
], dtype=np.float32) / 16.0 - 0.5


def _hex(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# Dark-to-bright multi-hue RGB ramps (all <= 14 colors; accents push total <= 20)
PALETTES: dict[str, dict[str, Any]] = {
    "spacium": {
        "ramp": [_hex(c) for c in ("#3C1878", "#24289C", "#1854D8", "#1098FF", "#3CE2FF", "#9AF8FF", "#ECFFFF", "#FFFFFF")],
        "accents": [_hex("#FF44D4"), _hex("#FFE860"), _hex("#FFFFFF")],
    },
    "water": {
        "ramp": [_hex(c) for c in ("#2C1E7A", "#1C3CA8", "#1078D8", "#18BAE8", "#5AE8FF", "#B8FAFF", "#EEFFFF", "#FFFFFF")],
        "accents": [_hex("#D070FF"), _hex("#88FFFF"), _hex("#FFFFFF")],
    },
    "air_catch": {
        "ramp": [_hex(c) for c in ("#581480", "#3828A8", "#2464DC", "#20B8F8", "#9C78FF", "#E878FF", "#FFDCFF", "#FFFFFF")],
        "accents": [_hex("#48F4FF"), _hex("#FF44C8"), _hex("#FFFFFF")],
    },
    "catch_gold": {
        "ramp": [_hex(c) for c in ("#681444", "#B82418", "#EA6800", "#FCB414", "#FDE038", "#FFF898", "#FFFFFF")],
        "accents": [_hex("#38ECFF"), _hex("#FF40C8"), _hex("#FFFFFF")],
    },
    "fire": {
        "ramp": [_hex(c) for c in ("#4C0828", "#980800", "#DC1E00", "#FA5C00", "#FC9E04", "#FDE028", "#FFF688", "#FFFCE8")],
        "accents": [_hex("#18D4FF"), _hex("#FF38B8"), _hex("#FFFFFF")],
    },
    "fire_guard": {
        "ramp": [_hex(c) for c in ("#54101C", "#A02008", "#E86408", "#FCA810", "#FFE448", "#FFFAC0", "#FFFFFF")],
        "accents": [_hex("#20E4FF"), _hex("#A8FCFF"), _hex("#FF48C4")],
    },
    "m87": {
        "ramp": [_hex(c) for c in ("#88105C", "#3E1CA0", "#1852E4", "#10B2FF", "#48F0FF", "#FFE248", "#FFFAC4", "#FFFFFF")],
        "accents": [_hex("#FF3448"), _hex("#FF58E0"), _hex("#FFFFFF")],
    },
    "zap": {
        "ramp": [_hex(c) for c in ("#6C1C88", "#2430B0", "#1484F8", "#50E8FF", "#FF8C04", "#FFD420", "#FFF894", "#FFFFFF")],
        "accents": [_hex("#38F0FF"), _hex("#FF40D0"), _hex("#FFFFFF")],
    },
    "frost": {
        "ramp": [_hex(c) for c in ("#482088", "#2244B8", "#188EE8", "#3CE0FF", "#9AF6FF", "#E4FFFF", "#FFFFFF")],
        "accents": [_hex("#FF78E8"), _hex("#B0FFE8"), _hex("#FFFFFF")],
    },
    "emerium": {
        "ramp": [_hex(c) for c in ("#242474", "#0C6470", "#0C9E54", "#24DC58", "#7CFF74", "#D8FFC4", "#FFFFFF")],
        "accents": [_hex("#FFE038"), _hex("#FF449C"), _hex("#28E8FF")],
    },
    "impact_arcade": {
        "ramp": [_hex(c) for c in ("#5C103C", "#B01818", "#F44C00", "#FCA814", "#FDE448", "#FFF89E", "#FFFFFF")],
        "accents": [_hex("#28E8FF"), _hex("#FF3EC4"), _hex("#FFFFFF")],
    },
    "guard_hex": {
        "ramp": [_hex(c) for c in ("#5A1C88", "#2836B0", "#1888F0", "#44E2FF", "#B8FBFF", "#FFFFFF")],
        "accents": [_hex("#FFE458"), _hex("#FF48D4"), _hex("#FFFFFF")],
    },
    "teleport": {
        "ramp": [_hex(c) for c in ("#341064", "#701CA8", "#C828D8", "#4898FF", "#58F0FF", "#F0E0FF", "#FFFFFF")],
        "accents": [_hex("#FFE458"), _hex("#30F0FF"), _hex("#FFFFFF")],
    },
}


def _hash_seed(tag: str) -> int:
    return int.from_bytes(hashlib.sha256(tag.encode("utf-8")).digest()[:4], "little")


def _value_noise(h: int, w: int, cell: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    gh = max(2, int(math.ceil(h / cell)) + 2)
    gw = max(2, int(math.ceil(w / cell)) + 2)
    grid = rng.random((gh, gw), dtype=np.float32)
    yy = np.arange(h, dtype=np.float32)[:, None] / cell
    xx = np.arange(w, dtype=np.float32)[None, :] / cell
    y0 = np.floor(yy).astype(np.int32)
    x0 = np.floor(xx).astype(np.int32)
    fy = yy - y0
    fx = xx - x0
    fy = fy * fy * (3.0 - 2.0 * fy)
    fx = fx * fx * (3.0 - 2.0 * fx)
    v00 = grid[y0, x0]
    v01 = grid[y0, x0 + 1]
    v10 = grid[y0 + 1, x0]
    v11 = grid[y0 + 1, x0 + 1]
    return (v00 * (1 - fx) + v01 * fx) * (1 - fy) + (v10 * (1 - fx) + v11 * fx) * fy


def _fbm(h: int, w: int, seed: int, base_cell: float = 5.0) -> np.ndarray:
    n1 = _value_noise(h, w, max(1.5, base_cell), seed)
    n2 = _value_noise(h, w, max(1.2, base_cell * 0.5), seed + 17)
    n3 = _value_noise(h, w, max(1.0, base_cell * 0.25), seed + 53)
    return 0.58 * n1 + 0.28 * n2 + 0.14 * n3


def _quantize_grid(
    field: np.ndarray,
    alpha_field: np.ndarray,
    pal_name: str,
    *,
    alpha_cut: float = 0.22,
    dither_amp: float = 0.52,
    alpha_dither: float = 0.18,
    accent_mask: np.ndarray | None = None,
    accent_mode: int = 0,
    upscale_2x: bool = True,
) -> np.ndarray:
    """Map logical grid intensities into coarse Bayer-dithered RGB pixels + binary Alpha."""
    h, w = field.shape
    pal = PALETTES[pal_name]
    ramp = np.array(pal["ramp"], dtype=np.uint8)
    n_col = len(ramp)
    b4 = np.tile(BAYER4, ((h + 3) // 4, (w + 3) // 4))[:h, :w]

    # Binary alpha with ordered Bayer fringe dissolution (no 1px noise spray).
    vis = (alpha_field + b4 * alpha_dither) >= alpha_cut
    f_clamp = np.clip(field, 0.0, 1.0)
    idx_f = f_clamp * (n_col - 1) + b4 * dither_amp
    idx = np.clip(np.rint(idx_f).astype(np.int32), 0, n_col - 1)

    rgb = ramp[idx]
    if accent_mask is not None and accent_mask.any():
        ac_arr = np.array(pal["accents"], dtype=np.uint8)
        yy_i, xx_i = np.indices((h, w))
        a_idx = (yy_i * 7 + xx_i * 13) % len(ac_arr)
        use = vis & accent_mask
        rgb[use] = ac_arr[a_idx[use]]

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[vis, :3] = rgb[vis]
    rgba[vis, 3] = 255
    if not upscale_2x:
        return rgba
    return np.repeat(np.repeat(rgba, 2, axis=0), 2, axis=1)


def _prune_isolated_1px(rgba: np.ndarray) -> np.ndarray:
    """Keep crisp 2x2 structural pixels and intentional glints; strip stray 1px orphans."""
    mask = (rgba[:, :, 3] > 0).astype(np.uint8)
    n_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if n_labels <= 1:
        return rgba
    areas = stats[1:, cv2.CC_STAT_AREA]
    major = np.zeros_like(mask)
    for i, a in enumerate(areas, 1):
        if a >= 4:
            major[labels == i] = 1
    if not major.any():
        return rgba
    near = cv2.dilate(major, np.ones((11, 11), dtype=np.uint8), iterations=1) > 0
    drop = np.zeros_like(mask, dtype=bool)
    for i, a in enumerate(areas, 1):
        if a == 1 and not (near & (labels == i)).any():
            drop[labels == i] = True
    out = rgba.copy()
    out[drop] = 0
    return out


def _add_1px_glints(
    rgba: np.ndarray,
    points: list[tuple[int, int, int, int]],
    pal_name: str,
) -> np.ndarray:
    """Stamp 1x1 arcade RGB sparkle glints (cx, cy, kind: 0=cross,1=dot, size:1..3)."""
    h, w, _ = rgba.shape
    pal = PALETTES[pal_name]
    accs = pal["accents"]
    out = rgba.copy()
    for i, (cx, cy, kind, sz) in enumerate(points):
        col = np.array([*accs[i % len(accs)], 255], dtype=np.uint8)
        white = np.array([255, 255, 255, 255], dtype=np.uint8)
        if not (0 <= cx < w and 0 <= cy < h):
            continue
        out[cy, cx] = white if kind == 0 else col
        if kind == 0:
            for d in range(1, sz + 1):
                c_use = white if d == 1 else col
                for nx, ny in ((cx + d, cy), (cx - d, cy), (cx, cy + d), (cx, cy - d)):
                    if 0 <= nx < w and 0 <= ny < h:
                        out[ny, nx] = c_use
    return out


def _coords(gw: int, gh: int, cx: float, cy: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    dx = xx - cx
    dy = yy - cy
    dist = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    return dx, dy, dist, ang


def _draw_segment(grid: np.ndarray, x0: float, y0: float, x1: float, y1: float, rad: float, val: float) -> None:
    gh, gw = grid.shape
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2) + 1)
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    for t in np.linspace(0.0, 1.0, n):
        px = x0 + (x1 - x0) * t
        py = y0 + (y1 - y0) * t
        d = np.hypot(xx - px, yy - py)
        contrib = np.clip(1.0 - d / max(0.8, rad), 0.0, 1.0) * val
        np.maximum(grid, contrib, out=grid)


# ---------------------------------------------------------------------------
# Family Generators
# ---------------------------------------------------------------------------

def gen_impact_frame(style: str, w: int, h: int, anc: tuple[int, int], fidx: int, nframes: int, pal: str, *, seed_key: str = "") -> np.ndarray:
    gw, gh = w // 2, h // 2
    cx, cy = anc[0] / 2.0, anc[1] / 2.0
    dx, dy, dist, ang = _coords(gw, gh, cx, cy)
    seed = _hash_seed(f"impact:{seed_key or style}")
    t = fidx / max(1, nframes - 1)
    rmax = min(gw, gh) * 0.44
    noise = _fbm(gh, gw, seed + fidx * 31, base_cell=3.2)

    field = np.zeros((gh, gw), dtype=np.float32)
    alpha = np.zeros((gh, gw), dtype=np.float32)

    if style in ("guard_shield", "guard_zoffy"):
        # Hex/octagram shield wave + angled deflection sparks
        cur_r = rmax * (0.34 + 0.56 * t)
        thickness = max(2.2, rmax * (0.30 * (1.0 - 0.52 * t)))
        phase = 0.55 if style == "guard_zoffy" else -0.25
        fold = 8.0 if style == "guard_zoffy" else 6.0
        arc_bias = 0.5 + 0.5 * np.cos(ang + phase)
        hex_mod = 1.0 + 0.14 * np.cos(fold * ang + fidx * 0.5)
        ring = np.exp(-((dist - cur_r * hex_mod) / thickness) ** 2) * (0.45 + 0.55 * arc_bias)
        core = np.exp(-(dist / (rmax * 0.26 * (1.0 - 0.65 * t) + 1.2)) ** 2)
        chev = np.maximum(0.0, np.cos((ang + phase) * 3.0 + fidx * 0.5)) * np.exp(-((dist - cur_r * 0.85) / (thickness * 1.4)) ** 2) * 0.42
        field = np.clip(core * 1.15 + ring * (1.0 - 0.22 * t) + chev + noise * 0.20 * ring, 0.0, 1.0)
        alpha = np.clip(ring * 1.15 + core * 1.1 + chev * 0.8, 0.0, 1.0)
        cut = 0.24 + 0.14 * t
    elif style in ("light_arcade", "fb_light"):
        # Asymmetric diagonal punch burst + crisp directional sparks (no spoke wheel!)
        rot = -0.35 + fidx * 0.28
        ang_r = ang - rot
        lobes = 0.45 + 0.35 * np.maximum(0.0, np.cos(ang_r * 3.0)) + 0.30 * np.maximum(0.0, np.sin(ang_r * 4.0 + 0.7))
        reach = rmax * (0.42 + 0.48 * np.sin(t * math.pi * 0.82 + 0.2)) * lobes
        body = np.clip(1.0 - dist / np.maximum(2.5, reach), 0.0, 1.0)
        if t > 0.55:
            p = (t - 0.55) / 0.45
            body = np.where(dist < rmax * 0.36 * p, body * 0.25, body) * (1.0 - 0.42 * p)
            body *= (0.45 + 0.85 * noise)
        core = np.exp(-(dist / max(1.5, rmax * (0.30 * (1.0 - 0.72 * t)))) ** 2)
        field = np.clip(core * 1.2 + body * 0.92 + noise * 0.16 * (body > 0.12), 0.0, 1.0)
        alpha = np.clip(body * 1.3 + core, 0.0, 1.0)
        cut = 0.23 + 0.12 * t
    elif style in ("medium_slash",):
        # Asymmetric diagonal slash wave + billowing secondary burst (distinct across frames)
        rot = -0.52 + fidx * 0.20
        u = dx * math.cos(rot) + dy * math.sin(rot)
        v = -dx * math.sin(rot) + dy * math.cos(rot)
        slash = np.exp(-(v / max(1.6, rmax * (0.18 - 0.06 * t))) ** 2) * np.exp(-(u / max(3.0, rmax * (0.58 + 0.38 * t))) ** 2)
        puff_r = rmax * (0.32 + 0.52 * t) * (0.75 + 0.45 * noise)
        puff = np.clip(1.0 - dist / np.maximum(2.5, puff_r), 0.0, 1.0) * (1.0 - 0.45 * t)
        if t > 0.55:
            puff *= (noise > 0.42)
        core = np.exp(-(dist / max(1.6, rmax * (0.32 * (1.0 - 0.65 * t)))) ** 2)
        field = np.clip(core * 1.15 + slash * 1.05 + puff * 0.65, 0.0, 1.0)
        alpha = np.clip(slash * 1.2 + puff * 1.05 + core, 0.0, 1.0)
        cut = 0.22 + 0.11 * t
    else:
        # Heavy / Crush / Super / Projectile Explosion: irregular asymmetric burst lobes -> fragmented dispersing ember puffs (ZERO hollow O-ring / ZERO 4-leaf flower!)
        rng_lobe = np.random.default_rng(seed)
        phase0 = float(rng_lobe.uniform(0.0, math.tau))
        ang_asym = ang - phase0
        lobe_w = (
            0.66
            + 0.28 * np.cos(ang_asym * 2.0 + 0.4)
            + 0.22 * np.sin(ang_asym * 3.0 - 0.8)
            + 0.14 * np.cos(ang_asym * 5.0 + 1.3)
        )
        # Off-center hot core shift breaks bilateral symmetry from frame 0
        core_ox = float(rng_lobe.uniform(-1.8, 1.8)) * (1.0 + 0.6 * t)
        core_oy = float(rng_lobe.uniform(-1.8, 1.8)) * (1.0 + 0.6 * t)
        dist_asym = np.hypot(dx - core_ox, dy - core_oy)
        fire_r = rmax * (0.40 + 0.56 * math.sin(min(1.0, t * 1.15) * math.pi * 0.72))
        turb = (noise - 0.46) * 0.54 * fire_r
        d_fire = dist_asym / np.maximum(3.0, fire_r * (0.72 + 0.36 * lobe_w) + turb)
        fire_body = np.clip(1.16 - d_fire, 0.0, 1.0)

        # 7 irregular unevenly-spaced ember/smoke puffs drifting radially outward
        clusters = np.zeros_like(fire_body)
        base_angles = (0.14, 0.96, 1.88, 2.79, 3.67, 4.74, 5.56)
        yy_g, xx_g = np.mgrid[0:gh, 0:gw].astype(np.float32)
        for ci, ba in enumerate(base_angles):
            jitter_a = float(rng_lobe.uniform(-0.22, 0.22))
            ca = phase0 + ba + jitter_a + fidx * (0.04 if ci % 2 == 0 else -0.03)
            orbit_mul = float(rng_lobe.uniform(0.62, 1.24))
            cr = rmax * (0.24 + 0.60 * t) * orbit_mul
            ox = cx + math.cos(ca) * cr
            oy = cy + math.sin(ca) * cr
            rad_mul = float(rng_lobe.uniform(0.58, 1.28))
            pr = max(1.8, rmax * (0.31 - 0.12 * t) * rad_mul)
            ex = 0.78 + 0.38 * (ci % 2)
            ey = 1.18 - 0.32 * (ci % 2)
            d_puff = np.hypot((xx_g - ox) * ex, (yy_g - oy) * ey)
            puff_fade = 1.0 - (0.38 if ci % 3 == 0 else 0.22) * max(0.0, (t - 0.45) / 0.55)
            clusters = np.maximum(clusters, np.clip(1.0 - d_puff / (pr * (0.72 + 0.55 * noise)), 0.0, 1.0) * puff_fade)

        if t > 0.48:
            p = (t - 0.48) / 0.52
            # Asymmetric noise erosion clears core into scattered multi-scale smoke/ember chunks (no closed ring!)
            erode_mask = noise > (0.34 + 0.24 * p)
            center_clear = np.clip((dist_asym - rmax * (0.18 + 0.36 * p) * (0.65 + 0.7 * noise)) / 2.6, 0.0, 1.0)
            body_broken = fire_body * center_clear * np.where(erode_mask, 0.92, 0.14) * (1.0 - 0.62 * p)
            puffs_broken = clusters * np.where(noise > (0.28 + 0.20 * p), 1.0 - 0.30 * p, 0.20)
            fire_body = np.maximum(body_broken, puffs_broken)
        else:
            fire_body = np.maximum(fire_body, clusters * 0.88)

        core = np.exp(-(dist_asym / max(1.4, rmax * (0.34 * (1.0 - 0.92 * t)))) ** 2) * (1.0 - 0.92 * max(0.0, (t - 0.45) / 0.45))
        jag_sparks = (
            (np.maximum(0.0, np.cos(ang_asym * 3.0 + 0.7)) * np.maximum(0.0, np.sin(ang_asym * 7.0 - 0.3)))
            * np.exp(-dist_asym / max(3.0, rmax * (0.48 + 0.35 * t)))
            * (1.0 - 0.78 * t)
        )
        field = np.clip(core * 1.18 + fire_body * 0.94 + jag_sparks * 0.68, 0.0, 1.0)
        alpha = np.clip(fire_body * 1.30 + core + jag_sparks * 0.95, 0.0, 1.0)
        cut = 0.21 + 0.11 * t

    accent = (noise > 0.82) & (alpha > cut) & (alpha < cut + 0.30)
    out = _quantize_grid(field, alpha, pal, alpha_cut=cut, accent_mask=accent, accent_mode=fidx)
    rng = np.random.default_rng(seed + fidx * 101)
    sparks = []
    n_sp = 5 if "heavy" in style or "super" in style else 3
    for i in range(n_sp):
        a = (i * 2.39996) + fidx * 0.55 + float(rng.uniform(-0.2, 0.2))
        rr = (rmax * 2.0) * (0.32 + 0.55 * t) * float(rng.uniform(0.6, 1.05))
        sx = int(round(anc[0] + math.cos(a) * rr))
        sy = int(round(anc[1] + math.sin(a) * rr))
        sparks.append((sx, sy, 0 if i % 2 == 0 else 1, 2 if (fidx < nframes // 2) else 1))
    return _prune_isolated_1px(_add_1px_glints(out, sparks, pal))


def gen_muzzle_start(style: str, w: int, h: int, anc: tuple[int, int], fidx: int, nframes: int, pal: str) -> np.ndarray:
    gw, gh = w // 2, h // 2
    cx, cy = anc[0] / 2.0, anc[1] / 2.0
    dx, dy, dist, ang = _coords(gw, gh, cx, cy)
    t = fidx / max(1, nframes - 1)
    rmax = min(gw, gh) * 0.44
    noise = _fbm(gh, gw, _hash_seed(f"start:{style}") + fidx * 19, base_cell=2.8)
    field = np.zeros((gh, gw), dtype=np.float32)

    if style == "specium_L":
        # Vertical hand-knife prism flare + horizontal thrust lance
        vert = np.exp(-(dx / (2.0 + 1.2 * (1 - t))) ** 2) * np.exp(-(dy / (rmax * (0.85 - 0.3 * t))) ** 2)
        horiz = np.exp(-(dy / 2.2) ** 2) * np.clip(1.0 - np.maximum(0.0, dx) / (rmax * (0.9 + 0.5 * t)), 0.0, 1.0) * (dx >= -2.5)
        core = np.exp(-(dist / (3.4 - 1.2 * t)) ** 2)
        field = np.clip(core * 1.2 + vert * 0.9 + horiz * 0.95 + noise * 0.14 * (vert + horiz > 0.2), 0.0, 1.0)
    elif style == "orb_ring":
        # Converging cyan-cobalt vortex beads + bright flash center
        r_ring = rmax * (0.78 - 0.52 * t)
        ring = np.exp(-((dist - r_ring) / 2.2) ** 2) * (0.55 + 0.45 * np.cos(ang * 4.0 + fidx * 0.9))
        core = np.exp(-(dist / (2.0 + 2.5 * t)) ** 2)
        field = np.clip(core * 1.15 + ring * 0.92 + noise * 0.18 * ring, 0.0, 1.0)
    elif style == "rise_angle":
        # 32-deg upward-right directional lance burst
        th = -0.56
        u = dx * math.cos(th) + dy * math.sin(th)
        v = -dx * math.sin(th) + dy * math.cos(th)
        spear = np.exp(-(v / max(1.8, 3.2 - 0.8 * t)) ** 2) * np.clip(1.0 - np.maximum(0.0, u) / (rmax * 1.25), 0.0, 1.0) * (u >= -3.0)
        wings = np.exp(-((abs(v) - np.clip(u * 0.35, 0, rmax * 0.5)) / 1.8) ** 2) * (u > 0) * (u < rmax * 0.9)
        core = np.exp(-(dist / 3.2) ** 2)
        field = np.clip(core * 1.2 + spear * 0.95 + wings * 0.65, 0.0, 1.0)
    elif style == "air_zap_fork":
        # Diagonal downward-right cracked lightning fork spark
        seg_pts = [(cx, cy, cx + gw * 0.36, cy + gh * 0.30), (cx + 3, cy + 2, cx + gw * 0.18, cy + gh * 0.42), (cx + 2, cy - 1, cx + gw * 0.40, cy + gh * 0.08)]
        for x0, y0, x1, y1 in seg_pts:
            mx = (x0 + x1) * 0.5 + math.sin(fidx * 2.1 + x1) * 2.5
            my = (y0 + y1) * 0.5 + math.cos(fidx * 1.7 + y1) * 2.5
            _draw_segment(field, x0, y0, mx, my, 2.2 - 0.6 * t, 0.95)
            _draw_segment(field, mx, my, x1, y1, 1.8 - 0.5 * t, 0.88)
        core = np.exp(-(dist / (3.4 - 1.0 * t)) ** 2)
        field = np.clip(np.maximum(field, core * 1.15), 0.0, 1.0)
    elif style == "gold_counter":
        # Genuine bright gold-orange counter star + absorbed cross glints (no grey-cyan tint!)
        rays = (np.maximum(0.0, np.cos(ang * 4.0 + fidx * 0.4)) ** 2) * np.exp(-dist / (rmax * (0.75 + 0.25 * math.sin(t * math.pi))))
        ring = np.exp(-((dist - rmax * (0.55 - 0.30 * t)) / 2.2) ** 2)
        core = np.exp(-(dist / (3.5 + 1.2 * (1 - t))) ** 2)
        field = np.clip(core * 1.2 + rays * 0.9 + ring * 0.78 + noise * 0.16 * rays, 0.0, 1.0)
    elif style == "beam_cannon":
        # Forward expanding arcade cannon cone + shock collar (evolving f0 -> f3, no tall vertical needle!)
        fwd = np.maximum(0.0, dx + 2.0)
        spread = 0.24 + 0.22 * t
        cone_h = (2.2 + 1.8 * (1 - t)) + fwd * spread
        reach = gw * (0.32 + 0.26 * t)
        cone = np.exp(-(dy / cone_h) ** 2) * np.exp(-fwd / reach) * (dx >= -2.5) * (0.85 + 0.3 * (noise - 0.5))
        collar_x = 3.0 + gw * (0.08 + 0.26 * t)
        ring = np.exp(-((dx - collar_x) / 2.2) ** 2) * np.exp(-(dy / (gh * (0.18 + 0.22 * t))) ** 2) * (1.0 - 0.35 * t)
        core = np.exp(-(dist / (4.4 - 1.4 * t)) ** 2)
        field = np.clip(core * 1.15 + cone * 0.95 + ring * 0.85 + noise * 0.20 * (cone > 0.18), 0.0, 1.0)
    else:
        # Compact oblique 4-point pulse start / heavy orb start
        star = (np.maximum(0.0, np.cos(ang * 4.0 + 0.45 + fidx * 0.35)) ** 2) * np.exp(-dist / (rmax * 0.78))
        fwd = np.exp(-(dy / 2.6) ** 2) * np.clip(1.0 - np.maximum(0.0, dx) / (rmax * 1.1), 0.0, 1.0) * (dx >= -2.0)
        core = np.exp(-(dist / (3.0 - 0.8 * t)) ** 2)
        field = np.clip(core * 1.2 + star * 0.85 + fwd * 0.8 + noise * 0.14 * star, 0.0, 1.0)

    alpha = field * (1.05 - 0.18 * t)
    accent = (noise > 0.72) & (alpha > 0.22)
    out = _quantize_grid(field, alpha, pal, alpha_cut=0.24, accent_mask=accent, accent_mode=fidx)
    sparks = [(anc[0], anc[1], 0, 2), (int(anc[0] + w * 0.18), int(anc[1] - h * 0.12), 1, 1), (int(anc[0] + w * 0.22), int(anc[1] + h * 0.14), 0, 1)]
    return _prune_isolated_1px(_add_1px_glints(out, sparks, pal))


def gen_hand_charge(style: str, w: int, h: int, fidx: int, nframes: int, pal: str) -> np.ndarray:
    gw, gh = w // 2, h // 2
    cx, cy = gw / 2.0, gh / 2.0
    dx, dy, dist, ang = _coords(gw, gh, cx, cy)
    rmax = min(gw, gh) * 0.44
    noise = _fbm(gh, gw, _hash_seed(f"hchg:{style}") + fidx * 23, base_cell=3.0)
    field = np.zeros((gh, gw), dtype=np.float32)

    if style == "zap_arcs":
        # Rich branching multi-tier lightning forks + unstable noisy electric plasma core (ZERO sparse pinwheel!)
        rng_zap = np.random.default_rng(_hash_seed("hchg:zap") + fidx * 97)
        base_dirs = (0.18, 1.48, 2.94, 4.45)
        for bi, b_ang in enumerate(base_dirs):
            a_root = b_ang + (fidx / max(1, nframes)) * math.tau * 0.35 + float(rng_zap.uniform(-0.28, 0.28))
            r_start = float(rng_zap.uniform(1.5, 4.0))
            r_end = rmax * float(rng_zap.uniform(0.84, 1.02))
            cur_x = cx + math.cos(a_root) * r_start
            cur_y = cy + math.sin(a_root) * r_start
            steps = 5
            for s in range(1, steps + 1):
                ft = s / steps
                rr = r_start + (r_end - r_start) * ft
                a_step = a_root + math.sin(fidx * 2.3 + s * 1.9 + bi) * 0.42
                nx_p = cx + math.cos(a_step) * rr
                ny_p = cy + math.sin(a_step) * rr
                _draw_segment(field, cur_x, cur_y, nx_p, ny_p, 1.45 - 0.25 * ft, 0.96 - 0.12 * ft)
                # Secondary forked offshoot on mid joints
                if s in (2, 3):
                    a_fork = a_step + (0.68 if (s + bi) % 2 == 0 else -0.72) + float(rng_zap.uniform(-0.2, 0.2))
                    fork_len = rmax * float(rng_zap.uniform(0.32, 0.50))
                    fx_p = cur_x + math.cos(a_fork) * fork_len
                    fy_p = cur_y + math.sin(a_fork) * fork_len
                    mx_p = (cur_x + fx_p) * 0.5 + float(rng_zap.uniform(-2.0, 2.0))
                    my_p = (cur_y + fy_p) * 0.5 + float(rng_zap.uniform(-2.0, 2.0))
                    _draw_segment(field, cur_x, cur_y, mx_p, my_p, 1.20, 0.85)
                    _draw_segment(field, mx_p, my_p, fx_p, fy_p, 1.05, 0.72)
                cur_x, cur_y = nx_p, ny_p
        # Outer crackle arc segments bridging active poles
        arc_r = rmax * (0.68 + 0.14 * math.sin(fidx * 1.9))
        arc_a0 = fidx * 0.92
        for k in range(4):
            a0 = arc_a0 + k * 1.57 + float(rng_zap.uniform(-0.2, 0.2))
            _draw_segment(
                field,
                cx + math.cos(a0) * arc_r,
                cy + math.sin(a0) * arc_r,
                cx + math.cos(a0 + 0.65) * (arc_r * 0.86),
                cy + math.sin(a0 + 0.65) * (arc_r * 0.86),
                1.1,
                0.76,
            )
        core_rad = 4.2 + 1.4 * math.sin(fidx * 1.5)
        core = np.exp(-(dist / max(2.2, core_rad)) ** 2) * (0.85 + 0.30 * noise)
        field = np.clip(np.maximum(field, core * 1.18), 0.0, 1.0)
    elif style == "frost_rune":
        # Rotating hexagonal pixel snowflake crystal + Bayer cold mist
        rot = (fidx / nframes) * (math.pi / 3.0)
        hex_arms = np.maximum(0.0, np.cos((ang - rot) * 6.0)) ** 4
        ring1 = np.exp(-((dist - rmax * (0.62 + 0.06 * math.sin(fidx))) / 1.8) ** 2) * (0.5 + 0.5 * np.cos((ang - rot) * 6.0))
        spokes = hex_arms * np.clip(1.0 - dist / (rmax * 0.90), 0.0, 1.0)
        mist = np.exp(-(dist / (rmax * 0.65)) ** 2) * noise * 0.65
        core = np.exp(-(dist / 3.4) ** 2)
        field = np.clip(core * 1.15 + spokes * 0.88 + ring1 * 0.82 + mist, 0.0, 1.0)
    elif style == "m87_supernova":
        # Blazing converging thermal arms + dynamic oblique cross rays (each frame distinct)
        phase = (fidx / nframes) * math.tau
        swirl = ang + 0.14 * dist - phase
        arms = np.maximum(0.0, np.cos(swirl * 3.0)) ** 1.6 * np.exp(-dist / (rmax * 0.68))
        cross = (np.maximum(0.0, np.cos((ang - phase * 0.5) * 4.0)) ** 3) * np.exp(-dist / (rmax * 0.88))
        pulse = rmax * (0.72 - 0.48 * ((fidx % 4) / 3.0))
        ring = np.exp(-((dist - pulse) / 2.2) ** 2)
        core = np.exp(-(dist / (4.5 + 1.2 * math.sin(fidx))) ** 2)
        field = np.clip(core * 1.2 + arms * 0.8 + cross * 0.85 + ring * 0.72 + noise * 0.18, 0.0, 1.0)
    else:
        # Rotating mini buzzsaw slash charge (6I)
        rot = (fidx / nframes) * (math.tau / 6.0)
        teeth = 0.5 + 0.5 * np.cos((ang - rot) * 14.0)
        r_saw = rmax * (0.58 + 0.24 * teeth)
        disc = np.clip(1.0 - np.maximum(0.0, dist - r_saw * 0.75) / np.maximum(1.5, r_saw * 0.28), 0.0, 1.0) * (dist <= r_saw + 1.2)
        rim = np.exp(-((dist - r_saw * 0.86) / 1.9) ** 2)
        core = np.exp(-(dist / 3.2) ** 2)
        field = np.clip(core * 1.1 + rim * 0.92 + disc * 0.45, 0.0, 1.0)

    alpha = field * 1.05
    accent = (noise > 0.73) & (alpha > 0.25)
    out = _quantize_grid(field, alpha, pal, alpha_cut=0.25, accent_mask=accent, accent_mode=fidx)
    sparks = []
    for k in range(4):
        a = (fidx / max(1, nframes)) * math.tau + k * (math.pi / 2.0)
        rr = (min(w, h) * 0.36) * (0.75 if k % 2 == 0 else 0.95)
        sparks.append((int(w / 2 + math.cos(a) * rr), int(h / 2 + math.sin(a) * rr), k % 2, 1))
    return _prune_isolated_1px(_add_1px_glints(out, sparks, pal))


def gen_beam_slot(style: str, w: int, h: int, anc: tuple[int, int], slot: int, nslots: int, pal: str) -> np.ndarray:
    """Pose-clock horizontal or diagonal pixel beam with solid pixel within 2px of anchor."""
    gw, gh = w // 2, h // 2
    ax, ay = anc[0] / 2.0, anc[1] / 2.0
    t = slot / max(1, nslots - 1)
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    dx = xx - ax
    dy = yy - ay
    noise = _fbm(gh, gw, _hash_seed(f"beam:{style}") + slot * 31, base_cell=3.4)
    field = np.zeros((gh, gw), dtype=np.float32)
    alpha = np.zeros((gh, gw), dtype=np.float32)
    accent = np.zeros((gh, gw), dtype=bool)

    # Phase profile: slot 0 grows halfway/surges, middle slots sustain full span, last slot narrows cleanly
    is_tail = (slot == nslots - 1)
    is_fade = (slot >= nslots - 2)
    len_frac = 0.58 if slot == 0 else (0.94 if not is_tail else 0.78)
    span_x = (gw - ax - 2.0) * len_frac

    if style == "air_zap_diag":
        # Diagonal beam from top-left anchor toward bottom-right
        dist_max = math.hypot(gw - ax - 3.0, gh - ay - 3.0) * (0.72 if slot == 0 else 0.96)
        th = math.atan2(gh - ay - 6.0, gw - ax - 6.0)
        u = dx * math.cos(th) + dy * math.sin(th)
        v = -dx * math.sin(th) + dy * math.cos(th)
        jag = np.sin(u * 0.34 - slot * 2.4) * 3.8 + np.sin(u * 0.78 + slot * 1.9) * 1.8
        jag *= (1.0 - np.exp(-np.maximum(0.0, u) / 6.0))
        rad = (4.2 if not is_tail else 2.2) + 1.2 * np.sin(u * 0.25 - slot * 1.5)
        main = np.exp(-((v - jag) / np.maximum(1.4, rad)) ** 2) * (u >= -2.5) * (u <= dist_max)
        sec = np.exp(-((v + jag * 0.75) / np.maximum(1.1, rad * 0.65)) ** 2) * (u >= 0.0) * (u <= dist_max * 0.92) * 0.78
        root = np.exp(-np.hypot(dx, dy) ** 2 / 14.0)
        field = np.clip(np.maximum(main, sec) + root * 0.95 + noise * 0.16 * (main > 0.2), 0.0, 1.0)
        alpha = field.copy()
        accent = (noise > 0.72) & (alpha > 0.25)
    else:
        # Horizontal beam: spacium / water_stream / air_catch / wave_beam / m87 / zap / specium_ray
        in_x = np.clip(dx / max(1.0, span_x), 0.0, 1.0)
        valid_x = (dx >= -3.0) & (dx <= span_x + 3.0)
        head_taper = np.clip(1.0 - np.maximum(0.0, dx - span_x * 0.86) / max(2.0, span_x * 0.16), 0.0, 1.0)
        base_half = gh * (0.31 if not is_fade else (0.20 if not is_tail else 0.11))

        if style == "wave_beam":
            # Bold coarse sawtooth alternating twin sine-wave beam (Zetton S2)
            amp = gh * (0.20 if not is_tail else 0.10)
            w1 = amp * np.sin(dx * 0.26 - slot * 1.45)
            w2 = -amp * np.sin(dx * 0.26 - slot * 1.45 + 0.4)
            thick = max(2.4, gh * (0.14 if not is_tail else 0.08))
            b1 = np.exp(-((dy - w1) / thick) ** 2)
            b2 = np.exp(-((dy - w2) / thick) ** 2) * 0.88
            trunk = np.exp(-(dy / (thick * 0.85)) ** 2) * 0.72
            field = np.clip(np.maximum(np.maximum(b1, b2), trunk) * valid_x * head_taper + noise * 0.18 * valid_x * head_taper, 0.0, 1.0)
            accent = (np.abs(dy - w2) < 1.6) & (dx > 8.0) & (noise > 0.56) & valid_x
        elif style == "zap_beam":
            # Bold Z-shaped zigzag high-voltage lightning trunk + secondary arc
            jag = (np.abs(((dx * 0.16 - slot * 0.65) % 4.0) - 2.0) - 1.0) * (gh * 0.19)
            jag *= np.clip(dx / 8.0, 0.0, 1.0)
            b1 = np.exp(-((dy - jag) / max(2.2, base_half * 0.44)) ** 2)
            b2 = np.exp(-((dy + jag * 0.65) / max(1.6, base_half * 0.30)) ** 2) * 0.82
            trunk = np.exp(-(dy / max(1.8, base_half * 0.32)) ** 2) * 0.76
            field = np.clip(np.maximum(np.maximum(b1, b2), trunk) * valid_x * head_taper + noise * 0.15 * valid_x, 0.0, 1.0)
            accent = (noise > 0.70) & (field > 0.25) & (field < 0.72)
        elif style == "water_stream":
            # Turbulent surging high-pressure hydro wave w/ curling white foam crests
            wave_y = np.sin(dx * 0.22 - slot * 1.35) * (gh * 0.11) + (noise - 0.5) * 4.5
            flare = 0.65 + 0.42 * in_x
            wrad = base_half * flare * (0.88 + 0.24 * np.sin(dx * 0.35 - slot * 1.8))
            field = np.exp(-((dy - wave_y) / np.maximum(2.2, wrad)) ** 2) * valid_x * head_taper
            foam = np.clip(noise * 0.35, 0.0, 0.35) * (field > 0.18)
            field = np.clip(field + foam, 0.0, 1.0)
            accent = (noise > 0.73) & (field > 0.22)
        elif style == "air_catch":
            # Anti-gravity ray studded with stepped expanding vertical restraint rings
            body = np.exp(-(dy / max(2.2, base_half * 0.52)) ** 2) * valid_x * head_taper
            rings = np.zeros_like(body)
            for rx in np.arange(14.0 + (slot % 3) * 7.0, span_x, 26.0):
                ring_v = np.exp(-((dx - rx) / 2.2) ** 2) * np.exp(-((abs(dy) - base_half * 0.92) / 2.0) ** 2)
                rings = np.maximum(rings, ring_v)
            field = np.clip(np.maximum(body, rings * 0.92) + noise * 0.15 * valid_x * head_taper, 0.0, 1.0)
            accent = (rings > 0.45) | ((noise > 0.75) & (body > 0.2))
        elif style == "m87_beam":
            # Rigid straight super-thermal blazing shaft + marching vertical shock-rings + spiky plasma outer teeth (ZERO worm wave!)
            core_w = base_half * 0.62
            plasma_teeth = 1.0 + 0.24 * np.maximum(0.0, np.cos(dx * 0.42 - slot * 2.1)) * (noise > 0.35)
            aura_w = base_half * 1.08 * plasma_teeth
            body = np.exp(-(dy / np.maximum(2.0, core_w)) ** 2) * 0.96 + np.exp(-(dy / np.maximum(2.6, aura_w)) ** 2) * 0.46
            rings = np.zeros_like(body)
            for rx in np.arange(14.0 + (slot % 4) * 6.0, span_x * 0.95, 24.0):
                ring_v = np.exp(-((dx - rx) / 2.2) ** 2) * np.exp(-(dy / (base_half * 1.36)) ** 2) * 0.88
                rings = np.maximum(rings, ring_v)
            root = np.exp(-np.hypot(dx, dy) ** 2 / max(8.0, base_half * 1.5)) * 1.05
            field = np.clip(np.maximum(body * valid_x * head_taper, np.maximum(rings * head_taper, root)) + noise * 0.14 * valid_x, 0.0, 1.0)
            accent = (((rings > 0.48) & (np.abs(dy) > core_w * 0.85)) | ((np.abs(dy) > core_w * 1.15) & (noise > 0.68))) & (field > 0.24)
        else:
            # spacium_beam / specium_ray: Rigid crisp horizontal tokusatsu ray + iconic crossed-wrist star flare at emitter + vertical cross-sparks
            core_w = base_half * 0.50
            edge_flutter = 1.0 + 0.18 * (noise - 0.5) * (np.abs(dy) > core_w)
            aura_w = base_half * 1.06 * edge_flutter
            body = np.exp(-(dy / np.maximum(1.8, core_w)) ** 2) * 0.95 + np.exp(-(dy / np.maximum(2.4, aura_w)) ** 2) * 0.42
            # Iconic bright white crossed-wrist star flare at origin (ax, ay)
            cross_v = np.exp(-(dx / 2.2) ** 2) * np.exp(-(dy / (gh * (0.44 if not is_tail else 0.24))) ** 2) * 1.12
            cross_d1 = np.exp(-((dx - dy) / 2.2) ** 2) * np.exp(-((dx + dy) / (gh * 0.34)) ** 2) * 0.92
            cross_d2 = np.exp(-((dx + dy) / 2.2) ** 2) * np.exp(-((dx - dy) / (gh * 0.34)) ** 2) * 0.92
            emitter_star = np.maximum(cross_v, np.maximum(cross_d1, cross_d2))
            # Marching chunky tokusatsu vertical cross-sparks down the beam shaft
            rings = np.zeros_like(body)
            step = 22.0 if gw < 240 else 26.0
            for rx in np.arange(14.0 + (slot % 4) * 5.5, span_x * 0.94, step):
                ring_v = np.exp(-((dx - rx) / 1.9) ** 2) * np.exp(-(dy / (base_half * 1.32)) ** 2) * 0.85
                rings = np.maximum(rings, ring_v)
            root = np.exp(-np.hypot(dx, dy) ** 2 / max(7.0, base_half * 1.25)) * 1.02
            beam_comb = np.maximum(body * valid_x * head_taper, np.maximum(rings * head_taper, np.maximum(root, emitter_star)))
            field = np.clip(beam_comb + noise * 0.12 * valid_x, 0.0, 1.0)
            accent = ((rings > 0.50) | (np.abs(dy) > core_w * 1.30)) & (field > 0.24) & (noise > 0.72)

        alpha = field.copy()
        # Pin emitter nozzle bright core within anchor radius (<= 1.5 grid px = <= 3 px)
        nozzle = np.exp(-np.hypot(dx, dy) ** 2 / 5.5)
        field = np.maximum(field, nozzle)
        alpha = np.maximum(alpha, nozzle)

    out = _quantize_grid(field, alpha, pal, alpha_cut=0.22, accent_mask=accent, accent_mode=slot)
    # Guarantee solid alpha=255 pixel directly at anchor (within 1px) on every beam slot
    ax_i, ay_i = int(round(anc[0])), int(round(anc[1]))
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            px, py = ax_i + ox, ay_i + oy
            if 0 <= px < w and 0 <= py < h:
                out[py, px] = [255, 255, 255, 255]
    return _prune_isolated_1px(out)


def gen_projectile_or_trail(style: str, w: int, h: int, anc: tuple[int, int], fidx: int, nframes: int, pal: str) -> np.ndarray:
    gw, gh = w // 2, h // 2
    cx, cy = anc[0] / 2.0, anc[1] / 2.0
    dx, dy, dist, ang = _coords(gw, gh, cx, cy)
    seed = _hash_seed(f"proj:{style}")
    noise = _fbm(gh, gw, seed + fidx * 29, base_cell=2.6)
    field = np.zeros((gh, gw), dtype=np.float32)
    alpha = np.zeros((gh, gw), dtype=np.float32)
    accent = np.zeros((gh, gw), dtype=bool)
    cut = 0.24

    if style == "saw_disc":
        # Genuine sharp 18-tooth rotating buzzsaw energy disc (slash / ranged_forward)
        rot = (fidx / nframes) * (math.tau / 9.0)
        rx = dx * 0.92
        ry = dy * (1.28 if gh < gw * 0.9 else 1.0)
        r_ell = np.hypot(rx, ry)
        rm = min(gw, gh) * 0.42
        teeth = 0.5 + 0.5 * np.cos((np.arctan2(ry, rx) - rot) * 18.0)
        rim_r = rm * (0.70 + 0.30 * teeth)
        body = np.clip(1.0 - np.maximum(0.0, r_ell - rim_r * 0.72) / np.maximum(1.4, rim_r * 0.30), 0.0, 1.0) * (r_ell <= rim_r + 0.8)
        rim_glow = np.exp(-((r_ell - rim_r * 0.84) / 1.8) ** 2)
        swirl = np.exp(-(r_ell / (rm * 0.45)) ** 2) * (0.75 + 0.25 * np.cos((ang - rot) * 3.0))
        field = np.clip(np.maximum(body * 0.75 + rim_glow * 0.55, swirl), 0.0, 1.0)
        alpha = np.clip(body * 1.15 + rim_glow * 0.8, 0.0, 1.0)
        accent = (teeth > 0.86) & (r_ell > rim_r * 0.78) & (alpha > cut) & (noise > 0.66)
    elif style == "twin_slash":
        # Side-by-side counter-rotating sharp dual serrated Ultra-Slash buzzsaws
        dx1, dy1 = dx + gw * 0.22, dy
        dx2, dy2 = dx - gw * 0.22, dy
        rot1 = (fidx / nframes) * (math.tau / 8.0)
        rot2 = -rot1 + 0.35
        rm = min(gw * 0.25, gh * 0.42)
        for ox, oy, rot in ((dx1, dy1, rot1), (dx2, dy2, rot2)):
            r_d = np.hypot(ox, oy)
            a_d = np.arctan2(oy, ox)
            teeth = 0.5 + 0.5 * np.cos((a_d - rot) * 16.0)
            rim_r = rm * (0.68 + 0.32 * teeth)
            d_b = np.clip(1.0 - np.maximum(0.0, r_d - rim_r * 0.65) / np.maximum(1.2, rim_r * 0.35), 0.0, 1.0) * (r_d <= rim_r + 0.7)
            rim_hi = np.exp(-((r_d - rim_r * 0.82) / 1.6) ** 2)
            core_s = np.exp(-(r_d / (rm * 0.42)) ** 2) * (0.78 + 0.22 * np.cos((a_d - rot) * 3.0))
            field = np.maximum(field, np.clip(np.maximum(d_b * 0.80 + rim_hi * 0.45, core_s), 0.0, 1.0))
            alpha = np.maximum(alpha, d_b * 1.1 + rim_hi * 0.7)
            accent |= (teeth > 0.88) & (r_d > rim_r * 0.76) & (d_b > 0.25) & (noise > 0.64)
    elif style == "super1_orb":
        # Zetton 1T Plasma Orb: churning internal swirl bands (matching zetton_super_fire grain!) + Bayer corona
        rm = min(gw, gh) * 0.42
        phase = (fidx / nframes) * math.tau
        swirl = 0.5 + 0.5 * np.sin(ang * 3.0 + dist * 0.45 - phase)
        # Keep hot interior textured, NOT a flat cream circle!
        inner = np.exp(-(dist / (rm * 0.55)) ** 2) * (0.58 + 0.42 * swirl)
        outer = np.exp(-((dist - rm * 0.68) / (rm * 0.26)) ** 2) * (0.45 + 0.55 * noise)
        flare = np.clip(1.0 - dist / (rm * (0.85 + 0.25 * noise)), 0.0, 1.0) * 0.72
        field = np.clip(inner + outer * 0.78 + flare * 0.45, 0.0, 1.0)
        alpha = np.clip(flare * 1.15 + inner + outer * 0.9, 0.0, 1.0)
        accent = (noise > 0.73) & (dist > rm * 0.55) & (alpha > cut)
    elif style in ("frost_lance", "frost_cone"):
        # Multi-faceted spinning crystal ice-lance cluster (all 8f unique!) or twin-palm frost gale cone
        is_cone = (style == "frost_cone")
        if is_cone:
            t = fidx / max(1, nframes - 1)
            cone_w = 4.0 + np.maximum(0.0, dx) * (0.36 + 0.14 * np.sin(t * math.pi))
            valid = (dx >= -2.0) & (dx <= gw - cx - 2.0)
            plume = np.exp(-(dy / cone_w) ** 2) * np.clip(1.0 - np.maximum(0.0, dx) / (gw - cx), 0.0, 1.0) * valid
            # Embedded ice shard chevrons racing forward
            shards = np.zeros_like(plume)
            for sx in np.arange(8.0 + (fidx % 4) * 5.0, (gw - cx) * 0.88, 16.0):
                sy_off = math.sin(sx * 0.4 + fidx) * (cone_w.mean() * 0.2)
                d_sh = np.abs(dx - sx) + np.abs(dy - sy_off) * 1.6
                shards = np.maximum(shards, np.clip(1.0 - d_sh / 4.8, 0.0, 1.0))
            field = np.clip(plume * (0.65 + 0.45 * noise) + shards * 0.85, 0.0, 1.0)
            alpha = np.clip(plume * 1.2 + shards, 0.0, 1.0)
            accent = (shards > 0.65) | ((noise > 0.76) & (alpha > cut))
        else:
            # Spinning faceted ice-lance + crystal shards (8 unique frames)
            rm = min(gw, gh) * 0.42
            shimmer = 0.5 + 0.5 * np.cos(dx * 0.25 - fidx * 0.8)
            spear = np.exp(-(dy / np.clip(4.8 - dx * 0.14, 1.2, 7.5)) ** 2) * (dx >= -gw * 0.36) * (dx <= gw * 0.38)
            facets = (np.abs(dx * 0.6 + fidx * 0.3) % 5.0 < 2.2) & (spear > 0.35)
            halo = np.exp(-(dist / (rm * 0.75)) ** 2) * noise * 0.55
            field = np.clip(spear * (0.8 + 0.25 * shimmer) + halo, 0.0, 1.0)
            field[facets] = np.clip(field[facets] + 0.25, 0.0, 1.0)
            alpha = np.clip(spear * 1.2 + halo, 0.0, 1.0)
            accent = (noise > 0.72) & (alpha > cut)
    elif style in ("orb_bolt", "heavy_orb", "pulse_bolt", "arrow_lance", "multi_bolt", "recharge_shuriken", "rise_dart", "air_pulse_dart", "rise_spiral"):
        rm = min(gw, gh) * 0.44
        if style == "multi_bolt":
            # 3 staggered jagged fire arrows flying forward-right
            for oy, ox_off, f_mul in ((-9.0, 4.0, 0.85), (0.0, 10.0, 1.0), (9.0, 2.0, 0.88)):
                px = dx - ox_off + math.sin(fidx * 1.2 + oy) * 1.5
                py = dy - oy
                body = np.exp(-(py / np.clip(2.8 - px * 0.12, 1.0, 3.6)) ** 2) * (px >= -16.0) * (px <= 12.0)
                field = np.maximum(field, body * f_mul)
                alpha = np.maximum(alpha, body * 1.15)
        elif style == "arrow_lance":
            head = np.exp(-(dy / np.clip(5.2 - np.maximum(0.0, dx) * 0.34, 0.8, 5.5)) ** 2) * (dx >= -6.0) * (dx <= gw - cx - 2.0)
            tail = np.exp(-(dy / 2.2) ** 2) * np.clip(1.0 + dx / max(6.0, cx * 0.9), 0.0, 1.0) * (dx < 0) * (dx >= -cx + 1.0)
            field = np.clip(np.maximum(head, tail) + noise * 0.18 * (head + tail > 0.2), 0.0, 1.0)
            alpha = np.clip(field * 1.15, 0.0, 1.0)
        elif style in ("rise_dart", "air_pulse_dart"):
            # rise_dart aims UP-RIGHT (-33 deg, vy=+8); air_pulse_dart aims DOWN-RIGHT (+38 deg, vy=-7)
            th = -0.58 if style == "rise_dart" else +0.66
            u = dx * math.cos(th) + dy * math.sin(th)
            v = -dx * math.sin(th) + dy * math.cos(th)
            max_u = min(gw, gh) * 0.44
            dart = np.exp(-(v / np.clip(3.8 - np.maximum(0.0, u) * 0.18, 0.9, 4.6)) ** 2) * (u >= -max_u * 0.9) * (u <= max_u)
            fins = np.exp(-((abs(v) - np.clip(4.2 - u * 0.25, 0.9, 7.2)) / 1.35) ** 2) * (u >= -max_u * 0.75) * (u <= 3.5) * 0.76
            nose = np.exp(-np.hypot(u - max_u * 0.65, v) ** 2 / 4.5) * 0.95
            field = np.clip(np.maximum(np.maximum(dart, fins), nose) + noise * 0.16 * dart, 0.0, 1.0)
            alpha = np.clip(field * 1.2, 0.0, 1.0)
        elif style == "rise_spiral":
            phase = (fidx / nframes) * math.tau
            h1 = np.exp(-((dy - np.sin(dx * 0.28 - phase) * (gh * 0.24)) / 2.6) ** 2)
            h2 = np.exp(-((dy + np.sin(dx * 0.28 - phase) * (gh * 0.24)) / 2.6) ** 2)
            env = np.exp(-((dx) / (gw * 0.36)) ** 2)
            field = np.clip((np.maximum(h1, h2) * 0.95 + 0.35 * np.exp(-(dist / (rm * 0.65)) ** 2)) * env, 0.0, 1.0)
            alpha = np.clip(field * 1.2, 0.0, 1.0)
        elif style == "recharge_shuriken":
            # 8 unique frames of spinning jagged golden energy star dart
            rot = (fidx / nframes) * (math.tau / 4.0)
            star = 0.55 + 0.45 * np.cos((ang - rot) * 4.0)
            dart = np.clip(1.0 - dist / (rm * 0.86 * star), 0.0, 1.0)
            tail = np.exp(-(dy / 2.8) ** 2) * np.clip(1.0 + dx / max(8.0, cx * 0.85), 0.0, 1.0) * (dx < 0) * (dx >= -cx + 2.0)
            field = np.clip(np.maximum(dart, tail * 0.82) + noise * 0.15 * (dart > 0.2), 0.0, 1.0)
            alpha = np.clip(field * 1.2, 0.0, 1.0)
        else:
            # orb_bolt / heavy_orb / pulse_bolt: blazing comet head + swirling flame/plasma tail (never shrunk clone!)
            swirl = 0.5 + 0.5 * np.sin(ang * 3.0 + dist * 0.35 - fidx * 1.1)
            head = np.exp(-(np.hypot(dx * 0.88, dy) / (rm * 0.55)) ** 2) * (0.72 + 0.28 * swirl)
            tail = np.exp(-(dy / (rm * 0.44 * np.clip(1.0 + dx / max(8.0, cx * 0.95), 0.15, 1.0))) ** 2) * (dx <= 2.0) * np.clip(1.0 + dx / max(8.0, cx * 0.95), 0.0, 1.0)
            corona = np.exp(-(dist / (rm * 0.85)) ** 2) * noise * 0.55
            field = np.clip(np.maximum(head * 1.12, tail * 0.86) + corona, 0.0, 1.0)
            alpha = np.clip(np.maximum(head, tail) * 1.2 + corona, 0.0, 1.0)
        accent = (noise > 0.72) & (alpha > cut)
    elif style in ("rings_flight", "ring_form_back", "ring_form_front"):
        rm = min(gw, gh) * 0.44
        if style == "rings_flight":
            # Concentric interlacing restraint rings w/ rotating nodes
            r1 = np.exp(-((dist - rm * (0.72 + 0.05 * math.sin(fidx))) / 2.2) ** 2)
            r2 = np.exp(-((dist - rm * 0.42) / 1.8) ** 2) * (0.55 + 0.45 * np.cos(ang * 4.0 + fidx * 0.9))
            field = np.clip(r1 * 0.95 + r2 * 0.88 + noise * 0.15 * (r1 + r2 > 0.2), 0.0, 1.0)
            alpha = np.clip((r1 + r2) * 1.1, 0.0, 1.0)
        else:
            # Ground-anchored catch ring form (back/front semi-ring halves)
            yy = dy + cy
            cy_r = gh * 0.46
            d_ring = np.hypot((dx) * 0.72, (yy - cy_r) * 1.35)
            ring = np.exp(-((d_ring - rm * (0.58 + 0.14 * (fidx / max(1, nframes - 1)))) / 2.2) ** 2)
            half = (yy <= cy_r + 1.0) if style == "ring_form_back" else (yy >= cy_r - 1.0)
            field = ring * half * (0.75 + 0.25 * noise)
            alpha = field * 1.15
        accent = (noise > 0.70) & (alpha > cut)
    elif style in ("special_spiral",):
        phase = (fidx / nframes) * math.tau
        s1 = np.exp(-((dist - (ang % math.tau) * 3.0) / 2.5) ** 2)
        sw = 0.5 + 0.5 * np.sin(ang * 2.0 + dist * 0.45 - phase)
        field = np.clip(np.exp(-(dist / (min(gw, gh) * 0.42)) ** 2) * (0.4 + 0.6 * sw), 0.0, 1.0)
        alpha = np.clip(field * 1.15 + s1 * 0.15, 0.0, 1.0)
    else:
        # TRUE trails (NO miniature cloned projectile!): drifting Bayer pixel spark tufts & wakes
        rm = min(gw, gh) * 0.42
        rng = np.random.default_rng(seed + fidx * 71)
        wisps = np.exp(-(dy / (rm * 0.52)) ** 2) * np.exp(-(dx / (gw * 0.34)) ** 2) * (noise ** 1.2)
        for _ in range(5):
            px = float(rng.uniform(gw * 0.18, gw * 0.82))
            py = float(rng.uniform(gh * 0.24, gh * 0.76))
            _draw_segment(field, px, py, px - rng.uniform(3.0, 8.0), py + rng.uniform(-2.0, 2.0), 1.4, float(rng.uniform(0.65, 0.98)))
        field = np.clip(np.maximum(field, wisps * 0.95), 0.0, 1.0)
        alpha = np.clip(field * 1.15, 0.0, 1.0)
        accent = (noise > 0.70) & (alpha > cut)

    out = _quantize_grid(field, alpha, pal, alpha_cut=cut, accent_mask=accent, accent_mode=fidx)
    sparks = []
    rng = np.random.default_rng(seed + fidx * 53)
    for i in range(3):
        sparks.append((int(rng.uniform(w * 0.2, w * 0.8)), int(rng.uniform(h * 0.2, h * 0.8)), i % 2, 1))
    return _prune_isolated_1px(_add_1px_glints(out, sparks, pal))


def gen_barrier_or_vortex(style: str, w: int, h: int, fidx: int, nframes: int, pal: str) -> np.ndarray:
    gw, gh = w // 2, h // 2
    cx, cy = gw / 2.0, gh / 2.0
    dx, dy, dist, ang = _coords(gw, gh, cx, cy)
    noise = _fbm(gh, gw, _hash_seed(f"bar:{style}") + fidx * 41, base_cell=2.8)
    field = np.zeros((gh, gw), dtype=np.float32)
    alpha = np.zeros((gh, gw), dtype=np.float32)
    accent = np.zeros((gh, gw), dtype=bool)
    cut = 0.24

    if style == "zoffy_barrier":
        # Diamond-cut curved energy buckler with animated scrolling hex lattice, pulsing star flare & edge arc flickers
        t = fidx / max(1, nframes - 1)
        xx = dx + cx
        shield_x = gw * 0.56 - (dy / max(1.0, gh * 0.45)) ** 2 * (gw * 0.22)
        dome = np.exp(-(xx - shield_x) ** 2 / 14.0) * (abs(dy) <= gh * 0.42)
        scroll = fidx * 2
        lat = ((np.rint(xx + dy + scroll) % 5 == 0) | (np.rint(xx - dy - scroll) % 5 == 0))
        scan_y = -gh * 0.34 + t * gh * 0.68
        scan = np.exp(-((dy - scan_y) / 2.4) ** 2) * 0.68
        # Sinusoidally pulsing central cross-star core across s0..s7
        star_amp = 0.58 + 0.42 * math.sin((fidx / max(1, nframes)) * math.tau)
        star_r = 10.0 + 9.0 * (0.5 + 0.5 * math.sin((fidx / max(1, nframes)) * math.tau))
        star_core = np.exp(-((xx - gw * 0.46) ** 2 + dy ** 2) / star_r) * star_amp
        star_rays = np.exp(-((xx - gw * 0.46) ** 2) / 3.0) * np.exp(-(dy ** 2) / (16.0 + 18.0 * star_amp)) * 0.75
        # Jumping crisp front-rim arc flicker nodes
        arc_y = math.sin(fidx * 2.1) * gh * 0.26
        rim_arc = np.exp(-((xx - (shield_x + 2.0)) ** 2 + (dy - arc_y) ** 2) / 8.0) * 0.72
        field = np.clip(dome * (0.36 + 0.34 * lat + scan) + star_core + star_rays + rim_arc, 0.0, 1.0)
        alpha = np.clip(dome * 1.15 + star_core + rim_arc, 0.0, 1.0)
        accent = ((scan > 0.44) | (rim_arc > 0.42) | (star_rays > 0.48)) & (alpha > cut)
    elif style == "zoffy_barrier_start":
        t = fidx / max(1, nframes - 1)
        scale_h = 0.28 + 0.72 * t
        shield_x = gw * 0.55 - (dy / max(1.0, gh * 0.44 * scale_h)) ** 2 * (gw * 0.22)
        xx = dx + cx
        dome = np.exp(-(xx - shield_x) ** 2 / 11.0) * (abs(dy) <= gh * 0.42 * scale_h)
        core = np.exp(-((xx - gw * 0.45) ** 2 + dy ** 2) / (8.0 + 10.0 * t))
        field = np.clip(dome * 0.88 + core, 0.0, 1.0)
        alpha = np.clip(field * 1.15, 0.0, 1.0)
        accent = (noise > 0.78) & (alpha > cut)
    elif style == "zetton_barrier_wave":
        # Fiery amber pixel hex-lattice energy dome (bold slot-0 opening scale >=0.56!)
        t = fidx / max(1, nframes - 1)
        rad_scale = (0.56 + 0.44 * (fidx / 5.0)) if fidx <= 5 else (1.0 - 0.48 * (fidx - 5) / 2.0)
        rx = gw * 0.36 * rad_scale
        ry = gh * 0.44 * rad_scale
        r_ell = np.hypot(dx / max(2.0, rx), dy / max(2.0, ry))
        rim = np.exp(-((r_ell - 0.82) / 0.16) ** 2)
        # Pixel hex diamond lattice inside dome
        lat = ((np.rint(dx + dy + fidx) % 5 == 0) | (np.rint(dx - dy - fidx) % 5 == 0)) & (r_ell <= 0.88)
        scan = np.exp(-((dy - (t * 2.0 - 1.0) * ry) / 2.2) ** 2) * (r_ell <= 0.90) * 0.52
        core = np.exp(-(r_ell / 0.30) ** 2) * (0.85 if fidx < 6 else 0.42)
        field = np.clip(rim * 0.95 + lat * 0.46 + scan + core * 0.8, 0.0, 1.0)
        alpha = np.clip(rim * 1.2 + lat * 0.92 + scan * 0.9 + core, 0.0, 1.0)
        accent = ((lat & (noise > 0.66)) | ((rim > 0.45) & (noise > 0.78))) & (alpha > cut)
    elif style in ("ultraman_barrier", "zetton_absorb_barrier", "shared_barrier"):
        rx, ry = gw * 0.34, gh * 0.42
        r_ell = np.hypot(dx / rx, dy / ry)
        rot = fidx * 0.78
        rim = np.exp(-((r_ell - 0.82) / 0.14) ** 2) * (0.7 + 0.3 * np.cos((ang - rot) * 6.0))
        veins = ((np.rint(dx + dy) % 5 == 0) & (r_ell < 0.82)) * 0.45
        scan = np.exp(-((dy - math.sin(rot) * ry * 0.65) / 2.4) ** 2) * (r_ell < 0.88) * 0.75
        field = np.clip(rim * 1.05 + veins + scan, 0.0, 1.0)
        alpha = np.clip(rim * 1.2 + veins * 1.3 + scan * 1.1, 0.0, 1.0)
        accent = (scan > 0.4) & (alpha > cut)
    elif style == "shield_push":
        # Heavy jagged golden armored ram-crescent arc w/ spikes (zetton_shield_push)
        arc_x = cx * 0.35 + (dy / max(1.0, cy * 0.9)) ** 2 * (-gw * 0.35) + gw * 0.25
        c_dist = np.abs(dx - arc_x)
        spikes = 1.0 + 0.25 * np.maximum(0.0, np.cos(dy * 0.45 + fidx * 0.8))
        wave = np.exp(-(c_dist / (4.5 * spikes)) ** 2) * (abs(dy) <= gh * 0.43)
        field = np.clip(wave + noise * 0.2 * (wave > 0.2), 0.0, 1.0)
        alpha = np.clip(field * 1.2, 0.0, 1.0)
        accent = (dx > arc_x + 1.0) & (alpha > cut)
    elif style in ("absorb_vortex", "absorb_guard"):
        rm = min(gw, gh) * 0.44
        rot = (fidx / nframes) * math.tau
        if style == "absorb_guard":
            # Ripple suction ring collapsing inward
            t = fidx / max(1, nframes - 1)
            r_in = rm * (0.85 - 0.58 * t)
            ring = np.exp(-((dist - r_in) / 2.4) ** 2) * (0.6 + 0.4 * np.cos(ang * 6.0 - rot))
            core = np.exp(-(dist / (3.0 + 2.5 * (1 - t))) ** 2)
            field = np.clip(ring + core * 0.95, 0.0, 1.0)
        else:
            # Stepped pixel centripetal vortex arms (8 unique frames!)
            sw = 0.5 + 0.5 * np.cos(ang * 4.0 - dist * 0.28 + rot)
            rim = np.exp(-((dist - rm * 0.72) / 3.2) ** 2) * 0.5
            field = np.clip(np.exp(-(dist / (rm * 0.76)) ** 2) * (0.38 + 0.62 * sw) + rim, 0.0, 1.0)
        alpha = np.clip(field * 1.2, 0.0, 1.0)
        accent = (noise > 0.70) & (alpha > cut)
    else:
        # special_teleport: crisp vertical scanline fold slices + violet/cyan prism shards
        rm = min(gw, gh) * 0.42
        slices = (np.abs((dx + cx + fidx * 2) % 4) <= 1.5)
        col = np.exp(-(dx / (rm * 0.34)) ** 2) * np.exp(-(dy / (rm * 0.95)) ** 2)
        ring = np.exp(-((dist - rm * (0.45 + 0.14 * fidx)) / 2.2) ** 2)
        field = np.clip(col * (0.6 + 0.4 * slices) + ring * 0.85, 0.0, 1.0)
        alpha = np.clip(field * 1.2, 0.0, 1.0)
        accent = (slices & (alpha > cut) & (noise > 0.58))

    out = _quantize_grid(field, alpha, pal, alpha_cut=cut, accent_mask=accent, accent_mode=fidx)
    sparks = [(int(w * 0.5 + math.cos(fidx + i * 1.5) * w * 0.25), int(h * 0.5 + math.sin(fidx + i * 1.9) * h * 0.28), i % 2, 1) for i in range(4)]
    return _prune_isolated_1px(_add_1px_glints(out, sparks, pal))


def gen_crush_or_burst(style: str, w: int, h: int, anc: tuple[int, int], fidx: int, nframes: int, pal: str) -> np.ndarray:
    gw, gh = w // 2, h // 2
    cx, cy = anc[0] / 2.0, anc[1] / 2.0
    dx, dy, dist, ang = _coords(gw, gh, cx, cy)
    t = fidx / max(1, nframes - 1)
    rm = min(gw, gh) * 0.45
    noise = _fbm(gh, gw, _hash_seed(f"cb:{style}") + fidx * 37, base_cell=2.8)
    field = np.zeros((gh, gw), dtype=np.float32)
    alpha = np.zeros((gh, gw), dtype=np.float32)
    accent = np.zeros((gh, gw), dtype=bool)
    cut = 0.22

    if style == "crush_charge":
        # Pulsing octahedral RGB prism diamond core + orbiting satellites (NO plain + cross!)
        dia = np.abs(dx) + np.abs(dy)
        r_dia = rm * (0.36 + 0.34 * ((fidx + 1) / nframes))
        core = np.clip(1.0 - dia / max(2.0, r_dia), 0.0, 1.0)
        ring = np.exp(-((dist - r_dia * 0.92) / 1.8) ** 2) * (0.6 + 0.4 * np.cos(ang * 4.0 + fidx * 0.9))
        field = np.clip(core * 1.15 + ring * 0.85, 0.0, 1.0)
        alpha = np.clip(core * 1.3 + ring, 0.0, 1.0)
        accent = (ring > 0.55) | (core < 0.35)
    elif style == "crush_wave":
        # Coherent 6-frame advancing jagged crescent shockwave slicing forward-right
        adv_x = cx + gw * (0.14 + 0.48 * t)
        rx = gw * (0.14 + 0.10 * math.sin(t * math.pi))
        ry = gh * (0.28 + 0.52 * t)
        # Back-curved crescent spine
        curve_x = adv_x - (dy / max(2.0, ry)) ** 2 * (gw * (0.18 + 0.20 * t))
        c_dist = (dx + cx - curve_x)
        # Asymmetric thick front edge + trailing Bayer fire/plasma wake
        cresc = np.where(c_dist >= 0, np.exp(-(c_dist / max(1.8, rx * 0.35)) ** 2), np.exp(-(c_dist / max(3.5, rx * 0.95)) ** 2))
        cresc *= (np.abs(dy) <= ry) * np.clip(1.0 - (np.abs(dy) / max(3.0, ry)) ** 2.2, 0.0, 1.0)
        if t > 0.72:
            cresc *= (1.0 - 0.45 * (t - 0.72) / 0.28)
        field = np.clip(cresc * (0.78 + 0.30 * noise), 0.0, 1.0)
        alpha = np.clip(cresc * 1.25, 0.0, 1.0)
        accent = (c_dist > 0.5) & (c_dist < 3.5) & (alpha > cut)
        cut = 0.22 + 0.08 * t
    else:
        # burst_wave: Jagged directional energy detonation ring + RGB flare lobes + Bayer smoke breakup
        r_ring = rm * (0.28 + 0.62 * t)
        lobes = 0.78 + 0.26 * np.cos(ang * 5.0 + fidx * 0.45) + 0.18 * (noise - 0.5)
        thick = max(2.2, rm * (0.26 * (1.0 - 0.45 * t)))
        ring = np.exp(-((dist - r_ring * lobes) / thick) ** 2)
        if fidx >= nframes - 2:
            ring *= (noise > 0.34) * (1.0 - 0.35 * (fidx - (nframes - 3)))
        spokes = (np.maximum(0.0, np.cos(ang * 6.0 + fidx * 0.35)) ** 2) * np.exp(-((dist - r_ring * 0.7) / (thick * 1.8)) ** 2) * 0.7
        field = np.clip(ring + spokes + noise * 0.22 * (ring > 0.2), 0.0, 1.0)
        alpha = np.clip((ring + spokes) * 1.2, 0.0, 1.0)
        accent = (noise > 0.72) & (alpha > cut)

    out = _quantize_grid(field, alpha, pal, alpha_cut=cut, accent_mask=accent, accent_mode=fidx)
    sparks = []
    for i in range(4):
        a = fidx * 0.8 + i * (math.pi / 2.0)
        rr = (min(w, h) * 0.36) * (0.4 + 0.45 * t)
        sparks.append((int(anc[0] + math.cos(a) * rr), int(anc[1] + math.sin(a) * rr), i % 2, 1))
    return _prune_isolated_1px(_add_1px_glints(out, sparks, pal))


def _load_fighter_charge_masks(fighter_id: str, fx_w: int, fx_h: int, fx_anchor: tuple[int, int]) -> np.ndarray:
    """Build dilated 1px union exclusion mask aligned to runtime side_view.gd Q-charge coordinates."""
    mask = np.zeros((fx_h, fx_w), dtype=bool)
    mf_path = ROOT / f"assets/fighters/{fighter_id}/animations/manifest.json"
    if not mf_path.is_file():
        return mask
    mf = json.loads(mf_path.read_text(encoding="utf-8"))
    clips = mf.get("clips", {})
    placements = {}
    if CHARGE_POLICY_JSON.is_file():
        placements = json.loads(CHARGE_POLICY_JSON.read_text(encoding="utf-8")).get("placements", {}).get(fighter_id, {})
    for state in ("charge_start", "charge", "charge_stop"):
        c = clips.get(state)
        if not c:
            continue
        tex = ROOT / c["texture"].removeprefix("res://")
        if not tex.is_file():
            continue
        im = np.array(Image.open(tex).convert("RGBA"))
        ancs = c.get("anchors", [])
        def_anc = c.get("anchor", mf.get("anchor"))
        policy_anc = placements.get(state, {}).get("anchor", [0, 0])
        for idx, r in enumerate(c["rects"]):
            x0, y0, rw, rh = r
            ca = ancs[idx] if idx < len(ancs) else def_anc
            sub_a = im[y0:y0 + rh, x0:x0 + rw, 3] > 0
            ys, xs = np.where(sub_a)
            if not len(xs):
                continue
            # Match presentation/side_view.gd:321 + UfeEffectGeometry.apply_anchor (facing=+1)
            tx = xs + (fx_anchor[0] - int(ca[0]) - int(policy_anc[0]))
            ty = ys + (fx_anchor[1] - int(ca[1]) + int(policy_anc[1]))
            ok = (tx >= 0) & (tx < fx_w) & (ty >= 0) & (ty < fx_h)
            mask[ty[ok], tx[ok]] = True
    # 1px dilation safety clearance as required by spec
    if mask.any():
        dil = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), dtype=np.uint8), iterations=1) > 0
        return dil
    return mask


def gen_q_charge_slot(
    fighter_id: str,
    phase_name: str,  # "start", "loop", "stop"
    w: int,
    h: int,
    anc: tuple[int, int],
    slot: int,
    nslots: int,
    pal: str,
    excl_mask: np.ndarray,
) -> np.ndarray:
    """Rich ascending 2x2 Bayer aura around fighter silhouette with strict 0px overlap."""
    gw, gh = w // 2, h // 2
    foot_y = anc[1] / 2.0
    # Logical exclusion dilated mask at 0.5x so coarse 2x2 blocks NEVER clip silhouette at 1x
    excl_2x_u8 = excl_mask.astype(np.uint8)
    excl_half = (excl_2x_u8[0::2, 0::2] | excl_2x_u8[1::2, 0::2] | excl_2x_u8[0::2, 1::2] | excl_2x_u8[1::2, 1::2]) > 0
    sil_cx = float(np.where(excl_half)[1].mean()) if excl_half.any() else (anc[0] / 2.0)
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    dx = xx - sil_cx
    height_from_foot = foot_y - yy
    t = slot / max(1, nslots - 1)

    seed = _hash_seed(f"q:{fighter_id}:{phase_name}")
    scroll_y = (yy + slot * 3.5) % gh
    noise1 = _fbm(gh, gw, seed + slot * 13, base_cell=3.4)
    noise2 = _fbm(gh, gw, seed + 503 + ((slot * 2) % 12) * 19, base_cell=2.4)
    flame_noise = 0.55 * noise1 + 0.45 * noise2

    max_aura_h = gh * 0.86
    base_half_w = gw * 0.41

    # Silhouette distance transform so aura hugs outer contour richly with zero overlap
    dt = cv2.distanceTransform((~excl_half).astype(np.uint8), cv2.DIST_L2, 5).astype(np.float32)

    if phase_name == "start":
        rise = 0.25 + 0.75 * t
        cur_h = max_aura_h * rise
    elif phase_name == "stop":
        rise = 1.0 - 0.80 * t
        cur_h = max_aura_h * rise
    else:
        rise = 1.0
        cur_h = max_aura_h * (0.95 + 0.05 * math.sin(slot * 0.8))

    flank_band = np.exp(-((dt - (5.5 + 3.8 * flame_noise)) / (7.5 + 5.2 * rise)) ** 2)
    v_env = np.clip((height_from_foot + 2.0) / 8.0, 0.0, 1.0) * np.clip(1.0 - (height_from_foot - cur_h * 0.68) / max(8.0, cur_h * 0.42), 0.0, 1.0)
    floor_base = np.exp(-((height_from_foot - 2.0) / 4.2) ** 2) * np.exp(-(dx / (base_half_w * (0.68 + 0.34 * rise))) ** 2)
    tongues = np.maximum(0.0, np.sin(dx * 0.28 + height_from_foot * 0.16 + slot * 0.9)) * 0.38 + 0.62
    field = np.clip((flank_band * tongues * v_env * (0.92 + 0.45 * flame_noise) + floor_base * 0.95), 0.0, 1.0)
    if phase_name == "stop" and slot >= nslots - 2:
        field *= (0.72 - 0.25 * (slot - (nslots - 2)))
    field[excl_half] = 0.0
    field[height_from_foot < -2.0] = 0.0

    alpha = field * 1.15
    accent = (flame_noise > 0.71) & (alpha > 0.24) & (dt > 2.5)
    out = _quantize_grid(field, alpha, pal, alpha_cut=0.22, accent_mask=accent, accent_mode=slot)
    # Enforce hard 0px overlap after quantization
    out[excl_mask] = 0
    return _prune_isolated_1px(out)


# ---------------------------------------------------------------------------
# Atlas Writing & Contract Registry
# ---------------------------------------------------------------------------

def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _save_sheet(path: Path, frames: list[np.ndarray], *, existing_top_row_384x256: np.ndarray | None = None) -> tuple[str, list[list[int]]]:
    """Assemble horizontal atlas strip (or 384x256 row-1 sheet), validate binary alpha & palette <= 24."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fw, fh = frames[0].shape[1], frames[0].shape[0]
    for fr in frames:
        assert fr.shape == (fh, fw, 4), f"Shape mismatch in {path}"
        alphas = set(np.unique(fr[:, :, 3]).tolist())
        assert alphas <= {0, 255}, f"Non-binary alpha {alphas} in {path}"

    if existing_top_row_384x256 is not None:
        assert len(frames) == 3 and (fw, fh) == (128, 128)
        canvas = np.zeros((256, 384, 4), dtype=np.uint8)
        canvas[:128, :, :] = existing_top_row_384x256
        for i, fr in enumerate(frames):
            canvas[128:256, i * 128:(i + 1) * 128, :] = fr
    else:
        canvas = np.zeros((fh, fw * len(frames), 4), dtype=np.uint8)
        for i, fr in enumerate(frames):
            canvas[:, i * fw:(i + 1) * fw, :] = fr

    # Check palette <= 24 on active frames
    vis_all = np.concatenate([fr[fr[:, :, 3] > 0][:, :3] for fr in frames if (fr[:, :, 3] > 0).any()], axis=0)
    uniq_cols = len({tuple(map(int, c)) for c in vis_all}) if len(vis_all) else 0
    assert uniq_cols <= 24, f"{path.name} exceeded 24 colors: {uniq_cols}"

    Image.fromarray(canvas, "RGBA").save(path)
    boxes = []
    for fr in frames:
        ys, xs = np.where(fr[:, :, 3] > 0)
        if len(xs):
            x0, x1 = int(xs.min()), int(xs.max())
            y0, y1 = int(ys.min()), int(ys.max())
            boxes.append([x0, y0, x1 - x0 + 1, y1 - y0 + 1])
        else:
            boxes.append([0, 0, 1, 1])
    return _sha256(path), boxes


def _anchored_boxes(frames: list[np.ndarray], anc: tuple[int, int]) -> list[list[int]]:
    boxes = []
    ax, ay = anc
    for fr in frames:
        ys, xs = np.where(fr[:, :, 3] > 0)
        if len(xs):
            x0, x1 = int(xs.min()), int(xs.max())
            y0, y1 = int(ys.min()), int(ys.max())
            boxes.append([x0 - ax, y0 - ay, x1 - x0 + 1, y1 - y0 + 1])
        else:
            boxes.append([0, 0, 1, 1])
    return boxes


# ---------------------------------------------------------------------------
# Full Effect Specifications Table
# ---------------------------------------------------------------------------

def _render_effect_frames(spec: dict[str, Any], q_cache: dict[str, np.ndarray]) -> list[np.ndarray]:
    """Deterministically generate unique logical frames for one effect spec."""
    eid = spec["id"]
    w, h = spec["cell"]
    anc = tuple(spec["anchor"])
    nslots = spec["nslots"]
    kind = spec["kind"]
    gen = spec["gen"]
    pal = spec["pal"]

    frames: list[np.ndarray] = []
    for s in range(nslots):
        if kind == "impact":
            fr = gen_impact_frame(gen, w, h, anc, s, nslots, pal, seed_key=eid)
        elif kind == "start":
            fr = gen_muzzle_start(gen, w, h, anc, s, nslots, pal)
        elif kind == "hchg":
            fr = gen_hand_charge(gen, w, h, s, nslots, pal)
        elif kind == "beam":
            fr = gen_beam_slot(gen, w, h, anc, s, nslots, pal)
        elif kind == "proj":
            fr = gen_projectile_or_trail(gen, w, h, anc, s, nslots, pal)
        elif kind == "bar":
            fr = gen_barrier_or_vortex(gen, w, h, s, nslots, pal)
        elif kind == "cb":
            fr = gen_crush_or_burst(gen, w, h, anc, s, nslots, pal)
        elif kind == "q":
            fid = spec["fighter"]
            qphase = gen
            ck = f"{fid}:{w}:{h}:{anc[0]}:{anc[1]}"
            if ck not in q_cache:
                q_cache[ck] = _load_fighter_charge_masks(fid, w, h, anc)
            fr = gen_q_charge_slot(fid, qphase, w, h, anc, s, nslots, pal, q_cache[ck])
        else:
            raise ValueError(f"Unknown kind {kind} for {eid}")
        frames.append(fr)
    return frames


def build_specs() -> list[dict[str, Any]]:
    """Build complete upgrade + new FX catalog preserving every registry contract."""
    specs: list[dict[str, Any]] = []

    def add(
        eid: str, tex: str, kind: str, gen: str, pal: str, cell: tuple[int, int], anc: tuple[int, int],
        *, nslots: int, rects_indices: list[int] | None = None, ticks: Any, loop: bool,
        cp: bool = True, omo: bool | None = None, ff: bool | None = None, ea: bool | None = None, bf: bool | None = None,
        dedicated: str | None = None, fighter: str | None = None, sync_impact: bool = False,
        row1_384x256: bool = False, authored_orientation: bool = True,
    ) -> None:
        idx_map = rects_indices if rects_indices is not None else list(range(nslots))
        specs.append({
            "id": eid, "texture": tex, "kind": kind, "gen": gen, "pal": pal,
            "cell": cell, "anchor": list(anc), "nslots": nslots, "indices": idx_map,
            "ticks": ticks, "loop": loop, "cp": cp, "omo": omo, "ff": ff, "ea": ea, "bf": bf,
            "dedicated": dedicated, "fighter": fighter, "sync_impact": sync_impact,
            "row1_384x256": row1_384x256, "authored_orientation": authored_orientation,
        })

    # --- 1. SHARED (14 entries; KEEP items are untouched) ---
    add("impact_light", "res://assets/effects/shared/impact_light/sprite-sheet-alpha.png", "impact", "light_arcade", "impact_arcade", (128, 128), (64, 64), nslots=3, ticks=2, loop=False, cp=True, sync_impact=True, row1_384x256=True)
    add("impact_guard", "res://assets/effects/shared/impact_light/variants/guard.png", "impact", "guard_shield", "guard_hex", (128, 128), (64, 64), nslots=3, ticks=2, loop=False, cp=True, sync_impact=True, row1_384x256=True)
    add("impact_heavy", "res://assets/effects/shared/impact_heavy/sprite-sheet-alpha.png", "impact", "heavy_arcade", "impact_arcade", (128, 128), (64, 64), nslots=3, ticks=2, loop=False, cp=True, sync_impact=True, row1_384x256=True)
    add("impact_feedback_light", "res://assets/effects/shared/impact_feedback_light/atlas.png", "impact", "fb_light", "impact_arcade", (64, 64), (32, 32), nslots=4, ticks=[1, 2, 1, 1], loop=False, cp=False, omo=True, sync_impact=True)
    add("impact_feedback_heavy", "res://assets/effects/shared/impact_feedback_heavy/atlas.png", "impact", "heavy_arcade", "spacium", (64, 64), (32, 32), nslots=4, ticks=[1, 2, 2, 1], loop=False, cp=False, omo=True, sync_impact=True)
    add("impact_feedback_crush", "res://assets/effects/shared/impact_feedback_crush/atlas.png", "impact", "heavy_crush", "fire", (64, 64), (32, 32), nslots=4, ticks=[1, 2, 2, 2], loop=False, cp=False, omo=True, sync_impact=True)
    add("crush_charge_pulse", "res://assets/effects/shared/crush_charge_pulse/atlas.png", "cb", "crush_charge", "catch_gold", (64, 64), (32, 32), nslots=4, ticks=[1, 2, 2, 2], loop=False, cp=True)
    add("beam_start", "res://assets/effects/shared/beam_start/sprite-sheet-alpha.png", "start", "beam_cannon", "spacium", (128, 128), (46, 64), nslots=4, ticks=4, loop=False, cp=True, sync_impact=True)
    add("beam_hit", "res://assets/effects/shared/beam_hit/sprite-sheet-alpha.png", "impact", "heavy_beam", "spacium", (64, 64), (36, 32), nslots=4, ticks=4, loop=False, cp=True, sync_impact=True)
    add("special_teleport", "res://assets/effects/shared/teleport/atlas.png", "bar", "special_teleport", "teleport", (192, 192), (96, 96), nslots=4, ticks=3, loop=False, cp=True)
    add("special_barrier", "res://assets/effects/shared/barrier/atlas.png", "bar", "shared_barrier", "guard_hex", (160, 160), (80, 80), nslots=4, ticks=3, loop=True, cp=True)
    add("special_rings", "res://assets/effects/shared/rings/atlas.png", "proj", "rings_flight", "catch_gold", (128, 128), (64, 64), nslots=4, ticks=3, loop=True, cp=True)
    add("special_spiral", "res://assets/effects/shared/spiral/atlas.png", "proj", "special_spiral", "emerium", (96, 96), (48, 48), nslots=4, ticks=3, loop=True, cp=True)
    add("special_arrow", "res://assets/effects/shared/arrow/atlas.png", "proj", "arrow_lance", "spacium", (64, 64), (32, 32), nslots=4, ticks=3, loop=True, cp=True)

    # --- 2. #1 ULTRAMAN (15 upgraded + 13 new dedicated = 28) ---
    u_dir = "res://assets/fx/phase3/ultraman"
    add("ultraman_fx_water_stream", f"{u_dir}/ultraman_fx_water_stream.png", "beam", "water_stream", "water", (400, 112), (16, 56), nslots=8, rects_indices=[0, 1] + [2, 3, 4, 5] * 6 + [2, 3, 4, 6, 6, 7], ticks=1, loop=False, cp=True, ff=True, ea=True, dedicated="ultraman")
    add("ultraman_fx_twin_slash", f"{u_dir}/ultraman_fx_twin_slash.png", "proj", "twin_slash", "spacium", (112, 80), (56, 40), nslots=4, ticks=2, loop=True, cp=True, dedicated="ultraman")
    add("ultraman_fx_spacium_beam", f"{u_dir}/ultraman_fx_spacium_beam.png", "beam", "spacium_beam", "spacium", (448, 96), (18, 48), nslots=7, rects_indices=[0, 0, 1, 1] + [2, 3, 4] * 13 + [2, 3, 5, 5, 6], ticks=1, loop=False, cp=True, ff=True, ea=True, dedicated="ultraman")
    add("ultraman_fx_air_catch", f"{u_dir}/ultraman_fx_air_catch.png", "beam", "air_catch", "air_catch", (400, 112), (16, 56), nslots=8, rects_indices=[0, 1, 2, 2, 3, 3, 4, 4, 3, 5, 6, 7], ticks=1, loop=False, cp=True, ff=True, ea=True, dedicated="ultraman")
    add("ultraman_catch_ring_form_back", "res://assets/effects/ultraman/catch_ring_form_back/atlas.png", "proj", "ring_form_back", "catch_gold", (128, 128), (64, 125), nslots=4, ticks=3, loop=False, bf=True, dedicated="ultraman")
    add("ultraman_catch_ring_form_front", "res://assets/effects/ultraman/catch_ring_form_front/atlas.png", "proj", "ring_form_front", "catch_gold", (128, 128), (64, 125), nslots=4, ticks=3, loop=False, bf=False, dedicated="ultraman")
    add("ultraman_fx_crush_charge", f"{u_dir}/ultraman_fx_crush_charge.png", "cb", "crush_charge", "spacium", (48, 48), (24, 24), nslots=4, ticks=2, loop=False, cp=True, dedicated="ultraman")
    add("ultraman_fx_crush_wave", f"{u_dir}/ultraman_fx_crush_wave.png", "cb", "crush_wave", "spacium", (128, 104), (12, 52), nslots=6, ticks=[2] * 6, loop=False, cp=False, dedicated="ultraman")
    add("ultraman_fx_q_charge_start", f"{u_dir}/ultraman_fx_q_charge_start.png", "q", "start", "spacium", (208, 208), (104, 198), nslots=9, ticks=1, loop=False, cp=True, ff=True, bf=True, dedicated="ultraman", fighter="ultraman")
    add("ultraman_fx_q_charge", f"{u_dir}/ultraman_fx_q_charge.png", "q", "loop", "spacium", (208, 208), (104, 198), nslots=8, rects_indices=[0, 1, 2, 3, 4, 1, 2, 3, 0, 5, 6, 7], ticks=2, loop=True, cp=True, ff=True, bf=True, dedicated="ultraman", fighter="ultraman")
    add("ultraman_fx_q_charge_stop", f"{u_dir}/ultraman_fx_q_charge_stop.png", "q", "stop", "spacium", (208, 208), (104, 198), nslots=9, ticks=1, loop=False, cp=True, ff=True, bf=True, dedicated="ultraman", fighter="ultraman")
    add("ultraman_hit_light", f"{u_dir}/ultraman_hit_light.png", "impact", "light_arcade", "impact_arcade", (72, 72), (36, 36), nslots=5, ticks=[1, 2, 2, 1, 1], loop=False, cp=False, omo=True, dedicated="ultraman")
    add("ultraman_hit_medium", f"{u_dir}/ultraman_hit_medium.png", "impact", "medium_slash", "spacium", (96, 96), (48, 48), nslots=6, ticks=[1, 2, 2, 2, 1, 1], loop=False, cp=False, omo=True, dedicated="ultraman")
    add("ultraman_hit_heavy", f"{u_dir}/ultraman_hit_heavy.png", "impact", "heavy_super", "spacium", (128, 128), (64, 64), nslots=8, ticks=[1, 2, 2, 2, 2, 1, 1, 1], loop=False, cp=False, omo=True, dedicated="ultraman")
    add("ultraman_hit_guard", f"{u_dir}/ultraman_hit_guard.png", "impact", "guard_shield", "guard_hex", (80, 80), (40, 40), nslots=5, ticks=[1, 2, 2, 1, 1], loop=False, cp=False, omo=True, dedicated="ultraman")
    # 13 new dedicated Ultraman FX
    add("ultraman_fx_pulse_start", f"{u_dir}/ultraman_fx_pulse_start.png", "start", "pulse_pop", "spacium", (64, 56), (20, 28), nslots=4, ticks=1, loop=False, cp=False, dedicated="ultraman")
    add("ultraman_fx_pulse_flight", f"{u_dir}/ultraman_fx_pulse_flight.png", "proj", "pulse_bolt", "spacium", (72, 48), (42, 24), nslots=6, ticks=2, loop=True, cp=False, ea=True, dedicated="ultraman", authored_orientation=False)
    add("ultraman_fx_pulse_trail", f"{u_dir}/ultraman_fx_pulse_trail.png", "proj", "trail_wisps", "spacium", (64, 44), (36, 22), nslots=4, ticks=2, loop=True, cp=False, dedicated="ultraman")
    add("ultraman_fx_slash_charge", f"{u_dir}/ultraman_fx_slash_charge.png", "hchg", "saw_charge", "spacium", (64, 64), (32, 32), nslots=4, ticks=2, loop=True, cp=False, dedicated="ultraman")
    add("ultraman_fx_slash_flight", f"{u_dir}/ultraman_fx_slash_flight.png", "proj", "saw_disc", "spacium", (72, 72), (36, 36), nslots=4, ticks=3, loop=True, cp=False, ea=True, dedicated="ultraman")
    add("ultraman_fx_slash_trail", f"{u_dir}/ultraman_fx_slash_trail.png", "proj", "trail_wisps", "air_catch", (64, 56), (32, 28), nslots=4, ticks=2, loop=True, cp=False, dedicated="ultraman")
    add("ultraman_fx_arrow_start", f"{u_dir}/ultraman_fx_arrow_start.png", "start", "rise_angle", "spacium", (64, 56), (20, 28), nslots=4, ticks=1, loop=False, cp=False, dedicated="ultraman")
    add("ultraman_fx_arrow_flight", f"{u_dir}/ultraman_fx_arrow_flight.png", "proj", "arrow_lance", "spacium", (80, 48), (50, 24), nslots=6, ticks=2, loop=True, cp=False, ea=True, dedicated="ultraman")
    add("ultraman_fx_arrow_trail", f"{u_dir}/ultraman_fx_arrow_trail.png", "proj", "trail_wisps", "water", (72, 40), (42, 20), nslots=4, ticks=2, loop=True, cp=False, dedicated="ultraman")
    add("ultraman_fx_barrier", f"{u_dir}/ultraman_fx_barrier.png", "bar", "ultraman_barrier", "spacium", (160, 160), (80, 80), nslots=4, ticks=3, loop=True, cp=False, dedicated="ultraman")
    add("ultraman_fx_catch_ring_flight", f"{u_dir}/ultraman_fx_catch_ring_flight.png", "proj", "rings_flight", "catch_gold", (128, 128), (64, 64), nslots=4, ticks=3, loop=True, cp=False, ea=True, dedicated="ultraman")
    add("ultraman_fx_rise_spiral", f"{u_dir}/ultraman_fx_rise_spiral.png", "proj", "rise_spiral", "spacium", (96, 96), (48, 48), nslots=6, ticks=3, loop=True, cp=False, ea=True, dedicated="ultraman")
    add("ultraman_fx_burst_wave", f"{u_dir}/ultraman_fx_burst_wave.png", "cb", "burst_wave", "spacium", (192, 192), (96, 104), nslots=8, ticks=2, loop=False, cp=False, dedicated="ultraman")

    # --- 3. #2 ZETTON (12 upgraded + shield_push + new absorb_barrier = 14) ---
    z_dir = "res://assets/fx/phase3/zetton"
    add("zetton_shield_push", "res://assets/effects/zetton/shield_push/atlas.png", "bar", "shield_push", "fire_guard", (96, 96), (48, 48), nslots=4, ticks=3, loop=False, cp=True, dedicated="zetton")
    add("zetton_fx_absorb_barrier", f"{z_dir}/zetton_fx_absorb_barrier.png", "bar", "zetton_absorb_barrier", "fire_guard", (160, 160), (80, 80), nslots=4, ticks=3, loop=True, cp=False, dedicated="zetton")
    add("zetton_fx_barrier_wave", f"{z_dir}/zetton_fx_barrier_wave.png", "bar", "zetton_barrier_wave", "fire_guard", (112, 160), (24, 80), nslots=8, ticks=2, loop=False, cp=True, ff=False, ea=False, bf=False, omo=False, dedicated="zetton")
    add("zetton_fx_multi_bolt", f"{z_dir}/zetton_fx_multi_bolt.png", "proj", "multi_bolt", "fire", (160, 96), (36, 48), nslots=8, ticks=2, loop=True, cp=True, ff=False, ea=True, bf=False, omo=False, dedicated="zetton")
    add("zetton_fx_super1_orb", f"{z_dir}/zetton_fx_super1_orb.png", "proj", "super1_orb", "fire", (128, 128), (64, 64), nslots=8, ticks=2, loop=True, cp=True, ff=False, ea=True, bf=False, omo=False, dedicated="zetton")
    add("zetton_fx_wave_beam", f"{z_dir}/zetton_fx_wave_beam.png", "beam", "wave_beam", "fire", (448, 112), (22, 56), nslots=16, rects_indices=[0, 1] + list(range(2, 14)) + list(range(2, 12)) + [14, 14, 15, 15], ticks=1, loop=False, cp=True, ff=True, ea=True, bf=False, omo=False, dedicated="zetton")
    add("zetton_fx_burst_wave", f"{z_dir}/zetton_fx_burst_wave.png", "cb", "burst_wave", "fire", (192, 192), (96, 104), nslots=8, ticks=2, loop=False, cp=True, ff=False, ea=False, bf=False, omo=False, dedicated="zetton")
    add("zetton_fx_crush_charge", f"{z_dir}/zetton_fx_crush_charge.png", "cb", "crush_charge", "fire", (56, 56), (28, 28), nslots=4, ticks=2, loop=False, cp=True, ff=False, ea=False, bf=False, omo=False, dedicated="zetton")
    add("zetton_fx_crush_wave", f"{z_dir}/zetton_fx_crush_wave.png", "cb", "crush_wave", "fire", (144, 120), (18, 60), nslots=6, ticks=[2] * 6, loop=False, cp=False, ff=False, ea=False, bf=False, omo=False, dedicated="zetton")
    add("zetton_hit_light", f"{z_dir}/zetton_hit_light.png", "impact", "light_arcade", "fire", (72, 72), (36, 36), nslots=5, ticks=[1, 2, 2, 1, 1], loop=False, cp=False, omo=True, ff=False, ea=False, bf=False, dedicated="zetton")
    add("zetton_hit_medium", f"{z_dir}/zetton_hit_medium.png", "impact", "medium_slash", "fire", (96, 96), (48, 48), nslots=6, ticks=[1, 2, 2, 2, 1, 1], loop=False, cp=False, omo=True, ff=False, ea=False, bf=False, dedicated="zetton")
    add("zetton_hit_heavy", f"{z_dir}/zetton_hit_heavy.png", "impact", "heavy_super", "fire", (128, 128), (64, 64), nslots=8, ticks=[1, 2, 2, 2, 2, 1, 1, 1], loop=False, cp=False, omo=True, ff=False, ea=False, bf=False, dedicated="zetton")
    add("zetton_hit_guard", f"{z_dir}/zetton_hit_guard.png", "impact", "guard_shield", "fire_guard", (80, 80), (40, 40), nslots=5, ticks=[1, 2, 2, 1, 1], loop=False, cp=False, omo=True, ff=False, ea=False, bf=False, dedicated="zetton")
    add("zetton_fx_q_charge_start", f"{z_dir}/zetton_fx_q_charge_start.png", "q", "start", "fire", (256, 256), (128, 248), nslots=9, ticks=1, loop=False, cp=True, omo=False, ff=True, ea=False, bf=True, dedicated="zetton", fighter="zetton")
    add("zetton_fx_q_charge", f"{z_dir}/zetton_fx_q_charge.png", "q", "loop", "fire", (256, 256), (128, 248), nslots=12, ticks=2, loop=True, cp=True, omo=False, ff=True, ea=False, bf=True, dedicated="zetton", fighter="zetton")
    add("zetton_fx_q_charge_stop", f"{z_dir}/zetton_fx_q_charge_stop.png", "q", "stop", "fire", (256, 256), (128, 248), nslots=9, ticks=1, loop=False, cp=True, omo=False, ff=True, ea=False, bf=True, dedicated="zetton", fighter="zetton")

    # --- 4. #3 ZOFFY (all 52) ---
    zo_dir = "res://assets/fx/phase3/zoffy"
    add("zoffy_fx_m87_beam", f"{zo_dir}/m87_beam.png", "beam", "m87_beam", "m87", (608, 128), (18, 64), nslots=8, rects_indices=[0, 0, 1, 1, 2, 3, 4, 5] * 4 + [6, 6, 7, 7], ticks=1, loop=False, cp=True, ff=True, ea=True, dedicated="zoffy")
    # Check exact legacy 36 indices for m87_beam and 26 for zap_beam so test expectations match 100%:
    specs[-1]["indices"] = [0, 0, 1, 1, 2, 3, 4, 5, 2, 3, 4, 5, 2, 3, 4, 5, 2, 3, 4, 5, 2, 3, 4, 5, 2, 3, 4, 5, 2, 3, 4, 5, 6, 6, 7, 7]
    add("zoffy_fx_zap_beam", f"{zo_dir}/zap_beam.png", "beam", "zap_beam", "zap", (400, 112), (16, 56), nslots=8, rects_indices=[0, 1, 2, 3, 4, 5, 2, 3, 4, 5, 2, 3, 4, 5, 2, 3, 4, 5, 2, 3, 4, 5, 6, 6, 7, 7], ticks=1, loop=False, cp=True, ff=True, ea=True, dedicated="zoffy")
    add("zoffy_fx_specium_ray", f"{zo_dir}/specium_ray.png", "beam", "specium_ray", "spacium", (384, 88), (14, 44), nslots=8, rects_indices=[0, 1, 2, 3, 4, 5, 2, 3, 6, 7], ticks=1, loop=False, cp=True, ff=True, ea=True, dedicated="zoffy")
    add("zoffy_fx_air_zap_beam", f"{zo_dir}/air_zap_beam.png", "beam", "air_zap_diag", "zap", (272, 168), (16, 24), nslots=4, rects_indices=[0, 1, 2, 2, 2, 1, 3, 3], ticks=1, loop=False, cp=True, ff=True, ea=True, dedicated="zoffy")

    add("zoffy_fx_m87_charge_start", f"{zo_dir}/m87_charge_start.png", "hchg", "m87_supernova", "m87", (144, 144), (72, 72), nslots=11, rects_indices=[0, 1, 2, 3, 4, 5, 6, 7, 8, 7, 9, 10], ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_zap_charge_start", f"{zo_dir}/zap_charge_start.png", "hchg", "zap_arcs", "zap", (112, 112), (56, 56), nslots=8, ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_frost_charge_start", f"{zo_dir}/frost_charge_start.png", "hchg", "frost_rune", "frost", (128, 128), (64, 64), nslots=8, ticks=2, loop=True, cp=True, dedicated="zoffy")

    add("zoffy_fx_frost_cone", f"{zo_dir}/frost_cone.png", "proj", "frost_cone", "frost", (208, 120), (14, 60), nslots=6, rects_indices=[0, 1, 2, 3, 2, 3, 2, 3, 2, 1, 4, 5], ticks=2, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_frost_flight", f"{zo_dir}/frost_flight.png", "proj", "frost_lance", "frost", (160, 112), (76, 56), nslots=8, ticks=3, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_frost_trail", f"{zo_dir}/frost_trail.png", "proj", "trail_wisps", "frost", (128, 96), (64, 48), nslots=5, rects_indices=[0, 1, 2, 3, 1, 4], ticks=3, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_frost_hit", f"{zo_dir}/frost_hit.png", "impact", "heavy_frost", "frost", (128, 128), (64, 64), nslots=8, ticks=2, loop=False, cp=True, dedicated="zoffy")

    add("zoffy_fx_barrier", f"{zo_dir}/barrier.png", "bar", "zoffy_barrier", "guard_hex", (84, 128), (6, 64), nslots=8, ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_barrier_start", f"{zo_dir}/barrier_start.png", "bar", "zoffy_barrier_start", "guard_hex", (72, 112), (8, 56), nslots=6, ticks=1, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_absorb_vortex", f"{zo_dir}/absorb_vortex.png", "bar", "absorb_vortex", "catch_gold", (128, 128), (64, 64), nslots=8, ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_absorb_guard", f"{zo_dir}/absorb_guard.png", "bar", "absorb_guard", "catch_gold", (104, 104), (52, 52), nslots=6, ticks=1, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_burst_wave", f"{zo_dir}/burst_wave.png", "cb", "burst_wave", "m87", (192, 192), (96, 104), nslots=8, ticks=2, loop=False, cp=True, dedicated="zoffy")

    # Zoffy 6 distinct *_start (no shared cone!)
    add("zoffy_fx_pulse_start", f"{zo_dir}/pulse_start.png", "start", "pulse_pop", "spacium", (64, 56), (24, 28), nslots=4, ticks=1, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_specium_start", f"{zo_dir}/specium_start.png", "start", "specium_L", "spacium", (80, 80), (34, 40), nslots=4, ticks=1, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_orb_start", f"{zo_dir}/orb_start.png", "start", "orb_ring", "water", (72, 72), (32, 36), nslots=4, ticks=1, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_rise_start", f"{zo_dir}/rise_start.png", "start", "rise_angle", "m87", (88, 88), (44, 44), nslots=4, ticks=1, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_air_zap_start", f"{zo_dir}/air_zap_start.png", "start", "air_zap_fork", "zap", (88, 88), (44, 44), nslots=4, ticks=1, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_recharge_counter_start", f"{zo_dir}/recharge_counter_start.png", "start", "gold_counter", "catch_gold", (80, 80), (32, 40), nslots=4, ticks=1, loop=False, cp=False, dedicated="zoffy")

    # Zoffy projectiles & distinct trails
    add("zoffy_fx_orb_flight", f"{zo_dir}/orb_flight.png", "proj", "orb_bolt", "water", (112, 72), (68, 36), nslots=8, ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_orb_trail", f"{zo_dir}/orb_trail.png", "proj", "trail_wisps", "water", (88, 56), (48, 28), nslots=6, ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_rise_ray_flight", f"{zo_dir}/rise_ray_flight.png", "proj", "rise_dart", "m87", (128, 112), (72, 48), nslots=8, ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_rise_trail", f"{zo_dir}/rise_trail.png", "proj", "trail_wisps", "m87", (96, 96), (48, 48), nslots=6, ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_heavy_orb_start", f"{zo_dir}/heavy_orb_start.png", "start", "orb_ring", "fire", (96, 96), (48, 48), nslots=4, rects_indices=[0, 1, 2, 3, 2, 1], ticks=2, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_heavy_orb_flight", f"{zo_dir}/heavy_orb_flight.png", "proj", "heavy_orb", "fire", (128, 96), (74, 48), nslots=8, ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_heavy_orb_trail", f"{zo_dir}/heavy_orb_trail.png", "proj", "trail_wisps", "fire", (96, 72), (52, 36), nslots=6, ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_pulse_flight", f"{zo_dir}/pulse_flight.png", "proj", "pulse_bolt", "spacium", (80, 48), (32, 24), nslots=6, ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_pulse_trail", f"{zo_dir}/pulse_trail.png", "proj", "trail_wisps", "spacium", (72, 44), (40, 22), nslots=4, ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_air_pulse_flight", f"{zo_dir}/air_pulse_flight.png", "proj", "air_pulse_dart", "zap", (72, 64), (36, 32), nslots=6, ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_air_pulse_trail", f"{zo_dir}/air_pulse_trail.png", "proj", "trail_wisps", "zap", (64, 56), (32, 28), nslots=4, ticks=2, loop=True, cp=True, dedicated="zoffy")
    add("zoffy_fx_recharge_counter_flight", f"{zo_dir}/recharge_counter_flight.png", "proj", "recharge_shuriken", "catch_gold", (128, 80), (80, 40), nslots=8, ticks=2, loop=True, cp=False, dedicated="zoffy")
    add("zoffy_fx_recharge_counter_trail", f"{zo_dir}/recharge_counter_trail.png", "proj", "trail_wisps", "catch_gold", (96, 64), (52, 32), nslots=6, ticks=2, loop=True, cp=False, dedicated="zoffy")

    # Zoffy 8 distinct projectile / beam explosions (NO cloned marshmallow cloud!)
    add("zoffy_fx_m87_hit", f"{zo_dir}/m87_hit.png", "impact", "heavy_super", "m87", (160, 160), (80, 80), nslots=10, ticks=2, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_zap_hit", f"{zo_dir}/zap_hit.png", "impact", "heavy_zap", "zap", (136, 136), (68, 68), nslots=8, ticks=2, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_specium_hit", f"{zo_dir}/specium_hit.png", "impact", "heavy_specium", "spacium", (136, 136), (68, 68), nslots=8, ticks=2, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_orb_hit", f"{zo_dir}/orb_hit.png", "impact", "medium_slash", "water", (120, 120), (60, 60), nslots=8, ticks=2, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_rise_hit", f"{zo_dir}/rise_hit.png", "impact", "heavy_rise", "m87", (136, 136), (68, 68), nslots=8, ticks=2, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_pulse_hit", f"{zo_dir}/pulse_hit.png", "impact", "light_arcade", "spacium", (96, 96), (48, 48), nslots=6, ticks=2, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_heavy_orb_hit", f"{zo_dir}/heavy_orb_hit.png", "impact", "heavy_crush", "fire", (152, 152), (76, 76), nslots=8, ticks=2, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_recharge_counter_hit", f"{zo_dir}/recharge_counter_hit.png", "impact", "heavy_counter", "catch_gold", (136, 136), (68, 68), nslots=8, ticks=2, loop=False, cp=False, dedicated="zoffy")

    # Zoffy melee & crush & Q charge
    add("zoffy_hit_light", "res://assets/effects/zoffy/zoffy_hit_light/atlas.png", "impact", "light_arcade", "zap", (72, 72), (36, 36), nslots=5, ticks=[1, 2, 2, 1, 1], loop=False, cp=False, omo=True, dedicated="zoffy")
    add("zoffy_hit_medium", "res://assets/effects/zoffy/zoffy_hit_medium/atlas.png", "impact", "medium_slash", "m87", (96, 96), (48, 48), nslots=6, ticks=[1, 2, 2, 2, 1, 1], loop=False, cp=False, omo=True, dedicated="zoffy")
    add("zoffy_hit_heavy", "res://assets/effects/zoffy/zoffy_hit_heavy/atlas.png", "impact", "heavy_super", "m87", (128, 128), (64, 64), nslots=8, ticks=[1, 2, 2, 2, 2, 1, 1, 1], loop=False, cp=False, omo=True, dedicated="zoffy")
    add("zoffy_hit_guard", "res://assets/effects/zoffy/zoffy_hit_guard/atlas.png", "impact", "guard_zoffy", "guard_hex", (80, 80), (40, 40), nslots=5, ticks=[1, 2, 2, 1, 1], loop=False, cp=False, omo=True, dedicated="zoffy")
    add("zoffy_fx_crush_charge", f"{zo_dir}/crush_charge.png", "cb", "crush_charge", "m87", (48, 48), (24, 24), nslots=4, ticks=2, loop=False, cp=True, dedicated="zoffy")
    add("zoffy_fx_crush_wave", f"{zo_dir}/crush_wave.png", "cb", "crush_wave", "m87", (128, 104), (12, 52), nslots=6, ticks=[2] * 6, loop=False, cp=False, dedicated="zoffy")
    add("zoffy_fx_q_charge_start", "res://assets/effects/zoffy/q_charge_192_start/atlas.png", "q", "start", "m87", (208, 208), (104, 198), nslots=9, ticks=1, loop=False, cp=True, ff=True, bf=True, dedicated="zoffy", fighter="zoffy")
    add("zoffy_fx_q_charge", "res://assets/effects/zoffy/q_charge_192/atlas.png", "q", "loop", "m87", (208, 208), (104, 198), nslots=12, ticks=2, loop=True, cp=True, ff=True, bf=True, dedicated="zoffy", fighter="zoffy")
    add("zoffy_fx_q_charge_stop", "res://assets/effects/zoffy/q_charge_192_stop/atlas.png", "q", "stop", "m87", (208, 208), (104, 198), nslots=9, ticks=1, loop=False, cp=True, ff=True, bf=True, dedicated="zoffy", fighter="zoffy")

    # --- 5. #4 ULTRASEVEN STAGED FX (6 staged assets outside phase3 registry) ---
    s_dir = "art/fighters/ultraseven/flow-20261124/staged/fx"
    for sid, kind, gen, nslots, ticks, loop, cp, cell, anc in [
        ("seven_fx_q_charge_start", "q", "start", 9, 1, False, True, (256, 256), (128, 248)),
        ("seven_fx_q_charge", "q", "loop", 12, 2, True, True, (256, 256), (128, 248)),
        ("seven_fx_q_charge_stop", "q", "stop", 9, 1, False, True, (256, 256), (128, 248)),
        ("seven_fx_burst_wave", "cb", "burst_wave", 8, 2, False, True, (192, 192), (96, 104)),
        ("seven_fx_crush_charge", "cb", "crush_charge", 4, 2, False, True, (56, 56), (28, 28)),
        ("seven_fx_crush_wave", "cb", "crush_wave", 6, [2] * 6, False, False, (144, 120), (18, 60)),
    ]:
        specs.append({
            "id": sid, "staged_png": f"{s_dir}/{sid}.png", "kind": kind, "gen": gen, "pal": "emerium",
            "cell": cell, "anchor": list(anc), "nslots": nslots, "indices": list(range(nslots)),
            "ticks": ticks, "loop": loop, "cp": cp, "dedicated": "ultraseven", "fighter": "ultraseven",
            "ff": (kind == "q"), "bf": (kind == "q"), "staged_only": True,
        })

    return specs


def render_prototype(out_path: Path) -> None:
    """Render 13 representative FX families (+ runtime Q silhouette overlay) into one review contact sheet."""
    proto_ids = [
        "impact_heavy",
        "impact_feedback_heavy",
        "beam_start",
        "ultraman_fx_spacium_beam",
        "ultraman_fx_twin_slash",
        "zetton_fx_barrier_wave",
        "zetton_fx_super1_orb",
        "zoffy_fx_m87_beam",
        "zoffy_fx_barrier",
        "zoffy_fx_m87_hit",
        "zoffy_fx_air_pulse_flight",
        "zoffy_fx_q_charge",
        "zoffy_fx_zap_charge_start",
    ]
    by_id = {s["id"]: s for s in build_specs()}
    q_cache: dict[str, np.ndarray] = {}

    row_imgs = []
    for eid in proto_ids:
        spec = by_id[eid]
        frames = _render_effect_frames(spec, q_cache)
        pick = [0, len(frames) // 3, (2 * len(frames)) // 3, len(frames) - 1]
        pick = [min(len(frames) - 1, max(0, p)) for p in pick]
        fw, fh = spec["cell"]
        vis_all = np.concatenate([fr[fr[:, :, 3] > 0][:, :3] for fr in frames if (fr[:, :, 3] > 0).any()], axis=0)
        n_cols = len({tuple(map(int, c)) for c in vis_all})

        q_sil_img = None
        if eid == "zoffy_fx_q_charge":
            ck = f"zoffy:{fw}:{fh}:{spec['anchor'][0]}:{spec['anchor'][1]}"
            excl = q_cache[ck]
            ov_px = max(int(((fr[:, :, 3] > 0) & excl).sum()) for fr in frames)
            sil = np.zeros((fh, fw, 4), dtype=np.uint8)
            # Load Zoffy's actual charge[0] shifted by policy anchor [-25, 0] to visualize 0px clearance
            zmf = json.loads((ROOT / "assets/fighters/zoffy/animations/manifest.json").read_text(encoding="utf-8"))
            zc = zmf["clips"]["charge"]
            zim = np.array(Image.open(ROOT / zc["texture"].removeprefix("res://")).convert("RGBA"))
            r0 = zc["rects"][0]
            ca0 = zc.get("anchors", [zc.get("anchor", zmf.get("anchor"))])[0]
            pol = json.loads(CHARGE_POLICY_JSON.read_text(encoding="utf-8"))["placements"]["zoffy"]["charge"]["anchor"]
            crop = zim[r0[1]:r0[1] + r0[3], r0[0]:r0[0] + r0[2]]
            ox = spec["anchor"][0] - int(ca0[0]) - int(pol[0])
            oy = spec["anchor"][1] - int(ca0[1]) + int(pol[1])
            ys_c, xs_c = np.where(crop[:, :, 3] > 0)
            tx, ty = xs_c + ox, ys_c + oy
            ok = (tx >= 0) & (tx < fw) & (ty >= 0) & (ty < fh)
            sil[ty[ok], tx[ok]] = crop[ys_c[ok], xs_c[ok]]
            q_sil_img = Image.fromarray(sil, "RGBA")
            extra_lbl = f" | ov={ov_px}px"
        else:
            extra_lbl = ""

        if max(fw, fh) > 220:
            tile_w, tile_h = min(fw, 340), fh
            tag = "1x FULL"
        elif max(fw, fh) >= 160:
            tile_w, tile_h = fw, fh
            tag = "1x FULL"
        else:
            scale = 3 if max(fw, fh) <= 72 else 2
            tile_w, tile_h = fw * scale, fh * scale
            tag = f"{scale}x NEAREST"
        row_h = max(68, tile_h + 28)
        row_w = 248 + 4 * (tile_w + 8) + 8
        row = Image.new("RGBA", (row_w, row_h), (24, 24, 30, 255))
        draw = ImageDraw.Draw(row)
        draw.text((8, 8), f"{eid}\n{fw}x{fh} | {n_cols}c | {tag}{extra_lbl}", fill=(235, 240, 255, 255))

        for j, fi in enumerate(pick):
            pil_f = Image.fromarray(frames[fi], "RGBA")
            if max(fw, fh) > 220:
                zf = pil_f.crop((0, 0, min(fw, 340), fh))
            elif max(fw, fh) >= 160:
                zf = pil_f
            else:
                zf = pil_f.resize((tile_w, tile_h), Image.Resampling.NEAREST)
            bx = 248 + j * (tile_w + 8)
            by = 22
            bg = Image.new("RGBA", zf.size, (18, 20, 28, 255))
            bg.alpha_composite(zf)
            if q_sil_img is not None:
                bg.alpha_composite(q_sil_img)
            row.paste(bg, (bx, by))
            draw.text((bx, 4), f"slot {fi}", fill=(180, 210, 255, 255))
        row_imgs.append(row)

    max_w = max(r.width for r in row_imgs)
    tot_h = sum(r.height + 6 for r in row_imgs) + 8
    sheet = Image.new("RGBA", (max_w, tot_h), (14, 14, 18, 255))
    y = 4
    for r in row_imgs:
        sheet.paste(r, (0, y))
        y += r.height + 6
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    print(f"PROTOTYPE_SHEET_SAVED {out_path} ({sheet.width}x{sheet.height})")


def run_all() -> None:
    p3 = json.loads(PHASE3_JSON.read_text(encoding="utf-8"))
    imp = json.loads(IMPACT_JSON.read_text(encoding="utf-8"))
    seven_meta = json.loads(SEVEN_META_JSON.read_text(encoding="utf-8"))

    # Capture original KEEP signatures so we prove we never modified them
    keep_before = {}
    for k in KEEP_LOCKED_IDS:
        if k in p3:
            e = p3[k]
            if "variants" in e:
                keep_before[k] = {lvl: _sha256(ROOT / v["texture"].removeprefix("res://")) for lvl, v in e["variants"].items()}
            elif "texture" in e:
                tex_p = ROOT / e["texture"].removeprefix("res://")
                if tex_p.is_file():
                    keep_before[k] = _sha256(tex_p)

    specs = build_specs()
    q_cache: dict[str, np.ndarray] = {}
    seen_dedicated_sha: dict[str, str] = {}
    updated_count = 0

    for spec in specs:
        eid = spec["id"]
        assert eid not in KEEP_LOCKED_IDS, f"Attempted overwrite of locked KEEP effect {eid}"
        frames = _render_effect_frames(spec, q_cache)
        fw, fh = spec["cell"]

        if spec.get("staged_only"):
            out_file = ROOT / spec["staged_png"]
            sha, fboxes = _save_sheet(out_file, frames)
            entry = seven_meta.get(eid, {})
            entry.update({
                "id": eid,
                "staged_png": spec["staged_png"],
                "atlas_sha256": sha,
                "cell": [fw, fh],
                "anchor": spec["anchor"],
                "rects": [[i * fw, 0, fw, fh] for i in spec["indices"]],
                "frame_boxes": fboxes,
                "ticks": spec["ticks"],
                "loop": spec["loop"],
                "visual_scale": 1,
                "display_scale": [1, 1],
                "alpha_binary": True,
                "color_parameter": spec["cp"],
                "full_frame": bool(spec.get("ff", False)),
                "behind_fighter": bool(spec.get("bf", False)),
                "emission_anchor": False,
                "ordinary_melee_only": False,
                "art_source": "Retro 2x2 RGB PixelFX Baker",
                "dedicated_to": "ultraseven",
            })
            if spec["kind"] == "q":
                entry["q_overlap_px"] = 0
            seven_meta[eid] = entry
            updated_count += 1
            continue

        tex_rel = spec["texture"].removeprefix("res://")
        out_file = ROOT / tex_rel
        existing_top = None
        if spec.get("row1_384x256") and out_file.is_file():
            old_arr = np.array(Image.open(out_file).convert("RGBA"))
            if old_arr.shape == (256, 384, 4):
                existing_top = old_arr[:128, :, :]

        sha, _ = _save_sheet(out_file, frames, existing_top_row_384x256=existing_top)

        # Validate dedicated uniqueness by SHA
        ded = spec.get("dedicated")
        if ded:
            if sha in seen_dedicated_sha and seen_dedicated_sha[sha] != ded:
                raise RuntimeError(f"SHA collision across dedicated fighters: {eid} ({ded}) == {seen_dedicated_sha[sha]}")
            seen_dedicated_sha[sha] = ded

        if spec["kind"] == "q":
            ck = f"{spec['fighter']}:{fw}:{fh}:{spec['anchor'][0]}:{spec['anchor'][1]}"
            excl = q_cache[ck]
            for fi, fr in enumerate(frames):
                ov = int(((fr[:, :, 3] > 0) & excl).sum())
                assert ov == 0, f"Q overlap > 0 on {eid}[{fi}]: {ov}px"

        if spec.get("ea"):
            # Pose-clock beam & projectile anchor pixel guarantee within 2px on active frames
            ax, ay = spec["anchor"]
            if spec["kind"] == "beam":
                for si, fr in enumerate(frames):
                    sub = fr[max(0, ay - 2):min(fh, ay + 3), max(0, ax - 2):min(fw, ax + 3), 3]
                    assert (sub == 255).any(), f"Beam {eid} slot {si} missing solid pixel within 2px of anchor {spec['anchor']}"

        y_off = 128 if spec.get("row1_384x256") else 0
        rects = [[i * fw, y_off, fw, fh] for i in spec["indices"]]
        fboxes = _anchored_boxes([frames[i] for i in spec["indices"]], tuple(spec["anchor"]))

        base_entry = dict(p3.get(eid, {}))
        base_entry["texture"] = spec["texture"]
        base_entry["rects"] = rects
        base_entry["ticks"] = spec["ticks"]
        base_entry["anchor"] = spec["anchor"]
        base_entry["loop"] = spec["loop"]
        base_entry["display_scale"] = [1, 1]
        base_entry["visual_scale"] = 1
        base_entry["alpha_binary"] = True
        base_entry["atlas_sha256"] = sha
        base_entry["color_parameter"] = spec["cp"]
        if eid.startswith(("ultraman_", "zetton_", "zoffy_")):
            base_entry["id"] = eid
        if spec.get("omo") is not None:
            base_entry["ordinary_melee_only"] = spec["omo"]
        if spec.get("ff") is not None:
            base_entry["full_frame"] = spec["ff"]
        if spec.get("ea") is not None:
            base_entry["emission_anchor"] = spec["ea"]
        if spec.get("bf") is not None:
            base_entry["behind_fighter"] = spec["bf"]
        if ded:
            base_entry["dedicated_to"] = ded
        if eid.startswith(("ultraman_", "zetton_", "zoffy_")) or "frame_boxes" in base_entry:
            base_entry["frame_boxes"] = fboxes
        base_entry["art_source"] = "Retro 2x2 RGB PixelFX Baker"
        if spec.get("authored_orientation", True):
            base_entry["orientation"] = "authored"
        else:
            base_entry.pop("orientation", None)
        p3[eid] = base_entry

        if spec.get("sync_impact") and eid in imp:
            imp_e = dict(imp[eid])
            imp_e["texture"] = spec["texture"]
            imp_e["rects"] = rects
            imp_e["ticks"] = spec["ticks"]
            imp_e["anchor"] = spec["anchor"]
            imp_e["loop"] = spec["loop"]
            imp_e["display_scale"] = [1, 1]
            imp_e["alpha_binary"] = True
            imp_e["atlas_sha256"] = sha
            imp_e["color_parameter"] = spec["cp"]
            if spec.get("omo") is not None:
                imp_e["ordinary_melee_only"] = spec["omo"]
            if "frame_boxes" in imp_e:
                imp_e["frame_boxes"] = fboxes
            imp[eid] = imp_e

        updated_count += 1

    # Post-bake hard assertions
    assert imp["impact_guard"].get("color_parameter") is True
    assert p3["impact_guard"].get("color_parameter") is True
    for tid in ("impact_feedback_light", "impact_feedback_heavy", "impact_feedback_crush"):
        assert imp[tid]["color_parameter"] is False
    for k, v in p3.items():
        if isinstance(v, dict) and (k.endswith("_fx_crush_wave") or "_hit_" in k and k.startswith(("ultraman_", "zetton_", "zoffy_"))):
            assert v.get("color_parameter") is False, f"{k} must have color_parameter=False"
            if "_hit_" in k:
                assert v.get("ordinary_melee_only") is True, f"{k} must have ordinary_melee_only=True"
    for zkey, expected_n in (("zoffy_fx_zap_charge_start", 8), ("zoffy_fx_frost_charge_start", 8), ("zoffy_fx_m87_charge_start", 12)):
        ze = p3[zkey]
        assert len(ze["rects"]) == expected_n and ze["ticks"] == 2 and ze["loop"] is True
        assert len({tuple(r) for r in ze["rects"]}) > 1
    for req_id in ("special_rings", "special_barrier", "special_spiral", "special_arrow", "pulse", "slash", "slash_charge", "zetton_shield_push", "crush_charge_pulse"):
        assert req_id in p3
    for k, prev in keep_before.items():
        e = p3[k]
        if isinstance(prev, dict):
            now = {lvl: _sha256(ROOT / v["texture"].removeprefix("res://")) for lvl, v in e["variants"].items()}
        else:
            now = _sha256(ROOT / e["texture"].removeprefix("res://"))
        assert now == prev, f"KEEP effect {k} changed unexpectedly!"

    PHASE3_JSON.write_text(json.dumps(p3, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    IMPACT_JSON.write_text(json.dumps(imp, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    SEVEN_META_JSON.write_text(json.dumps(seven_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"RGB_PIXELFX_BAKE_PASS updated={updated_count} hard_locks_verified=True")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--prototype", type=Path, help="Output path for 12-family prototype review sheet")
    ap.add_argument("--all", action="store_true", help="Bake all shared, #1/#2/#3, and #4 staged FX and update registries")
    args = ap.parse_args()
    if args.prototype:
        render_prototype(args.prototype)
    elif args.all:
        run_all()
    else:
        ap.error("Specify --prototype PATH or --all")


if __name__ == "__main__":
    main()
