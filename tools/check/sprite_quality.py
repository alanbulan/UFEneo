"""通用精灵像素质检硬门 CLI（无任何角色硬编码）。

硬门指标（与 docs/HANDBOOK.md 4.3 节对齐）：
1. 真实 Alpha 与辉光门：主体（alpha>=200 最大 4 连通块）外扩 3 px 外，
   alpha>=200 像素数 == 0 且 alpha>=16 像素数 <= 100；成品帧要求二值 Alpha {0, 255}。
2. 游离孤岛像素检测：4 连通分离碎点（<=16 px 或非多部件豁免片段内 >1 连通块）。
3. 全套共用调色板颜色数 <= 32。
4. 站姿高度相对锚点偏差 <= 8%，同组相邻站姿帧高度突变 <= 10%（蹲/躺/被投/腾空豁免并登记）。
5. 走路循环帧时长方差 variance == 0，且相邻帧存在可见像素位移（非整图平移）。

用法：
    .venv/bin/python tools/check/sprite_quality.py --fighter ultraseven
    .venv/bin/python tools/check/sprite_quality.py --frames f0.png f1.png --anchor idle.png --ticks 10,10
    .venv/bin/python tools/check/sprite_quality.py --dir art/fighters/<id>/stage1/cells --anchor anchor.png
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import statistics
import sys
from typing import Any

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
MAX_PALETTE_COLORS = 32
GLOW_DILATION_RADIUS = 3
MAX_OUTER_ALPHA16 = 100
DEFAULT_STRAY_ISLAND_AREA = 16
STANDING_ANCHOR_TOLERANCE = 0.08
STANDING_ADJACENT_TOLERANCE = 0.10
DEFAULT_MIN_WALK_DIFF_PX = 20
INTENTIONAL_BODY_SCALE_CLIPS = frozenset({"capture_shrinking", "capture_restore"})
AREA_RATIO_ERR_MAX = 1.38
AREA_RATIO_WARN_MAX = 1.28
AREA_RATIO_ERR_MIN = 0.40
AREA_RATIO_LOW_GUARD = 0.68
IDLE_INTERNAL_AREA_TOLERANCE = 0.12

# 非站姿豁免列表（蹲、躺、被投、腾空、倒地、滚翻等），只登记不按站姿站高门判错。
NON_STANDING_TOKENS = (
    "crouch", "sweep", "slide", "down", "ko", "defeat", "wake", "roll", "flip", "bounce",
    "thrown", "air", "jump", "takeoff", "launch", "fall", "dive",
    "chase", "vertical", "diagonal", "hit_crouch", "hit_air",
    "block_crouch", "guard_crouch", "low_pulse", "capture_", "backstep",
)
MULTI_COMPONENT_TOKENS = (
    "air_special", "throw", "thrown", "special", "motion_", "win", "victory", "intro", "taunt",
)
WALK_CLIPS = ("walk_forward", "walk_back")


def is_standing_clip(clip_name: str) -> bool:
    low = clip_name.lower()
    return not any(token in low for token in NON_STANDING_TOKENS)


def allows_multi_component(clip_name: str) -> bool:
    low = clip_name.lower()
    return any(token in low for token in MULTI_COMPONENT_TOKENS)


def analyze_frame(arr: np.ndarray, *, max_stray_area: int = DEFAULT_STRAY_ISLAND_AREA) -> dict[str, Any]:
    alpha = arr[:, :, 3]
    alpha_values = sorted(int(v) for v in np.unique(alpha))
    visible = alpha > 0
    if not visible.any():
        return {
            "empty": True,
            "alpha_values": alpha_values,
            "binary_alpha": False,
            "height": 0,
            "width": 0,
            "area": 0,
            "thick_max": 0.0,
            "thick_p85": 0.0,
            "glow_out200": 0,
            "glow_out16": 0,
            "components": 0,
            "stray_islands": [],
        }

    ys, xs = np.nonzero(visible)
    height = int(ys.max() - ys.min() + 1)
    width = int(xs.max() - xs.min() + 1)
    solid128 = (alpha >= 128).astype(np.uint8)
    area = int(solid128.sum())
    if area > 0:
        pad = np.pad(solid128, 1, mode="constant")
        dt = cv2.distanceTransform(pad, cv2.DIST_L2, 5)[1:-1, 1:-1]
        dt_vals = dt[solid128 > 0]
        thick_max = round(float(dt_vals.max()), 3)
        thick_p85 = round(float(np.percentile(dt_vals, 85)), 3)
    else:
        thick_max = 0.0
        thick_p85 = 0.0

    solid200 = (alpha >= 200).astype(np.uint8)
    n200, labels200, stats200, _ = cv2.connectedComponentsWithStats(solid200, connectivity=4)
    if n200 <= 1:
        glow_out200 = int(np.count_nonzero(alpha >= 200))
        glow_out16 = int(np.count_nonzero(alpha >= 16))
    else:
        areas = stats200[1:, cv2.CC_STAT_AREA]
        main_label = 1 + int(np.argmax(areas))
        main_mask = (labels200 == main_label).astype(np.uint8)
        kernel = np.ones((GLOW_DILATION_RADIUS * 2 + 1, GLOW_DILATION_RADIUS * 2 + 1), np.uint8)
        dilated = cv2.dilate(main_mask, kernel, iterations=1) > 0
        glow_out200 = int(np.count_nonzero((alpha >= 200) & ~dilated))
        glow_out16 = int(np.count_nonzero((alpha >= 16) & ~dilated))

    mask_nonzero = (alpha > 0).astype(np.uint8)
    n_comp, _, stats_comp, _ = cv2.connectedComponentsWithStats(mask_nonzero, connectivity=4)
    comp_areas = [int(stats_comp[i, cv2.CC_STAT_AREA]) for i in range(1, n_comp)]
    main_area = max(comp_areas, default=0)
    stray = [
        {"area": int(stats_comp[i, cv2.CC_STAT_AREA]),
         "bbox": [int(stats_comp[i, cv2.CC_STAT_LEFT]), int(stats_comp[i, cv2.CC_STAT_TOP]),
                  int(stats_comp[i, cv2.CC_STAT_WIDTH]), int(stats_comp[i, cv2.CC_STAT_HEIGHT])]}
        for i in range(1, n_comp)
        if int(stats_comp[i, cv2.CC_STAT_AREA]) <= max_stray_area and int(stats_comp[i, cv2.CC_STAT_AREA]) < main_area
    ]

    return {
        "empty": False,
        "alpha_values": alpha_values,
        "binary_alpha": set(alpha_values).issubset({0, 255}) and 255 in alpha_values,
        "height": height,
        "width": width,
        "area": area,
        "thick_max": thick_max,
        "thick_p85": thick_p85,
        "glow_out200": glow_out200,
        "glow_out16": glow_out16,
        "components": max(0, n_comp - 1),
        "stray_islands": stray,
    }


def _aligned_pose_diff(arr_a: np.ndarray, arr_b: np.ndarray) -> tuple[int, int]:
    """返回 (同画布不同像素数, 对齐各自底边中心后的轮廓异或像素数)。"""
    if arr_a.shape == arr_b.shape:
        raw_diff = int(np.count_nonzero(np.any(arr_a != arr_b, axis=-1)))
    else:
        ch = max(arr_a.shape[0], arr_b.shape[0])
        cw = max(arr_a.shape[1], arr_b.shape[1])
        ca_pad = np.zeros((ch, cw, 4), dtype=np.uint8)
        cb_pad = np.zeros((ch, cw, 4), dtype=np.uint8)
        ca_pad[ch - arr_a.shape[0] :, (cw - arr_a.shape[1]) // 2 : (cw - arr_a.shape[1]) // 2 + arr_a.shape[1]] = arr_a
        cb_pad[ch - arr_b.shape[0] :, (cw - arr_b.shape[1]) // 2 : (cw - arr_b.shape[1]) // 2 + arr_b.shape[1]] = arr_b
        raw_diff = int(np.count_nonzero(np.any(ca_pad != cb_pad, axis=-1)))
    ma = arr_a[:, :, 3] > 0
    mb = arr_b[:, :, 3] > 0
    if not ma.any() or not mb.any():
        return raw_diff, 0
    ya, xa = np.nonzero(ma)
    yb, xb = np.nonzero(mb)
    ca = ma[int(ya.min()):int(ya.max()) + 1, int(xa.min()):int(xa.max()) + 1]
    cb = mb[int(yb.min()):int(yb.max()) + 1, int(xb.min()):int(xb.max()) + 1]
    h = max(ca.shape[0], cb.shape[0])
    w = max(ca.shape[1], cb.shape[1])
    pa = np.zeros((h, w), dtype=bool)
    pb = np.zeros((h, w), dtype=bool)
    pa[h - ca.shape[0] :, (w - ca.shape[1]) // 2 : (w - ca.shape[1]) // 2 + ca.shape[1]] = ca
    pb[h - cb.shape[0] :, (w - cb.shape[1]) // 2 : (w - cb.shape[1]) // 2 + cb.shape[1]] = cb
    aligned_xor = int(np.count_nonzero(pa ^ pb))
    return raw_diff, aligned_xor


def inspect_clip_sequence(
    clip_name: str,
    frames: list[np.ndarray],
    *,
    ticks: list[int] | None = None,
    anchor_height: int | None = None,
    idle_area: float | None = None,
    idle_thick: float | None = None,
    idle_thick_p85: float | None = None,
    allow_soft_alpha: bool = False,
    allow_multi_component: bool | None = None,
    max_stray_area: int = DEFAULT_STRAY_ISLAND_AREA,
    min_walk_diff: int = DEFAULT_MIN_WALK_DIFF_PX,
    standing_override: bool | None = None,
    standing_by_frame: list[bool | None] | None = None,
    standing_reasons: list[str | None] | None = None,
    palette_colors: set[tuple[int, int, int]] | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    exempt_frames: list[dict[str, Any]] = []
    frame_rows: list[dict[str, Any]] = []

    standing_clip = standing_override if standing_override is not None else is_standing_clip(clip_name)
    if standing_by_frame is not None and len(standing_by_frame) != len(frames):
        raise ValueError(f"{clip_name}: standing_by_frame 张数与图帧不符")
    if standing_reasons is not None and len(standing_reasons) != len(frames):
        raise ValueError(f"{clip_name}: standing_reasons 张数与图帧不符")
    multi_ok = allow_multi_component if allow_multi_component is not None else allows_multi_component(clip_name)

    prev_standing_h: int | None = None
    idle_frame0_area: float | None = None
    for idx, arr in enumerate(frames):
        info = analyze_frame(arr, max_stray_area=max_stray_area)
        frame_standing = standing_clip
        if standing_clip and standing_by_frame is not None and standing_by_frame[idx] is not None:
            frame_standing = standing_by_frame[idx]
        info["clip"] = clip_name
        info["frame"] = idx
        info["standing"] = frame_standing
        frame_rows.append(info)

        if info["empty"]:
            errors.append(f"{clip_name}[{idx:02d}]: 帧全透明无像素")
            continue

        if clip_name == "idle":
            if idx == 0:
                idle_frame0_area = float(info["area"])
            elif idle_frame0_area and idle_frame0_area > 0:
                idle_drift = abs(info["area"] - idle_frame0_area) / idle_frame0_area
                if idle_drift > IDLE_INTERNAL_AREA_TOLERANCE:
                    errors.append(
                        f"idle[{idx:02d}]: 待机内部面积相对 idle[0] 偏差 {idle_drift:.1%} "
                        f"(>{IDLE_INTERNAL_AREA_TOLERANCE:.0%}, area={info['area']} vs {int(idle_frame0_area)})"
                    )

        if palette_colors is not None:
            visible = arr[:, :, 3] >= (128 if allow_soft_alpha else 1)
            if visible.any():
                uniq = np.unique(arr[:, :, :3][visible].reshape(-1, 3), axis=0)
                palette_colors.update((int(r), int(g), int(b)) for r, g, b in uniq)

        if not allow_soft_alpha and not info["binary_alpha"]:
            errors.append(f"{clip_name}[{idx:02d}]: Alpha 非二值 {info['alpha_values'][:8]}")
        if info["glow_out200"] > 0:
            errors.append(f"{clip_name}[{idx:02d}]: 辉光门失败 out200={info['glow_out200']} (>0)")
        if info["glow_out16"] > MAX_OUTER_ALPHA16:
            errors.append(f"{clip_name}[{idx:02d}]: 辉光门失败 out16={info['glow_out16']} (>{MAX_OUTER_ALPHA16})")
        if info["stray_islands"]:
            errors.append(
                f"{clip_name}[{idx:02d}]: 检测到 {len(info['stray_islands'])} 处游离孤岛像素"
            )
        if not multi_ok and info["components"] > 1:
            warnings.append(f"{clip_name}[{idx:02d}]: 连通块 {info['components']} (>1)")

        if idle_area and idle_area > 0 and clip_name not in INTENTIONAL_BODY_SCALE_CLIPS:
            area_ratio = info["area"] / idle_area
            thick_ratio = (info["thick_max"] / idle_thick) if (idle_thick and idle_thick > 0) else 1.0
            tp85_ratio = (info["thick_p85"] / idle_thick_p85) if (idle_thick_p85 and idle_thick_p85 > 0) else 1.0
            wide_span = bool(anchor_height and anchor_height > 0 and info["width"] > 1.32 * anchor_height)
            tucked_ok = (
                (not frame_standing)
                and tp85_ratio >= 0.84
                and thick_ratio >= 0.72
                and (not anchor_height or max(info["width"], info["height"]) <= 0.95 * anchor_height)
            )
            info["area_ratio"] = round(area_ratio, 3)
            info["thick_ratio"] = round(thick_ratio, 3)
            info["tp85_ratio"] = round(tp85_ratio, 3)
            err_hi = (
                area_ratio > AREA_RATIO_ERR_MAX
                or (area_ratio > AREA_RATIO_WARN_MAX and (thick_ratio > 1.18 or tp85_ratio > 1.22 or wide_span))
                or (area_ratio > 1.18 and thick_ratio > 1.34 and tp85_ratio > 1.38)
            )
            err_lo = (
                area_ratio < AREA_RATIO_ERR_MIN
                or (area_ratio < AREA_RATIO_LOW_GUARD and (frame_standing or tp85_ratio < 0.84 or thick_ratio < 0.72))
            )
            warn_hi = (not err_hi) and area_ratio > 1.30
            warn_lo = (not err_lo) and area_ratio < 0.62 and (not tucked_ok)
            if err_hi or err_lo:
                errors.append(
                    f"{clip_name}[{idx:02d}]: 跨剪辑体型越界 area={area_ratio:.2f}x "
                    f"(thick={thick_ratio:.2f}x, tp85={tp85_ratio:.2f}x, {info['width']}x{info['height']})"
                )
            elif warn_hi or warn_lo:
                warnings.append(
                    f"{clip_name}[{idx:02d}]: 跨剪辑体型偏离 area={area_ratio:.2f}x "
                    f"(thick={thick_ratio:.2f}x, tp85={tp85_ratio:.2f}x, {info['width']}x{info['height']})"
                )

        h = info["height"]
        if not frame_standing:
            reason = (
                standing_reasons[idx]
                if standing_reasons is not None and standing_reasons[idx]
                else "non_standing_pose"
            )
            exempt_frames.append({"clip": clip_name, "frame": idx, "height": h, "reason": reason})
            prev_standing_h = None
            continue

        if anchor_height and anchor_height > 0:
            drift = abs(h - anchor_height) / anchor_height
            if drift > STANDING_ANCHOR_TOLERANCE:
                errors.append(
                    f"{clip_name}[{idx:02d}]: 站高 {h} 相对锚点 {anchor_height} 偏差 {drift:.1%} (>8%)"
                )
        if prev_standing_h is not None and min(h, prev_standing_h) > 0:
            jump = abs(h - prev_standing_h) / min(h, prev_standing_h)
            if jump > STANDING_ADJACENT_TOLERANCE:
                errors.append(
                    f"{clip_name}[{idx:02d}]: 相邻站姿高度突变 {prev_standing_h}->{h} ({jump:.1%} > 10%)"
                )
        prev_standing_h = h

    is_walk = clip_name in WALK_CLIPS or "walk" in clip_name.lower()
    if is_walk and ticks:
        mean_t = sum(ticks) / len(ticks)
        variance = sum((t - mean_t) ** 2 for t in ticks) / len(ticks)
        if variance != 0:
            errors.append(f"{clip_name}: 走路帧时长方差 variance={variance:.4f} (!=0), ticks={ticks}")
    if is_walk and len(frames) >= 2:
        for i in range(len(frames)):
            nxt = (i + 1) % len(frames)
            raw_diff, aligned_xor = _aligned_pose_diff(frames[i], frames[nxt])
            if raw_diff < min_walk_diff or aligned_xor == 0:
                errors.append(
                    f"{clip_name}[{i:02d}->{nxt:02d}]: 走路相邻帧位移不足 raw_diff={raw_diff}, aligned_xor={aligned_xor}"
                )

    return {
        "clip": clip_name,
        "frames": len(frames),
        "standing": standing_clip,
        "frame_metrics": frame_rows,
        "exempt_frames": exempt_frames,
        "errors": errors,
        "warnings": warnings,
    }


def _load_fighter_clips(fighter: str) -> tuple[dict[str, tuple[list[np.ndarray], list[int]]], int | None]:
    manifest_path = ROOT / f"assets/fighters/{fighter}/animations/manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"缺少角色动画清单：{manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    clips_data: dict[str, tuple[list[np.ndarray], list[int]]] = {}
    atlas_cache: dict[Path, Image.Image] = {}
    for clip_name, entry in sorted((manifest.get("clips") or {}).items()):
        tex_rel = str(entry["texture"]).removeprefix("res://")
        atlas_path = ROOT / tex_rel
        if not atlas_path.is_file():
            raise FileNotFoundError(f"{clip_name}: 缺少图集 {atlas_path}")
        atlas = atlas_cache.get(atlas_path)
        if atlas is None:
            with Image.open(atlas_path) as opened:
                atlas = opened.convert("RGBA")
            atlas_cache[atlas_path] = atlas
        frames = [
            np.array(atlas.crop((int(r[0]), int(r[1]), int(r[0]) + int(r[2]), int(r[1]) + int(r[3]))), dtype=np.uint8)
            for r in entry.get("rects", [])
        ]
        ticks = [int(t) for t in entry.get("ticks", [])]
        clips_data[clip_name] = (frames, ticks)

    anchor_height: int | None = None
    if "idle" in clips_data and clips_data["idle"][0]:
        idle0 = clips_data["idle"][0][0]
        ys = np.nonzero(idle0[:, :, 3] > 0)[0]
        if ys.size:
            anchor_height = int(ys.max() - ys.min() + 1)
    return clips_data, anchor_height


def _load_standing_metadata(
    fighter: str,
    clips_data: dict[str, tuple[list[np.ndarray], list[int]]],
    path: Path | None = None,
) -> tuple[dict[str, list[bool | None]], dict[str, list[str | None]], list[str]]:
    """只采纳与当前图集像素、制作输出 SHA 同时一致且有原因的逐帧豁免。"""
    source_root = (ROOT / "art/fighters" / fighter).resolve()
    explicit_path = path is not None
    path = path or source_root / "stage1/cells/cells.json"
    path = (path if path.is_absolute() else ROOT / path).resolve()
    if not path.is_relative_to(source_root):
        raise ValueError(f"姿势登记必须位于本角色制作目录：{path}")
    if not path.is_file():
        if explicit_path:
            raise FileNotFoundError(f"缺少指定姿势登记：{path}")
        return {}, {}, []
    document = json.loads(path.read_text(encoding="utf-8"))
    rows = document.get("frames", []) if isinstance(document, dict) else []
    flags = {clip: [None] * len(frames) for clip, (frames, _) in clips_data.items()}
    reasons = {clip: [None] * len(frames) for clip, (frames, _) in clips_data.items()}
    warnings: list[str] = []

    normalized_clips = {
        re.sub(r"[-_]+", "_", clip): clip for clip in clips_data if is_standing_clip(clip)
    }
    for row in rows:
        if not isinstance(row, dict) or row.get("standing") is not False:
            continue
        frame_name = str(row.get("frame", ""))
        if not frame_name.endswith("-cell"):
            continue
        normalized_name = re.sub(r"[-_]+", "_", frame_name[:-5])
        for normalized_clip, clip in normalized_clips.items():
            prefix = normalized_clip + "_"
            if not normalized_name.startswith(prefix):
                continue
            match = re.match(r"(\d+)(?:_|$)", normalized_name[len(prefix):])
            if match is None:
                continue
            index = int(match.group(1))
            frames = clips_data[clip][0]
            if index >= len(frames):
                continue
            reason = row.get("standing_reason")
            output = row.get("output")
            expected_sha = row.get("output_sha256")
            problem = ""
            if not isinstance(reason, str) or not reason.strip():
                problem = "缺少逐帧姿势原因"
            elif not isinstance(output, str) or not output:
                problem = "缺少制作输出路径"
            elif not isinstance(expected_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_sha):
                problem = "缺少有效制作输出 SHA256"
            else:
                output_path = Path(output)
                output_path = (output_path if output_path.is_absolute() else ROOT / output_path).resolve()
                if not output_path.is_relative_to(source_root) or not output_path.is_file():
                    problem = "制作输出缺失或不在本角色制作目录"
                elif hashlib.sha256(output_path.read_bytes()).hexdigest() != expected_sha:
                    problem = "制作输出 SHA256 已变化"
                else:
                    with Image.open(output_path) as opened:
                        output_pixels = np.array(opened.convert("RGBA"), dtype=np.uint8)
                    if not np.array_equal(output_pixels, frames[index]):
                        problem = "制作输出与当前图集帧像素不一致"
            if problem:
                warnings.append(f"{clip}[{index:02d}]: 忽略无效非站姿登记：{problem}")
            else:
                flags[clip][index] = False
                reasons[clip][index] = reason.strip()
            break
    return flags, reasons, warnings


def run_check(args: argparse.Namespace) -> dict[str, Any]:
    palette_colors: set[tuple[int, int, int]] = set()
    clip_reports: list[dict[str, Any]] = []
    all_errors: list[str] = []
    all_warnings: list[str] = []
    exempt_frames: list[dict[str, Any]] = []

    anchor_height = args.anchor_height
    idle_area: float | None = None
    idle_thick: float | None = None
    idle_thick_p85: float | None = None
    if args.anchor is not None:
        anchor_path = args.anchor if args.anchor.is_absolute() else ROOT / args.anchor
        with Image.open(anchor_path) as opened:
            arr = np.array(opened.convert("RGBA"), dtype=np.uint8)
        ys = np.nonzero(arr[:, :, 3] > 0)[0]
        if ys.size == 0:
            raise ValueError(f"锚点图无可见像素：{anchor_path}")
        anchor_height = int(ys.max() - ys.min() + 1)
        anchor_info = analyze_frame(arr, max_stray_area=args.max_stray_area)
        idle_area = float(anchor_info["area"])
        idle_thick = float(anchor_info["thick_max"])
        idle_thick_p85 = float(anchor_info["thick_p85"])

    if args.fighter:
        clips_data, idle_h = _load_fighter_clips(args.fighter)
        if anchor_height is None:
            anchor_height = idle_h
        if "idle" in clips_data and clips_data["idle"][0]:
            idle_metrics = [
                analyze_frame(f, max_stray_area=args.max_stray_area)
                for f in clips_data["idle"][0]
            ]
            idle_metrics = [m for m in idle_metrics if not m["empty"] and m["area"] > 0]
            if idle_metrics:
                idle_area = float(statistics.median(m["area"] for m in idle_metrics))
                idle_thick = float(statistics.median(m["thick_max"] for m in idle_metrics))
                idle_thick_p85 = float(statistics.median(m["thick_p85"] for m in idle_metrics))
        selected = set(args.clip) if args.clip else None
        selected_clips = {
            clip: data for clip, data in clips_data.items() if selected is None or clip in selected
        }
        standing_flags, standing_reasons, metadata_warnings = _load_standing_metadata(
            args.fighter, selected_clips, args.standing_metadata
        )
        all_warnings.extend(metadata_warnings)
        for clip_name, (frames, ticks) in clips_data.items():
            if selected is not None and clip_name not in selected:
                continue
            rep = inspect_clip_sequence(
                clip_name, frames, ticks=ticks, anchor_height=anchor_height,
                idle_area=idle_area, idle_thick=idle_thick, idle_thick_p85=idle_thick_p85,
                allow_soft_alpha=args.allow_soft_alpha,
                allow_multi_component=True if args.allow_multi_component else None,
                max_stray_area=args.max_stray_area,
                min_walk_diff=args.min_walk_diff,
                standing_by_frame=standing_flags.get(clip_name),
                standing_reasons=standing_reasons.get(clip_name),
                palette_colors=palette_colors,
            )
            clip_reports.append(rep)
            all_errors.extend(rep["errors"])
            all_warnings.extend(rep["warnings"])
            exempt_frames.extend(rep["exempt_frames"])
    else:
        paths: list[Path] = []
        if args.frames:
            paths = [p if p.is_absolute() else ROOT / p for p in args.frames]
        elif args.dir:
            base = args.dir if args.dir.is_absolute() else ROOT / args.dir
            paths = sorted(p for p in base.glob("*.png") if not p.name.startswith("."))
        else:
            raise SystemExit("请指定 --fighter、--frames 或 --dir")
        if not paths:
            raise SystemExit("未找到可检查的 PNG 帧")
        frames: list[np.ndarray] = []
        for p in paths:
            with Image.open(p) as opened:
                frames.append(np.array(opened.convert("RGBA"), dtype=np.uint8))
        if anchor_height is None and frames:
            ys = np.nonzero(frames[0][:, :, 3] > 0)[0]
            if ys.size:
                anchor_height = int(ys.max() - ys.min() + 1)
        ticks = [int(t) for t in args.ticks.split(",") if t.strip()] if args.ticks else None
        clip_name = args.clip[0] if args.clip else "sequence"
        rep = inspect_clip_sequence(
            clip_name, frames, ticks=ticks, anchor_height=anchor_height,
            idle_area=idle_area, idle_thick=idle_thick, idle_thick_p85=idle_thick_p85,
            allow_soft_alpha=args.allow_soft_alpha,
            allow_multi_component=args.allow_multi_component,
            max_stray_area=args.max_stray_area,
            min_walk_diff=args.min_walk_diff,
            standing_override=False if args.non_standing else None,
            palette_colors=palette_colors,
        )
        clip_reports.append(rep)
        all_errors.extend(rep["errors"])
        all_warnings.extend(rep["warnings"])
        exempt_frames.extend(rep["exempt_frames"])

    palette_count = len(palette_colors)
    if palette_count > MAX_PALETTE_COLORS:
        all_errors.append(f"全套可见调色板颜色数 {palette_count} 超过上限 {MAX_PALETTE_COLORS}")

    return {
        "check": "sprite_quality",
        "target": args.fighter or str(args.dir or f"{len(args.frames)} frames"),
        "anchor_height": anchor_height,
        "palette_colors": palette_count,
        "palette_limit": MAX_PALETTE_COLORS,
        "clips_checked": len(clip_reports),
        "frames_checked": sum(r["frames"] for r in clip_reports),
        "exempt_frames": exempt_frames,
        "errors": all_errors,
        "warnings": all_warnings,
        "passed": not all_errors,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fighter", default="", help="检查已装角色 assets/fighters/<id>")
    parser.add_argument("--dir", type=Path, default=None, help="检查指定目录下全部 PNG 帧")
    parser.add_argument("--frames", type=Path, nargs="*", default=[], help="检查显式 PNG 帧序列")
    parser.add_argument("--clip", action="append", default=[], help="仅检查指定 clip 名（可重复）")
    parser.add_argument("--anchor", type=Path, default=None, help="参考待机身份锚 PNG")
    parser.add_argument("--anchor-height", type=int, default=None, help="显式锚点站高（像素）")
    parser.add_argument("--ticks", default="", help="帧时长列表（逗号分隔，用于走路方差检查）")
    parser.add_argument("--allow-soft-alpha", action="store_true", help="允许软 Alpha（仅检辉光门，用于 raw 原图）")
    parser.add_argument("--allow-multi-component", action="store_true", help="允许多个连通块（如飞行道具分离帧）")
    parser.add_argument("--non-standing", action="store_true", help="把目标序列标为蹲/躺/被投/腾空非站姿（豁免并登记）")
    parser.add_argument("--max-stray-area", type=int, default=DEFAULT_STRAY_ISLAND_AREA, help="孤岛碎点最大面积阈值")
    parser.add_argument("--min-walk-diff", type=int, default=DEFAULT_MIN_WALK_DIFF_PX, help="走路相邻帧最小像素差异")
    parser.add_argument("--json-out", type=Path, default=None, help="写入 JSON 报告路径")
    parser.add_argument("--standing-metadata", type=Path, default=None, help="当前制作 cells.json；豁免须与已装帧像素及输出 SHA 一致")
    parser.add_argument("--json", action="store_true", help="标准输出打印完整 JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    report = run_check(args)
    if args.json_out is not None:
        out_path = args.json_out if args.json_out.is_absolute() else ROOT / args.json_out
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(
            f"target={report['target']} clips={report['clips_checked']} "
            f"frames={report['frames_checked']} palette={report['palette_colors']}/{MAX_PALETTE_COLORS} "
            f"exempt={len(report['exempt_frames'])} warnings={len(report['warnings'])} errors={len(report['errors'])}"
        )
        for err in report["errors"][:30]:
            print("  ERROR:", err)
        for warn in report["warnings"][:15]:
            print("  WARN:", warn)
    print("SPRITE_QUALITY " + ("PASS" if report["passed"] else "FAIL"))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
