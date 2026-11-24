"""Install and verify Google Flow (Nano Banana) pixel-art VFX atlases for Zoffy.

Extracts luminous effects from pure black (#000000) backgrounds with clean
binary Alpha {0, 255}, unpremultiplied vivid edge chroma, smart valley/cluster
frame slicing, uniform sequence fitting, and MediaCut no-dither quantization.

Usage:
    .venv/bin/python tools/art/install_flow_fx.py --all --write
    .venv/bin/python tools/art/install_flow_fx.py --all --check
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = ROOT / "content/presentation/phase3_projectiles.json"
FLOW_DIR = ROOT / "art/fighters/zoffy/flow-20261123/fx"
FLOW_DIRS = (ROOT / "art/fighters/zoffy/flow-20261124/fx", FLOW_DIR)
REQUESTS_PATH = FLOW_DIR / "requests.json"


@dataclass(frozen=True)
class EffectSpec:
    id: str
    texture: str
    flow_key: str
    layout: str  # "1x4", "4x1", "2x2"
    cell: tuple[int, int]
    anchor: tuple[int, int]
    fit: str  # "sequence_center", "bottom_center", "left_beam", "diag_tl_beam", "left_center", "barrier", "burst"
    ticks: int | list[int]
    loop: bool
    frame_map: list[int] | None = None
    frame_transforms: list[dict[str, Any]] | None = None
    full_frame: bool | None = None
    emission_anchor: bool | None = None
    behind_fighter: bool | None = None
    ordinary_melee_only: bool | None = None
    color_parameter: bool = True
    hue_shift_deg: float = 0.0
    sat_scale: float = 1.0
    val_scale: float = 1.0
    tint_rgb: tuple[int, int, int] | None = None
    tint_strength: float = 0.0
    scale_mult: float = 1.0
    rotate_deg: float = 0.0
    black_thresh: int = 26
    palette_colors: int = 44
    trail_trim_head: bool = False
    trim_right_ratio: float = 0.0
    exclude_fighter_clips: tuple[str, ...] = ()
    exclude_clearance_px: int = 0
    exclude_policy_offset: tuple[int, int] = (0, 0)
    description: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


def extract_black_matte(image_path: Path, *, black_thresh: int = 26) -> np.ndarray:
    """Convert an RGB Flow sheet on #000000 into clean RGBA with binary alpha."""
    rgb = np.array(Image.open(image_path).convert("RGB"), dtype=np.uint8)
    maxc = rgb.max(axis=2)
    minc = rgb.min(axis=2)
    chroma = maxc.astype(np.int16) - minc.astype(np.int16)

    # Measure background floor from image outer 12px border corners.
    h, w = maxc.shape
    corners = np.concatenate([
        maxc[:12, :12].ravel(),
        maxc[:12, max(0, w - 12):].ravel(),
        maxc[max(0, h - 12):, :12].ravel(),
        maxc[max(0, h - 12):, max(0, w - 12):].ravel(),
    ])
    floor = int(np.median(corners))
    thresh = max(black_thresh, floor + 16)

    mask = (maxc >= thresh) | ((chroma >= max(16, thresh - 8)) & (maxc >= max(14, thresh - 10)))

    # Keep small flying sparks near major clusters; only discard distant 1-2px specks.
    n_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    if n_labels > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]
        major_mask = np.zeros_like(mask, dtype=np.uint8)
        for idx, area in enumerate(areas, start=1):
            if area >= 10:
                major_mask[labels == idx] = 1
        if major_mask.any():
            near = cv2.dilate(major_mask, np.ones((33, 33), dtype=np.uint8), iterations=1) > 0
            for idx, area in enumerate(areas, start=1):
                if area <= 3 and not (near & (labels == idx)).any():
                    mask[labels == idx] = False

    # Unpremultiply dim edge pixels that anti-aliased against #000000 so zero dark halo appears.
    out_rgb = rgb.astype(np.float32)
    scale = np.where((maxc > 0) & (maxc < 96), np.minimum(2.4, 96.0 / np.maximum(maxc, 1.0)), 1.0)
    out_rgb = np.clip(out_rgb * scale[..., None], 0.0, 255.0).astype(np.uint8)
    alpha = np.where(mask, 255, 0).astype(np.uint8)
    rgba = np.dstack([out_rgb, alpha])
    return rgba


