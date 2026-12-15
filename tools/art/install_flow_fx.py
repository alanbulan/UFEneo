"""Install and verify shared and fighter-specific Google Flow pixel-art VFX atlases.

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
import shutil
import subprocess
import sys
import tempfile
from typing import Any

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PHASE3_REGISTRY_PATH = ROOT / "content/presentation/phase3_projectiles.json"
IMPACT_REGISTRY_PATH = ROOT / "content/presentation/impact_effects.json"
FLOW_DIR = ROOT / "art/fighters/zoffy/flow-20261123/fx"
FLOW_DIRS = (ROOT / "art/fighters/zoffy/flow-20261124/fx", FLOW_DIR)
REQUESTS_PATH = FLOW_DIR / "requests.json"

DEPRECATED_PER_FIGHTER_MELEE_AND_CRUSH_IDS = (
    "ultraman_hit_light", "ultraman_hit_medium", "ultraman_hit_heavy", "ultraman_hit_guard",
    "zoffy_hit_light", "zoffy_hit_medium", "zoffy_hit_heavy", "zoffy_hit_guard",
    "zetton_hit_light", "zetton_hit_medium", "zetton_hit_heavy", "zetton_hit_guard",
    "seven_hit_light", "seven_hit_medium", "seven_hit_heavy", "seven_hit_guard",
    "ultraman_fx_crush_charge", "ultraman_fx_crush_wave",
    "zoffy_fx_crush_charge", "zoffy_fx_crush_wave",
    "zetton_fx_crush_charge", "zetton_fx_crush_wave",
)


@dataclass(frozen=True)
class EffectSpec:
    id: str
    texture: str
    flow_key: str
    layout: str  # "1x1", "1x4", "4x1", "2x2", "atlas_4", "twin_slash", "slash_trail", "ring_half_back", "ring_half_front"
    cell: tuple[int, int]
    anchor: tuple[int, int]
    fit: str  # "sequence_center", "bottom_center", "left_beam", "diag_tl_beam", "diag_bl_beam", "left_center", "barrier", "burst", "head_right", "presized"
    ticks: int | list[int]
    loop: bool
    source_path: str | None = None
    dedicated_to: str | None = "zoffy"
    exclude_fighter: str = "zoffy"
    target_registry: str = "phase3"  # "phase3", "impact", "both"
    max_beam_reach: int | None = None
    barrier_bounds: tuple[int, int, int, int] | None = None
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
    palette_colors: int = 28
    trail_trim_head: bool = False
    trim_right_ratio: float = 0.0
    exclude_fighter_clips: tuple[str, ...] = ()
    exclude_clearance_px: int = 0
    exclude_policy_offset: tuple[int, int] = (0, 0)
    inner_hollow_ellipse: tuple[float, float] | None = None
    custom_row_splits: tuple[int, ...] | None = None
    max_aspect_stretch: float = 1.45
    beam_splice_mid: tuple[float, float] | None = None
    taper_right_px: int = 0
    beam_variant_parent: tuple[str, str, tuple[str, ...]] | None = None
    video_frames: tuple[int, ...] | None = None
    video_fps: int = 24
    video_floor: float = 0.08
    video_erode: float = 0.16
    video_erode_pow: float = 1.5
    video_tail_fade: int = 0
    value_ramp: tuple[tuple[float, tuple[int, int, int]], ...] | None = None
    ramp_highlight: float = 0.0
    description: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


def extract_black_matte(image_path: Path, *, black_thresh: int = 26) -> np.ndarray:
    """Convert an RGB Flow sheet on #000000 (or existing transparent PNG) into binary-alpha RGBA."""
    img_rgba = np.array(Image.open(image_path).convert("RGBA"), dtype=np.uint8)
    # Preserve authentic pixel art that already carries genuine Alpha transparency (e.g. slash, omega_burst_ring).
    if (img_rgba[:, :, 3] < 255).any():
        mask = img_rgba[:, :, 3] >= 128
        out = np.zeros_like(img_rgba)
        out[mask, :3] = img_rgba[mask, :3]
        out[mask, 3] = 255
        return out

    rgb = img_rgba[:, :, :3]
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


def extract_video_black_frames(
    video_path: Path,
    frame_indices: tuple[int, ...],
    *,
    fps: int = 24,
    floor: float = 0.08,
    erode: float = 0.16,
    erode_pow: float = 1.5,
    tail_fade: int = 0,
) -> list[np.ndarray]:
    """Decode sampled frames from a black-bg video into jitter-free binary-alpha RGBA crops."""
    if not frame_indices:
        raise ValueError(f"{video_path}: video_frames must be non-empty")
    ffmpeg_exe = shutil.which("ffmpeg")
    if not ffmpeg_exe:
        raise RuntimeError("ffmpeg is required to extract video FX flipbooks")

    work = ROOT / "reports"
    if work.resolve() != work:
        raise ValueError(f"Unexpected extraction directory: {work}")
    with tempfile.TemporaryDirectory(dir=work, prefix="fx_vid_") as tmpdir:
        out_pat = str(Path(tmpdir) / "f_%04d.png")
        subprocess.run(
            [ffmpeg_exe, "-loglevel", "error", "-i", str(video_path), "-vf", f"fps={int(fps)}", out_pat],
            check=True,
        )
        decoded = sorted(Path(tmpdir).glob("f_*.png"))
        if not decoded:
            raise ValueError(f"{video_path}: ffmpeg decoded 0 frames")

        sampled_rgbs: list[np.ndarray] = []
        for idx in frame_indices:
            clamped = max(0, min(len(decoded) - 1, int(idx)))
            sampled_rgbs.append(np.array(Image.open(decoded[clamped]).convert("RGB"), dtype=np.uint8))

    total = len(sampled_rgbs)
    keyed: list[np.ndarray] = []
    bboxes: list[tuple[int, int, int, int]] = []
    for k, rgb in enumerate(sampled_rgbs):
        t = k / max(1, total - 1)
        lum = (0.30 * rgb[:, :, 0] + 0.55 * rgb[:, :, 1] + 0.15 * rgb[:, :, 2]) / 255.0
        maxc = rgb.max(axis=2).astype(np.float32) / 255.0
        strength = np.maximum(lum, 0.85 * maxc)
        density = np.clip((strength - float(floor)) / max(1e-4, 1.0 - float(floor)), 0.0, 1.0)

        thresh = (0.02 + float(erode) * (t ** float(erode_pow))) if total > 1 else 0.02
        eroded = np.clip((density - thresh) / max(1e-4, 1.0 - thresh), 0.0, 1.0)
        if tail_fade > 0 and total > 1 and k >= total - tail_fade:
            eroded = eroded * float(total - 1 - k) / float(tail_fade)

        mask = eroded >= 0.5
        out_rgb = rgb.astype(np.float32)
        cmax = rgb.max(axis=2)
        scale = np.where((cmax > 0) & (cmax < 96), np.minimum(2.4, 96.0 / np.maximum(cmax, 1.0)), 1.0)
        out_rgb = np.clip(out_rgb * scale[..., None], 0.0, 255.0).astype(np.uint8)
        alpha = np.where(mask, 255, 0).astype(np.uint8)
        frame_rgba = np.dstack([out_rgb, alpha])
        frame_rgba[~mask, :] = 0
        keyed.append(frame_rgba)

        ys, xs = np.nonzero(mask)
        if len(xs) > 0:
            bboxes.append((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))

    if bboxes:
        h, w = keyed[0].shape[:2]
        pad = 2
        ux0 = max(0, min(b[0] for b in bboxes) - pad)
        uy0 = max(0, min(b[1] for b in bboxes) - pad)
        ux1 = min(w, max(b[2] for b in bboxes) + pad)
        uy1 = min(h, max(b[3] for b in bboxes) + pad)
        keyed = [fr[uy0:uy1, ux0:ux1].copy() for fr in keyed]
    return keyed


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


def _compose_twin_slash_frames(frames4: list[np.ndarray], cw: int, ch: int, ax: int, ay: int) -> list[np.ndarray]:
    """Compose staggered dual Ultra-Slash discs strictly keeping both inner holes 0px clear."""
    out_frames: list[np.ndarray] = []
    for idx in range(4):
        canvas = np.zeros((ch, cw, 4), dtype=np.uint8)
        f_a = frames4[idx % len(frames4)]
        f_b = frames4[(idx + 2) % len(frames4)]
        # Place disc A upper-right (ax+17, ay-11), disc B lower-left (ax-13, ay+11) with subtle ice-cyan tint.
        for src, ox, oy in ((f_a, ax + 17 - f_a.shape[1] // 2, ay - 11 - f_a.shape[0] // 2),
                            (f_b, ax - 13 - f_b.shape[1] // 2, ay + 11 - f_b.shape[0] // 2)):
            for sy in range(src.shape[0]):
                dy = oy + sy
                if dy < 0 or dy >= ch:
                    continue
                for sx in range(src.shape[1]):
                    dx = ox + sx
                    if 0 <= dx < cw and src[sy, sx, 3] > 0:
                        canvas[dy, dx] = src[sy, sx]
        # Crisp 1px speed trails behind each spinning sawtooth (strictly outside both discs).
        for cx, cy in ((ax + 17, ay - 11), (ax - 13, ay + 11)):
            for ty, tx0, tx1, col in (
                (cy - 2, cx - 32, cx - 22, (140, 215, 255, 255)),
                (cy, cx - 30, cx - 21, (255, 255, 255, 255)),
                (cy + 2, cx - 28, cx - 20, (110, 190, 255, 255)),
            ):
                if 2 <= ty < ch - 2:
                    for tx in range(max(2, tx0), min(cw - 2, tx1)):
                        canvas[ty, tx] = col
        out_frames.append(canvas)
    return out_frames


def _compose_slash_trail_frames(frames4: list[np.ndarray], cw: int, ch: int, ax: int, ay: int) -> list[np.ndarray]:
    """Extract sleek outer razor arcs from original Ultra-Slash frames for motion wakes."""
    out_frames: list[np.ndarray] = []
    for idx in range(4):
        canvas = np.zeros((ch, cw, 4), dtype=np.uint8)
        src = frames4[idx % len(frames4)]
        # Keep sweeping outer teeth left of disc center to form crisp hollow wake streaks.
        crop, _, _ = _crop_alpha(src)
        nw = max(16, int(round(crop.shape[1] * 0.85)))
        nh = max(8, int(round(crop.shape[0] * 0.85)))
        res = _resize_binary_rgba(crop, nw, nh)
        res[:, nw // 2 :, :] = 0
        canvas = _blit_into_cell(res, cw, ch, max(4, ax - nw // 2 - 4), ay - nh // 2)
        out_frames.append(canvas)
    return out_frames


def _compose_ring_half_frames(frames4: list[np.ndarray], cw: int, ch: int, ax: int, ay: int, *, is_front: bool) -> list[np.ndarray]:
    """Split Catch Ring frames into torso-height rising front/back halves (matches animation height)."""
    out_frames: list[np.ndarray] = []
    for idx in range(4):
        prog = idx / 3.0
        y_center = int(round(ay - 44 - prog * 58))
        src = frames4[idx % len(frames4)]
        crop, _, _ = _crop_alpha(src)
        # Squash vertically to perspective oval (~76x22) at chest/palm height.
        res = _resize_binary_rgba(crop, 76, 22)
        if is_front:
            res[:10, :, :] = 0
        else:
            res[12:, :, :] = 0
        canvas = _blit_into_cell(res, cw, ch, ax - 38, y_center - 11)
        out_frames.append(canvas)
    return out_frames


def slice_sheet(rgba: np.ndarray, spec: EffectSpec) -> list[np.ndarray]:
    """Slice extracted RGBA spritesheet into ordered individual frame arrays."""
    layout = spec.layout
    h, w, _ = rgba.shape
    mask = rgba[:, :, 3] > 0
    if layout == "1x1":
        return [rgba]
    if layout == "atlas_4":
        fw = w // 4
        return [rgba[:, i * fw : (i + 1) * fw] for i in range(4)]
    if layout == "twin_slash":
        fw = w // 4
        return _compose_twin_slash_frames([rgba[:, i * fw : (i + 1) * fw] for i in range(4)], spec.cell[0], spec.cell[1], spec.anchor[0], spec.anchor[1])
    if layout == "slash_trail":
        fw = w // 4
        return _compose_slash_trail_frames([rgba[:, i * fw : (i + 1) * fw] for i in range(4)], spec.cell[0], spec.cell[1], spec.anchor[0], spec.anchor[1])
    if layout in ("ring_half_back", "ring_half_front"):
        row_spans = _valley_splits(mask.sum(axis=1), 2)
        frames4: list[np.ndarray] = []
        for y0, y1 in row_spans:
            band = rgba[y0:y1, :]
            col_spans = _valley_splits((band[:, :, 3] > 0).sum(axis=0), 2)
            for x0, x1 in col_spans:
                frames4.append(band[:, x0:x1])
        return _compose_ring_half_frames(frames4, spec.cell[0], spec.cell[1], spec.anchor[0], spec.anchor[1], is_front=(layout == "ring_half_front"))
    if layout == "1x4":
        spans = _valley_splits(mask.sum(axis=0), 4)
        return [rgba[:, x0:x1] for x0, x1 in spans]
    if layout == "4x1":
        if spec.custom_row_splits is not None and len(spec.custom_row_splits) == 5:
            rs = spec.custom_row_splits
            return [rgba[rs[i] : rs[i + 1], :] for i in range(4)]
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


def _splice_beam_mid(rgba: np.ndarray, a: float, b: float) -> np.ndarray:
    """Excise middle shaft band [a..b] of a beam while smoothly blending left muzzle and right spearhead."""
    crop, _, _ = _crop_alpha(rgba)
    ch, cw, _ = crop.shape
    if cw < 64 or b <= a or a <= 0.05 or b >= 0.95:
        return rgba
    cut0 = int(round(cw * a))
    cut1 = int(round(cw * b))
    ov = min(14, max(4, cut0 // 4), max(4, (cw - cut1) // 4))
    if cut0 + ov > cw or cut1 - ov < 0 or cut0 - ov < 0:
        return rgba
    left_main = crop[:, :cut0]
    left_ov = crop[:, cut0 : cut0 + ov].astype(np.float32)
    right_ov_raw = crop[:, cut1 - ov : cut1]
    right_main_raw = crop[:, cut1:]
    # Align vertical shaft core across the splice so slight arc waves connect cleanly.
    _, lcy = _core_centroid(crop[:, max(0, cut0 - 12) : cut0 + 4])
    _, rcy = _core_centroid(crop[:, max(0, cut1 - 4) : min(cw, cut1 + 12)])
    dy = max(-8, min(8, int(round(lcy - rcy))))
    right_full = np.hstack([right_ov_raw, right_main_raw])
    if dy != 0:
        shifted = np.zeros_like(right_full)
        if dy > 0:
            shifted[dy:, :] = right_full[:-dy, :]
        else:
            shifted[:dy, :] = right_full[-dy:, :]
        right_full = shifted
    right_ov = right_full[:, :ov].astype(np.float32)
    right_main = right_full[:, ov:]

    seam = np.zeros((ch, ov, 4), dtype=np.uint8)
    for ix in range(ov):
        t = (ix + 0.5) / float(ov)
        la = left_ov[:, ix, 3] > 0
        ra = right_ov[:, ix, 3] > 0
        both = la & ra
        only_l = la & ~ra
        only_r = ra & ~la
        col_rgb = np.zeros((ch, 3), dtype=np.float32)
        if both.any():
            col_rgb[both] = left_ov[both, ix, :3] * (1.0 - t) + right_ov[both, ix, :3] * t
        if only_l.any() and t < 0.72:
            col_rgb[only_l] = left_ov[only_l, ix, :3]
        if only_r.any() and t > 0.28:
            col_rgb[only_r] = right_ov[only_r, ix, :3]
        vis = both | (only_l & (t < 0.72)) | (only_r & (t > 0.28))
        seam[vis, ix, :3] = np.clip(col_rgb[vis], 0.0, 255.0).astype(np.uint8)
        seam[vis, ix, 3] = 255
    return np.hstack([left_main, seam, right_main])


def _taper_right_edge(rgba: np.ndarray, taper_px: int) -> np.ndarray:
    """Sculpt a clean jagged pixel spearhead on frames whose content clipped against the right edge."""
    if taper_px <= 0:
        return rgba
    ys, xs = np.nonzero(rgba[:, :, 3] > 0)
    if len(xs) == 0 or int(xs.max()) < rgba.shape[1] - 3:
        return rgba
    out = rgba.copy()
    max_x = int(xs.max())
    x_start = max(0, max_x - int(taper_px))
    mid_slice = out[:, max(0, x_start - 16) : max_x + 1]
    _, cy = _core_centroid(mid_slice)
    vis_y = ys[xs >= max(0, x_start - 16)]
    hh = max(12.0, ((int(vis_y.max()) - int(vis_y.min())) * 0.52) if len(vis_y) else (out.shape[0] * 0.35))
    h = out.shape[0]
    y_idx = np.arange(h, dtype=np.float32)
    dist = np.abs(y_idx - cy)
    for x in range(x_start, max_x + 1):
        t = (x - x_start) / float(max(1, max_x - x_start))
        jag = (((x * 19 + np.arange(h) * 37) % 11) - 5) * (0.9 * (1.0 - t))
        allow_r = max(1.5, hh * (1.0 - t ** 0.88)) + jag
        kill = dist > allow_r
        if t > 0.84:
            # Break outermost pixels cleanly into a razor tip.
            kill = kill | ((dist > max(1.0, (1.0 - t) * 14.0)) & (((x + np.arange(h)) % 2) == 0))
        out[kill, x, :] = 0
    return out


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


def _apply_value_ramp(
    rgba: np.ndarray,
    *,
    value_ramp: tuple[tuple[float, tuple[int, int, int]], ...],
    highlight: float = 0.0,
) -> np.ndarray:
    """Remap foreground luminance onto a 4-step dark-rim -> saturated -> bright -> hot-core ramp."""
    if not value_ramp:
        return rgba
    stops = sorted(value_ramp, key=lambda item: float(item[0]))
    ks = [float(k) for k, _ in stops]
    cols = [c for _, c in stops]

    out = rgba.copy()
    mask = out[:, :, 3] > 0
    if not mask.any():
        return out
    rgb_f = out[:, :, :3].astype(np.float32)
    lum = (0.30 * rgb_f[:, :, 0] + 0.55 * rgb_f[:, :, 1] + 0.15 * rgb_f[:, :, 2]) / 255.0
    mapped = np.stack(
        [np.interp(lum, ks, [float(c[ch]) for c in cols]) for ch in range(3)],
        axis=-1,
    )
    if highlight > 0.0:
        blur_lum = cv2.GaussianBlur(lum.astype(np.float32), (0, 0), sigmaX=1.6)
        hp = np.clip((lum - blur_lum) * float(highlight), 0.0, 1.0)[..., None]
        hot = np.array(cols[-1], dtype=np.float32)[None, None, :]
        mapped = mapped * (1.0 - hp) + hot * hp

    out[mask, :3] = np.clip(np.rint(mapped[mask]), 0, 255).astype(np.uint8)
    out[~mask, :] = 0
    return out


def audit_fx_atlas(
    atlas_rgba: np.ndarray,
    rects: list[list[int]],
    *,
    spec: EffectSpec | None = None,
) -> dict[str, Any]:
    """Run vfx-review anti-plain luminance/timing/gate checks on a binary-alpha FX atlas."""
    alphas = set(int(v) for v in np.unique(atlas_rgba[:, :, 3]))
    fg_all = atlas_rgba[atlas_rgba[:, :, 3] > 0][:, :3]
    unique_colors = int(len(np.unique(fg_all, axis=0))) if len(fg_all) else 0

    flags: list[str] = []
    if not alphas.issubset({0, 255}):
        flags.append("non_binary_alpha")
    if unique_colors > 32:
        flags.append("palette_over_32")
    if 0 < unique_colors <= 6:
        flags.append("low_color_plain")

    frame_stats: list[dict[str, float | int]] = []
    pink_px_total = 0
    border_touches = 0
    is_beam_fit = bool(spec and spec.fit in ("left_beam", "diag_tl_beam", "diag_bl_beam"))

    for rx, ry, rw, rh in rects:
        cell = atlas_rgba[ry : ry + rh, rx : rx + rw]
        a = cell[:, :, 3] > 0
        area = int(a.sum())
        if area == 0:
            frame_stats.append({"area": 0, "hot_ratio": 0.0, "sat_mid_ratio": 0.0, "white_desat_ratio": 0.0})
            continue
        rgb = cell[a][:, :3].astype(np.float32)
        cmax = rgb.max(axis=1)
        cmin = rgb.min(axis=1)
        lum = (0.30 * rgb[:, 0] + 0.55 * rgb[:, 1] + 0.15 * rgb[:, 2]) / 255.0
        sat = np.where(cmax > 0, (cmax - cmin) / np.maximum(cmax, 1.0), 0.0)
        hot_ratio = float(((lum >= 0.85) & (cmin >= 180.0)).mean())
        sat_mid_ratio = float(((sat >= 0.45) & (lum >= 0.25) & (lum <= 0.85)).mean())
        white_desat_ratio = float(((lum >= 0.94) & (sat < 0.15)).mean())
        frame_stats.append({
            "area": area,
            "hot_ratio": hot_ratio,
            "sat_mid_ratio": sat_mid_ratio,
            "white_desat_ratio": white_desat_ratio,
        })
        pink_px_total += int(((rgb[:, 0] > 180) & (rgb[:, 2] > 140) & (rgb[:, 1] < 120)).sum())
        if not is_beam_fit and (a[0, :].any() or a[-1, :].any() or a[:, 0].any() or a[:, -1].any()):
            border_touches += 1

    n_frames = len(frame_stats)
    areas = [int(s["area"]) for s in frame_stats]
    peak_area = max(areas) if areas else 0
    peak_idx = int(np.argmax(areas)) if areas else 0
    peak_hot = max((float(s["hot_ratio"]) for s in frame_stats), default=0.0)
    peak_sat_mid = float(frame_stats[peak_idx]["sat_mid_ratio"]) if frame_stats else 0.0
    max_sat_mid = max((float(s["sat_mid_ratio"]) for s in frame_stats), default=0.0)

    if peak_area > 0 and peak_hot < 0.005:
        flags.append("no_white_hot_core")
    if peak_area > 0 and max(peak_sat_mid, max_sat_mid) < 0.15:
        flags.append("washed_out")
    blown_frames = sum(1 for s in frame_stats if float(s["white_desat_ratio"]) > 0.35)
    if blown_frames > 2 and n_frames > 0 and (blown_frames / n_frames) > 0.5:
        flags.append("blown_out")

    is_hit_or_burst = bool(spec and (spec.target_registry in ("impact", "both") or "hit" in spec.id or "burst" in spec.id))
    white_flash_frames = sum(1 for s in frame_stats if float(s["hot_ratio"]) >= 0.25 or float(s["white_desat_ratio"]) >= 0.25)
    if is_hit_or_burst and n_frames >= 4 and white_flash_frames > max(5, int(0.4 * n_frames)):
        flags.append("lingering_flash")

    is_fire = bool(spec and any(k in f"{spec.id} {spec.description}".lower() for k in ("fire", "flame", "burn", "dynamite", "blaze")))
    if is_fire and len(fg_all) > 0 and (pink_px_total / max(1, len(fg_all))) > 0.02:
        flags.append("pink_fire")

    if n_frames >= 4 and peak_area > 0:
        tail_start = max(1, int(round(n_frames * 0.65)))
        if max(areas[tail_start:]) < 0.05 * peak_area:
            flags.append("dead_tail")
        if spec and not spec.loop and not is_beam_fit and areas[-1] > 0.85 * peak_area:
            flags.append("cut_off")

    if border_touches > 0:
        flags.append("border_bleed")

    return {
        "colors": unique_colors,
        "frames": n_frames,
        "peak_area": peak_area,
        "peak_hot_ratio": round(peak_hot, 4),
        "peak_sat_mid_ratio": round(max(peak_sat_mid, max_sat_mid), 4),
        "blown_frames": blown_frames,
        "flags": flags,
    }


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

    if spec.fit == "presized":
        for rf in raw_frames:
            fitted.append(_blit_into_cell(rf, cw, ch, 0, 0))
        return fitted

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
        avail_w = max(16, cw - ax - 6)
        scale = min(avail_w / max(1.0, max_w), (ch - 8) / max(1.0, max_h)) * spec.scale_mult
        for crop, _, _ in crops:
            nw = max(1, int(round(crop.shape[1] * scale)))
            nh = max(1, int(round(crop.shape[0] * scale)))
            res = _resize_binary_rgba(crop, nw, nh)
            # Keep >=75% projectile silhouette ahead of anchor ax.
            dx = max(2, ax - min(10, nw // 8))
            dy = ay - nh // 2
            fitted.append(_blit_into_cell(res, cw, ch, dx, dy))

    elif spec.fit == "left_beam":
        # Stretch beam shaft horizontally cleanly to reach limit while capping vertical/horizontal distortion.
        max_w = max(c.shape[1] for c, _, _ in crops)
        max_h = max(c.shape[0] for c, _, _ in crops)
        dx = 0 if ax == 0 else max(2, ax - 10)
        if spec.max_beam_reach is not None:
            end_x = min(cw - 3, ax + int(spec.max_beam_reach) + 1)
        elif ax == 0:
            end_x = cw
        else:
            end_x = cw - 3
        target_w = max(32, end_x - dx)
        scale_x = target_w / max(1.0, max_w)
        scale_y = min((ch - 8) / max(1.0, max_h), 1.0, scale_x * spec.max_aspect_stretch) * spec.scale_mult
        for crop, _, _ in crops:
            nh = max(1, min(ch - 6, int(round(crop.shape[0] * scale_y))))
            res = _resize_binary_rgba(crop, target_w, nh)
            # Align left column bright vertical center right onto ay so muzzle sits on hand!
            left_slice = res[:, : min(24, target_w)]
            _, lcy = _core_centroid(left_slice)
            dy = int(round(ay - lcy))
            dy = max(3, min(ch - nh - 3, dy))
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

    elif spec.fit == "diag_bl_beam":
        max_w = max(c.shape[1] for c, _, _ in crops)
        max_h = max(c.shape[0] for c, _, _ in crops)
        avail_w = max(32, cw - ax - 6)
        avail_h = max(32, ay - 6)
        scale = min(avail_w / max(1.0, max_w), avail_h / max(1.0, max_h)) * spec.scale_mult
        for crop, _, _ in crops:
            nw = max(1, int(round(crop.shape[1] * scale)))
            nh = max(1, int(round(crop.shape[0] * scale)))
            res = _resize_binary_rgba(crop, nw, nh)
            # Anchor near bottom-left tail (mx, my) onto (ax, ay) so full beam fires up-right.
            vy, vx = np.nonzero(res[:, :, 3] > 0)
            if len(vx) > 0:
                bl_mask = (vx <= vx.min() + 16) & (vy >= vy.max() - 16)
                mx = int(np.median(vx[bl_mask])) if bl_mask.any() else int(vx.min())
                my = int(np.median(vy[bl_mask])) if bl_mask.any() else int(vy.max())
            else:
                mx, my = 4, nh - 4
            cell = _blit_into_cell(res, cw, ch, ax - mx, ay - my)
            if not _has_pixel_near(cell, ax, ay, radius=2):
                cv2.circle(cell, (ax, ay), 3, (255, 255, 255, 255), thickness=-1)
            fitted.append(cell)

    elif spec.fit == "barrier":
        max_w = max(c.shape[1] for c, _, _ in crops)
        max_h = max(c.shape[0] for c, _, _ in crops)
        if spec.barrier_bounds is not None:
            rx0, ry0, rw, rh = spec.barrier_bounds
            bx0, by0 = ax + rx0, ay + ry0
            for crop, _, _ in crops:
                res = _resize_binary_rgba(crop, rw, rh)
                fitted.append(_blit_into_cell(res, cw, ch, bx0, by0))
        else:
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


def build_effect(spec: EffectSpec, sheet_cache: dict[tuple[Any, ...], list[np.ndarray]]) -> tuple[Image.Image, dict[str, Any]]:
    """Build deterministic atlas PNG and registry metadata entry for `spec`."""
    raw_path = (ROOT / spec.source_path) if spec.source_path else _resolve_flow_path(spec.flow_key)
    cache_key = (
        str(raw_path),
        spec.layout,
        spec.black_thresh,
        spec.custom_row_splits,
        spec.cell if spec.layout in ("twin_slash", "slash_trail", "ring_half_back", "ring_half_front") else None,
        spec.anchor if spec.layout in ("twin_slash", "slash_trail", "ring_half_back", "ring_half_front") else None,
        spec.video_frames,
        spec.video_fps,
        spec.video_floor,
        spec.video_erode,
        spec.video_erode_pow,
        spec.video_tail_fade,
    )
    if cache_key not in sheet_cache:
        if spec.video_frames is not None and raw_path.suffix.lower() in (".mp4", ".mov", ".webm"):
            sheet_cache[cache_key] = extract_video_black_frames(
                raw_path,
                spec.video_frames,
                fps=spec.video_fps,
                floor=spec.video_floor,
                erode=spec.video_erode,
                erode_pow=spec.video_erode_pow,
                tail_fade=spec.video_tail_fade,
            )
        else:
            rgba = extract_black_matte(raw_path, black_thresh=spec.black_thresh)
            sheet_cache[cache_key] = slice_sheet(rgba, spec)

    raw_frames = sheet_cache[cache_key]
    if spec.beam_splice_mid is not None:
        a_mid, b_mid = spec.beam_splice_mid
        raw_frames = [_splice_beam_mid(f, a_mid, b_mid) for f in raw_frames]
    if spec.taper_right_px > 0:
        raw_frames = [_taper_right_edge(f, spec.taper_right_px) for f in raw_frames]
    if abs(spec.rotate_deg) >= 1e-3:
        raw_frames = [_rotate_binary_rgba(f, spec.rotate_deg) for f in raw_frames]
    base_fitted = fit_sequence(raw_frames, spec)

    graded = [
        _apply_value_ramp(
            _apply_palette_grade(
                f,
                hue_shift_deg=spec.hue_shift_deg,
                sat_scale=spec.sat_scale,
                val_scale=spec.val_scale,
                tint_rgb=spec.tint_rgb,
                tint_strength=spec.tint_strength,
            ),
            value_ramp=spec.value_ramp,
            highlight=spec.ramp_highlight,
        )
        if spec.value_ramp is not None
        else _apply_palette_grade(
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
            spec.exclude_fighter,
            spec.exclude_fighter_clips,
            cell_w=cw,
            cell_h=ch,
            anchor_x=ax,
            anchor_y=ay,
            policy_offset=spec.exclude_policy_offset,
            clearance_px=spec.exclude_clearance_px,
        )
    hollow_mask: np.ndarray | None = None
    if spec.inner_hollow_ellipse is not None:
        rx_h, ry_h = spec.inner_hollow_ellipse
        yy, xx = np.mgrid[0:ch, 0:cw]
        hollow_mask = (((xx - ax) / float(rx_h)) ** 2 + ((yy - ay) / float(ry_h)) ** 2) <= 1.0

    fmap = spec.frame_map if spec.frame_map is not None else list(range(len(graded)))
    xforms = spec.frame_transforms if spec.frame_transforms is not None else [{} for _ in fmap]
    if len(xforms) != len(fmap):
        raise ValueError(f"{spec.id}: frame_transforms length {len(xforms)} != frame_map {len(fmap)}")

    # Deduplicate physical transformed frames so atlas stays compact even for 48-tick beams!
    tile_index: dict[tuple[int, str], int] = {}
    tiles: list[np.ndarray] = []
    rects: list[list[int]] = []
    for base_idx, xf in zip(fmap, xforms):
        key = (base_idx, json.dumps(xf, sort_keys=True))
        if key not in tile_index:
            built = _apply_transform(graded[base_idx], cell_w=cw, cell_h=ch, anchor_x=ax, anchor_y=ay, transform=xf)
            if hollow_mask is not None:
                built[hollow_mask] = 0
            if excl_mask is not None:
                built[excl_mask] = 0
                vis = (built[:, :, 3] > 0).astype(np.uint8)
                n_lbl, lbls, stats, _ = cv2.connectedComponentsWithStats(vis, connectivity=8)
                for lbl in range(1, n_lbl):
                    if stats[lbl, cv2.CC_STAT_AREA] <= 3:
                        built[lbls == lbl] = 0
            if (spec.full_frame or spec.emission_anchor) and not _has_pixel_near(built, ax, ay, radius=2) and spec.fit in ("left_beam", "diag_tl_beam", "diag_bl_beam"):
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

    src_rel = str(raw_path.relative_to(ROOT))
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
        "source": src_rel,
        "source_kind": "pixelized_curated_fx",
        "art_source": "Curated Original & Google Flow FX",
        "license": "MIT",
        "orientation": "authored",
        "frame_boxes": frame_boxes,
    }
    if spec.dedicated_to:
        entry["dedicated_to"] = spec.dedicated_to
    if spec.target_registry in ("impact", "both"):
        entry["layer"] = "hit"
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


def _beam_sequence_spec(
    total: int,
    *,
    lead_ratios: list[float],
    tail_count: int,
    rows: tuple[int, ...] = (0, 1, 2, 3),
) -> tuple[list[int], list[dict[str, Any]]]:
    sustain = max(0, total - len(lead_ratios) - tail_count)
    n_rows = len(rows)
    tail_rows = [rows[-(1 + (i % min(2, n_rows)))] for i in range(tail_count)]
    fmap = [rows[i % n_rows] for i in range(len(lead_ratios))] + [rows[i % n_rows] for i in range(sustain)] + tail_rows
    xfs: list[dict[str, Any]] = [{"crop_left_ratio": r} for r in lead_ratios] + [{} for _ in range(sustain)]
    for t in range(tail_count):
        k = (t + 1) / max(1, tail_count)
        xfs.append({"thin_y": round(max(0.38, 1.0 - 0.58 * k), 2), "fade_keep": round(max(0.32, 1.0 - 0.65 * k), 2)})
    return fmap, xfs


def specs_catalog() -> list[EffectSpec]:
    """Declarative catalog of ALL unified shared melee/crush FX + Zoffy/Ultraman/Zetton & roster beam FX."""
    beam36_map, beam36_xf = _beam_sequence_spec(36, lead_ratios=[0.50, 0.50, 0.84, 0.84], tail_count=4)
    beam26_no2_map, beam26_no2_xf = _beam_sequence_spec(26, lead_ratios=[0.56, 0.86], tail_count=4, rows=(0, 1, 3))
    beam10_map, beam10_xf = _beam_sequence_spec(10, lead_ratios=[0.58, 0.88], tail_count=2)
    beam48_map, beam48_xf = _beam_sequence_spec(48, lead_ratios=[0.38, 0.68, 0.88], tail_count=5)
    beam32_map, beam32_xf = _beam_sequence_spec(32, lead_ratios=[0.48, 0.78], tail_count=5)
    beam28_map, beam28_xf = _beam_sequence_spec(28, lead_ratios=[0.45, 0.78], tail_count=5)
    catch12_map = [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3]
    catch12_xf: list[dict[str, Any]] = [
        {"crop_left_ratio": round(0.28 + 0.72 * min(1.0, i / 7.0), 2)} if i < 7 else ({} if i < 11 else {"fade_keep": 0.72})
        for i in range(12)
    ]

    diag8_map = [0, 1, 2, 2, 2, 1, 3, 3]
    diag8_xf: list[dict[str, Any]] = [{} for _ in range(8)]

    beam8_map, beam8_xf = _beam_sequence_spec(8, lead_ratios=[0.56, 0.88], tail_count=2)
    burst8_map = [0, 1, 1, 2, 2, 3, 3, 3]
    burst8_xf: list[dict[str, Any]] = [
        {"scale": 0.72}, {"scale": 0.88}, {}, {"scale": 0.94},
        {}, {"scale": 0.94}, {"fade_keep": 0.66}, {"fade_keep": 0.38},
    ]
    start6_map = [0, 1, 2, 2, 3, 3]
    start6_xf: list[dict[str, Any]] = [
        {"scale": 0.82}, {}, {"scale": 1.04}, {"fade_keep": 0.82}, {"fade_keep": 0.62}, {"fade_keep": 0.38},
    ]

    jack_specium_ramp = (
        (0.0, (22, 72, 165)),
        (0.35, (36, 158, 245)),
        (0.72, (125, 228, 255)),
        (1.0, (242, 252, 255)),
    )
    jack_bracelet_ramp = (
        (0.0, (24, 68, 158)),
        (0.38, (48, 172, 248)),
        (0.76, (250, 212, 88)),
        (1.0, (255, 250, 228)),
    )
    jack_fog_ramp = (
        (0.0, (26, 86, 152)),
        (0.38, (54, 186, 224)),
        (0.75, (152, 242, 248)),
        (1.0, (244, 254, 255)),
    )
    jack_fog_hit_ramp = (
        (0.0, (20, 74, 142)),
        (0.54, (42, 168, 214)),
        (0.88, (106, 220, 238)),
        (1.0, (244, 254, 255)),
    )
    jack_cross_ramp = (
        (0.0, (28, 72, 180)),
        (0.45, (56, 184, 255)),
        (0.80, (255, 212, 72)),
        (1.0, (255, 252, 235)),
    )

    father_warm_gold_ramp = (
        (0.0, (176, 52, 12)),
        (0.36, (242, 148, 28)),
        (0.74, (255, 218, 86)),
        (1.0, (255, 252, 226)),
    )
    father_crescent_ramp = (
        (0.0, (186, 44, 18)),
        (0.38, (248, 162, 54)),
        (0.75, (255, 232, 138)),
        (1.0, (255, 254, 236)),
    )
    father_array_ramp = (
        (0.0, (148, 88, 16)),
        (0.36, (238, 178, 36)),
        (0.74, (255, 236, 126)),
        (1.0, (255, 255, 242)),
    )
    father_barrier_ramp = (
        (0.0, (142, 84, 22)),
        (0.38, (232, 172, 56)),
        (0.76, (255, 228, 136)),
        (1.0, (255, 254, 240)),
    )
    jack_cinerama_ramp = (
        (0.0, (172, 48, 8)),
        (0.36, (242, 132, 18)),
        (0.74, (255, 214, 64)),
        (1.0, (255, 250, 218)),
    )
    ace_prism_ramp = (
        (0.0, (20, 74, 172)),
        (0.36, (44, 182, 248)),
        (0.74, (148, 244, 252)),
        (1.0, (248, 254, 255)),
    )
    ace_guillotine_ramp = (
        (0.0, (124, 16, 36)),
        (0.48, (214, 46, 68)),
        (0.84, (248, 166, 52)),
        (1.0, (255, 246, 212)),
    )
    ace_multi_cut_ramp = (
        (0.0, (18, 60, 152)),
        (0.48, (32, 146, 228)),
        (0.84, (96, 224, 248)),
        (1.0, (252, 250, 232)),
    )
    taro_prism_ramp = (
        (0.0, (24, 92, 168)),
        (0.44, (36, 178, 184)),
        (0.82, (238, 192, 54)),
        (1.0, (254, 250, 232)),
    )
    taro_blaze_ramp = (
        (0.0, (128, 18, 28)),
        (0.46, (224, 62, 34)),
        (0.78, (255, 194, 72)),
        (1.0, (255, 250, 224)),
    )
    taro_slice_ramp = (
        (0.0, (16, 62, 152)),
        (0.48, (32, 154, 224)),
        (0.84, (86, 224, 242)),
        (1.0, (250, 252, 236)),
    )

    xf_8_charge = [
        {"scale": 0.42}, {"scale": 0.56}, {"scale": 0.70}, {"scale": 0.84},
        {"scale": 0.96}, {"scale": 1.00}, {"scale": 0.92}, {"scale": 0.82},
    ]
    xf_12_charge = [
        {"scale": 0.38}, {"scale": 0.48}, {"scale": 0.58}, {"scale": 0.68},
        {"scale": 0.78}, {"scale": 0.88}, {"scale": 0.96}, {"scale": 1.00},
        {"scale": 0.95}, {"scale": 1.00}, {"scale": 0.90}, {"scale": 0.84},
    ]
    q_start_xf = [
        {"scale": 0.86, "fade_keep": 0.45}, {"scale": 0.89, "fade_keep": 0.56},
        {"scale": 0.91, "fade_keep": 0.66}, {"scale": 0.93, "fade_keep": 0.74},
        {"scale": 0.95, "fade_keep": 0.82}, {"scale": 0.96, "fade_keep": 0.88},
        {"scale": 0.98, "fade_keep": 0.94}, {"scale": 0.99, "fade_keep": 0.97},
        {"scale": 1.00, "fade_keep": 1.00},
    ]
    q_loop_xf = [
        {"scale": 0.97, "shift_y": 0}, {"scale": 0.99, "shift_y": -1},
        {"scale": 1.01, "shift_y": -2}, {"scale": 1.03, "shift_y": -1},
        {"scale": 1.02, "shift_y": -2, "flip_h": True}, {"scale": 1.00, "shift_y": -1, "flip_h": True},
        {"scale": 0.98, "shift_y": 1, "flip_h": True}, {"scale": 0.99, "shift_y": 0, "flip_h": True},
        {"scale": 1.01, "shift_y": -1}, {"scale": 1.03, "shift_y": -2},
        {"scale": 1.00, "shift_y": 0}, {"scale": 0.98, "shift_y": 1},
    ]
    q_stop_xf = [
        {"scale": 1.00, "fade_keep": 0.95}, {"scale": 1.01, "fade_keep": 0.88},
        {"scale": 1.02, "fade_keep": 0.78}, {"scale": 1.03, "fade_keep": 0.70},
        {"scale": 1.04, "fade_keep": 0.62}, {"scale": 1.05, "fade_keep": 0.54},
        {"scale": 1.06, "fade_keep": 0.45}, {"scale": 1.06, "fade_keep": 0.36},
        {"scale": 1.07, "fade_keep": 0.30},
    ]

    return [
        # =====================================================================
        # A. UNIFIED SHARED MELEE, GUARD & CRUSH FX (All 30 Fighters & Kaiju)
        # =====================================================================
        EffectSpec(
            id="impact_feedback_light",
            texture="res://assets/fx/phase3/shared/impact_feedback_light/atlas.png",
            flow_key="shared_impact_light",
            source_path="art/shared/sources/e031808820ef38d9beab7dda96635ba3d8ca955a5604bf98ba74a6fb17e3ce25.png",
            layout="2x2", cell=(64, 64), anchor=(32, 32), fit="burst",
            ticks=[1, 2, 1, 1], loop=False, dedicated_to=None, target_registry="both",
            ordinary_melee_only=True, color_parameter=False, scale_mult=0.92,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="impact_feedback_heavy",
            texture="res://assets/fx/phase3/shared/impact_feedback_heavy/atlas.png",
            flow_key="shared_impact_heavy",
            source_path="art/shared/sources/8926c81ad312f463b560f783c9ea17c05d40962a39d8eeef3c5b8bf8f3c82bd8.png",
            layout="2x2", cell=(64, 64), anchor=(32, 32), fit="burst",
            ticks=[1, 2, 2, 1], loop=False, dedicated_to=None, target_registry="both",
            ordinary_melee_only=True, color_parameter=False, scale_mult=1.00,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="impact_feedback_crush",
            texture="res://assets/fx/phase3/shared/impact_feedback_crush/atlas.png",
            flow_key="shared_impact_crush",
            source_path="art/fighters/ultraman/flow-20261124/fx/melee_sparks/nb-1.jpg",
            layout="1x4", cell=(80, 80), anchor=(40, 40), fit="burst",
            ticks=[1, 2, 2, 2], loop=False, dedicated_to=None, target_registry="both",
            ordinary_melee_only=True, color_parameter=False, scale_mult=1.00,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="impact_light",
            texture="res://assets/fx/phase3/shared/impact_light/sprite-sheet-alpha.png",
            flow_key="shared_impact_light_fallback",
            source_path="art/shared/sources/e031808820ef38d9beab7dda96635ba3d8ca955a5604bf98ba74a6fb17e3ce25.png",
            layout="2x2", cell=(128, 128), anchor=(64, 64), fit="burst",
            ticks=2, loop=False, dedicated_to=None, target_registry="both",
            color_parameter=True, scale_mult=0.72, frame_map=[0, 1, 2],
        ),
        EffectSpec(
            id="impact_heavy",
            texture="res://assets/fx/phase3/shared/impact_heavy/sprite-sheet-alpha.png",
            flow_key="shared_impact_heavy_fallback",
            source_path="art/shared/sources/8926c81ad312f463b560f783c9ea17c05d40962a39d8eeef3c5b8bf8f3c82bd8.png",
            layout="2x2", cell=(128, 128), anchor=(64, 64), fit="burst",
            ticks=2, loop=False, dedicated_to=None, target_registry="both",
            color_parameter=True, scale_mult=0.80, frame_map=[0, 1, 2],
        ),
        EffectSpec(
            id="impact_guard",
            texture="res://assets/fx/phase3/shared/impact_light/variants/guard.png",
            flow_key="shared_impact_guard",
            source_path="art/shared/sources/a13f7e56927f3a2920a3cbc930499c4ca96a21f9f6dd640f9f58208ef2a2e73d.png",
            layout="2x2", cell=(128, 128), anchor=(64, 64), fit="burst",
            ticks=2, loop=False, dedicated_to=None, target_registry="both",
            color_parameter=True, scale_mult=0.78, frame_map=[0, 1, 2],
        ),
        EffectSpec(
            id="crush_charge_pulse",
            texture="res://assets/fx/phase3/shared/crush_charge_pulse/atlas.png",
            flow_key="crush_charge", layout="1x4", cell=(64, 64), anchor=(32, 32),
            fit="sequence_center", ticks=2, loop=False, dedicated_to=None, target_registry="both",
            color_parameter=True, scale_mult=0.82, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="crush_release_wave",
            texture="res://assets/fx/phase3/shared/crush_release_wave/atlas.png",
            flow_key="shared_crush_wave",
            source_path="art/fighters/ultraman/flow-20261124/fx/crush_wave/nb-1.jpg",
            layout="1x4", cell=(128, 104), anchor=(12, 52), fit="left_center",
            ticks=[2, 2, 2, 2, 2, 2], loop=False, dedicated_to=None, target_registry="both",
            color_parameter=False, black_thresh=24, palette_colors=28,
            tint_rgb=(255, 224, 150), tint_strength=0.45,
            frame_map=[0, 1, 1, 2, 2, 3],
            frame_transforms=[
                {"scale": 0.78}, {}, {"scale": 1.06}, {},
                {"scale": 1.04, "fade_keep": 0.72}, {"fade_keep": 0.48},
            ],
        ),

        # =====================================================================
        # B. SHARED SKILL FX
        # =====================================================================
        EffectSpec(
            id="beam_start",
            texture="res://assets/fx/phase3/shared/beam_start/sprite-sheet-alpha.png",
            flow_key="shared_beam_start",
            source_path="art/shared/sources/06a04648a3b1789ef9246afc29930c8bc48c5bb8d4dbe9393033270a7eb68185.png",
            layout="2x2", cell=(128, 128), anchor=(24, 64), fit="left_center",
            ticks=2, loop=False, dedicated_to=None, target_registry="both", color_parameter=True,
        ),
        EffectSpec(
            id="beam_hit",
            texture="res://assets/fx/phase3/shared/beam_hit/sprite-sheet-alpha.png",
            flow_key="explosion_blue", layout="1x4", cell=(64, 64), anchor=(32, 32),
            fit="burst", ticks=2, loop=False, dedicated_to=None, target_registry="both",
            color_parameter=True, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="special_arrow",
            texture="res://assets/fx/phase3/shared/arrow/atlas.png",
            flow_key="shared_arrow",
            source_path="art/shared/sources/e6096ad2cc8e0287ab5e8b1eda2528c1383d35f8e31cc49f75abf431788bbdc1.png",
            layout="2x2", cell=(80, 52), anchor=(16, 26), fit="left_center",
            ticks=3, loop=True, dedicated_to=None, color_parameter=True,
        ),
        EffectSpec(
            id="special_spiral",
            texture="res://assets/fx/phase3/shared/spiral/atlas.png",
            flow_key="hand_charge", layout="1x4", cell=(96, 96), anchor=(48, 48),
            fit="burst", ticks=3, loop=True, dedicated_to=None, color_parameter=True,
        ),
        EffectSpec(
            id="special_rings",
            texture="res://assets/fx/phase3/shared/rings/atlas.png",
            flow_key="shared_rings",
            source_path="art/shared/sources/b5c2d62b1aafa5c2e0bad010aa7002014070044863bceaf2563ce650ae486c53.png",
            layout="2x2", cell=(128, 128), anchor=(64, 64), fit="burst",
            ticks=3, loop=True, dedicated_to=None, color_parameter=True,
        ),
        EffectSpec(
            id="special_barrier",
            texture="res://assets/fx/phase3/shared/barrier/atlas.png",
            flow_key="barrier_v2", layout="1x4", cell=(112, 160), anchor=(16, 80),
            fit="barrier", barrier_bounds=(-6, -60, 88, 120),
            ticks=3, loop=True, dedicated_to=None, color_parameter=True,
            extra={"visible_bounds": [-6, -60, 88, 120]},
        ),
        EffectSpec(
            id="special_teleport",
            texture="res://assets/fx/phase3/shared/teleport/atlas.png",
            flow_key="shared_teleport",
            source_path="art/shared/sources/eb7b547a1837ee0dfd330bae99606a4dffbc1bf6d77e2e1fcacb7e736fc00db5.png",
            layout="2x2", cell=(192, 192), anchor=(96, 96), fit="burst",
            ticks=3, loop=False, dedicated_to=None, color_parameter=True,
        ),

        # =====================================================================
        # C. ZOFFY SKILL FX
        # =====================================================================
        EffectSpec(
            id="zoffy_fx_q_charge_start",
            texture="res://assets/fx/phase3/zoffy/q_charge_192_start/atlas.png",
            flow_key="q_charge_ring_v2", layout="2x2", cell=(208, 208), anchor=(104, 198),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            scale_mult=0.90, black_thresh=24, palette_colors=32, exclude_fighter="zoffy",
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(-25, 0),
            frame_map=[0, 0, 1, 1, 2, 2, 3, 3, 0], frame_transforms=q_start_xf,
        ),
        EffectSpec(
            id="zoffy_fx_q_charge",
            texture="res://assets/fx/phase3/zoffy/q_charge_192/atlas.png",
            flow_key="q_charge_ring_v2", layout="2x2", cell=(208, 208), anchor=(104, 198),
            fit="bottom_center", ticks=2, loop=True, full_frame=True, behind_fighter=True,
            scale_mult=0.90, black_thresh=24, palette_colors=32, exclude_fighter="zoffy",
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(-25, 0),
            frame_map=[0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3], frame_transforms=q_loop_xf,
        ),
        EffectSpec(
            id="zoffy_fx_q_charge_stop",
            texture="res://assets/fx/phase3/zoffy/q_charge_192_stop/atlas.png",
            flow_key="q_charge_ring_v2", layout="2x2", cell=(208, 208), anchor=(104, 198),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            scale_mult=0.90, black_thresh=24, palette_colors=32, exclude_fighter="zoffy",
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(-25, 0),
            frame_map=[3, 3, 2, 2, 1, 1, 0, 0, 0], frame_transforms=q_stop_xf,
        ),
        EffectSpec(
            id="zoffy_fx_m87_beam",
            texture="res://assets/fx/phase3/zoffy/m87_beam.png",
            flow_key="m87_beam_v4",
            source_path="art/fighters/zoffy/flow-20261125/fx/m87_beam_v4.png",
            layout="4x1", cell=(608, 208), anchor=(12, 104),
            fit="left_beam", max_beam_reach=560, ticks=1, loop=False, full_frame=True, emission_anchor=True,
            palette_colors=32,
            frame_map=beam36_map, frame_transforms=beam36_xf,
        ),
        EffectSpec(
            id="zoffy_fx_zap_beam",
            texture="res://assets/fx/phase3/zoffy/zap_beam.png",
            flow_key="zap_beam_v4",
            source_path="art/fighters/zoffy/flow-20261125/fx/zap_beam_v4.png",
            layout="4x1", cell=(400, 128), anchor=(12, 64),
            fit="left_beam", max_beam_reach=360, beam_splice_mid=(0.45, 0.70), max_aspect_stretch=1.38,
            ticks=1, loop=False, full_frame=True, emission_anchor=True,
            palette_colors=32, hue_shift_deg=-155.0, sat_scale=1.18, tint_rgb=(255, 210, 55), tint_strength=0.48,
            frame_map=beam26_no2_map, frame_transforms=beam26_no2_xf,
        ),
        EffectSpec(
            id="zoffy_fx_specium_ray",
            texture="res://assets/fx/phase3/zoffy/specium_ray.png",
            flow_key="specium_ray_v4",
            source_path="art/fighters/zoffy/flow-20261125/fx/specium_ray_v4.png",
            layout="4x1", cell=(384, 104), anchor=(12, 52),
            fit="left_beam", max_beam_reach=340, ticks=1, loop=False, full_frame=True, emission_anchor=True,
            palette_colors=32,
            frame_map=beam10_map, frame_transforms=beam10_xf,
        ),
        EffectSpec(
            id="zoffy_fx_air_zap_beam",
            texture="res://assets/fx/phase3/zoffy/air_zap_beam.png",
            flow_key="zap_beam_v4",
            source_path="art/fighters/zoffy/flow-20261125/fx/zap_beam_v4.png",
            layout="4x1", cell=(320, 196), anchor=(14, 26),
            fit="diag_tl_beam", beam_splice_mid=(0.45, 0.65), rotate_deg=-26.6, scale_mult=0.95,
            ticks=1, loop=False, full_frame=True, emission_anchor=True,
            palette_colors=32, hue_shift_deg=-155.0, sat_scale=1.18, tint_rgb=(255, 210, 55), tint_strength=0.48,
            frame_map=[0, 1, 3, 1, 3, 1, 3, 0], frame_transforms=diag8_xf,
        ),
        EffectSpec(
            id="zoffy_fx_frost_cone",
            texture="res://assets/fx/phase3/zoffy/frost_cone.png",
            flow_key="frost_cone", layout="4x1", cell=(208, 120), anchor=(14, 60),
            fit="left_center", ticks=2, loop=False,
            frame_map=[0, 1, 2, 3, 2, 3, 2, 3, 2, 1, 0, 0],
            frame_transforms=[{}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {"fade_keep": 0.72}, {"fade_keep": 0.45}],
        ),
        EffectSpec(
            id="zoffy_fx_frost_flight",
            texture="res://assets/fx/phase3/zoffy/frost_flight.png",
            flow_key="frost_flight", layout="2x2", cell=(160, 112), anchor=(32, 56),
            fit="left_center", ticks=3, loop=True, frame_map=[1, 2, 3, 2, 1, 2, 3, 2],
        ),
        EffectSpec(
            id="zoffy_fx_frost_trail",
            texture="res://assets/fx/phase3/zoffy/frost_trail.png",
            flow_key="frost_flight", layout="2x2", cell=(128, 96), anchor=(64, 48),
            fit="sequence_center", ticks=3, loop=True, scale_mult=0.72,
            frame_map=[1, 2, 3, 0, 2, 3],
            frame_transforms=[{"fade_keep": 0.65}, {"fade_keep": 0.55}, {"fade_keep": 0.45}, {"fade_keep": 0.65}, {"fade_keep": 0.55}, {"fade_keep": 0.40}],
        ),
        EffectSpec(
            id="zoffy_fx_frost_hit",
            texture="res://assets/fx/phase3/zoffy/frost_hit.png",
            flow_key="frost_hit", layout="1x4", cell=(128, 128), anchor=(64, 64),
            fit="burst", ticks=2, loop=False,
            frame_map=[0, 0, 1, 1, 2, 2, 3, 3],
            frame_transforms=[{"scale": 0.66}, {}, {"scale": 0.90}, {}, {}, {"fade_keep": 0.78}, {}, {"fade_keep": 0.45}],
        ),
        EffectSpec(
            id="zoffy_fx_pulse_flight",
            texture="res://assets/fx/phase3/zoffy/pulse_flight.png",
            flow_key="pulse_flight", layout="2x2", cell=(80, 48), anchor=(20, 24),
            fit="left_center", ticks=2, loop=True, scale_mult=1.18, frame_map=[0, 1, 2, 3, 1, 2],
        ),
        EffectSpec(
            id="zoffy_fx_pulse_trail",
            texture="res://assets/fx/phase3/zoffy/pulse_trail.png",
            flow_key="pulse_flight", layout="2x2", cell=(72, 44), anchor=(40, 22),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.84,
            frame_map=[2, 3, 1, 0], frame_transforms=[{"fade_keep": 0.58, "trim_tail_left": 0.28}] * 4,
        ),
        EffectSpec(
            id="zoffy_fx_air_pulse_flight",
            texture="res://assets/fx/phase3/zoffy/air_pulse_flight.png",
            flow_key="air_pulse_flight", layout="2x2", cell=(72, 64), anchor=(20, 18),
            fit="diag_tl_beam", ticks=2, loop=True, scale_mult=1.08, frame_map=[1, 2, 3, 2, 1, 2],
        ),
        EffectSpec(
            id="zoffy_fx_air_pulse_trail",
            texture="res://assets/fx/phase3/zoffy/air_pulse_trail.png",
            flow_key="air_pulse_flight", layout="2x2", cell=(64, 56), anchor=(32, 28),
            fit="sequence_center", ticks=2, loop=True, scale_mult=0.86,
            frame_map=[2, 3, 1, 0], frame_transforms=[{"fade_keep": 0.56}] * 4,
        ),
        EffectSpec(
            id="zoffy_fx_orb_flight",
            texture="res://assets/fx/phase3/zoffy/orb_flight.png",
            flow_key="orb_flight", layout="2x2", cell=(112, 76), anchor=(28, 38),
            fit="left_center", ticks=2, loop=True, frame_map=[0, 1, 2, 3, 0, 1, 2, 3],
        ),
        EffectSpec(
            id="zoffy_fx_orb_trail",
            texture="res://assets/fx/phase3/zoffy/orb_trail.png",
            flow_key="orb_flight", layout="2x2", cell=(88, 56), anchor=(48, 28),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.70,
            frame_map=[1, 2, 3, 0, 2, 3], frame_transforms=[{"fade_keep": 0.50, "trim_tail_left": 0.35}] * 6,
        ),
        EffectSpec(
            id="zoffy_fx_rise_ray_flight",
            texture="res://assets/fx/phase3/zoffy/rise_ray_flight.png",
            flow_key="rise_ray_flight", layout="2x2", cell=(128, 112), anchor=(24, 82),
            fit="diag_bl_beam", ticks=2, loop=True,
            frame_map=[0, 3, 0, 3, 0, 3, 0, 3],
            frame_transforms=[
                {"scale": 0.94}, {"scale": 0.98}, {"scale": 1.04}, {"scale": 1.00},
                {"scale": 0.94}, {"scale": 0.98}, {"scale": 1.04}, {"scale": 1.00},
            ],
        ),
        EffectSpec(
            id="zoffy_fx_rise_trail",
            texture="res://assets/fx/phase3/zoffy/rise_trail.png",
            flow_key="rise_ray_flight", layout="2x2", cell=(96, 96), anchor=(48, 48),
            fit="sequence_center", ticks=2, loop=True, scale_mult=0.70,
            frame_map=[0, 3, 0, 3, 0, 3], frame_transforms=[{"fade_keep": 0.52}] * 6,
        ),
        EffectSpec(
            id="zoffy_fx_heavy_orb_flight",
            texture="res://assets/fx/phase3/zoffy/heavy_orb_flight.png",
            flow_key="heavy_orb_flight", layout="2x2", cell=(128, 96), anchor=(30, 48),
            fit="left_center", ticks=2, loop=True, frame_map=[0, 1, 2, 3, 0, 1, 2, 3],
        ),
        EffectSpec(
            id="zoffy_fx_heavy_orb_trail",
            texture="res://assets/fx/phase3/zoffy/heavy_orb_trail.png",
            flow_key="heavy_orb_flight", layout="2x2", cell=(96, 72), anchor=(52, 36),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.72,
            frame_map=[1, 2, 3, 0, 2, 3], frame_transforms=[{"fade_keep": 0.52, "trim_tail_left": 0.32}] * 6,
        ),
        EffectSpec(
            id="zoffy_fx_recharge_counter_flight",
            texture="res://assets/fx/phase3/zoffy/recharge_counter_flight.png",
            flow_key="recharge_counter_flight", layout="2x2", cell=(128, 80), anchor=(28, 40),
            fit="left_center", ticks=2, loop=True, frame_map=[1, 2, 3, 2, 1, 2, 3, 2],
        ),
        EffectSpec(
            id="zoffy_fx_recharge_counter_trail",
            texture="res://assets/fx/phase3/zoffy/recharge_counter_trail.png",
            flow_key="recharge_counter_flight", layout="2x2", cell=(96, 64), anchor=(52, 32),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.70,
            frame_map=[1, 2, 3, 0, 2, 3], frame_transforms=[{"fade_keep": 0.52, "trim_tail_left": 0.32}] * 6,
        ),
        EffectSpec(
            id="zoffy_fx_barrier",
            texture="res://assets/fx/phase3/zoffy/barrier.png",
            flow_key="barrier_v2", layout="1x4", cell=(84, 128), anchor=(6, 64),
            fit="barrier", barrier_bounds=(0, -56, 74, 112), ticks=2, loop=True,
            hue_shift_deg=10.0, sat_scale=1.18, tint_rgb=(95, 180, 255), tint_strength=0.30,
            frame_map=[0, 1, 2, 3, 2, 1, 0, 3], extra={"visible_bounds": [0, -56, 74, 112]},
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
            frame_transforms=[{"scale": 0.72}, {"scale": 0.88}, {}, {"scale": 0.94}, {}, {"scale": 0.96}, {"fade_keep": 0.68}, {"fade_keep": 0.40}],
        ),
        EffectSpec(
            id="zoffy_fx_m87_hit",
            texture="res://assets/fx/phase3/zoffy/m87_hit.png",
            flow_key="explosion_blue", layout="1x4", cell=(160, 160), anchor=(80, 80),
            fit="burst", ticks=2, loop=False,
            frame_map=[0, 0, 1, 1, 2, 2, 2, 3, 3, 3],
            frame_transforms=[{"scale": 0.70}, {}, {"scale": 0.90}, {}, {"scale": 0.94}, {}, {"fade_keep": 0.86}, {"fade_keep": 0.74}, {"fade_keep": 0.52}, {"fade_keep": 0.34}],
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
            sat_scale=0.12, val_scale=1.06, tint_rgb=(255, 214, 42), tint_strength=0.92,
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
            fit="sequence_center", ticks=2, loop=False, frame_map=[0, 1, 2, 3, 2, 1],
        ),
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
            sat_scale=0.15, val_scale=1.05, tint_rgb=(255, 216, 48), tint_strength=0.88, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="zoffy_fx_recharge_counter_start",
            texture="res://assets/fx/phase3/zoffy/recharge_counter_start.png",
            flow_key="muzzle_flare", layout="1x4", cell=(80, 80), anchor=(32, 40),
            fit="left_center", ticks=1, loop=False,
            tint_rgb=(255, 205, 85), tint_strength=0.65, frame_map=[0, 1, 2, 3],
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

        # =====================================================================
        # D. ULTRAMAN SKILL FX
        # =====================================================================
        EffectSpec(
            id="ultraman_fx_q_charge_start",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_q_charge_start.png",
            flow_key="um_q_charge",
            source_path="art/fighters/ultraman/flow-20261124/fx/q_charge_ring/nb-1.jpg",
            layout="2x2", cell=(208, 208), anchor=(104, 198),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="ultraman", exclude_fighter="ultraman",
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 0, 1, 1, 2, 2, 3, 3, 0], frame_transforms=q_start_xf,
        ),
        EffectSpec(
            id="ultraman_fx_q_charge",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_q_charge.png",
            flow_key="um_q_charge",
            source_path="art/fighters/ultraman/flow-20261124/fx/q_charge_ring/nb-1.jpg",
            layout="2x2", cell=(208, 208), anchor=(104, 198),
            fit="bottom_center", ticks=2, loop=True, full_frame=True, behind_fighter=True,
            dedicated_to="ultraman", exclude_fighter="ultraman",
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3], frame_transforms=q_loop_xf,
        ),
        EffectSpec(
            id="ultraman_fx_q_charge_stop",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_q_charge_stop.png",
            flow_key="um_q_charge",
            source_path="art/fighters/ultraman/flow-20261124/fx/q_charge_ring/nb-1.jpg",
            layout="2x2", cell=(208, 208), anchor=(104, 198),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="ultraman", exclude_fighter="ultraman",
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[3, 3, 2, 2, 1, 1, 0, 0, 0], frame_transforms=q_stop_xf,
        ),
        EffectSpec(
            id="ultraman_fx_spacium_beam",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_spacium_beam.png",
            flow_key="spacium_beam_v4",
            source_path="art/fighters/ultraman/flow-20261125/fx/spacium_beam_v4.png",
            layout="4x1", cell=(720, 168), anchor=(12, 84),
            fit="left_beam", max_beam_reach=680, max_aspect_stretch=1.40,
            ticks=1, loop=False, full_frame=True, emission_anchor=True,
            dedicated_to="ultraman", color_parameter=False, palette_colors=32,
            frame_map=beam48_map, frame_transforms=beam48_xf,
        ),
        EffectSpec(
            id="ultraman_fx_water_stream",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_water_stream.png",
            flow_key="um_water_stream",
            source_path="art/fighters/ultraman/flow-20261124/fx/water_stream/nb-1.jpg",
            layout="4x1", cell=(432, 128), anchor=(18, 64),
            fit="left_beam", max_beam_reach=400, ticks=1, loop=False, full_frame=True, emission_anchor=True,
            dedicated_to="ultraman", color_parameter=False,
            frame_map=beam32_map, frame_transforms=beam32_xf,
        ),
        EffectSpec(
            id="ultraman_fx_air_catch",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_air_catch.png",
            flow_key="um_air_catch",
            source_path="art/fighters/ultraman/flow-20261124/fx/air_catch_beam/nb-1.jpg",
            layout="4x1", cell=(432, 128), anchor=(18, 64),
            fit="left_beam", max_beam_reach=404, ticks=1, loop=False, full_frame=True, emission_anchor=True,
            dedicated_to="ultraman", color_parameter=True,
            frame_map=catch12_map, frame_transforms=catch12_xf,
        ),
        EffectSpec(
            id="ultraman_fx_slash_flight",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_slash_flight.png",
            flow_key="orig_slash",
            source_path="assets/fx/phase3/slash/atlas.png",
            layout="atlas_4", cell=(72, 72), anchor=(36, 36), fit="sequence_center",
            ticks=2, loop=True, dedicated_to="ultraman", color_parameter=False, emission_anchor=True,
            inner_hollow_ellipse=(10.0, 3.0),
            scale_mult=1.00, tint_rgb=(175, 232, 255), tint_strength=0.28, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="ultraman_fx_slash_charge",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_slash_charge.png",
            flow_key="orig_slash_charge",
            source_path="assets/fx/phase3/slash_charge/atlas.png",
            layout="atlas_4", cell=(64, 64), anchor=(32, 32), fit="sequence_center",
            ticks=2, loop=True, dedicated_to="ultraman", color_parameter=True,
            inner_hollow_ellipse=(6.0, 2.0),
            scale_mult=1.00, tint_rgb=(180, 236, 255), tint_strength=0.25, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="ultraman_fx_twin_slash",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_twin_slash.png",
            flow_key="orig_slash",
            source_path="assets/fx/phase3/slash/atlas.png",
            layout="twin_slash", cell=(112, 80), anchor=(56, 40), fit="presized",
            ticks=2, loop=True, dedicated_to="ultraman", color_parameter=False,
            tint_rgb=(175, 232, 255), tint_strength=0.25, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="ultraman_fx_slash_trail",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_slash_trail.png",
            flow_key="orig_slash",
            source_path="assets/fx/phase3/slash/atlas.png",
            layout="slash_trail", cell=(72, 48), anchor=(42, 24), fit="presized",
            ticks=2, loop=True, dedicated_to="ultraman", color_parameter=True,
            tint_rgb=(160, 224, 255), tint_strength=0.35, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="ultraman_fx_barrier",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_barrier.png",
            flow_key="barrier_v2", layout="1x4", cell=(112, 160), anchor=(16, 80),
            fit="barrier", barrier_bounds=(-6, -60, 88, 120),
            ticks=3, loop=True, dedicated_to="ultraman", color_parameter=False,
            tint_rgb=(210, 248, 255), tint_strength=0.35,
            extra={"visible_bounds": [-6, -60, 88, 120]},
        ),
        EffectSpec(
            id="ultraman_fx_burst_wave",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_burst_wave.png",
            flow_key="orig_omega_burst",
            source_path="assets/fx/phase3/ultraman-omega/burst_ring/atlas.png",
            layout="atlas_4", cell=(192, 192), anchor=(96, 104), fit="burst",
            ticks=2, loop=False, dedicated_to="ultraman", color_parameter=False,
            scale_mult=0.72, frame_map=[0, 0, 1, 1, 2, 2, 3, 3],
            frame_transforms=[{"scale": 0.70}, {"scale": 0.84}, {}, {"scale": 0.94}, {}, {"scale": 0.98}, {"fade_keep": 0.72}, {"fade_keep": 0.45}],
        ),
        EffectSpec(
            id="ultraman_fx_rise_spiral",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_rise_spiral.png",
            flow_key="shared_emerald_spiral",
            source_path="art/shared/sources/5be38bcd922993eed7e991b7c587ec2d5b97df6e18ef0c067c6f8e0dd90b119d.png",
            layout="2x2", cell=(112, 80), anchor=(16, 40), fit="left_center",
            ticks=3, loop=True, dedicated_to="ultraman", color_parameter=False, emission_anchor=True,
            hue_shift_deg=70.0, tint_rgb=(120, 224, 255), tint_strength=0.45,
            frame_map=[1, 2, 3, 1, 2, 3],
        ),
        EffectSpec(
            id="ultraman_fx_catch_ring_flight",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_catch_ring_flight.png",
            flow_key="shared_rings",
            source_path="art/shared/sources/b5c2d62b1aafa5c2e0bad010aa7002014070044863bceaf2563ce650ae486c53.png",
            layout="2x2", cell=(128, 128), anchor=(32, 64), fit="left_center",
            ticks=3, loop=True, dedicated_to="ultraman", color_parameter=False, emission_anchor=True,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="ultraman_catch_ring_form_back",
            texture="res://assets/fx/phase3/ultraman/catch_ring_form_back/atlas.png",
            flow_key="shared_rings",
            source_path="art/shared/sources/b5c2d62b1aafa5c2e0bad010aa7002014070044863bceaf2563ce650ae486c53.png",
            layout="ring_half_back", cell=(128, 128), anchor=(64, 125), fit="presized",
            ticks=3, loop=False, dedicated_to="ultraman", color_parameter=True, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="ultraman_catch_ring_form_front",
            texture="res://assets/fx/phase3/ultraman/catch_ring_form_front/atlas.png",
            flow_key="shared_rings",
            source_path="art/shared/sources/b5c2d62b1aafa5c2e0bad010aa7002014070044863bceaf2563ce650ae486c53.png",
            layout="ring_half_front", cell=(128, 128), anchor=(64, 125), fit="presized",
            ticks=3, loop=False, dedicated_to="ultraman", color_parameter=True, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="ultraman_fx_pulse_start",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_pulse_start.png",
            flow_key="muzzle_flare", layout="1x4", cell=(64, 56), anchor=(24, 28),
            fit="left_center", ticks=1, loop=False, dedicated_to="ultraman", color_parameter=False,
            hue_shift_deg=-12.0, tint_rgb=(215, 248, 255), tint_strength=0.42, scale_mult=0.92,
            frame_map=[0, 1, 2, 3],
            frame_transforms=[{"scale": 0.84}, {}, {"scale": 1.06}, {"fade_keep": 0.65}],
        ),
        EffectSpec(
            id="ultraman_fx_pulse_flight",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_pulse_flight.png",
            flow_key="shared_arrow",
            source_path="art/shared/sources/e6096ad2cc8e0287ab5e8b1eda2528c1383d35f8e31cc49f75abf431788bbdc1.png",
            layout="2x2", cell=(80, 48), anchor=(20, 24), fit="left_center",
            ticks=2, loop=True, dedicated_to="ultraman", color_parameter=False, emission_anchor=True,
            frame_map=[0, 1, 2, 3, 1, 2],
        ),
        EffectSpec(
            id="ultraman_fx_pulse_trail",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_pulse_trail.png",
            flow_key="shared_arrow",
            source_path="art/shared/sources/e6096ad2cc8e0287ab5e8b1eda2528c1383d35f8e31cc49f75abf431788bbdc1.png",
            layout="2x2", cell=(64, 40), anchor=(40, 20), fit="head_right",
            ticks=2, loop=True, trail_trim_head=True, scale_mult=0.80,
            dedicated_to="ultraman", color_parameter=False, frame_map=[2, 3, 1, 0],
            frame_transforms=[{"fade_keep": 0.56, "trim_tail_left": 0.30}] * 4,
        ),
        EffectSpec(
            id="ultraman_fx_air_pulse_flight",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_air_pulse_flight.png",
            flow_key="air_pulse_flight", layout="2x2", cell=(76, 84), anchor=(22, 20),
            fit="diag_tl_beam", ticks=2, loop=True, scale_mult=1.08,
            dedicated_to="ultraman", color_parameter=False, emission_anchor=True,
            frame_map=[1, 2, 3, 2, 1, 2],
        ),
        EffectSpec(
            id="ultraman_fx_arrow_start",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_arrow_start.png",
            flow_key="muzzle_flare", layout="1x4", cell=(64, 56), anchor=(20, 28),
            fit="left_center", ticks=1, loop=False, dedicated_to="ultraman", color_parameter=False,
            hue_shift_deg=14.0, sat_scale=1.18, tint_rgb=(135, 210, 255), tint_strength=0.50, scale_mult=1.08,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="ultraman_fx_arrow_flight",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_arrow_flight.png",
            flow_key="pulse_flight", layout="2x2", cell=(96, 52), anchor=(24, 26),
            fit="left_center", ticks=2, loop=True, dedicated_to="ultraman", color_parameter=False,
            emission_anchor=True, frame_map=[0, 1, 2, 3, 1, 2],
        ),
        EffectSpec(
            id="ultraman_fx_arrow_trail",
            texture="res://assets/fx/phase3/ultraman/ultraman_fx_arrow_trail.png",
            flow_key="pulse_flight", layout="2x2", cell=(72, 40), anchor=(42, 20),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.80,
            dedicated_to="ultraman", color_parameter=False, frame_map=[2, 3, 1, 0],
            frame_transforms=[{"fade_keep": 0.58, "trim_tail_left": 0.28}] * 4,
        ),

        # =====================================================================
        # E. ZETTON SKILL FX
        # =====================================================================
        EffectSpec(
            id="zetton_fx_q_charge_start",
            texture="res://assets/fx/phase3/zetton/zetton_fx_q_charge_start.png",
            flow_key="zt_q_charge",
            source_path="art/fighters/zetton/flow-20261124/fx/q_charge_ring/nb-1.jpg",
            layout="2x2", cell=(208, 208), anchor=(104, 198),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="zetton", exclude_fighter="zetton",
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 0, 1, 1, 2, 2, 3, 3, 0], frame_transforms=q_start_xf,
        ),
        EffectSpec(
            id="zetton_fx_q_charge",
            texture="res://assets/fx/phase3/zetton/zetton_fx_q_charge.png",
            flow_key="zt_q_charge",
            source_path="art/fighters/zetton/flow-20261124/fx/q_charge_ring/nb-1.jpg",
            layout="2x2", cell=(208, 208), anchor=(104, 198),
            fit="bottom_center", ticks=2, loop=True, full_frame=True, behind_fighter=True,
            dedicated_to="zetton", exclude_fighter="zetton",
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3], frame_transforms=q_loop_xf,
        ),
        EffectSpec(
            id="zetton_fx_q_charge_stop",
            texture="res://assets/fx/phase3/zetton/zetton_fx_q_charge_stop.png",
            flow_key="zt_q_charge",
            source_path="art/fighters/zetton/flow-20261124/fx/q_charge_ring/nb-1.jpg",
            layout="2x2", cell=(208, 208), anchor=(104, 198),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="zetton", exclude_fighter="zetton",
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[3, 3, 2, 2, 1, 1, 0, 0, 0], frame_transforms=q_stop_xf,
        ),
        EffectSpec(
            id="zetton_fx_wave_beam",
            texture="res://assets/fx/phase3/zetton/zetton_fx_wave_beam.png",
            flow_key="wave_beam_v4",
            source_path="art/fighters/zetton/flow-20261125/fx/wave_beam_v4.png",
            layout="4x1", cell=(560, 176), anchor=(12, 88),
            fit="left_beam", max_beam_reach=520, ticks=1, loop=False, full_frame=True, emission_anchor=True,
            dedicated_to="zetton", color_parameter=True, palette_colors=32,
            frame_map=beam28_map, frame_transforms=beam28_xf,
        ),
        EffectSpec(
            id="zetton_fx_super1_orb",
            texture="res://assets/fx/phase3/zetton/zetton_fx_super1_orb.png",
            flow_key="zt_super1_orb",
            source_path="art/fighters/zetton/flow-20261124/fx/super1_orb/nb-1.jpg",
            layout="1x4", cell=(128, 128), anchor=(28, 64), fit="left_center",
            ticks=2, loop=True, dedicated_to="zetton", color_parameter=True, emission_anchor=True,
            frame_map=[0, 1, 2, 3, 0, 1, 2, 3],
        ),
        EffectSpec(
            id="zetton_fx_multi_bolt",
            texture="res://assets/fx/phase3/zetton/zetton_fx_multi_bolt.png",
            flow_key="zt_multi_bolt",
            source_path="art/fighters/zetton/flow-20261124/fx/multi_bolt/nb-1.jpg",
            layout="1x4", cell=(128, 88), anchor=(22, 44), fit="left_center",
            ticks=2, loop=True, dedicated_to="zetton", color_parameter=False, emission_anchor=True,
            frame_map=[0, 1, 2, 3, 0, 1, 2, 3],
        ),
        EffectSpec(
            id="zetton_fx_barrier_wave",
            texture="res://assets/fx/phase3/zetton/zetton_fx_barrier_wave.png",
            flow_key="zt_barrier_wave",
            source_path="art/fighters/zetton/flow-20261124/fx/barrier_wave/nb-1.jpg",
            layout="1x4", cell=(112, 160), anchor=(24, 80),
            fit="barrier", barrier_bounds=(-8, -60, 88, 120),
            ticks=2, loop=False, dedicated_to="zetton", color_parameter=True,
            frame_map=[0, 1, 2, 3, 2, 1, 0, 3],
            extra={"visible_bounds": [-8, -60, 88, 120]},
        ),
        EffectSpec(
            id="zetton_fx_absorb_barrier",
            texture="res://assets/fx/phase3/zetton/zetton_fx_absorb_barrier.png",
            flow_key="absorb_vortex", layout="1x4", cell=(160, 160), anchor=(80, 80),
            fit="burst", ticks=3, loop=True, dedicated_to="zetton", color_parameter=False,
            hue_shift_deg=-14.0, sat_scale=1.15, tint_rgb=(255, 130, 35), tint_strength=0.35, frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="zetton_fx_burst_wave",
            texture="res://assets/fx/phase3/zetton/zetton_fx_burst_wave.png",
            flow_key="zt_burst_wave",
            source_path="art/fighters/zetton/flow-20261124/fx/burst_wave/nb-1.jpg",
            layout="1x4", cell=(192, 192), anchor=(96, 104), fit="burst",
            ticks=2, loop=False, dedicated_to="zetton", color_parameter=False,
            frame_map=[0, 1, 1, 2, 2, 3, 3, 3],
            frame_transforms=[{"scale": 0.70}, {"scale": 0.88}, {}, {"scale": 0.96}, {}, {"scale": 1.00}, {"fade_keep": 0.70}, {"fade_keep": 0.42}],
        ),
        EffectSpec(
            id="zetton_shield_push",
            texture="res://assets/fx/phase3/zetton/shield_push/atlas.png",
            flow_key="zt_barrier_wave",
            source_path="art/fighters/zetton/flow-20261124/fx/barrier_wave/nb-1.jpg",
            layout="1x4", cell=(96, 96), anchor=(48, 48), fit="burst",
            ticks=3, loop=False, dedicated_to="zetton", color_parameter=True,
            frame_map=[0, 1, 2, 3],
        ),

        # =====================================================================
        # F. ROSTER SUPER & SPECIAL BEAMS (Upgraded Anti-Plain Full-Frame Beams)
        # =====================================================================
        EffectSpec(
            id="seven_fx_wide1",
            texture="res://assets/fx/phase3/ultraseven/fx_wide1/atlas.png",
            flow_key="wide_beam_v4",
            source_path="art/fighters/ultraseven/flow-20261125/fx/wide_beam_v4.png",
            layout="4x1",
            cell=(472, 128), anchor=(12, 64), fit="left_beam", max_beam_reach=448, max_aspect_stretch=1.40,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="ultraseven", color_parameter=False, palette_colors=32,
            frame_map=[1, 2, 1, 2],
            frame_transforms=[{}, {}, {"flip_v": True}, {"flip_v": True}],
        ),
        EffectSpec(
            id="seven_fx_wide2",
            texture="res://assets/fx/phase3/ultraseven/fx_wide2/atlas.png",
            flow_key="wide_beam_v4",
            source_path="art/fighters/ultraseven/flow-20261125/fx/wide_beam_v4.png",
            layout="4x1",
            cell=(588, 168), anchor=(12, 84), fit="left_beam", max_beam_reach=560, max_aspect_stretch=1.40,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="ultraseven", color_parameter=False, palette_colors=32,
            frame_map=[2, 3, 2, 3],
            frame_transforms=[{}, {}, {"flip_v": True}, {"flip_v": True}],
        ),
        EffectSpec(
            id="seven_fx_emerium",
            texture="res://assets/fx/phase3/ultraseven/seven-emerium-super-pixelfx-20261102-v1/seven_fx_emerium/atlas.png",
            flow_key="emerium_beam_v4",
            source_path="art/fighters/ultraseven/flow-20261125/fx/emerium_beam_v4.png",
            layout="4x1", cell=(720, 88), anchor=(12, 44),
            fit="left_beam", max_beam_reach=680, max_aspect_stretch=1.40, taper_right_px=72,
            ticks=1, loop=False, full_frame=True, emission_anchor=True,
            dedicated_to="ultraseven", color_parameter=False, palette_colors=32,
            frame_map=beam48_map, frame_transforms=beam48_xf,
        ),
        EffectSpec(
            id="seven_beam_core",
            texture="res://assets/fx/phase3/ultraseven/seven_beam_core/atlas.png",
            flow_key="emerium_beam_v4",
            source_path="art/fighters/ultraseven/flow-20261125/fx/emerium_beam_v4.png",
            layout="4x1", cell=(476, 44), anchor=(12, 22),
            fit="left_beam", max_beam_reach=450, max_aspect_stretch=1.35,
            ticks=2, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="ultraseven", color_parameter=False, palette_colors=32,
            frame_map=[0, 1, 0, 1],
            frame_transforms=[{}, {}, {"flip_v": True}, {"flip_v": True}],
        ),
        EffectSpec(
            id="seven_shake_pixelfx_beam",
            texture="res://assets/fx/phase3/ultraseven/seven-shake-pixelfx-20261102-v1/seven_shake_pixelfx_beam/atlas.png",
            flow_key="stop_ray_v4",
            source_path="art/fighters/ultraseven/flow-20261125/fx/stop_ray_v4.png",
            layout="4x1", cell=(336, 88), anchor=(12, 44),
            fit="left_beam", max_beam_reach=300, beam_splice_mid=(0.40, 0.72), max_aspect_stretch=1.38,
            ticks=2, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="ultraseven", color_parameter=False, palette_colors=32,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="gaia_fx_stream_beam",
            texture="res://assets/fx/phase3/ultraman-gaia/stream_beam/atlas.png",
            flow_key="photon_stream_v4",
            source_path="art/fighters/ultraman-gaia/flow-20261125/fx/photon_stream_v4.png",
            layout="4x1", cell=(592, 144), anchor=(12, 72),
            fit="left_beam", max_beam_reach=560, max_aspect_stretch=1.35,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="ultraman-gaia", color_parameter=False, palette_colors=32,
            frame_map=[1, 2, 1, 2],
            frame_transforms=[{}, {}, {"flip_v": True}, {"flip_v": True}],
        ),
        EffectSpec(
            id="gaia_fx_crusher_beam",
            texture="res://assets/fx/phase3/ultraman-gaia/crusher_beam/atlas.png",
            flow_key="photon_crusher_v4",
            source_path="art/fighters/ultraman-gaia/flow-20261125/fx/photon_crusher_v4.png",
            layout="4x1", cell=(584, 144), anchor=(12, 72),
            fit="left_beam", max_beam_reach=560, max_aspect_stretch=1.45,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="ultraman-gaia", color_parameter=False, palette_colors=32,
            frame_map=[2, 3, 2, 3],
            frame_transforms=[{}, {}, {"flip_v": True}, {"flip_v": True}],
        ),
        EffectSpec(
            id="king_fx_flasher_beam",
            texture="res://assets/fx/phase3/ultraman-king/flasher_beam/atlas.png",
            flow_key="king_flasher_v4",
            source_path="art/fighters/ultraman-king/flow-20261125/fx/king_flasher_v4.png",
            layout="4x1", cell=(512, 108), anchor=(12, 54),
            fit="left_beam", max_beam_reach=480, max_aspect_stretch=1.40,
            ticks=2, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="ultraman-king", color_parameter=False, palette_colors=32,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="king_fx_rebirth_beam",
            texture="res://assets/fx/phase3/ultraman-king/rebirth_beam/atlas.png",
            flow_key="king_rebirth_v4",
            source_path="art/fighters/ultraman-king/flow-20261125/fx/king_rebirth_v4.png",
            layout="4x1", cell=(716, 160), anchor=(12, 80),
            fit="left_beam", max_beam_reach=680, max_aspect_stretch=1.40,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="ultraman-king", color_parameter=False, palette_colors=32,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="mother_fx_ray_beam",
            texture="res://assets/fx/phase3/mother-of-ultra/ray_beam/atlas.png",
            flow_key="mother_ray_v4",
            source_path="art/fighters/mother-of-ultra/flow-20261125/fx/mother_ray_v4.png",
            layout="4x1", cell=(392, 96), anchor=(12, 48),
            fit="left_beam", max_beam_reach=360, beam_splice_mid=(0.42, 0.70), max_aspect_stretch=1.38,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="mother-of-ultra", color_parameter=False, palette_colors=32,
            frame_map=[1, 2, 3, 2],
            frame_transforms=[{}, {}, {}, {"flip_v": True}],
        ),
        EffectSpec(
            id="mother_fx_buster_beam",
            texture="res://assets/fx/phase3/mother-of-ultra/buster_beam/atlas.png",
            flow_key="mother_buster_v4",
            source_path="art/fighters/mother-of-ultra/flow-20261125/fx/mother_buster_v4.png",
            layout="4x1", cell=(600, 144), anchor=(12, 72),
            fit="left_beam", max_beam_reach=560, max_aspect_stretch=1.40,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="mother-of-ultra", color_parameter=False, palette_colors=32,
            frame_map=[2, 3, 2, 3],
            frame_transforms=[{}, {}, {"flip_v": True}, {"flip_v": True}],
        ),
        EffectSpec(
            id="father_fx_beam",
            texture="res://assets/fx/phase3/father-of-ultra/fx-family-20261112-v1/beam/atlas.png",
            flow_key="father_beam_v4",
            source_path="art/fighters/father-of-ultra/flow-20261125/fx/father_beam_v4.png",
            layout="4x1", cell=(516, 124), anchor=(12, 62),
            fit="left_beam", max_beam_reach=480, max_aspect_stretch=1.40,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=32,
            frame_map=[1, 2, 3, 2],
            frame_transforms=[{}, {}, {}, {"flip_v": True}],
        ),
        EffectSpec(
            id="father_fx_beam_420",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_beam_420.png",
            flow_key="father_beam_v4",
            source_path="art/fighters/father-of-ultra/flow-20261125/fx/father_beam_v4.png",
            layout="4x1", cell=(456, 116), anchor=(12, 58),
            fit="left_beam", max_beam_reach=420, beam_splice_mid=(0.44, 0.66), max_aspect_stretch=1.38,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            beam_variant_parent=("father_fx_beam", "father-of-ultra", ("420:1", "420:2")),
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=32,
            frame_map=[1, 2, 3, 2],
            frame_transforms=[{}, {}, {}, {"flip_v": True}],
        ),
        EffectSpec(
            id="father_fx_beam_280",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_beam_280.png",
            flow_key="father_beam_v4",
            source_path="art/fighters/father-of-ultra/flow-20261125/fx/father_beam_v4.png",
            layout="4x1", cell=(312, 96), anchor=(12, 48),
            fit="left_beam", max_beam_reach=280, beam_splice_mid=(0.38, 0.72), max_aspect_stretch=1.38,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            beam_variant_parent=("father_fx_beam", "father-of-ultra", ("280:1",)),
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=32,
            frame_map=[0, 1, 0, 1],
            frame_transforms=[{}, {}, {"flip_v": True}, {"flip_v": True}],
        ),
        EffectSpec(
            id="justice_fx_beam",
            texture="res://assets/fx/phase3/ultraman-justice/fx-family-20261112-v1/beam/atlas.png",
            flow_key="justice_beam_v4",
            source_path="art/fighters/ultraman-justice/flow-20261125/fx/justice_beam_v4.png",
            layout="4x1", cell=(676, 144), anchor=(12, 72),
            fit="left_beam", max_beam_reach=640, max_aspect_stretch=1.40,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="ultraman-justice", color_parameter=False, palette_colors=32,
            frame_map=[2, 3, 2, 3],
            frame_transforms=[{}, {}, {"flip_v": True}, {"flip_v": True}],
        ),
        EffectSpec(
            id="justice_fx_beam_520",
            texture="res://assets/fx/phase3/ultraman-justice/justice_fx_beam_520.png",
            flow_key="justice_beam_v4",
            source_path="art/fighters/ultraman-justice/flow-20261125/fx/justice_beam_v4.png",
            layout="4x1", cell=(556, 132), anchor=(12, 66),
            fit="left_beam", max_beam_reach=520, beam_splice_mid=(0.46, 0.62), max_aspect_stretch=1.38,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            beam_variant_parent=("justice_fx_beam", "ultraman-justice", ("520:1", "520:2")),
            dedicated_to="ultraman-justice", color_parameter=False, palette_colors=32,
            frame_map=[2, 3, 2, 3],
            frame_transforms=[{}, {}, {"flip_v": True}, {"flip_v": True}],
        ),
        EffectSpec(
            id="justice_fx_beam_420",
            texture="res://assets/fx/phase3/ultraman-justice/justice_fx_beam_420.png",
            flow_key="justice_beam_v4",
            source_path="art/fighters/ultraman-justice/flow-20261125/fx/justice_beam_v4.png",
            layout="4x1", cell=(456, 116), anchor=(12, 58),
            fit="left_beam", max_beam_reach=420, beam_splice_mid=(0.42, 0.68), max_aspect_stretch=1.38,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            beam_variant_parent=("justice_fx_beam", "ultraman-justice", ("420:1",)),
            dedicated_to="ultraman-justice", color_parameter=False, palette_colors=32,
            frame_map=[1, 2, 3, 2],
            frame_transforms=[{}, {}, {}, {"flip_v": True}],
        ),
        EffectSpec(
            id="justice_fx_beam_360",
            texture="res://assets/fx/phase3/ultraman-justice/justice_fx_beam_360.png",
            flow_key="justice_beam_v4",
            source_path="art/fighters/ultraman-justice/flow-20261125/fx/justice_beam_v4.png",
            layout="4x1", cell=(392, 108), anchor=(12, 54),
            fit="left_beam", max_beam_reach=360, beam_splice_mid=(0.38, 0.72), max_aspect_stretch=1.38,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            beam_variant_parent=("justice_fx_beam", "ultraman-justice", ("360:1",)),
            dedicated_to="ultraman-justice", color_parameter=False, palette_colors=32,
            frame_map=[0, 1, 2, 1],
            frame_transforms=[{}, {}, {}, {"flip_v": True}],
        ),
        EffectSpec(
            id="zero_fx_wide_beam",
            texture="res://assets/fx/phase3/ultraman-zero/fx-family-pixelfx-20261112-v1/wide_beam/atlas.png",
            flow_key="zero_wide_v4",
            source_path="art/fighters/ultraman-zero/flow-20261125/fx/zero_wide_v4.png",
            layout="4x1", cell=(452, 104), anchor=(12, 52),
            fit="left_beam", max_beam_reach=420, beam_splice_mid=(0.36, 0.68), max_aspect_stretch=1.32,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="ultraman-zero", color_parameter=False, palette_colors=32,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="zero_fx_emerium_beam",
            texture="res://assets/fx/phase3/ultraman-zero/fx-family-pixelfx-20261112-v1/emerium_beam/atlas.png",
            flow_key="zero_emerium_v4",
            source_path="art/fighters/ultraman-zero/flow-20261125/fx/zero_emerium_v4.png",
            layout="4x1", cell=(452, 88), anchor=(12, 44),
            fit="left_beam", max_beam_reach=420, beam_splice_mid=(0.42, 0.66), max_aspect_stretch=1.35,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="ultraman-zero", color_parameter=False, palette_colors=32,
            frame_map=[2, 3, 2, 3],
            frame_transforms=[{}, {}, {"flip_v": True}, {"flip_v": True}],
        ),
        EffectSpec(
            id="black_king_fx2_ranged_loop",
            texture="res://assets/fx/phase3/black_king/heatbeam-pixelfx-20261102-v1/black_king_heat_pixelfx_480_2/atlas.png",
            flow_key="heat_beam_v4",
            source_path="art/fighters/black_king/flow-20261125/fx/heat_beam_v4.png",
            layout="4x1", cell=(528, 96), anchor=(12, 48),
            fit="left_beam", max_beam_reach=480, max_aspect_stretch=1.40,
            ticks=2, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="black_king", color_parameter=False, palette_colors=32,
            frame_map=[0, 1, 2, 1],
        ),
        EffectSpec(
            id="black_king_fx2_super1_loop",
            texture="res://assets/fx/phase3/black_king/heatbeam-pixelfx-20261102-v1/black_king_heat_pixelfx_640_1/atlas.png",
            flow_key="heat_beam_v4",
            source_path="art/fighters/black_king/flow-20261125/fx/heat_beam_v4.png",
            layout="4x1", cell=(688, 96), anchor=(12, 48),
            fit="left_beam", max_beam_reach=640, max_aspect_stretch=1.40,
            ticks=2, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="black_king", color_parameter=False, palette_colors=32,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="black_king_fx2_super2_loop",
            texture="res://assets/fx/phase3/black_king/heatbeam-pixelfx-20261102-v1/black_king_heat_pixelfx_640_2/atlas.png",
            flow_key="heat_beam_v4",
            source_path="art/fighters/black_king/flow-20261125/fx/heat_beam_v4.png",
            layout="4x1", cell=(688, 136), anchor=(12, 68),
            fit="left_beam", max_beam_reach=640, max_aspect_stretch=1.40,
            ticks=2, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="black_king", color_parameter=False, palette_colors=32,
            sat_scale=1.12, tint_rgb=(255, 110, 20), tint_strength=0.18,
            frame_map=[1, 2, 3, 2],
        ),
        EffectSpec(
            id="black_king_fx2_super3_loop",
            texture="res://assets/fx/phase3/black_king/heatbeam-pixelfx-20261102-v1/black_king_heat_pixelfx_640_3/atlas.png",
            flow_key="heat_beam_v4",
            source_path="art/fighters/black_king/flow-20261125/fx/heat_beam_v4.png",
            layout="4x1", cell=(688, 176), anchor=(12, 88),
            fit="left_beam", max_beam_reach=640, max_aspect_stretch=1.40,
            ticks=2, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="black_king", color_parameter=False, palette_colors=32,
            sat_scale=1.20, tint_rgb=(255, 65, 15), tint_strength=0.25,
            frame_map=[2, 3, 2, 3],
            frame_transforms=[{}, {}, {"flip_v": True}, {"flip_v": True}],
        ),
        EffectSpec(
            id="ex_gomora_line_flight",
            texture="res://assets/fx/phase3/ex_gomora/line_wave_pixelfx_20261102_v3/atlas.png",
            flow_key="oscillatory_wave_v4",
            source_path="art/fighters/ex_gomora/flow-20261125/fx/oscillatory_wave_v4.png",
            layout="4x1", cell=(384, 128), anchor=(12, 64),
            fit="left_beam", max_beam_reach=336, beam_splice_mid=(0.38, 0.72), max_aspect_stretch=1.40,
            ticks=2, loop=True, full_frame=True, emission_anchor=True,
            dedicated_to="ex_gomora", color_parameter=False, palette_colors=32,
            frame_map=[1, 2, 3, 2],
            frame_transforms=[{}, {}, {}, {"flip_v": True}],
        ),
        EffectSpec(
            id="mother_air_ray_420",
            texture="res://assets/fx/phase3/mother-of-ultra/mother_air_ray_420.png",
            flow_key="mother_ray_v4",
            source_path="art/fighters/mother-of-ultra/flow-20261125/fx/mother_ray_v4.png",
            layout="4x1", cell=(452, 92), anchor=(12, 46),
            fit="left_beam", max_beam_reach=420, beam_splice_mid=(0.44, 0.66), max_aspect_stretch=1.38,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            beam_variant_parent=("beam_loop", "mother-of-ultra", ("420:1",)),
            dedicated_to="mother-of-ultra", color_parameter=False, palette_colors=32,
            frame_map=[1, 2, 3, 2],
            frame_transforms=[{}, {}, {}, {"flip_v": True}],
        ),
        EffectSpec(
            id="gaia_air_photon_420",
            texture="res://assets/fx/phase3/ultraman-gaia/gaia_air_photon_420.png",
            flow_key="photon_crusher_v4",
            source_path="art/fighters/ultraman-gaia/flow-20261125/fx/photon_crusher_v4.png",
            layout="4x1", cell=(452, 96), anchor=(12, 48),
            fit="left_beam", max_beam_reach=420, beam_splice_mid=(0.42, 0.68), max_aspect_stretch=1.38,
            ticks=4, loop=True, full_frame=True, emission_anchor=True,
            beam_variant_parent=("beam_loop", "ultraman-gaia", ("420:1",)),
            dedicated_to="ultraman-gaia", color_parameter=False, palette_colors=32,
            frame_map=[1, 2, 3, 2],
            frame_transforms=[{}, {}, {"flip_v": True}, {"flip_v": True}],
        ),
        EffectSpec(
            id="king_air_flasher_280",
            texture="res://assets/fx/phase3/ultraman-king/king_air_flasher_280.png",
            flow_key="king_flasher_v4",
            source_path="art/fighters/ultraman-king/flow-20261125/fx/king_flasher_v4.png",
            layout="4x1", cell=(312, 84), anchor=(12, 42),
            fit="left_beam", max_beam_reach=280, beam_splice_mid=(0.38, 0.72), max_aspect_stretch=1.38,
            ticks=2, loop=True, full_frame=True, emission_anchor=True,
            beam_variant_parent=("beam_loop", "ultraman-king", ("280:1",)),
            dedicated_to="ultraman-king", color_parameter=False, palette_colors=32,
            frame_map=[0, 1, 2, 3],
        ),

        # =====================================================================
        # G. ULTRASEVEN NEW FLOW FX (Track 2)
        # =====================================================================
        EffectSpec(
            id="seven_fx_q_charge_start",
            texture="res://assets/fx/phase3/ultraseven/seven_fx_q_charge_start.png",
            flow_key="seven_q_charge",
            source_path="art/fighters/ultraseven/flow-20261124/fx/q_charge_ring/nb-2.jpg",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="ultraseven", exclude_fighter="ultraseven",
            scale_mult=0.92, black_thresh=24, palette_colors=24,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 0, 1, 1, 2, 2, 3, 3, 0], frame_transforms=q_start_xf,
        ),
        EffectSpec(
            id="seven_fx_q_charge",
            texture="res://assets/fx/phase3/ultraseven/seven_fx_q_charge.png",
            flow_key="seven_q_charge",
            source_path="art/fighters/ultraseven/flow-20261124/fx/q_charge_ring/nb-2.jpg",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=2, loop=True, full_frame=True, behind_fighter=True,
            dedicated_to="ultraseven", exclude_fighter="ultraseven",
            scale_mult=0.92, black_thresh=24, palette_colors=24,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3], frame_transforms=q_loop_xf,
        ),
        EffectSpec(
            id="seven_fx_q_charge_stop",
            texture="res://assets/fx/phase3/ultraseven/seven_fx_q_charge_stop.png",
            flow_key="seven_q_charge",
            source_path="art/fighters/ultraseven/flow-20261124/fx/q_charge_ring/nb-2.jpg",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="ultraseven", exclude_fighter="ultraseven",
            scale_mult=0.92, black_thresh=24, palette_colors=24,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[3, 3, 2, 2, 1, 1, 0, 0, 0], frame_transforms=q_stop_xf,
        ),
        EffectSpec(
            id="seven_fx_burst_wave",
            texture="res://assets/fx/phase3/ultraseven/seven_fx_burst_wave.png",
            flow_key="seven_burst_wave",
            source_path="art/fighters/ultraseven/flow-20261124/fx/burst_wave/nb-2.jpg",
            layout="1x4", cell=(192, 192), anchor=(96, 104),
            fit="burst", ticks=2, loop=False,
            dedicated_to="ultraseven", color_parameter=False, palette_colors=24,
            frame_map=[0, 1, 1, 2, 2, 3, 3, 3],
            frame_transforms=[{"scale": 0.72}, {"scale": 0.88}, {}, {"scale": 0.94}, {}, {"scale": 0.96}, {"fade_keep": 0.68}, {"fade_keep": 0.40}],
        ),
        EffectSpec(
            id="seven_fx_air_pulse_flight",
            texture="res://assets/fx/phase3/ultraseven/seven_fx_air_pulse_flight.png",
            flow_key="emerium_beam_v4",
            source_path="art/fighters/ultraseven/flow-20261125/fx/emerium_beam_v4.png",
            layout="4x1", cell=(88, 76), anchor=(20, 18),
            fit="diag_tl_beam", rotate_deg=-38.0, ticks=2, loop=True,
            dedicated_to="ultraseven", color_parameter=False, emission_anchor=True, palette_colors=32,
            frame_map=[0, 1, 2, 3, 1, 2],
        ),
        EffectSpec(
            id="seven_pixelfx_emerium_air",
            texture="res://assets/fx/phase3/ultraseven/seven_pixelfx_emerium_air.png",
            flow_key="emerium_beam_v4",
            source_path="art/fighters/ultraseven/flow-20261125/fx/emerium_beam_v4.png",
            layout="4x1", cell=(88, 76), anchor=(20, 58),
            fit="diag_bl_beam", rotate_deg=38.0, ticks=2, loop=True,
            dedicated_to="ultraseven", color_parameter=False, emission_anchor=True, palette_colors=32,
            frame_map=[0, 1, 2, 3, 1, 2, 3, 0],
        ),

        # =====================================================================
        # H. ULTRAMAN-JACK SKILL FX (Track 0/1: <=32c, binary alpha, value_ramp)
        # =====================================================================
        EffectSpec(
            id="jack_fx_q_charge_start",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_q_charge_start.png",
            flow_key="q_charge_ring_v2",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="ultraman-jack", exclude_fighter="ultraman-jack", color_parameter=False,
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            value_ramp=jack_bracelet_ramp, ramp_highlight=0.35,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 0, 1, 1, 2, 2, 3, 3, 0], frame_transforms=q_start_xf,
        ),
        EffectSpec(
            id="jack_fx_q_charge",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_q_charge.png",
            flow_key="q_charge_ring_v2",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=2, loop=True, full_frame=True, behind_fighter=True,
            dedicated_to="ultraman-jack", exclude_fighter="ultraman-jack", color_parameter=False,
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            value_ramp=jack_bracelet_ramp, ramp_highlight=0.35,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3], frame_transforms=q_loop_xf,
        ),
        EffectSpec(
            id="jack_fx_q_charge_stop",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_q_charge_stop.png",
            flow_key="q_charge_ring_v2",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="ultraman-jack", exclude_fighter="ultraman-jack", color_parameter=False,
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            value_ramp=jack_bracelet_ramp, ramp_highlight=0.35,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[3, 3, 2, 2, 1, 1, 0, 0, 0], frame_transforms=q_stop_xf,
        ),
        EffectSpec(
            id="jack_fx_burst_wave",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_burst_wave.png",
            flow_key="burst_wave",
            layout="1x4", cell=(192, 192), anchor=(96, 96),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_bracelet_ramp, ramp_highlight=0.30,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="jack_fx_short_beam",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_short_beam.png",
            flow_key="specium_ray_v4",
            source_path="art/fighters/zoffy/flow-20261125/fx/specium_ray_v4.png",
            layout="4x1", cell=(488, 96), anchor=(12, 48),
            fit="left_beam", max_beam_reach=450, beam_splice_mid=(0.44, 0.66), max_aspect_stretch=1.38,
            ticks=1, loop=False, full_frame=True, emission_anchor=True,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=32,
            value_ramp=jack_specium_ramp, ramp_highlight=0.32,
            frame_map=beam8_map, frame_transforms=beam8_xf,
        ),
        EffectSpec(
            id="jack_fx_short_start",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_short_start.png",
            flow_key="muzzle_flare",
            layout="1x4", cell=(64, 56), anchor=(22, 28),
            fit="left_center", ticks=1, loop=False,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_specium_ramp, ramp_highlight=0.25,
            frame_map=start6_map, frame_transforms=start6_xf,
        ),
        EffectSpec(
            id="jack_fx_short_hit",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_short_hit.png",
            flow_key="explosion_blue",
            layout="1x4", cell=(96, 96), anchor=(48, 48),
            fit="burst", ticks=2, loop=False, scale_mult=0.88,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_specium_ramp, ramp_highlight=0.28,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="jack_fx_air_pulse_flight",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_air_pulse_flight.png",
            flow_key="air_pulse_flight",
            layout="2x2", cell=(76, 80), anchor=(22, 20),
            fit="diag_tl_beam", ticks=2, loop=True, scale_mult=1.08,
            dedicated_to="ultraman-jack", color_parameter=False, emission_anchor=True, palette_colors=28,
            value_ramp=jack_specium_ramp, ramp_highlight=0.30,
            frame_map=[1, 2, 3, 2, 1, 2],
        ),
        EffectSpec(
            id="jack_fx_air_pulse_trail",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_air_pulse_trail.png",
            flow_key="air_pulse_flight",
            layout="2x2", cell=(64, 56), anchor=(32, 28),
            fit="sequence_center", ticks=2, loop=True, scale_mult=0.84,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_specium_ramp,
            frame_map=[2, 3, 1, 0], frame_transforms=[{"fade_keep": 0.56}] * 4,
        ),
        EffectSpec(
            id="jack_fx_air_pulse_hit",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_air_pulse_hit.png",
            flow_key="explosion_blue",
            layout="1x4", cell=(96, 96), anchor=(48, 48),
            fit="burst", ticks=2, loop=False, scale_mult=0.82,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_specium_ramp, ramp_highlight=0.28,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="jack_fx_fog_beam_flight",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_fog_beam_flight.png",
            flow_key="frost_cone",
            layout="4x1", cell=(168, 124), anchor=(18, 96),
            fit="diag_bl_beam", rotate_deg=24.0, ticks=2, loop=True, scale_mult=0.92,
            dedicated_to="ultraman-jack", color_parameter=False, emission_anchor=True, palette_colors=32,
            value_ramp=jack_fog_ramp, ramp_highlight=0.28,
            frame_map=[0, 1, 2, 3, 2, 1],
        ),
        EffectSpec(
            id="jack_fx_fog_beam_hit",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_fog_beam_hit.png",
            flow_key="frost_hit",
            layout="1x4", cell=(128, 128), anchor=(64, 64),
            fit="burst", ticks=2, loop=False, scale_mult=0.92,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_fog_hit_ramp, ramp_highlight=0.14,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="jack_fx_saw_flight",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_saw_flight.png",
            flow_key="jack_orig_saw",
            source_path="assets/fx/phase3/ultraman-jack/saw_flight/atlas.png",
            layout="atlas_4", cell=(80, 64), anchor=(40, 32),
            fit="sequence_center", ticks=2, loop=True,
            dedicated_to="ultraman-jack", color_parameter=False, emission_anchor=True, palette_colors=28,
            value_ramp=jack_specium_ramp, ramp_highlight=0.28,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="jack_fx_saw_trail",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_saw_trail.png",
            flow_key="jack_orig_saw",
            source_path="assets/fx/phase3/ultraman-jack/saw_flight/atlas.png",
            layout="atlas_4", cell=(80, 56), anchor=(46, 28),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.84,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_specium_ramp,
            frame_map=[0, 1, 2, 3],
            frame_transforms=[{"fade_keep": 0.58, "trim_tail_left": 0.28}] * 4,
        ),
        EffectSpec(
            id="jack_fx_saw_hit",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_saw_hit.png",
            flow_key="explosion_blue",
            layout="1x4", cell=(120, 120), anchor=(60, 60),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_specium_ramp, ramp_highlight=0.28,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="jack_fx_lance_flight",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_lance_flight.png",
            flow_key="jack_orig_lance",
            source_path="assets/fx/phase3/ultraman-jack/lance2_flight/atlas.png",
            layout="atlas_4", cell=(224, 64), anchor=(112, 32),
            fit="sequence_center", ticks=2, loop=True, black_thresh=16, sat_scale=1.10,
            dedicated_to="ultraman-jack", color_parameter=False, emission_anchor=True, palette_colors=32,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="jack_fx_lance_trail",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_lance_trail.png",
            flow_key="jack_orig_lance_trail",
            source_path="assets/fx/phase3/ultraman-jack/lance2_trail/atlas.png",
            layout="atlas_4", cell=(192, 64), anchor=(112, 32),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, black_thresh=16,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_specium_ramp,
            frame_map=[0, 1, 2, 3], frame_transforms=[{"fade_keep": 0.62}] * 4,
        ),
        EffectSpec(
            id="jack_fx_lance_hit",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_lance_hit.png",
            flow_key="explosion_blue",
            layout="1x4", cell=(128, 128), anchor=(64, 64),
            fit="burst", ticks=2, loop=False, scale_mult=0.92,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_specium_ramp, ramp_highlight=0.28,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="jack_fx_spark_flight",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_spark_flight.png",
            flow_key="jack_orig_spark",
            source_path="assets/fx/phase3/ultraman-jack/spark2_flight/atlas.png",
            layout="atlas_4", cell=(72, 64), anchor=(24, 32),
            fit="sequence_center", ticks=2, loop=True, black_thresh=16, sat_scale=1.12,
            dedicated_to="ultraman-jack", color_parameter=False, emission_anchor=True, palette_colors=32,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="jack_fx_spark_trail",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_spark_trail.png",
            flow_key="jack_orig_spark_trail",
            source_path="assets/fx/phase3/ultraman-jack/spark2_trail/atlas.png",
            layout="atlas_4", cell=(112, 56), anchor=(68, 28),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, black_thresh=16,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_specium_ramp,
            frame_map=[0, 1, 2, 3], frame_transforms=[{"fade_keep": 0.58}] * 4,
        ),
        EffectSpec(
            id="jack_fx_spark_hit",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_spark_hit.png",
            flow_key="explosion_blue",
            layout="1x4", cell=(120, 120), anchor=(60, 60),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_bracelet_ramp, ramp_highlight=0.28,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="jack_fx_ultra_cross_flight",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_ultra_cross_flight.png",
            flow_key="pulse_flight",
            layout="2x2", cell=(112, 64), anchor=(24, 32),
            fit="left_center", ticks=2, loop=True, scale_mult=1.12,
            dedicated_to="ultraman-jack", color_parameter=False, emission_anchor=True, palette_colors=32,
            value_ramp=jack_cross_ramp, ramp_highlight=0.25,
            frame_map=[0, 1, 2, 3, 1, 2],
        ),
        EffectSpec(
            id="jack_fx_ultra_cross_trail",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_ultra_cross_trail.png",
            flow_key="pulse_flight",
            layout="2x2", cell=(88, 52), anchor=(48, 26),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.84,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_cross_ramp,
            frame_map=[2, 3, 1, 0],
            frame_transforms=[{"fade_keep": 0.58, "trim_tail_left": 0.28}] * 4,
        ),
        EffectSpec(
            id="jack_fx_ultra_cross_hit",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_ultra_cross_hit.png",
            flow_key="explosion_gold",
            layout="1x4", cell=(136, 136), anchor=(68, 68),
            fit="burst", ticks=2, loop=False, scale_mult=0.92,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_bracelet_ramp, ramp_highlight=0.30,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="jack_fx_shield_barrier",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_shield_barrier.png",
            flow_key="barrier_v2",
            layout="1x4", cell=(112, 160), anchor=(16, 80),
            fit="barrier", barrier_bounds=(-6, -60, 88, 120),
            ticks=3, loop=True, dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_bracelet_ramp, ramp_highlight=0.30,
            extra={"visible_bounds": [-6, -60, 88, 120]},
        ),
        EffectSpec(
            id="jack_fx_shield_reflect_hit",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_shield_reflect_hit.png",
            flow_key="guard_deflect",
            layout="1x4", cell=(104, 104), anchor=(52, 52),
            fit="sequence_center", ticks=1, loop=False, black_thresh=20,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_bracelet_ramp, ramp_highlight=0.28,
            frame_map=[0, 1, 1, 2, 3, 3],
            frame_transforms=[{"scale": 0.74}, {}, {"scale": 1.00}, {}, {"fade_keep": 0.76}, {"fade_keep": 0.45}],
        ),
        EffectSpec(
            id="jack_fx_specium_beam",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_specium_beam.png",
            flow_key="spacium_beam_v4",
            source_path="art/fighters/ultraman/flow-20261125/fx/spacium_beam_v4.png",
            layout="4x1", cell=(488, 128), anchor=(12, 64),
            fit="left_beam", max_beam_reach=448, beam_splice_mid=(0.44, 0.66), max_aspect_stretch=1.38,
            ticks=1, loop=False, full_frame=True, emission_anchor=True,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=32,
            value_ramp=jack_specium_ramp, ramp_highlight=0.35,
            frame_map=beam32_map, frame_transforms=beam32_xf,
        ),
        EffectSpec(
            id="jack_fx_specium_start",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_specium_start.png",
            flow_key="muzzle_flare",
            layout="1x4", cell=(80, 80), anchor=(32, 40),
            fit="left_center", ticks=1, loop=False,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_specium_ramp, ramp_highlight=0.28,
            frame_map=start6_map, frame_transforms=start6_xf,
        ),
        EffectSpec(
            id="jack_fx_specium_hit",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_specium_hit.png",
            flow_key="explosion_blue",
            layout="1x4", cell=(136, 136), anchor=(68, 68),
            fit="burst", ticks=2, loop=False, scale_mult=0.92,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_specium_ramp, ramp_highlight=0.28,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="jack_fx_meteor_kick_wave",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_meteor_kick_wave.png",
            flow_key="crush_wave",
            layout="1x4", cell=(192, 192), anchor=(96, 96),
            fit="burst", ticks=2, loop=False, scale_mult=0.88,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_cinerama_ramp, ramp_highlight=0.35,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="jack_fx_cinerama_beam",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_cinerama_beam.png",
            flow_key="jack_orig_cinerama",
            source_path="assets/fx/phase3/ultraman-jack/cinerama_beam/atlas.png",
            layout="atlas_4", cell=(716, 176), anchor=(12, 88),
            fit="left_beam", max_beam_reach=680, ticks=1, loop=False, full_frame=True, emission_anchor=True,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=32,
            value_ramp=jack_cinerama_ramp, ramp_highlight=0.35,
            frame_map=beam48_map, frame_transforms=beam48_xf,
        ),
        EffectSpec(
            id="jack_fx_cinerama_start",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_cinerama_start.png",
            flow_key="muzzle_flare",
            layout="1x4", cell=(96, 96), anchor=(36, 48),
            fit="left_center", ticks=1, loop=False, scale_mult=1.06,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_cinerama_ramp, ramp_highlight=0.35,
            frame_map=start6_map, frame_transforms=start6_xf,
        ),
        EffectSpec(
            id="jack_fx_cinerama_hit",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_cinerama_hit.png",
            flow_key="explosion_gold",
            layout="1x4", cell=(168, 168), anchor=(84, 84),
            fit="burst", ticks=2, loop=False, scale_mult=0.92,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=28,
            value_ramp=jack_cinerama_ramp, ramp_highlight=0.35,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="jack_fx_cinerama_finish",
            texture="res://assets/fx/phase3/ultraman-jack/jack_fx_cinerama_finish.png",
            flow_key="explosion_gold",
            layout="1x4", cell=(256, 256), anchor=(128, 128),
            fit="burst", ticks=2, loop=False, scale_mult=0.92,
            dedicated_to="ultraman-jack", color_parameter=False, palette_colors=32,
            value_ramp=jack_cinerama_ramp, ramp_highlight=0.35,
            frame_map=[0, 0, 1, 1, 2, 2, 2, 3, 3, 3],
            frame_transforms=[
                {"scale": 0.72}, {}, {"scale": 0.90}, {}, {"scale": 0.95}, {},
                {"fade_keep": 0.86}, {"fade_keep": 0.72}, {"fade_keep": 0.50}, {"fade_keep": 0.34},
            ],
        ),

        # =====================================================================
        # I. FATHER-OF-ULTRA SKILL FX (Track 0/1: <=32c, binary alpha, value_ramp)
        # =====================================================================
        EffectSpec(
            id="father_fx_q_charge_start",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_q_charge_start.png",
            flow_key="q_charge_ring_v2",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="father-of-ultra", exclude_fighter="father-of-ultra", color_parameter=False,
            scale_mult=0.96, black_thresh=24, palette_colors=28,
            value_ramp=father_warm_gold_ramp, ramp_highlight=0.32,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 0, 1, 1, 2, 2, 3, 3, 0], frame_transforms=q_start_xf,
        ),
        EffectSpec(
            id="father_fx_q_charge",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_q_charge.png",
            flow_key="q_charge_ring_v2",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=2, loop=True, full_frame=True, behind_fighter=True,
            dedicated_to="father-of-ultra", exclude_fighter="father-of-ultra", color_parameter=False,
            scale_mult=0.96, black_thresh=24, palette_colors=28,
            value_ramp=father_warm_gold_ramp, ramp_highlight=0.32,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3], frame_transforms=q_loop_xf,
        ),
        EffectSpec(
            id="father_fx_q_charge_stop",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_q_charge_stop.png",
            flow_key="q_charge_ring_v2",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="father-of-ultra", exclude_fighter="father-of-ultra", color_parameter=False,
            scale_mult=0.96, black_thresh=24, palette_colors=28,
            value_ramp=father_warm_gold_ramp, ramp_highlight=0.32,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[3, 3, 2, 2, 1, 1, 0, 0, 0], frame_transforms=q_stop_xf,
        ),
        EffectSpec(
            id="father_fx_burst_wave",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_burst_wave.png",
            flow_key="burst_wave",
            layout="1x4", cell=(192, 192), anchor=(96, 96),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=28,
            value_ramp=father_warm_gold_ramp, ramp_highlight=0.30,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="father_fx_pulse_flight",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_pulse_flight.png",
            flow_key="pulse_flight",
            layout="2x2", cell=(84, 52), anchor=(22, 26),
            fit="left_center", ticks=2, loop=True, scale_mult=1.12,
            dedicated_to="father-of-ultra", color_parameter=False, emission_anchor=True, palette_colors=28,
            value_ramp=father_warm_gold_ramp, ramp_highlight=0.30,
            frame_map=[0, 1, 2, 3, 1, 2],
        ),
        EffectSpec(
            id="father_fx_pulse_hit",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_pulse_hit.png",
            flow_key="explosion_gold",
            layout="1x4", cell=(96, 96), anchor=(48, 48),
            fit="burst", ticks=2, loop=False, scale_mult=0.86,
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=28,
            value_ramp=father_warm_gold_ramp, ramp_highlight=0.28,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="father_fx_arrow_flight",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_arrow_flight.png",
            flow_key="father_orig_crescent",
            source_path="assets/fx/phase3/father-of-ultra/fx-family-20261112-v1/arrow_flight/atlas.png",
            layout="atlas_4", cell=(88, 72), anchor=(24, 36),
            fit="left_center", ticks=2, loop=True, black_thresh=16,
            dedicated_to="father-of-ultra", color_parameter=False, emission_anchor=True, palette_colors=28,
            value_ramp=father_crescent_ramp, ramp_highlight=0.28,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="father_fx_arrow_hit",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_arrow_hit.png",
            flow_key="explosion_gold",
            layout="1x4", cell=(120, 120), anchor=(60, 60),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=28,
            value_ramp=father_crescent_ramp, ramp_highlight=0.28,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="father_fx_spiral",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_spiral.png",
            flow_key="shared_emerald_spiral",
            source_path="art/shared/sources/5be38bcd922993eed7e991b7c587ec2d5b97df6e18ef0c067c6f8e0dd90b119d.png",
            layout="2x2", cell=(112, 80), anchor=(16, 40),
            fit="left_center", ticks=3, loop=True,
            dedicated_to="father-of-ultra", color_parameter=False, emission_anchor=True, palette_colors=28,
            value_ramp=father_warm_gold_ramp, ramp_highlight=0.30,
            frame_map=[1, 2, 3, 1, 2, 3],
        ),
        EffectSpec(
            id="father_fx_spiral_hit",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_spiral_hit.png",
            flow_key="explosion_gold",
            layout="1x4", cell=(128, 128), anchor=(64, 64),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=28,
            value_ramp=father_warm_gold_ramp, ramp_highlight=0.28,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="father_fx_rings",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_rings.png",
            flow_key="shared_rings",
            source_path="art/shared/sources/b5c2d62b1aafa5c2e0bad010aa7002014070044863bceaf2563ce650ae486c53.png",
            layout="2x2", cell=(128, 128), anchor=(32, 64),
            fit="left_center", ticks=3, loop=True,
            dedicated_to="father-of-ultra", color_parameter=False, emission_anchor=True, palette_colors=28,
            value_ramp=father_array_ramp, ramp_highlight=0.28,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="father_fx_rings_hit",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_rings_hit.png",
            flow_key="explosion_gold",
            layout="1x4", cell=(128, 128), anchor=(64, 64),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=28,
            value_ramp=father_array_ramp, ramp_highlight=0.28,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="father_fx_catch_back",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_catch_back.png",
            flow_key="shared_rings",
            source_path="art/shared/sources/b5c2d62b1aafa5c2e0bad010aa7002014070044863bceaf2563ce650ae486c53.png",
            layout="ring_half_back", cell=(128, 128), anchor=(64, 125),
            fit="presized", ticks=2, loop=False,
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=28,
            value_ramp=father_array_ramp, ramp_highlight=0.25,
            frame_map=[0, 1, 2, 3, 3, 3],
            frame_transforms=[{}, {}, {}, {}, {"scale": 0.72, "fade_keep": 0.30}, {"scale": 0.52, "fade_keep": 0.22}],
        ),
        EffectSpec(
            id="father_fx_catch_front",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_catch_front.png",
            flow_key="shared_rings",
            source_path="art/shared/sources/b5c2d62b1aafa5c2e0bad010aa7002014070044863bceaf2563ce650ae486c53.png",
            layout="ring_half_front", cell=(128, 128), anchor=(64, 125),
            fit="presized", ticks=2, loop=False,
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=28,
            value_ramp=father_array_ramp, ramp_highlight=0.25,
            frame_map=[0, 1, 2, 3, 3, 3],
            frame_transforms=[{}, {}, {}, {}, {"scale": 0.72, "fade_keep": 0.30}, {"scale": 0.52, "fade_keep": 0.22}],
        ),
        EffectSpec(
            id="father_fx_barrier",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_barrier.png",
            flow_key="barrier_v2",
            layout="1x4", cell=(112, 160), anchor=(16, 80),
            fit="barrier", barrier_bounds=(-6, -60, 88, 120),
            ticks=3, loop=True, dedicated_to="father-of-ultra", color_parameter=False, palette_colors=28,
            value_ramp=father_barrier_ramp, ramp_highlight=0.28,
            extra={"visible_bounds": [-6, -60, 88, 120]},
        ),
        EffectSpec(
            id="father_fx_ultra_array_flight",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_ultra_array_flight.png",
            flow_key="heavy_orb_flight",
            layout="2x2", cell=(128, 96), anchor=(30, 48),
            fit="left_center", ticks=2, loop=True,
            dedicated_to="father-of-ultra", color_parameter=False, emission_anchor=True, palette_colors=32,
            value_ramp=father_array_ramp, ramp_highlight=0.35,
            frame_map=[0, 1, 2, 3, 0, 1, 2, 3],
        ),
        EffectSpec(
            id="father_fx_ultra_array_trail",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_ultra_array_trail.png",
            flow_key="heavy_orb_flight",
            layout="2x2", cell=(96, 72), anchor=(52, 36),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.72,
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=28,
            value_ramp=father_array_ramp,
            frame_map=[1, 2, 3, 0, 2, 3],
            frame_transforms=[{"fade_keep": 0.54, "trim_tail_left": 0.30}] * 6,
        ),
        EffectSpec(
            id="father_fx_ultra_array_hit",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_ultra_array_hit.png",
            flow_key="explosion_gold",
            layout="1x4", cell=(144, 144), anchor=(72, 72),
            fit="burst", ticks=2, loop=False, scale_mult=0.92,
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=28,
            value_ramp=father_array_ramp, ramp_highlight=0.32,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="father_fx_beam_hit",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_beam_hit.png",
            flow_key="explosion_gold",
            layout="1x4", cell=(144, 144), anchor=(72, 72),
            fit="burst", ticks=2, loop=False, scale_mult=0.92,
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=28,
            value_ramp=father_warm_gold_ramp, ramp_highlight=0.32,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="father_fx_ultra_charge_wave",
            texture="res://assets/fx/phase3/father-of-ultra/father_fx_ultra_charge_wave.png",
            flow_key="burst_wave",
            layout="1x4", cell=(192, 192), anchor=(96, 96),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            dedicated_to="father-of-ultra", color_parameter=False, palette_colors=28,
            value_ramp=father_array_ramp, ramp_highlight=0.32,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),

        # =====================================================================
        # J. ULTRAMAN-ACE SKILL FX (Track 0/1: <=32c, binary alpha, value_ramp)
        # =====================================================================
        EffectSpec(
            id="ace_fx_q_charge_start",
            texture="res://assets/fx/phase3/ultraman-ace/ace_fx_q_charge_start.png",
            flow_key="q_charge_ring_v2",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="ultraman-ace", exclude_fighter="ultraman-ace", color_parameter=False,
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            value_ramp=ace_prism_ramp, ramp_highlight=0.34,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 0, 1, 1, 2, 2, 3, 3, 0], frame_transforms=q_start_xf,
        ),
        EffectSpec(
            id="ace_fx_q_charge",
            texture="res://assets/fx/phase3/ultraman-ace/ace_fx_q_charge.png",
            flow_key="q_charge_ring_v2",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=2, loop=True, full_frame=True, behind_fighter=True,
            dedicated_to="ultraman-ace", exclude_fighter="ultraman-ace", color_parameter=False,
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            value_ramp=ace_prism_ramp, ramp_highlight=0.34,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3], frame_transforms=q_loop_xf,
        ),
        EffectSpec(
            id="ace_fx_q_charge_stop",
            texture="res://assets/fx/phase3/ultraman-ace/ace_fx_q_charge_stop.png",
            flow_key="q_charge_ring_v2",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=1, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="ultraman-ace", exclude_fighter="ultraman-ace", color_parameter=False,
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            value_ramp=ace_prism_ramp, ramp_highlight=0.34,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[3, 3, 2, 2, 1, 1, 0, 0, 0], frame_transforms=q_stop_xf,
        ),
        EffectSpec(
            id="ace_fx_burst_wave",
            texture="res://assets/fx/phase3/ultraman-ace/ace_fx_burst_wave.png",
            flow_key="burst_wave",
            layout="1x4", cell=(192, 192), anchor=(96, 96),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            dedicated_to="ultraman-ace", color_parameter=False, palette_colors=28,
            value_ramp=ace_prism_ramp, ramp_highlight=0.32,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="ace_fx_horiz_blade_flight",
            texture="res://assets/fx/phase3/ultraman-ace/ace_fx_horiz_blade_flight.png",
            flow_key="ace_orig_ultra_disc",
            source_path="assets/fx/phase3/ultraman-ace/ultra_disc_flight/atlas.png",
            layout="atlas_4", cell=(96, 48), anchor=(48, 24),
            fit="sequence_center", ticks=2, loop=True, scale_mult=0.96,
            dedicated_to="ultraman-ace", color_parameter=False, emission_anchor=True, palette_colors=28,
            value_ramp=ace_guillotine_ramp, ramp_highlight=0.18,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="ace_fx_horiz_blade_trail",
            texture="res://assets/fx/phase3/ultraman-ace/ace_fx_horiz_blade_trail.png",
            flow_key="ace_orig_ultra_disc_trail",
            source_path="assets/fx/phase3/ultraman-ace/ultra_disc_trail/atlas.png",
            layout="atlas_4", cell=(104, 48), anchor=(58, 24),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.88,
            dedicated_to="ultraman-ace", color_parameter=False, palette_colors=28,
            value_ramp=ace_guillotine_ramp, ramp_highlight=0.14,
            frame_map=[0, 1, 2, 3],
            frame_transforms=[{"fade_keep": 0.58, "trim_tail_left": 0.25}] * 4,
        ),
        EffectSpec(
            id="ace_fx_horiz_blade_start",
            texture="res://assets/fx/phase3/ultraman-ace/ace_fx_horiz_blade_start.png",
            flow_key="muzzle_flare",
            layout="1x4", cell=(72, 64), anchor=(26, 32),
            fit="left_center", ticks=1, loop=False,
            dedicated_to="ultraman-ace", color_parameter=False, palette_colors=28,
            value_ramp=ace_guillotine_ramp, ramp_highlight=0.18,
            frame_map=start6_map, frame_transforms=start6_xf,
        ),
        EffectSpec(
            id="ace_fx_horiz_blade_hit",
            texture="res://assets/fx/phase3/ultraman-ace/ace_fx_horiz_blade_hit.png",
            flow_key="explosion_gold",
            layout="1x4", cell=(120, 120), anchor=(60, 60),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            dedicated_to="ultraman-ace", color_parameter=False, palette_colors=28,
            value_ramp=ace_guillotine_ramp, ramp_highlight=0.18,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="ace_fx_multi_cut_flight",
            texture="res://assets/fx/phase3/ultraman-ace/ace_fx_multi_cut_flight.png",
            flow_key="ace_orig_saw",
            source_path="assets/fx/phase3/ultraman-ace/ace_saw_flight/atlas.png",
            layout="atlas_4", cell=(108, 56), anchor=(54, 28),
            fit="sequence_center", ticks=2, loop=True, scale_mult=0.96,
            dedicated_to="ultraman-ace", color_parameter=False, emission_anchor=True, palette_colors=28,
            value_ramp=ace_multi_cut_ramp, ramp_highlight=0.16,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="ace_fx_multi_cut_diag_flight",
            texture="res://assets/fx/phase3/ultraman-ace/ace_fx_multi_cut_diag_flight.png",
            flow_key="ace_orig_vblade",
            source_path="assets/fx/phase3/ultraman-ace/vertical_blade_flight/atlas.png",
            layout="atlas_4", cell=(104, 112), anchor=(52, 56),
            fit="sequence_center", rotate_deg=24.0, ticks=2, loop=True, scale_mult=0.96,
            dedicated_to="ultraman-ace", color_parameter=False, emission_anchor=True, palette_colors=28,
            value_ramp=ace_multi_cut_ramp, ramp_highlight=0.16,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="ace_fx_multi_cut_trail",
            texture="res://assets/fx/phase3/ultraman-ace/ace_fx_multi_cut_trail.png",
            flow_key="ace_orig_saw_trail",
            source_path="assets/fx/phase3/ultraman-ace/ace_saw_trail/atlas.png",
            layout="atlas_4", cell=(112, 48), anchor=(62, 24),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.86,
            dedicated_to="ultraman-ace", color_parameter=False, palette_colors=28,
            value_ramp=ace_multi_cut_ramp, ramp_highlight=0.14,
            frame_map=[0, 1, 2, 3],
            frame_transforms=[{"fade_keep": 0.56, "trim_tail_left": 0.28}] * 4,
        ),
        EffectSpec(
            id="ace_fx_multi_cut_start",
            texture="res://assets/fx/phase3/ultraman-ace/ace_fx_multi_cut_start.png",
            flow_key="muzzle_flare",
            layout="1x4", cell=(88, 80), anchor=(32, 40),
            fit="left_center", ticks=1, loop=False, scale_mult=1.04,
            dedicated_to="ultraman-ace", color_parameter=False, palette_colors=28,
            value_ramp=ace_multi_cut_ramp, ramp_highlight=0.16,
            frame_map=start6_map, frame_transforms=start6_xf,
        ),
        EffectSpec(
            id="ace_fx_multi_cut_hit",
            texture="res://assets/fx/phase3/ultraman-ace/ace_fx_multi_cut_hit.png",
            flow_key="explosion_blue",
            layout="1x4", cell=(144, 144), anchor=(72, 72),
            fit="burst", ticks=2, loop=False, scale_mult=0.92,
            dedicated_to="ultraman-ace", color_parameter=False, palette_colors=28,
            value_ramp=ace_multi_cut_ramp, ramp_highlight=0.16,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        # K. ULTRAMAN-TARO SKILL FX (Track 0/1: <=32c, binary alpha, value_ramp)
        EffectSpec(
            id="taro_fx_q_charge_start",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_q_charge_start.png",
            flow_key="q_charge_ring_v2",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=2, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="ultraman-taro", exclude_fighter="ultraman-taro", color_parameter=False,
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            value_ramp=taro_prism_ramp, ramp_highlight=0.32,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 0, 1, 1, 2, 2, 3, 3, 0], frame_transforms=q_start_xf,
        ),
        EffectSpec(
            id="taro_fx_q_charge",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_q_charge.png",
            flow_key="q_charge_ring_v2",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=2, loop=True, full_frame=True, behind_fighter=True,
            dedicated_to="ultraman-taro", exclude_fighter="ultraman-taro", color_parameter=False,
            scale_mult=0.94, black_thresh=24, palette_colors=28,
            value_ramp=taro_prism_ramp, ramp_highlight=0.32,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3], frame_transforms=q_loop_xf,
        ),
        EffectSpec(
            id="taro_fx_q_charge_stop",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_q_charge_stop.png",
            flow_key="q_charge_ring_v2",
            layout="2x2", cell=(256, 256), anchor=(128, 248),
            fit="bottom_center", ticks=2, loop=False, full_frame=True, behind_fighter=True,
            dedicated_to="ultraman-taro", exclude_fighter="ultraman-taro", color_parameter=False,
            scale_mult=0.92, black_thresh=24, palette_colors=28,
            value_ramp=taro_prism_ramp, ramp_highlight=0.32,
            exclude_fighter_clips=("charge_start", "charge", "charge_stop"),
            exclude_clearance_px=6, exclude_policy_offset=(0, 0),
            frame_map=[3, 3, 2, 2, 1, 1, 0, 0, 0], frame_transforms=q_stop_xf,
        ),
        EffectSpec(
            id="taro_fx_burst_wave",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_burst_wave.png",
            flow_key="explosion_gold",
            layout="1x4", cell=(192, 192), anchor=(96, 96),
            fit="burst", ticks=2, loop=False, scale_mult=0.94,
            dedicated_to="ultraman-taro", color_parameter=False, palette_colors=28,
            value_ramp=taro_blaze_ramp, ramp_highlight=0.18,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="taro_fx_rise_bolt_flight",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_rise_bolt_flight.png",
            flow_key="rise_ray_flight", layout="2x2", cell=(128, 112), anchor=(24, 82),
            fit="diag_bl_beam", ticks=2, loop=True,
            dedicated_to="ultraman-taro", color_parameter=False, emission_anchor=True, palette_colors=28,
            value_ramp=taro_blaze_ramp, ramp_highlight=0.18,
            frame_map=[0, 3, 0, 3, 0, 3, 0, 3],
            frame_transforms=[
                {"scale": 0.94}, {"scale": 0.98}, {"scale": 1.04}, {"scale": 1.00},
                {"scale": 0.94}, {"scale": 0.98}, {"scale": 1.04}, {"scale": 1.00},
            ],
        ),
        EffectSpec(
            id="taro_fx_rise_bolt_trail",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_rise_bolt_trail.png",
            flow_key="rise_ray_flight", layout="2x2", cell=(96, 96), anchor=(48, 48),
            fit="sequence_center", ticks=2, loop=True, scale_mult=0.72,
            dedicated_to="ultraman-taro", color_parameter=False, palette_colors=28,
            value_ramp=taro_blaze_ramp, ramp_highlight=0.14,
            frame_map=[0, 3, 0, 3, 0, 3], frame_transforms=[{"fade_keep": 0.54}] * 6,
        ),
        EffectSpec(
            id="taro_fx_rise_bolt_start",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_rise_bolt_start.png",
            flow_key="muzzle_flare", layout="1x4", cell=(80, 72), anchor=(28, 36),
            fit="left_center", ticks=1, loop=False,
            dedicated_to="ultraman-taro", color_parameter=False, palette_colors=28,
            value_ramp=taro_blaze_ramp, ramp_highlight=0.18,
            frame_map=start6_map, frame_transforms=start6_xf,
        ),
        EffectSpec(
            id="taro_fx_rise_bolt_hit",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_rise_bolt_hit.png",
            flow_key="explosion_gold", layout="1x4", cell=(120, 120), anchor=(60, 60),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            dedicated_to="ultraman-taro", color_parameter=False, palette_colors=28,
            value_ramp=taro_blaze_ramp, ramp_highlight=0.26,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="taro_fx_slice_flight",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_slice_flight.png",
            flow_key="taro_orig_cutter",
            source_path="assets/fx/phase3/ultraman-taro/cutter_blades/atlas.png",
            layout="atlas_4", cell=(104, 64), anchor=(52, 32),
            fit="sequence_center", ticks=2, loop=True, scale_mult=0.96,
            dedicated_to="ultraman-taro", color_parameter=False, emission_anchor=True, palette_colors=28,
            value_ramp=taro_slice_ramp, ramp_highlight=0.16,
            frame_map=[0, 1, 2, 3],
        ),
        EffectSpec(
            id="taro_fx_slice_trail",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_slice_trail.png",
            flow_key="taro_orig_cutter_trail",
            source_path="assets/fx/phase3/ultraman-taro/cutter_trail/atlas.png",
            layout="atlas_4", cell=(104, 48), anchor=(58, 24),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.86,
            dedicated_to="ultraman-taro", color_parameter=False, palette_colors=28,
            value_ramp=taro_slice_ramp, ramp_highlight=0.14,
            frame_map=[0, 1, 2, 3],
            frame_transforms=[{"fade_keep": 0.56, "trim_tail_left": 0.25}] * 4,
        ),
        EffectSpec(
            id="taro_fx_slice_start",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_slice_start.png",
            flow_key="muzzle_flare", layout="1x4", cell=(72, 64), anchor=(26, 32),
            fit="left_center", ticks=1, loop=False,
            dedicated_to="ultraman-taro", color_parameter=False, palette_colors=28,
            value_ramp=taro_slice_ramp, ramp_highlight=0.16,
            frame_map=start6_map, frame_transforms=start6_xf,
        ),
        EffectSpec(
            id="taro_fx_slice_hit",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_slice_hit.png",
            flow_key="explosion_blue", layout="1x4", cell=(120, 120), anchor=(60, 60),
            fit="burst", ticks=2, loop=False, scale_mult=0.90,
            dedicated_to="ultraman-taro", color_parameter=False, palette_colors=28,
            value_ramp=taro_slice_ramp, ramp_highlight=0.16,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
        EffectSpec(
            id="taro_fx_dynamite_orb_flight",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_dynamite_orb_flight.png",
            flow_key="heavy_orb_flight", layout="2x2", cell=(128, 96), anchor=(30, 48),
            fit="left_center", ticks=2, loop=True,
            dedicated_to="ultraman-taro", color_parameter=False, emission_anchor=True, palette_colors=28,
            value_ramp=taro_blaze_ramp, ramp_highlight=0.18,
            frame_map=[0, 1, 2, 3, 0, 1, 2, 3],
        ),
        EffectSpec(
            id="taro_fx_dynamite_orb_trail",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_dynamite_orb_trail.png",
            flow_key="heavy_orb_flight", layout="2x2", cell=(96, 72), anchor=(52, 36),
            fit="head_right", ticks=2, loop=True, trail_trim_head=True, scale_mult=0.72,
            dedicated_to="ultraman-taro", color_parameter=False, palette_colors=28,
            value_ramp=taro_blaze_ramp, ramp_highlight=0.14,
            frame_map=[1, 2, 3, 0, 2, 3],
            frame_transforms=[{"fade_keep": 0.54, "trim_tail_left": 0.30}] * 6,
        ),
        EffectSpec(
            id="taro_fx_dynamite_orb_start",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_dynamite_orb_start.png",
            flow_key="muzzle_flare", layout="1x4", cell=(88, 80), anchor=(32, 40),
            fit="left_center", ticks=1, loop=False, scale_mult=1.02,
            dedicated_to="ultraman-taro", color_parameter=False, palette_colors=28,
            value_ramp=taro_blaze_ramp, ramp_highlight=0.18,
            frame_map=start6_map, frame_transforms=start6_xf,
        ),
        EffectSpec(
            id="taro_fx_dynamite_orb_hit",
            texture="res://assets/fx/phase3/ultraman-taro/taro_fx_dynamite_orb_hit.png",
            flow_key="explosion_gold", layout="1x4", cell=(144, 144), anchor=(72, 72),
            fit="burst", ticks=2, loop=False, scale_mult=0.92,
            dedicated_to="ultraman-taro", color_parameter=False, palette_colors=28,
            value_ramp=taro_blaze_ramp, ramp_highlight=0.18,
            frame_map=burst8_map, frame_transforms=burst8_xf,
        ),
    ]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(*, write: bool, check: bool, only: set[str] | None, audit_vfx: bool = False) -> int:
    phase3_registry = json.loads(PHASE3_REGISTRY_PATH.read_text(encoding="utf-8-sig"))
    impact_registry = json.loads(IMPACT_REGISTRY_PATH.read_text(encoding="utf-8-sig"))
    sheet_cache: dict[tuple[Any, ...], list[np.ndarray]] = {}
    catalog = [s for s in specs_catalog() if not only or s.id in only]
    if not catalog:
        print("No matching FX specs.", file=sys.stderr)
        return 1

    requests_meta: dict[str, Any] = {}
    req_paths = [d / "requests.json" for d in reversed(FLOW_DIRS)] + sorted(
        (ROOT / "art/fighters").glob("*/flow-20261125/fx/requests.json")
    )
    for req_path in req_paths:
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
            entry["flow_source"] = meta.get("file", meta.get("path", ""))
            entry["flow_sha256"] = meta.get("sha256", "")

        if write:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(png_bytes)
            if spec.target_registry in ("phase3", "both"):
                p3_entry = dict(entry)
                p3_entry.pop("layer", None)
                phase3_registry[spec.id] = p3_entry
                if spec.beam_variant_parent is not None:
                    parent_id, fighter_id, variant_keys = spec.beam_variant_parent
                    parent_entry = phase3_registry.get(parent_id)
                    if parent_entry is None:
                        raise KeyError(f"{spec.id}: missing beam_variant_parent '{parent_id}' in phase3_projectiles.json")
                    fv = parent_entry.setdefault("beam_fighter_variants", {}).setdefault(fighter_id, {})
                    for vkey in variant_keys:
                        fv[vkey] = dict(p3_entry)
            if spec.target_registry in ("impact", "both"):
                impact_registry[spec.id] = dict(entry)

        if check:
            if not out_path.is_file():
                mismatches.append(f"{spec.id}: missing texture {out_path}")
            else:
                disk_sha = _sha256_bytes(out_path.read_bytes())
                if disk_sha != atlas_sha:
                    mismatches.append(f"{spec.id}: atlas sha mismatch {disk_sha} != {atlas_sha}")
            if spec.target_registry in ("phase3", "both"):
                reg_entry = phase3_registry.get(spec.id)
                if not reg_entry:
                    mismatches.append(f"{spec.id}: missing phase3_projectiles entry")
                else:
                    if reg_entry.get("atlas_sha256") != atlas_sha:
                        mismatches.append(f"{spec.id}: phase3 atlas_sha256 mismatch")
                    if reg_entry.get("frame_boxes") != entry["frame_boxes"]:
                        mismatches.append(f"{spec.id}: phase3 frame_boxes mismatch")
                if spec.beam_variant_parent is not None:
                    parent_id, fighter_id, variant_keys = spec.beam_variant_parent
                    fv = (phase3_registry.get(parent_id) or {}).get("beam_fighter_variants", {}).get(fighter_id, {})
                    for vkey in variant_keys:
                        ventry = fv.get(vkey)
                        if not ventry:
                            mismatches.append(f"{spec.id}: missing beam_fighter_variant {parent_id}/{fighter_id}/{vkey}")
                        elif ventry.get("atlas_sha256") != atlas_sha:
                            mismatches.append(f"{spec.id}: variant {parent_id}/{fighter_id}/{vkey} sha mismatch")
            if spec.target_registry in ("impact", "both"):
                imp_entry = impact_registry.get(spec.id)
                if not imp_entry:
                    mismatches.append(f"{spec.id}: missing impact_effects entry")
                else:
                    if imp_entry.get("atlas_sha256") != atlas_sha:
                        mismatches.append(f"{spec.id}: impact atlas_sha256 mismatch")
            if out_path.is_file():
                disk_arr = np.array(Image.open(out_path).convert("RGBA"))
                alphas = set(int(v) for v in np.unique(disk_arr[:, :, 3]))
                if not alphas.issubset({0, 255}):
                    mismatches.append(f"{spec.id}: non-binary alpha {sorted(alphas)}")

        payload: dict[str, Any] = {
            "id": spec.id,
            "mode": "write" if write else ("audit" if audit_vfx and not check else "check"),
            "texture": spec.texture,
            "rects": len(entry["rects"]),
            "cell": list(spec.cell),
            "sha256": atlas_sha[:16],
        }
        if audit_vfx:
            audit_src = np.array(Image.open(out_path).convert("RGBA"), dtype=np.uint8) if out_path.is_file() else np.array(atlas, dtype=np.uint8)
            payload["vfx_audit"] = audit_fx_atlas(audit_src, entry["rects"], spec=spec)
        print(json.dumps(payload, ensure_ascii=False))

    if write and not only:
        for stale_id in DEPRECATED_PER_FIGHTER_MELEE_AND_CRUSH_IDS:
            phase3_registry.pop(stale_id, None)
            impact_registry.pop(stale_id, None)

    if write:
        PHASE3_REGISTRY_PATH.write_text(json.dumps(phase3_registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        IMPACT_REGISTRY_PATH.write_text(json.dumps(impact_registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if check:
        if not only:
            for stale_id in DEPRECATED_PER_FIGHTER_MELEE_AND_CRUSH_IDS:
                if stale_id in phase3_registry or stale_id in impact_registry:
                    mismatches.append(f"{stale_id}: deprecated per-fighter melee/crush id still present")
        if mismatches:
            for msg in mismatches:
                print("FAIL:", msg, file=sys.stderr)
            return 1
        print(f"INSTALL_FLOW_FX PASS ({len(catalog)} entries)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Process all shared and fighter-specific Flow FX entries")
    parser.add_argument("--id", action="append", default=[], help="Process specific FX id(s)")
    parser.add_argument("--write", action="store_true", help="Write PNG atlases and update phase3_projectiles.json")
    parser.add_argument("--check", action="store_true", help="Deterministically verify atlases, SHA-256, and registry")
    parser.add_argument("--audit-vfx", action="store_true", help="Run vfx-review anti-plain luminance/timing/gate metrics")
    args = parser.parse_args()
    only = set(args.id) if args.id else None
    if not args.all and not only:
        parser.error("Specify --all or --id <fx_id>")
    if not args.write and not args.check and not args.audit_vfx:
        parser.error("Specify --write, --check, and/or --audit-vfx")
    return run(write=args.write, check=args.check, only=only, audit_vfx=args.audit_vfx)


if __name__ == "__main__":
    raise SystemExit(main())