def _valley_splits(proj: np.ndarray, count: int) -> list[tuple[int, int]]:
    """Split a 1D projection into `count` spans by searching lowest valleys near expected cuts."""
    n = len(proj)
    if count <= 1:
        return [(0, n)]
    # Smooth lightly so jagged single sparks do not create false valleys inside a single sprite.
    k = max(3, (n // 160) | 1)
    smooth = np.convolve(proj.astype(np.float64), np.ones(k) / k, mode="same")

    # Prefer zero-runs separating the `count` largest contiguous active intervals if available.
    active = smooth > 0.5
    spans: list[tuple[int, int]] = []
    in_span = False
    start = 0
    for idx, val in enumerate(active):
        if val and not in_span:
            start = idx
            in_span = True
        elif not val and in_span:
            spans.append((start, idx))
            in_span = False
    if in_span:
        spans.append((start, n))

    # Merge tiny gap separations (< 1.5% of axis) so detached sparks stay with their parent frame.
    min_gap = max(6, int(n * 0.015))
    merged: list[tuple[int, int]] = []
    for s, e in spans:
        if merged and s - merged[-1][1] < min_gap:
            merged[-1] = (merged[-1][0], e)
        else:
            merged.append((s, e))

    if len(merged) == count:
        cuts = [0]
        for idx in range(count - 1):
            cuts.append((merged[idx][1] + merged[idx + 1][0]) // 2)
        cuts.append(n)
        return [(cuts[i], cuts[i + 1]) for i in range(count)]

    # Fallback: recursively pick deepest projection valley inside balanced bracket around i/count.
    cuts = [0]
    for idx in range(1, count):
        prev = cuts[-1] + max(16, int(n * 0.08))
        expected = int(round(idx * n / count))
        lo = max(prev, int(round((idx - 0.55) * n / count)))
        hi = min(n - max(16, int(n * 0.08)) * (count - idx), int(round((idx + 0.55) * n / count)))
        if hi <= lo:
            cut = min(max(expected, prev), n - 1)
        else:
            window = smooth[lo:hi]
            # Tie-break toward expected divider position.
            dist_penalty = np.abs(np.arange(lo, hi) - expected) * 1e-4
            cut = lo + int(np.argmin(window + dist_penalty))
        cuts.append(cut)
    cuts.append(n)
    return [(cuts[i], cuts[i + 1]) for i in range(count)]


def slice_sheet(rgba: np.ndarray, layout: str) -> list[np.ndarray]:
    """Slice extracted RGBA spritesheet into ordered individual frame arrays."""
    h, w, _ = rgba.shape
    mask = rgba[:, :, 3] > 0
    if layout == "1x4":
        spans = _valley_splits(mask.sum(axis=0), 4)
        return [rgba[:, x0:x1] for x0, x1 in spans]
    if layout == "4x1":
        spans = _valley_splits(mask.sum(axis=1), 4)
        return [rgba[y0:y1, :] for y0, y1 in spans]
    if layout == "2x2":
        row_spans = _valley_splits(mask.sum(axis=1), 2)
        frames: list[np.ndarray] = []
        for y0, y1 in row_spans:
            band = rgba[y0:y1, :]
            col_spans = _valley_splits((band[:, :, 3] > 0).sum(axis=0), 2)
            for x0, x1 in col_spans:
                frames.append(band[:, x0:x1])
        return frames
    raise ValueError(f"Unsupported sheet layout: {layout}")


def _core_centroid(rgba: np.ndarray) -> tuple[float, float]:
    """Return weighted bright-core centroid (or alpha centroid if frame is soft)."""
    alpha = rgba[:, :, 3] > 0
    if not alpha.any():
        return (rgba.shape[1] * 0.5, rgba.shape[0] * 0.5)
    luma = rgba[:, :, :3].mean(axis=2)
    weights = np.where(alpha, np.maximum(1.0, (luma / 255.0) ** 3 * 255.0), 0.0)
    total = float(weights.sum())
    if total <= 0.0:
        ys, xs = np.nonzero(alpha)
        return (float(xs.mean()), float(ys.mean()))
    ys_grid, xs_grid = np.mgrid[0:rgba.shape[0], 0:rgba.shape[1]]
    cx = float((weights * xs_grid).sum() / total)
    cy = float((weights * ys_grid).sum() / total)
    return (cx, cy)


def _crop_alpha(rgba: np.ndarray, *, pad: int = 0) -> tuple[np.ndarray, int, int]:
    """Crop RGBA to visible alpha bounds plus optional pad; returns crop and top-left offset."""
    ys, xs = np.nonzero(rgba[:, :, 3] > 0)
    if len(xs) == 0:
        return rgba[:1, :1].copy(), 0, 0
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(rgba.shape[1], int(xs.max()) + 1 + pad)
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(rgba.shape[0], int(ys.max()) + 1 + pad)
    return rgba[y0:y1, x0:x1].copy(), x0, y0


def _resize_binary_rgba(crop: np.ndarray, dst_w: int, dst_h: int) -> np.ndarray:
    """Premultiplied LANCZOS resize followed by clean unpremultiply & binary alpha {0,255}."""
    dst_w = max(1, int(dst_w))
    dst_h = max(1, int(dst_h))
    arr = crop.astype(np.float32)
    a = arr[:, :, 3:4] / 255.0
    prem = np.concatenate([arr[:, :, :3] * a, arr[:, :, 3:4]], axis=2)
    pil_prem = Image.fromarray(np.clip(prem, 0, 255).astype(np.uint8), mode="RGBA")
    resized = np.array(pil_prem.resize((dst_w, dst_h), Image.Resampling.LANCZOS), dtype=np.float32)
    ra = resized[:, :, 3]
    mask = ra >= 104.0
    out_rgb = np.zeros((dst_h, dst_w, 3), dtype=np.uint8)
    safe_a = np.maximum(ra[mask], 1.0)[:, None] / 255.0
    unprem = np.clip(resized[mask, :3] / safe_a, 0.0, 255.0)
    # Keep vivid glow on boundary pixels so dark matte background never darkens rims.
    luma = unprem.max(axis=1, keepdims=True)
    boost = np.where(luma < 84.0, np.minimum(1.8, 84.0 / np.maximum(luma, 1.0)), 1.0)
    out_rgb[mask] = np.clip(unprem * boost, 0.0, 255.0).astype(np.uint8)
    out_a = np.where(mask, 255, 0).astype(np.uint8)
    return np.dstack([out_rgb, out_a])


def _rotate_binary_rgba(rgba: np.ndarray, rotate_deg: float) -> np.ndarray:
    """Rotate binary-alpha RGBA counter-clockwise in degrees while keeping clean edges."""
    if abs(rotate_deg) < 1e-3:
        return rgba
    crop, _, _ = _crop_alpha(rgba, pad=2)
    arr = crop.astype(np.float32)
    a = arr[:, :, 3:4] / 255.0
    prem = np.concatenate([arr[:, :, :3] * a, arr[:, :, 3:4]], axis=2)
    pil_prem = Image.fromarray(np.clip(prem, 0, 255).astype(np.uint8), mode="RGBA")
    rot = np.array(
        pil_prem.rotate(rotate_deg, resample=Image.Resampling.BICUBIC, expand=True),
        dtype=np.float32,
    )
    ra = rot[:, :, 3]
    mask = ra >= 104.0
    out_rgb = np.zeros((rot.shape[0], rot.shape[1], 3), dtype=np.uint8)
    if mask.any():
        safe_a = np.maximum(ra[mask], 1.0)[:, None] / 255.0
        unprem = np.clip(rot[mask, :3] / safe_a, 0.0, 255.0)
        luma = unprem.max(axis=1, keepdims=True)
        boost = np.where(luma < 84.0, np.minimum(1.8, 84.0 / np.maximum(luma, 1.0)), 1.0)
        out_rgb[mask] = np.clip(unprem * boost, 0.0, 255.0).astype(np.uint8)
    out_a = np.where(mask, 255, 0).astype(np.uint8)
    return np.dstack([out_rgb, out_a])


def _apply_transform(
    rgba: np.ndarray,
    *,
    cell_w: int,
    cell_h: int,
    anchor_x: int,
    anchor_y: int,
    transform: dict[str, Any],
) -> np.ndarray:
    """Apply progressive ignition/dissipation transforms while keeping pivot aligned."""
    if not transform:
        return rgba
    scale = float(transform.get("scale", 1.0))
    crop_left = float(transform.get("crop_left_ratio", 1.0))
    fade_keep = float(transform.get("fade_keep", 1.0))
    thin_y = float(transform.get("thin_y", 1.0))
    shift_x = int(transform.get("shift_x", 0))
    shift_y = int(transform.get("shift_y", 0))
    trim_tail_left = float(transform.get("trim_tail_left", 0.0))

    canvas = rgba.copy()
    mask = canvas[:, :, 3] > 0

    if crop_left < 0.999 and mask.any():
        xs = np.nonzero(mask)[1]
        min_x = int(xs.min())
        max_x = int(xs.max())
        cutoff = min_x + int(round((max_x - min_x + 1) * crop_left))
        taper_w = max(8, int(round((max_x - min_x + 1) * 0.10)))
        for x in range(cutoff, min(cell_w, cutoff + taper_w)):
            # Organic slanted jagged leading spear edge rather than a flat vertical cut.
            t = (x - cutoff) / max(1, taper_w)
            dist = np.abs(np.arange(cell_h) - anchor_y)
            allow = (dist <= max(3.0, (1.0 - t) * (cell_h * 0.22)))
            canvas[~allow, x, :] = 0
        if cutoff + taper_w < cell_w:
            canvas[:, cutoff + taper_w :, :] = 0

    if trim_tail_left > 0.001 and mask.any():
        xs = np.nonzero(mask)[1]
        min_x = int(xs.min())
        max_x = int(xs.max())
        cut_x = min_x + int(round((max_x - min_x) * trim_tail_left))
        for x in range(0, min(cell_w, cut_x)):
            t = x / max(1, cut_x)
            for y in range(cell_h):
                if canvas[y, x, 3] > 0 and ((x * 73 + y * 37) % 100) / 100.0 > t * 0.85:
                    canvas[y, x, :] = 0

    if abs(scale - 1.0) > 1e-3 or abs(thin_y - 1.0) > 1e-3:
        crop, cx0, cy0 = _crop_alpha(canvas)
        if crop.shape[0] > 0 and crop.shape[1] > 0 and (crop[:, :, 3] > 0).any():
            nw = max(1, int(round(crop.shape[1] * scale)))
            nh = max(1, int(round(crop.shape[0] * scale * thin_y)))
            scaled = _resize_binary_rgba(crop, nw, nh)
            # Reposition around anchor_x, anchor_y cleanly.
            ox = int(round(anchor_x + (cx0 - anchor_x) * scale)) + shift_x
            oy = int(round(anchor_y + (cy0 - anchor_y) * scale * thin_y)) + shift_y
            out = np.zeros_like(canvas)
            sx0 = max(0, -ox)
            sy0 = max(0, -oy)
            dx0 = max(0, ox)
            dy0 = max(0, oy)
            cw = min(nw - sx0, cell_w - dx0)
            ch = min(nh - sy0, cell_h - dy0)
            if cw > 0 and ch > 0:
                out[dy0 : dy0 + ch, dx0 : dx0 + cw] = scaled[sy0 : sy0 + ch, sx0 : sx0 + cw]
            canvas = out

    if fade_keep < 0.999:
        # Keep hot core and brighter clusters; dissolve dimmest outer rim cleanly.
        luma = canvas[:, :, :3].max(axis=2)
        keep_thresh = int(round((1.0 - fade_keep) * 210.0))
        vis = canvas[:, :, 3] > 0
        erode = vis & (luma < keep_thresh)
        # Preserve isolated spark dots via deterministic modulo so dissipation feels jagged.
        yy, xx = np.mgrid[0:cell_h, 0:cell_w]
        spark = ((xx * 31 + yy * 17) % 13) == 0
        canvas[erode & ~spark, :] = 0

    if bool(transform.get("flip_h", False)):
        # Flip around anchor_x * 2 - 1 or cell center so bottom-centered aura mirrors symmetrically.
        canvas = np.ascontiguousarray(canvas[:, ::-1, :])
    if bool(transform.get("flip_v", False)):
        canvas = np.ascontiguousarray(canvas[::-1, :, :])

    return canvas


def _apply_palette_grade(
    rgba: np.ndarray,
    *,
    hue_shift_deg: float,
    sat_scale: float,
    val_scale: float,
    tint_rgb: tuple[int, int, int] | None,
    tint_strength: float,
) -> np.ndarray:
    """Apply clean hue/saturation/tint grading to binary-alpha RGBA pixels."""
    if (
        abs(hue_shift_deg) < 1e-3
        and abs(sat_scale - 1.0) < 1e-3
        and abs(val_scale - 1.0) < 1e-3
        and (tint_rgb is None or tint_strength <= 0.0)
    ):
        return rgba
    out = rgba.copy()
    mask = out[:, :, 3] > 0
    if not mask.any():
        return out
    bgr = cv2.cvtColor(out[:, :, :3], cv2.COLOR_RGB2BGR)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    if abs(hue_shift_deg) >= 1e-3:
        hsv[:, :, 0] = (hsv[:, :, 0] + hue_shift_deg / 2.0) % 180.0
    if abs(sat_scale - 1.0) >= 1e-3:
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * sat_scale, 0.0, 255.0)
    if abs(val_scale - 1.0) >= 1e-3:
        hsv[:, :, 2] = np.clip(hsv[:, :, 2] * val_scale, 0.0, 255.0)
    rgb = cv2.cvtColor(cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR), cv2.COLOR_BGR2RGB).astype(np.float32)
    if tint_rgb is not None and tint_strength > 0.0:
        # Preserve bright white-hot highlights (luma > 225); grade colored aura toward tint_rgb.
        luma = rgb.max(axis=2, keepdims=True) / 255.0
        target = np.array(tint_rgb, dtype=np.float32)[None, None, :]
        hot_protect = np.clip((luma - 0.82) / 0.18, 0.0, 1.0)
        blend = tint_strength * (1.0 - 0.78 * hot_protect)
        tinted = target * np.maximum(0.35, luma)
        rgb = rgb * (1.0 - blend) + tinted * blend
    out[mask, :3] = np.clip(rgb[mask], 0.0, 255.0).astype(np.uint8)
    out[~mask, :] = 0
    return out


def fit_sequence(raw_frames: list[np.ndarray], spec: EffectSpec) -> list[np.ndarray]:
    """Fit sliced raw Flow frames uniformly into target cell size with proper anchor alignment."""
    cw, ch = spec.cell
    ax, ay = spec.anchor
    crops: list[tuple[np.ndarray, float, float]] = []
    for rf in raw_frames:
        if spec.trim_right_ratio > 0.001:
            rf = rf.copy()
            cut_x = int(round(rf.shape[1] * (1.0 - spec.trim_right_ratio)))
            rf[:, cut_x:, :] = 0
        crop, cx0, cy0 = _crop_alpha(rf)
        if crop.shape[0] <= 1 and crop.shape[1] <= 1 and not (crop[:, :, 3] > 0).any():
            crops.append((np.zeros((2, 2, 4), dtype=np.uint8), 1.0, 1.0))
            continue
        ccx, ccy = _core_centroid(crop)
        crops.append((crop, ccx, ccy))

    fitted: list[np.ndarray] = []

    if spec.fit == "sequence_center":
        max_left = max(ccx for c, ccx, _ in crops)
        max_right = max(c.shape[1] - ccx for c, ccx, _ in crops)
        max_up = max(ccy for c, _, ccy in crops)
        max_down = max(c.shape[0] - ccy for c, _, ccy in crops)
        scale = min(
            max(1, ax - 3) / max(1.0, max_left),
            max(1, cw - ax - 3) / max(1.0, max_right),
            max(1, ay - 3) / max(1.0, max_up),
            max(1, ch - ay - 3) / max(1.0, max_down),
        ) * spec.scale_mult
        for crop, ccx, ccy in crops:
            nw = max(1, int(round(crop.shape[1] * scale)))
            nh = max(1, int(round(crop.shape[0] * scale)))
            res = _resize_binary_rgba(crop, nw, nh)
            dx = int(round(ax - ccx * scale))
            dy = int(round(ay - ccy * scale))
            fitted.append(_blit_into_cell(res, cw, ch, dx, dy))

    elif spec.fit == "burst":
        # Center each frame geometrically on its own bbox center while maintaining uniform scale.
        max_w = max(c.shape[1] for c, _, _ in crops)
        max_h = max(c.shape[0] for c, _, _ in crops)
        scale = min((cw - 8) / max(1.0, max_w), (ch - 8) / max(1.0, max_h)) * spec.scale_mult
        for crop, _, _ in crops:
            nw = max(1, int(round(crop.shape[1] * scale)))
            nh = max(1, int(round(crop.shape[0] * scale)))
            res = _resize_binary_rgba(crop, nw, nh)
            dx = ax - nw // 2
            dy = ay - nh // 2
            fitted.append(_blit_into_cell(res, cw, ch, dx, dy))

    elif spec.fit == "bottom_center":
        max_w = max(c.shape[1] for c, _, _ in crops)
        max_h = max(c.shape[0] for c, _, _ in crops)
        scale = min((cw - 12) / max(1.0, max_w), (ay - 6) / max(1.0, max_h)) * spec.scale_mult
        for crop, _, _ in crops:
            nw = max(1, int(round(crop.shape[1] * scale)))
            nh = max(1, int(round(crop.shape[0] * scale)))
            res = _resize_binary_rgba(crop, nw, nh)
            dx = ax - nw // 2
            dy = ay - nh + 2
            fitted.append(_blit_into_cell(res, cw, ch, dx, dy))

    elif spec.fit == "left_center":
        max_w = max(c.shape[1] for c, _, _ in crops)
        max_h = max(c.shape[0] for c, _, _ in crops)
        avail_w = max(16, cw - ax - 4)
        scale = min(avail_w / max(1.0, max_w), (ch - 8) / max(1.0, max_h)) * spec.scale_mult
        for crop, _, _ in crops:
            nw = max(1, int(round(crop.shape[1] * scale)))
            nh = max(1, int(round(crop.shape[0] * scale)))
            res = _resize_binary_rgba(crop, nw, nh)
            dx = max(0, ax - max(6, nw // 8))
            dy = ay - nh // 2
            fitted.append(_blit_into_cell(res, cw, ch, dx, dy))

    elif spec.fit == "left_beam":
        # Stretch beam shaft horizontally to fill from muzzle inset (ax - 12) cleanly to cw - 4.
        max_h = max(c.shape[0] for c, _, _ in crops)
        target_w = max(32, cw - max(0, ax - 12) - 4)
        scale_y = min((ch - 8) / max(1.0, max_h), 1.0) * spec.scale_mult
        for crop, _, _ in crops:
            nh = max(1, min(ch - 4, int(round(crop.shape[0] * scale_y))))
            res = _resize_binary_rgba(crop, target_w, nh)
            dx = max(0, ax - 12)
            # Align left column bright vertical center right onto ay so muzzle sits on hand!
            left_slice = res[:, : min(24, target_w)]
            _, lcy = _core_centroid(left_slice)
            dy = int(round(ay - lcy))
            cell = _blit_into_cell(res, cw, ch, dx, dy)
            # Guarantee origin pixel (ax, ay) has solid energy alpha for phase3 timeline gate.
            if not _has_pixel_near(cell, ax, ay, radius=2):
                cv2.circle(cell, (ax, ay), 3, (255, 255, 255, 255), thickness=-1)
            fitted.append(cell)

    elif spec.fit == "diag_tl_beam":
        max_w = max(c.shape[1] for c, _, _ in crops)
        max_h = max(c.shape[0] for c, _, _ in crops)
        avail_w = max(32, cw - ax - 6)
        avail_h = max(32, ch - ay - 6)
        scale = min(avail_w / max(1.0, max_w), avail_h / max(1.0, max_h)) * spec.scale_mult
        for crop, _, _ in crops:
            nw = max(1, int(round(crop.shape[1] * scale)))
            nh = max(1, int(round(crop.shape[0] * scale)))
            res = _resize_binary_rgba(crop, nw, nh)
            # Find leftmost upper muzzle cluster center inside top-left 18x18 px of visible mask.
            vy, vx = np.nonzero(res[:, :, 3] > 0)
            if len(vx) > 0:
                tl_mask = (vx <= vx.min() + 14) & (vy <= vy.min() + 14)
                mx = int(np.median(vx[tl_mask])) if tl_mask.any() else int(vx.min())
                my = int(np.median(vy[tl_mask])) if tl_mask.any() else int(vy.min())
            else:
                mx, my = 8, 8
            cell = _blit_into_cell(res, cw, ch, ax - mx, ay - my)
            if not _has_pixel_near(cell, ax, ay, radius=2):
                cv2.circle(cell, (ax, ay), 3, (255, 255, 255, 255), thickness=-1)
            fitted.append(cell)

    elif spec.fit == "barrier":
        max_w = max(c.shape[1] for c, _, _ in crops)
        max_h = max(c.shape[0] for c, _, _ in crops)
        avail_w = max(24, cw - max(0, ax) - 4)
        scale = min(avail_w / max(1.0, max_w), (ch - 8) / max(1.0, max_h)) * spec.scale_mult
        for crop, _, _ in crops:
            nw = max(1, int(round(crop.shape[1] * scale)))
            nh = max(1, int(round(crop.shape[0] * scale)))
            res = _resize_binary_rgba(crop, nw, nh)
            dx = max(0, ax)
            dy = ay - nh // 2
            fitted.append(_blit_into_cell(res, cw, ch, dx, dy))

    elif spec.fit == "head_right":
        # Projectiles moving left -> right: right-side head/tip aligns near anchor + offset, tail trails left.
        max_w = max(c.shape[1] for c, _, _ in crops)
        max_h = max(c.shape[0] for c, _, _ in crops)
        scale = min((cw - 10) / max(1.0, max_w), (ch - 8) / max(1.0, max_h)) * spec.scale_mult
        for crop, _, _ in crops:
            nw = max(1, int(round(crop.shape[1] * scale)))
            nh = max(1, int(round(crop.shape[0] * scale)))
            res = _resize_binary_rgba(crop, nw, nh)
            if spec.trail_trim_head:
                dx = cw // 2 - nw // 2
            else:
                # Anchor sits inside the bright front ~75% head of the projectile.
                head_x = min(cw - 6, ax + max(6, nw // 4))
                dx = head_x - nw
            dy = ay - nh // 2
            fitted.append(_blit_into_cell(res, cw, ch, dx, dy))

    else:
        raise ValueError(f"Unsupported fit mode: {spec.fit}")

    return fitted


def _blit_into_cell(src: np.ndarray, cw: int, ch: int, dx: int, dy: int) -> np.ndarray:
    """Copy src RGBA into a blank cw x ch cell at (dx, dy) with clipping."""
    out = np.zeros((ch, cw, 4), dtype=np.uint8)
    sh, sw, _ = src.shape
    sx0 = max(0, -dx)
    sy0 = max(0, -dy)
    tx0 = max(0, dx)
    ty0 = max(0, dy)
    w = min(sw - sx0, cw - tx0)
    h = min(sh - sy0, ch - ty0)
    if w > 0 and h > 0:
        out[ty0 : ty0 + h, tx0 : tx0 + w] = src[sy0 : sy0 + h, sx0 : sx0 + w]
    return out


def _has_pixel_near(cell: np.ndarray, px: int, py: int, *, radius: int = 2) -> bool:
    h, w, _ = cell.shape
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx * dx + dy * dy > radius * radius:
                continue
            x = px + dx
            y = py + dy
            if 0 <= x < w and 0 <= y < h and cell[y, x, 3] >= 200:
                return True
    return False


def quantize_strip_nodither(tiles: list[np.ndarray], *, colors: int) -> Image.Image:
    """Pack physical tiles horizontally and quantize cleanly with MediaCut (zero Bayer dither)."""
    if not tiles:
        raise ValueError("Empty tile list")
    ch, cw, _ = tiles[0].shape
    strip = np.zeros((ch, cw * len(tiles), 4), dtype=np.uint8)
    for idx, tile in enumerate(tiles):
        strip[:, idx * cw : (idx + 1) * cw] = tile

    mask = strip[:, :, 3] > 0
    if not mask.any():
        return Image.fromarray(strip, mode="RGBA")

    rgb_only = strip[:, :, :3].copy()
    # Replace transparent RGB with dominant visible core color before MediaCut so palette slots are not wasted on black.
    vis_pixels = rgb_only[mask]
    mean_vis = np.median(vis_pixels, axis=0).astype(np.uint8)
    rgb_only[~mask] = mean_vis

    pal_img = Image.fromarray(rgb_only, mode="RGB").quantize(
        colors=max(8, min(64, int(colors))),
        method=Image.Quantize.MEDIANCUT,
        dither=Image.Dither.NONE,
    ).convert("RGB")
    q_rgb = np.array(pal_img, dtype=np.uint8)
    q_rgb[~mask] = 0
    q_rgba = np.dstack([q_rgb, np.where(mask, 255, 0).astype(np.uint8)])
    return Image.fromarray(q_rgba, mode="RGBA")


def _build_fighter_exclusion_mask(
    fighter_id: str,
    clip_ids: tuple[str, ...],
    *,
    cell_w: int,
    cell_h: int,
    anchor_x: int,
    anchor_y: int,
    policy_offset: tuple[int, int],
    clearance_px: int,
) -> np.ndarray:
    """Build dilated boolean clearance mask around fighter charge poses in FX cell coords."""
    manifest_path = ROOT / f"assets/fighters/{fighter_id}/animations/manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    clips = manifest.get("clips", {})
    default_anchor = manifest.get("anchor", [96, 184])
    union = np.zeros((cell_h, cell_w), dtype=np.uint8)
    atlas_cache: dict[str, np.ndarray] = {}
    pox, poy = policy_offset

    for clip_id in clip_ids:
        clip = clips.get(clip_id)
        if not clip:
            continue
        tex_rel = str(clip.get("texture", "")).removeprefix("res://")
        if tex_rel not in atlas_cache:
            atlas_cache[tex_rel] = np.array(Image.open(ROOT / tex_rel).convert("RGBA"), dtype=np.uint8)
        atlas = atlas_cache[tex_rel]
        fax, fay = clip.get("anchor", default_anchor)
        for rx, ry, rw, rh in clip.get("rects", []):
            cell = atlas[ry : ry + rh, rx : rx + rw]
            ys, xs = np.nonzero(cell[:, :, 3] >= 128)
            if len(xs) == 0:
                continue
            fx_xs = anchor_x + (xs.astype(np.int32) - int(fax)) - int(pox)
            fx_ys = anchor_y + (ys.astype(np.int32) - int(fay)) - int(poy)
            valid = (fx_xs >= 0) & (fx_xs < cell_w) & (fx_ys >= 0) & (fx_ys < cell_h)
            union[fx_ys[valid], fx_xs[valid]] = 1

    if clearance_px > 0 and union.any():
        k = 2 * int(clearance_px) + 1
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
        union = cv2.dilate(union, kernel, iterations=1)
    return union > 0


def build_effect(spec: EffectSpec, sheet_cache: dict[str, list[np.ndarray]]) -> tuple[Image.Image, dict[str, Any]]:
    """Build deterministic atlas PNG and registry metadata entry for `spec`."""
    if spec.flow_key not in sheet_cache:
        raw_path = _resolve_flow_path(spec.flow_key)
        rgba = extract_black_matte(raw_path, black_thresh=spec.black_thresh)
        sheet_cache[spec.flow_key] = slice_sheet(rgba, spec.layout)

    raw_frames = sheet_cache[spec.flow_key]
    if abs(spec.rotate_deg) >= 1e-3:
        raw_frames = [_rotate_binary_rgba(f, spec.rotate_deg) for f in raw_frames]
    base_fitted = fit_sequence(raw_frames, spec)

    graded = [
        _apply_palette_grade(
            f,
            hue_shift_deg=spec.hue_shift_deg,
            sat_scale=spec.sat_scale,
            val_scale=spec.val_scale,
            tint_rgb=spec.tint_rgb,
            tint_strength=spec.tint_strength,
        )
        for f in base_fitted
    ]

    cw, ch = spec.cell
    ax, ay = spec.anchor
    excl_mask: np.ndarray | None = None
    if spec.exclude_clearance_px > 0 and spec.exclude_fighter_clips:
        excl_mask = _build_fighter_exclusion_mask(
            "zoffy",
            spec.exclude_fighter_clips,
            cell_w=cw,
            cell_h=ch,
            anchor_x=ax,
            anchor_y=ay,
            policy_offset=spec.exclude_policy_offset,
            clearance_px=spec.exclude_clearance_px,
        )

    fmap = spec.frame_map if spec.frame_map is not None else list(range(len(graded)))
    xforms = spec.frame_transforms if spec.frame_transforms is not None else [{} for _ in fmap]
    if len(xforms) != len(fmap):
        raise ValueError(f"{spec.id}: frame_transforms length {len(xforms)} != frame_map {len(fmap)}")

    # Deduplicate physical transformed frames so atlas stays compact even for 36-tick beams!
    tile_index: dict[tuple[int, str], int] = {}
    tiles: list[np.ndarray] = []
    rects: list[list[int]] = []
    for base_idx, xf in zip(fmap, xforms):
        key = (base_idx, json.dumps(xf, sort_keys=True))
        if key not in tile_index:
            built = _apply_transform(graded[base_idx], cell_w=cw, cell_h=ch, anchor_x=ax, anchor_y=ay, transform=xf)
            if excl_mask is not None:
                built[excl_mask] = 0
                vis = (built[:, :, 3] > 0).astype(np.uint8)
                n_lbl, lbls, stats, _ = cv2.connectedComponentsWithStats(vis, connectivity=8)
                for lbl in range(1, n_lbl):
                    if stats[lbl, cv2.CC_STAT_AREA] <= 3:
                        built[lbls == lbl] = 0
            if (spec.full_frame or spec.emission_anchor) and not _has_pixel_near(built, ax, ay, radius=2) and spec.fit in ("left_beam", "diag_tl_beam"):
                cv2.circle(built, (ax, ay), 2, (255, 255, 255, 255), thickness=-1)
            tile_index[key] = len(tiles)
            tiles.append(built)
        t_idx = tile_index[key]
        rects.append([t_idx * cw, 0, cw, ch])

    atlas = quantize_strip_nodither(tiles, colors=spec.palette_colors)
    arr = np.array(atlas, dtype=np.uint8)
    frame_boxes: list[list[int]] = []
    for rx, ry, rw, rh in rects:
        cell = arr[ry : ry + rh, rx : rx + rw]
        ys, xs = np.nonzero(cell[:, :, 3] > 0)
        if len(xs) == 0:
            frame_boxes.append([0, 0, 0, 0])
        else:
            x0, x1 = int(xs.min()), int(xs.max())
            y0, y1 = int(ys.min()), int(ys.max())
            frame_boxes.append([x0 - ax, y0 - ay, x1 - x0 + 1, y1 - y0 + 1])

    out_path = ROOT / spec.texture.removeprefix("res://")
    entry: dict[str, Any] = {
        "id": spec.id,
        "texture": spec.texture,
        "rects": rects,
        "anchor": [ax, ay],
        "ticks": spec.ticks,
        "loop": spec.loop,
        "visual_scale": 1,
        "display_scale": [1, 1],
        "alpha_binary": True,
        "color_parameter": spec.color_parameter,
        "source_kind": "google_flow_nano_banana",
        "art_source": "Google Flow (Nano Banana)",
        "license": "MIT",
        "dedicated_to": "zoffy",
        "orientation": "authored",
        "frame_boxes": frame_boxes,
    }
    if spec.full_frame is not None:
        entry["full_frame"] = spec.full_frame
    if spec.emission_anchor is not None:
        entry["emission_anchor"] = spec.emission_anchor
    if spec.behind_fighter is not None:
        entry["behind_fighter"] = spec.behind_fighter
    if spec.ordinary_melee_only is not None:
        entry["ordinary_melee_only"] = spec.ordinary_melee_only
    for k, v in spec.extra.items():
        entry[k] = v
    return atlas, entry


def _resolve_flow_path(flow_key: str) -> Path:
    for flow_dir in FLOW_DIRS:
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            p = flow_dir / f"{flow_key}{ext}"
            if p.is_file():
                return p
    raise FileNotFoundError(f"Missing Flow source image for key '{flow_key}' in {FLOW_DIRS}")


def specs_catalog() -> list[EffectSpec]:
    """Declarative catalog of all 48 Zoffy Google Flow VFX entries."""
    beam36_map = (
        [0, 0, 1, 1]
        + [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3]
        + [3, 3, 2, 2]
    )
    beam36_xf = (
        [{"crop_left_ratio": 0.50}, {"crop_left_ratio": 0.50}, {"crop_left_ratio": 0.84}, {"crop_left_ratio": 0.84}]
        + [{} for _ in range(28)]
        + [{"thin_y": 0.72, "fade_keep": 0.65}, {"thin_y": 0.72, "fade_keep": 0.65}, {"thin_y": 0.45, "fade_keep": 0.38}, {"thin_y": 0.45, "fade_keep": 0.38}]
    )

    beam26_map = (
        [0, 1]
        + [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3]
        + [2, 2, 3, 3]
    )
    beam26_xf = (
        [{"crop_left_ratio": 0.56}, {"crop_left_ratio": 0.86}]
        + [{} for _ in range(20)]
        + [{"thin_y": 0.70, "fade_keep": 0.62}, {"thin_y": 0.70, "fade_keep": 0.62}, {"thin_y": 0.44, "fade_keep": 0.36}, {"thin_y": 0.44, "fade_keep": 0.36}]
    )

    beam10_map = [0, 1, 0, 1, 2, 3, 0, 1, 2, 3]
    beam10_xf = (
        [{"crop_left_ratio": 0.58}, {"crop_left_ratio": 0.88}]
        + [{} for _ in range(6)]
        + [{"thin_y": 0.72, "fade_keep": 0.68}, {"thin_y": 0.46, "fade_keep": 0.40}]
    )

    diag8_map = [0, 1, 2, 2, 2, 1, 3, 3]
    diag8_xf: list[dict[str, Any]] = [{} for _ in range(8)]

    # Startup hand charges must preserve exact rect count & ticks=2 for phase3_fx_audio.gd!
    xf_8_charge = [
        {"scale": 0.42}, {"scale": 0.56}, {"scale": 0.70}, {"scale": 0.84},
        {"scale": 0.96}, {"scale": 1.00}, {"scale": 0.92}, {"scale": 0.82},
    ]
    xf_12_charge = [
        {"scale": 0.38}, {"scale": 0.48}, {"scale": 0.58}, {"scale": 0.68},
        {"scale": 0.78}, {"scale": 0.88}, {"scale": 0.96}, {"scale": 1.00},
        {"scale": 0.95}, {"scale": 1.00}, {"scale": 0.90}, {"scale": 0.84},
    ]

    return [
        # --- Q Charge & Super-Heavy Charge ---
        EffectSpec(
            id="zoffy_fx_q_charge_start",
            texture="res://assets/effects/zoffy/q_charge_192_start/atlas.png",
            flow_key="q_charge_ring_v2", layout="2x2", cell=(208, 208), anchor=(104, 198),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            scale_mult=0.90, black_thresh=24, palette_colors=48,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(-25, 0),
            frame_map=[0, 0, 1, 1, 2, 2, 3, 3, 0],
            frame_transforms=[
                {"scale": 0.86, "fade_keep": 0.45},
                {"scale": 0.89, "fade_keep": 0.56},
                {"scale": 0.91, "fade_keep": 0.66},
                {"scale": 0.93, "fade_keep": 0.74},
                {"scale": 0.95, "fade_keep": 0.82},
                {"scale": 0.96, "fade_keep": 0.88},
                {"scale": 0.98, "fade_keep": 0.94},
                {"scale": 0.99, "fade_keep": 0.97},
                {"scale": 1.00, "fade_keep": 1.00},
            ],
        ),
        EffectSpec(
            id="zoffy_fx_q_charge",
            texture="res://assets/effects/zoffy/q_charge_192/atlas.png",
            flow_key="q_charge_ring_v2", layout="2x2", cell=(208, 208), anchor=(104, 198),
            fit="bottom_center", ticks=2, loop=True, full_frame=True, behind_fighter=True,
            scale_mult=0.90, black_thresh=24, palette_colors=48,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(-25, 0),
            frame_map=[0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3],
            frame_transforms=[
                {"scale": 0.97, "shift_y": 0},
                {"scale": 0.99, "shift_y": -1},
                {"scale": 1.01, "shift_y": -2},
                {"scale": 1.03, "shift_y": -1},
                {"scale": 1.02, "shift_y": -2, "flip_h": True},
                {"scale": 1.00, "shift_y": -1, "flip_h": True},
                {"scale": 0.98, "shift_y": 1, "flip_h": True},
                {"scale": 0.99, "shift_y": 0, "flip_h": True},
                {"scale": 1.01, "shift_y": -1},
                {"scale": 1.03, "shift_y": -2},
                {"scale": 1.00, "shift_y": 0},
                {"scale": 0.98, "shift_y": 1},
            ],
        ),
        EffectSpec(
            id="zoffy_fx_q_charge_stop",
            texture="res://assets/effects/zoffy/q_charge_192_stop/atlas.png",
            flow_key="q_charge_ring_v2", layout="2x2", cell=(208, 208), anchor=(104, 198),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            scale_mult=0.90, black_thresh=24, palette_colors=48,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(-25, 0),
            frame_map=[3, 3, 2, 2, 1, 1, 0, 0, 0],
            frame_transforms=[
                {"scale": 1.00, "fade_keep": 0.95},
                {"scale": 1.01, "fade_keep": 0.88},
                {"scale": 1.02, "fade_keep": 0.78},
                {"scale": 1.03, "fade_keep": 0.70},
                {"scale": 1.04, "fade_keep": 0.62},
                {"scale": 1.05, "fade_keep": 0.54},
                {"scale": 1.06, "fade_keep": 0.45},
                {"scale": 1.06, "fade_keep": 0.36},
                {"scale": 1.07, "fade_keep": 0.30},
            ],
        ),
        EffectSpec(
            id="zoffy_fx_crush_charge",
            texture="res://assets/fx/phase3/zoffy/crush_charge.png",
            flow_key="crush_charge_v2", layout="1x4", cell=(48, 48), anchor=(24, 24),
            fit="sequence_center", ticks=2, loop=False, scale_mult=0.72,
            frame_map=[0, 1, 2, 3],
            frame_transforms=[{"scale": 0.72}, {"scale": 0.92}, {"scale": 1.00}, {"scale": 0.80, "fade_keep": 0.65}],
        ),
        # --- Full-Frame Beams ---
        EffectSpec(
            id="zoffy_fx_m87_beam",
            texture="res://assets/fx/phase3/zoffy/m87_beam.png",
            flow_key="m87_beam", layout="4x1", cell=(608, 128), anchor=(18, 64),
            fit="left_beam", ticks=1, loop=False, full_frame=True, emission_anchor=True,
            frame_map=beam36_map, frame_transforms=beam36_xf,
        ),
        EffectSpec(
            id="zoffy_fx_zap_beam",
            texture="res://assets/fx/phase3/zoffy/zap_beam.png",
            flow_key="zap_beam", layout="4x1", cell=(400, 112), anchor=(16, 56),
            fit="left_beam", ticks=1, loop=False, full_frame=True, emission_anchor=True,
            trim_right_ratio=0.06,
            frame_map=beam26_map, frame_transforms=beam26_xf,
        ),
        EffectSpec(
            id="zoffy_fx_specium_ray",
            texture="res://assets/fx/phase3/zoffy/specium_ray.png",
            flow_key="specium_ray", layout="4x1", cell=(384, 88), anchor=(14, 44),
            fit="left_beam", ticks=1, loop=False, full_frame=True, emission_anchor=True,
            frame_map=beam10_map, frame_transforms=beam10_xf,
        ),
        EffectSpec(
            id="zoffy_fx_air_zap_beam",
            texture="res://assets/fx/phase3/zoffy/air_zap_beam.png",
            flow_key="air_zap_beam", layout="2x2", cell=(272, 168), anchor=(16, 24),
            fit="diag_tl_beam", ticks=1, loop=False, full_frame=True, emission_anchor=True,
            frame_map=diag8_map, frame_transforms=diag8_xf,
        ),
        # --- Frost Special2 ---
        EffectSpec(
            id="zoffy_fx_frost_cone",
            texture="res://assets/fx/phase3/zoffy/frost_cone.png",
            flow_key="frost_cone", layout="4x1", cell=(208, 120), anchor=(14, 60),
            fit="left_center", ticks=2, loop=False,
            frame_map=[0, 1, 2, 3, 2, 3, 2, 3, 2, 1, 0, 0],
            frame_transforms=[
                {}, {}, {}, {},
                {}, {}, {}, {},
                {}, {}, {"fade_keep": 0.72}, {"fade_keep": 0.45},
            ],
        ),
        EffectSpec(
            id="zoffy_fx_frost_flight",
            texture="res://assets/fx/phase3/zoffy/frost_flight.png",
            flow_key="frost_flight", layout="2x2", cell=(160, 112), anchor=(76, 56),
            fit="sequence_center", ticks=3, loop=True,
            frame_map=[1, 2, 3, 2, 1, 2, 3, 2],
        ),
        EffectSpec(
            id="zoffy_fx_frost_trail",
            texture="res://assets/fx/phase3/zoffy/frost_trail.png",
            flow_key="frost_flight", layout="2x2", cell=(128, 96), anchor=(64, 48),
            fit="sequence_center", ticks=3, loop=True, scale_mult=0.72,
            frame_map=[1, 2, 3, 0, 2, 3],
            frame_transforms=[
                {"fade_keep": 0.65}, {"fade_keep": 0.55}, {"fade_keep": 0.45},
                {"fade_keep": 0.65}, {"fade_keep": 0.55}, {"fade_keep": 0.40},
            ],
        ),
        EffectSpec(
            id="zoffy_fx_frost_hit",
            texture="res://assets/fx/phase3/zoffy/frost_hit.png",
            flow_key="frost_hit", layout="1x4", cell=(128, 128), anchor=(64, 64),
            fit="burst", ticks=2, loop=False,
            frame_map=[0, 0, 1, 1, 2, 2, 3, 3],
            frame_transforms=[
                {"scale": 0.66}, {}, {"scale": 0.90}, {},
                {}, {"fade_keep": 0.78}, {}, {"fade_keep": 0.45},
            ],
        ),
        # --- Projectiles & Trails ---
        EffectSpec(
            id="zoffy_fx_pulse_flight",
            texture="res://assets/fx/phase3/zoffy/pulse_flight.png",
            flow_key="pulse_flight", layout="2x2", cell=(80, 48), anchor=(32, 24),
            fit="head_right", ticks=2, loop=True, scale_mult=1.18, frame_map=[0, 1, 2, 3, 1, 2],
        ),
        EffectSpec(
            id="zoffy_fx_pulse_trail",
            texture="res://assets/fx/phase3/zoffy/pulse_trail.png",
            flow_key="pulse_flight", layout="2x2", cell=(72, 44), anchor=(40, 22),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.84,
            frame_map=[2, 3, 1, 0],
            frame_transforms=[{"fade_keep": 0.58, "trim_tail_left": 0.28}] * 4,
        ),
        EffectSpec(
            id="zoffy_fx_air_pulse_flight",
            texture="res://assets/fx/phase3/zoffy/air_pulse_flight.png",
            flow_key="air_pulse_flight", layout="2x2", cell=(72, 64), anchor=(36, 32),
            fit="sequence_center", ticks=2, loop=True, scale_mult=1.22, frame_map=[1, 2, 3, 2, 1, 2],
        ),
        EffectSpec(
            id="zoffy_fx_air_pulse_trail",
            texture="res://assets/fx/phase3/zoffy/air_pulse_trail.png",
            flow_key="air_pulse_flight", layout="2x2", cell=(64, 56), anchor=(32, 28),
            fit="sequence_center", ticks=2, loop=True, scale_mult=0.86,
            frame_map=[2, 3, 1, 0],
            frame_transforms=[{"fade_keep": 0.56}] * 4,
        ),
        EffectSpec(
            id="zoffy_fx_orb_flight",
            texture="res://assets/fx/phase3/zoffy/orb_flight.png",
            flow_key="orb_flight", layout="2x2", cell=(112, 72), anchor=(68, 36),
            fit="head_right", ticks=2, loop=True, frame_map=[0, 1, 2, 3, 0, 1, 2, 3],
        ),
        EffectSpec(
            id="zoffy_fx_orb_trail",
            texture="res://assets/fx/phase3/zoffy/orb_trail.png",
            flow_key="orb_flight", layout="2x2", cell=(88, 56), anchor=(48, 28),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.70,
            frame_map=[1, 2, 3, 0, 2, 3],
            frame_transforms=[{"fade_keep": 0.50, "trim_tail_left": 0.35}] * 6,
        ),
        EffectSpec(
            id="zoffy_fx_rise_ray_flight",
            texture="res://assets/fx/phase3/zoffy/rise_ray_flight.png",
            flow_key="rise_ray_flight", layout="2x2", cell=(128, 112), anchor=(72, 48),
            fit="sequence_center", ticks=2, loop=True, frame_map=[0, 1, 2, 3, 0, 1, 2, 3],
        ),
        EffectSpec(
            id="zoffy_fx_rise_trail",
            texture="res://assets/fx/phase3/zoffy/rise_trail.png",
            flow_key="rise_ray_flight", layout="2x2", cell=(96, 96), anchor=(48, 48),
            fit="sequence_center", ticks=2, loop=True, scale_mult=0.70,
            frame_map=[1, 2, 3, 0, 2, 3],
            frame_transforms=[{"fade_keep": 0.52}] * 6,
        ),
        EffectSpec(
            id="zoffy_fx_heavy_orb_flight",
            texture="res://assets/fx/phase3/zoffy/heavy_orb_flight.png",
            flow_key="heavy_orb_flight", layout="2x2", cell=(128, 96), anchor=(74, 48),
            fit="head_right", ticks=2, loop=True, frame_map=[0, 1, 2, 3, 0, 1, 2, 3],
        ),
        EffectSpec(
            id="zoffy_fx_heavy_orb_trail",
            texture="res://assets/fx/phase3/zoffy/heavy_orb_trail.png",
            flow_key="heavy_orb_flight", layout="2x2", cell=(96, 72), anchor=(52, 36),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.72,
            frame_map=[1, 2, 3, 0, 2, 3],
            frame_transforms=[{"fade_keep": 0.52, "trim_tail_left": 0.32}] * 6,
        ),
        EffectSpec(
            id="zoffy_fx_recharge_counter_flight",
            texture="res://assets/fx/phase3/zoffy/recharge_counter_flight.png",
            flow_key="recharge_counter_flight", layout="2x2", cell=(128, 80), anchor=(80, 40),
            fit="head_right", ticks=2, loop=True, frame_map=[1, 2, 3, 2, 1, 2, 3, 2],
        ),
        EffectSpec(
            id="zoffy_fx_recharge_counter_trail",
            texture="res://assets/fx/phase3/zoffy/recharge_counter_trail.png",
            flow_key="recharge_counter_flight", layout="2x2", cell=(96, 64), anchor=(52, 32),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.70,
            frame_map=[1, 2, 3, 0, 2, 3],
            frame_transforms=[{"fade_keep": 0.52, "trim_tail_left": 0.32}] * 6,
        ),
        # --- Barrier / Absorb / Burst ---
        EffectSpec(
            id="zoffy_fx_barrier",
            texture="res://assets/fx/phase3/zoffy/barrier.png",
            flow_key="barrier_v2", layout="1x4", cell=(84, 128), anchor=(6, 64),
            fit="barrier", ticks=2, loop=True, scale_mult=0.96, frame_map=[0, 1, 2, 3, 2, 1, 0, 3],
        ),
        EffectSpec(
            id="zoffy_fx_barrier_start",
            texture="res://assets/fx/phase3/zoffy/barrier_start.png",
            flow_key="barrier_v2", layout="1x4", cell=(72, 112), anchor=(8, 56),
            fit="barrier", ticks=1, loop=False,
            frame_map=[0, 0, 1, 1, 2, 3],
            frame_transforms=[{"scale": 0.55}, {"scale": 0.72}, {"scale": 0.88}, {"scale": 1.00}, {"fade_keep": 0.80}, {"fade_keep": 0.55}],
        ),
        EffectSpec(
            id="zoffy_fx_absorb_vortex",
            texture="res://assets/fx/phase3/zoffy/absorb_vortex.png",
            flow_key="absorb_vortex", layout="1x4", cell=(128, 128), anchor=(64, 64),
            fit="burst", ticks=2, loop=True, frame_map=[0, 1, 2, 3, 0, 1, 2, 3],
        ),
        EffectSpec(
            id="zoffy_fx_burst_wave",
            texture="res://assets/fx/phase3/zoffy/burst_wave.png",
            flow_key="burst_wave", layout="1x4", cell=(192, 192), anchor=(96, 104),
            fit="burst", ticks=2, loop=False,
            frame_map=[0, 1, 1, 2, 2, 3, 3, 3],
            frame_transforms=[
                {"scale": 0.72}, {"scale": 0.88}, {}, {"scale": 0.94},
                {}, {"scale": 0.96}, {"fade_keep": 0.68}, {"fade_keep": 0.40},
            ],
        ),
        # --- Explosions / Hits ---
        EffectSpec(
            id="zoffy_fx_m87_hit",
            texture="res://assets/fx/phase3/zoffy/m87_hit.png",
            flow_key="explosion_blue", layout="1x4", cell=(160, 160), anchor=(80, 80),
            fit="burst", ticks=2, loop=False,
            frame_map=[0, 0, 1, 1, 2, 2, 2, 3, 3, 3],
            frame_transforms=[
                {"scale": 0.70}, {}, {"scale": 0.90}, {},
                {"scale": 0.94}, {}, {"fade_keep": 0.86}, {"fade_keep": 0.74}, {"fade_keep": 0.52}, {"fade_keep": 0.34},
            ],
        ),
        EffectSpec(
            id="zoffy_fx_specium_hit",
            texture="res://assets/fx/phase3/zoffy/specium_hit.png",
            flow_key="explosion_blue", layout="1x4", cell=(136, 136), anchor=(68, 68),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            hue_shift_deg=-10.0, tint_rgb=(170, 245, 255), tint_strength=0.45,
            frame_map=[0, 1, 1, 2, 2, 3, 3, 3],
            frame_transforms=[{"scale": 0.76}, {}, {"scale": 0.94}, {}, {"fade_keep": 0.82}, {}, {"fade_keep": 0.55}, {"fade_keep": 0.34}],
        ),
        EffectSpec(
            id="zoffy_fx_zap_hit",
            texture="res://assets/fx/phase3/zoffy/zap_hit.png",
            flow_key="explosion_gold", layout="1x4", cell=(136, 136), anchor=(68, 68),
            fit="burst", ticks=2, loop=False, scale_mult=0.92,
            hue_shift_deg=8.0, tint_rgb=(255, 232, 130), tint_strength=0.35,
            frame_map=[0, 1, 1, 2, 2, 3, 3, 3],
            frame_transforms=[{"scale": 0.78}, {}, {"scale": 0.95}, {}, {"fade_keep": 0.82}, {}, {"fade_keep": 0.55}, {"fade_keep": 0.34}],
        ),
        EffectSpec(
            id="zoffy_fx_rise_hit",
            texture="res://assets/fx/phase3/zoffy/rise_hit.png",
            flow_key="explosion_blue", layout="1x4", cell=(136, 136), anchor=(68, 68),
            fit="burst", ticks=2, loop=False, scale_mult=0.86,
            hue_shift_deg=-4.0, tint_rgb=(205, 238, 255), tint_strength=0.38,
            frame_map=[0, 1, 1, 2, 2, 3, 3, 3],
            frame_transforms=[{"scale": 0.78}, {}, {"scale": 0.95}, {}, {"fade_keep": 0.82}, {}, {"fade_keep": 0.55}, {"fade_keep": 0.34}],
        ),
        EffectSpec(
            id="zoffy_fx_orb_hit",
            texture="res://assets/fx/phase3/zoffy/orb_hit.png",
            flow_key="explosion_blue", layout="1x4", cell=(120, 120), anchor=(60, 60),
            fit="burst", ticks=2, loop=False, scale_mult=0.86,
            frame_map=[0, 1, 1, 2, 2, 3, 3, 3],
            frame_transforms=[{"scale": 0.76}, {}, {"scale": 0.94}, {}, {"fade_keep": 0.80}, {}, {"fade_keep": 0.52}, {"fade_keep": 0.32}],
        ),
        EffectSpec(
            id="zoffy_fx_pulse_hit",
            texture="res://assets/fx/phase3/zoffy/pulse_hit.png",
            flow_key="explosion_blue", layout="1x4", cell=(96, 96), anchor=(48, 48),
            fit="burst", ticks=2, loop=False, scale_mult=0.82,
            frame_map=[0, 1, 2, 2, 3, 3],
            frame_transforms=[{"scale": 0.78}, {}, {}, {"fade_keep": 0.76}, {}, {"fade_keep": 0.42}],
        ),
        EffectSpec(
            id="zoffy_fx_heavy_orb_hit",
            texture="res://assets/fx/phase3/zoffy/heavy_orb_hit.png",
            flow_key="explosion_gold", layout="1x4", cell=(152, 152), anchor=(76, 76),
            fit="burst", ticks=2, loop=False,
            frame_map=[0, 1, 1, 2, 2, 3, 3, 3],
            frame_transforms=[{"scale": 0.76}, {}, {"scale": 0.95}, {}, {"fade_keep": 0.84}, {}, {"fade_keep": 0.56}, {"fade_keep": 0.36}],
        ),
        EffectSpec(
            id="zoffy_fx_recharge_counter_hit",
            texture="res://assets/fx/phase3/zoffy/recharge_counter_hit.png",
            flow_key="explosion_gold", layout="1x4", cell=(136, 136), anchor=(68, 68),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            hue_shift_deg=6.0, tint_rgb=(255, 210, 100), tint_strength=0.30,
            frame_map=[0, 1, 1, 2, 2, 3, 3, 3],
            frame_transforms=[{"scale": 0.78}, {}, {"scale": 0.94}, {}, {"fade_keep": 0.82}, {}, {"fade_keep": 0.55}, {"fade_keep": 0.34}],
        ),
        # --- Hand Charges (must keep exact rect counts & ticks=2) ---
        EffectSpec(
            id="zoffy_fx_m87_charge_start",
            texture="res://assets/fx/phase3/zoffy/m87_charge_start.png",
            flow_key="hand_charge", layout="1x4", cell=(144, 144), anchor=(72, 72),
            fit="sequence_center", ticks=2, loop=True, scale_mult=0.72,
            frame_map=[0, 0, 1, 1, 2, 2, 3, 3, 2, 3, 2, 3], frame_transforms=xf_12_charge,
        ),
        EffectSpec(
            id="zoffy_fx_zap_charge_start",
            texture="res://assets/fx/phase3/zoffy/zap_charge_start.png",
            flow_key="hand_charge", layout="1x4", cell=(112, 112), anchor=(56, 56),
            fit="sequence_center", ticks=2, loop=True, scale_mult=0.78,
            tint_rgb=(255, 224, 105), tint_strength=0.45,
            frame_map=[0, 1, 2, 3, 1, 2, 3, 0], frame_transforms=xf_8_charge,
        ),
        EffectSpec(
            id="zoffy_fx_frost_charge_start",
            texture="res://assets/fx/phase3/zoffy/frost_charge_start.png",
            flow_key="hand_charge", layout="1x4", cell=(128, 128), anchor=(64, 64),
            fit="sequence_center", ticks=2, loop=True, scale_mult=0.78,
            tint_rgb=(175, 244, 255), tint_strength=0.52,
            frame_map=[0, 1, 2, 3, 1, 2, 3, 0], frame_transforms=xf_8_charge,
        ),
        EffectSpec(
            id="zoffy_fx_heavy_orb_start",
            texture="res://assets/fx/phase3/zoffy/heavy_orb_start.png",
            flow_key="crush_charge", layout="1x4", cell=(96, 96), anchor=(48, 48),
            fit="sequence_center", ticks=2, loop=False,
            frame_map=[0, 1, 2, 3, 2, 1],
        ),
        # --- Muzzle Flares ---
        EffectSpec(
            id="zoffy_fx_pulse_start",
            texture="res://assets/fx/phase3/zoffy/pulse_start.png",
            flow_key="muzzle_flare", layout="1x4", cell=(64, 56), anchor=(24, 28),
            fit="left_center", ticks=1, loop=False, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="zoffy_fx_specium_start",
            texture="res://assets/fx/phase3/zoffy/specium_start.png",
            flow_key="muzzle_flare", layout="1x4", cell=(80, 80), anchor=(34, 40),
            fit="left_center", ticks=1, loop=False,
            tint_rgb=(190, 248, 255), tint_strength=0.35, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="zoffy_fx_orb_start",
            texture="res://assets/fx/phase3/zoffy/orb_start.png",
            flow_key="muzzle_flare", layout="1x4", cell=(72, 72), anchor=(32, 36),
            fit="left_center", ticks=1, loop=False, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="zoffy_fx_rise_start",
            texture="res://assets/fx/phase3/zoffy/rise_start.png",
            flow_key="muzzle_flare", layout="1x4", cell=(88, 88), anchor=(44, 44),
            fit="sequence_center", ticks=1, loop=False, rotate_deg=32.0,
            tint_rgb=(195, 240, 255), tint_strength=0.30, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="zoffy_fx_air_zap_start",
            texture="res://assets/fx/phase3/zoffy/air_zap_start.png",
            flow_key="muzzle_flare", layout="1x4", cell=(88, 88), anchor=(44, 44),
            fit="sequence_center", ticks=1, loop=False, rotate_deg=-26.6,
            tint_rgb=(255, 224, 110), tint_strength=0.40, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="zoffy_fx_recharge_counter_start",
            texture="res://assets/fx/phase3/zoffy/recharge_counter_start.png",
            flow_key="muzzle_flare", layout="1x4", cell=(80, 80), anchor=(32, 40),
            fit="left_center", ticks=1, loop=False,
            tint_rgb=(255, 205, 85), tint_strength=0.65, frame_map=[0, 1, 2, 3],
        ),
        # --- Melee Sparks & Guard Sparks ---
        EffectSpec(
            id="zoffy_hit_light",
            texture="res://assets/effects/zoffy/zoffy_hit_light/atlas.png",
            flow_key="melee_sparks", layout="1x4", cell=(72, 72), anchor=(36, 36),
            fit="sequence_center", ticks=[1, 2, 2, 1, 1], loop=False,
            ordinary_melee_only=True, color_parameter=False, scale_mult=0.82,
            frame_map=[0, 1, 2, 3, 3],
            frame_transforms=[{"scale": 0.72}, {}, {}, {"fade_keep": 0.70}, {"fade_keep": 0.42}],
        ),
        EffectSpec(
            id="zoffy_hit_medium",
            texture="res://assets/effects/zoffy/zoffy_hit_medium/atlas.png",
            flow_key="melee_sparks", layout="1x4", cell=(96, 96), anchor=(48, 48),
            fit="sequence_center", ticks=[1, 2, 2, 2, 1, 1], loop=False,
            ordinary_melee_only=True, color_parameter=False, scale_mult=0.92,
            tint_rgb=(175, 236, 255), tint_strength=0.25,
            frame_map=[0, 1, 1, 2, 3, 3],
            frame_transforms=[{"scale": 0.76}, {}, {"scale": 1.04}, {}, {"fade_keep": 0.72}, {"fade_keep": 0.42}],
        ),
        EffectSpec(
            id="zoffy_hit_heavy",
            texture="res://assets/effects/zoffy/zoffy_hit_heavy/atlas.png",
            flow_key="melee_sparks", layout="1x4", cell=(128, 128), anchor=(64, 64),
            fit="sequence_center", ticks=[1, 2, 2, 2, 2, 1, 1, 1], loop=False,
            ordinary_melee_only=True, color_parameter=False,
            tint_rgb=(255, 210, 110), tint_strength=0.35,
            frame_map=[0, 1, 1, 2, 2, 3, 3, 3],
            frame_transforms=[{"scale": 0.78}, {}, {"scale": 1.06}, {}, {"scale": 1.02}, {}, {"fade_keep": 0.65}, {"fade_keep": 0.36}],
        ),
        EffectSpec(
            id="zoffy_hit_guard",
            texture="res://assets/effects/zoffy/zoffy_hit_guard/atlas.png",
            flow_key="guard_deflect", layout="1x4", cell=(80, 80), anchor=(40, 40),
            fit="sequence_center", ticks=[1, 2, 2, 1, 1], loop=False,
            ordinary_melee_only=True, color_parameter=False, black_thresh=20,
            frame_map=[0, 1, 2, 2, 3],
            frame_transforms=[{"scale": 0.74}, {}, {}, {"fade_keep": 0.78}, {"fade_keep": 0.85}],
        ),
        EffectSpec(
            id="zoffy_fx_absorb_guard",
            texture="res://assets/fx/phase3/zoffy/absorb_guard.png",
            flow_key="guard_deflect", layout="1x4", cell=(104, 104), anchor=(52, 52),
            fit="sequence_center", ticks=1, loop=False, black_thresh=20,
            tint_rgb=(255, 214, 96), tint_strength=0.65,
            frame_map=[0, 1, 1, 2, 3, 3],
            frame_transforms=[{"scale": 0.74}, {}, {"scale": 1.04}, {}, {}, {"fade_keep": 0.72}],
        ),
        EffectSpec(
            id="zoffy_fx_crush_wave",
            texture="res://assets/fx/phase3/zoffy/crush_wave.png",
            flow_key="crush_wave", layout="1x4", cell=(128, 104), anchor=(12, 52),
            fit="left_center", ticks=[2, 2, 2, 2, 2, 2], loop=False,
            color_parameter=False, black_thresh=24, palette_colors=44,
            frame_map=[0, 1, 1, 2, 2, 3],
            frame_transforms=[
                {"scale": 0.78},
                {},
                {"scale": 1.06},
                {},
                {"scale": 1.04, "fade_keep": 0.72},
                {"fade_keep": 0.48},
            ],
        ),
    ]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(*, write: bool, check: bool, only: set[str] | None) -> int:
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8-sig"))
    sheet_cache: dict[str, list[np.ndarray]] = {}
    catalog = [s for s in specs_catalog() if not only or s.id in only]
    if not catalog:
        print("No matching FX specs.", file=sys.stderr)
        return 1

    requests_meta: dict[str, Any] = {}
    for req_dir in reversed(FLOW_DIRS):
        req_path = req_dir / "requests.json"
        if req_path.is_file():
            loaded = json.loads(req_path.read_text(encoding="utf-8-sig"))
            fx_dict = loaded.get("fx")
            if isinstance(fx_dict, dict):
                requests_meta.update(fx_dict)
            elif "flow_key" in loaded:
                requests_meta[str(loaded["flow_key"])] = loaded
            elif "crush_wave" in loaded and isinstance(loaded["crush_wave"], dict):
                requests_meta["crush_wave"] = loaded["crush_wave"]

    mismatches: list[str] = []
    for spec in catalog:
        atlas, entry = build_effect(spec, sheet_cache)
        out_path = ROOT / spec.texture.removeprefix("res://")

        from io import BytesIO
        buf = BytesIO()
        atlas.save(buf, format="PNG")
        png_bytes = buf.getvalue()
        atlas_sha = _sha256_bytes(png_bytes)
        entry["atlas_sha256"] = atlas_sha

        if spec.flow_key in requests_meta:
            meta = requests_meta[spec.flow_key]
            entry["flow_source"] = meta.get("path", "")
            entry["flow_sha256"] = meta.get("sha256", "")

        if write:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(png_bytes)
            registry[spec.id] = entry

        if check:
            if not out_path.is_file():
                mismatches.append(f"{spec.id}: missing texture {out_path}")
            else:
                disk_sha = _sha256_bytes(out_path.read_bytes())
                if disk_sha != atlas_sha:
                    mismatches.append(f"{spec.id}: atlas sha mismatch {disk_sha} != {atlas_sha}")
            reg_entry = registry.get(spec.id)
            if not reg_entry:
                mismatches.append(f"{spec.id}: missing registry entry")
            else:
                if reg_entry.get("atlas_sha256") != atlas_sha:
                    mismatches.append(f"{spec.id}: registry atlas_sha256 mismatch")
                if reg_entry.get("frame_boxes") != entry["frame_boxes"]:
                    mismatches.append(f"{spec.id}: registry frame_boxes mismatch")
                # Enforce strict binary alpha {0, 255} on disk image
                disk_arr = np.array(Image.open(out_path).convert("RGBA"))
                alphas = set(int(v) for v in np.unique(disk_arr[:, :, 3]))
                if not alphas.issubset({0, 255}):
                    mismatches.append(f"{spec.id}: non-binary alpha {sorted(alphas)}")

        print(json.dumps({
            "id": spec.id,
            "mode": "write" if write else "check",
            "texture": spec.texture,
            "rects": len(entry["rects"]),
            "cell": list(spec.cell),
            "sha256": atlas_sha[:16],
        }, ensure_ascii=False))

    if write:
        REGISTRY_PATH.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if check and mismatches:
        for msg in mismatches:
            print("FAIL:", msg, file=sys.stderr)
        return 1
    if check:
        print(f"INSTALL_FLOW_FX PASS ({len(catalog)} entries)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Process all Zoffy Flow FX entries")
    parser.add_argument("--id", action="append", default=[], help="Process specific FX id(s)")
    parser.add_argument("--write", action="store_true", help="Write PNG atlases and update phase3_projectiles.json")
    parser.add_argument("--check", action="store_true", help="Deterministically verify atlases, SHA-256, and registry")
    args = parser.parse_args()
    only = set(args.id) if args.id else None
    if not args.all and not only:
        parser.error("Specify --all or --id <fx_id>")
    if not args.write and not args.check:
        parser.error("Specify --write and/or --check")
    return run(write=args.write, check=args.check, only=only)


if __name__ == "__main__":
    raise SystemExit(main())
