"""运行时音频清单与文件的一致性检查；不代替听审。

检查项：
- 核对运行时、战斗音乐、投射物、图鉴音效和离线试听清单的路径；
- 清单引用的每个文件可读、16 位 PCM、采样率与位深统一；
- 清单引用的文件无静音、无削波、无异常短文件；未引用文件只列 orphan，不作为运行时硬门；
- 同类（sfx/voice/music）内部响度极差不超过阈值；
- 区分待装成品、制作素材和用途待复核的音频，检查 Godot 导入范围。
- 按原视频路径核对 Flow 来源，单独提示缺失和哈希不符。

输出 reports/audio-manifest.json，失败时退出码 1。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import wave
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
AUDIO_ROOT = ROOT / "assets/audio"
MANIFESTS = (
    "content/audio/runtime.json",
    "content/audio/battle_music.json",
    "content/presentation/projectile_audio.json",
)
# 同类响度极差上限（dB）。超过说明混音没统一。
LOUDNESS_SPREAD_DB = 12.0
# 视为无效的极短文件（秒）。
MIN_SECONDS = 0.03
SILENT_PEAK = 0.01
CLIPPED_PEAK = 0.995


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def collect_paths(node, found: set) -> None:
    """递归收集所有 path 字段。"""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "path" and isinstance(value, str) and value.startswith("res://"):
                found.add(value)
            else:
                collect_paths(value, found)
    elif isinstance(node, list):
        for item in node:
            collect_paths(item, found)


def referenced() -> set:
    found: set = set()
    for name in MANIFESTS:
        path = ROOT / name
        if path.is_file():
            collect_paths(read(path), found)
    found.update(read_catalogue_sounds())
    return found


def read_catalogue_sounds() -> set[str]:
    script = ROOT / "ui/kit/catalogue_sound.gd"
    text = script.read_text(encoding="utf-8")
    paths = set(re.findall(r'^const PICK_SOUND\s*:?=\s*"(res://[^"]+)"', text, re.M))
    candidates = re.search(r'^const VOICE_CANDIDATES[^=]*=\s*\[([^\]]*)\]', text, re.M)
    if candidates:
        for tail in re.findall(r'"([a-zA-Z0-9_/-]+\.wav)"', candidates[1]):
            for path in (AUDIO_ROOT / "characters").glob("*/" + tail):
                paths.add("res://" + path.relative_to(ROOT).as_posix())
    return paths


def production_paths(unused: set[str], records: list[dict]) -> set[str]:
    fields = {"path": "sha256", "file": "sha256", "source": "source_sha256", "source_file": "source_sha256",
              "kits_input_file": "kits_input_sha256", "clean_raw_file": "clean_raw_sha256"}
    hashes = defaultdict(set)

    def collect(node):
        if isinstance(node, list):
            for item in node:
                collect(item)
        elif isinstance(node, dict):
            for field, value in node.items():
                if field in fields and isinstance(value, str):
                    path = "res://" + value.removeprefix("res://")
                    if path in unused:
                        hashes[path].add(node.get(fields[field]))
                elif isinstance(value, (list, dict)):
                    collect(value)

    collect(records)
    return {path for path, expected in hashes.items()
            if hashlib.sha256((ROOT / path.removeprefix("res://")).read_bytes()).hexdigest() in expected}


def video_sources(records: list[dict]) -> dict:
    expected = defaultdict(set)
    for row in records:
        if row.get("video_source"):
            expected[row["video_source"]].add(row.get("video_sha256"))
    missing = []
    mismatched = []
    for name, hashes in sorted(expected.items()):
        path = ROOT / name.removeprefix("res://")
        if not path.is_relative_to(ROOT / "art") or path.resolve() != path or not path.is_file():
            missing.append(name)
        elif hashes != {hashlib.sha256(path.read_bytes()).hexdigest()}:
            mismatched.append(name)
    return {"total": len(expected), "missing": missing, "mismatched": mismatched}


def measure(path: Path) -> dict:
    """WAV 直接读 PCM；OGG 没有标准库解码器，只核对容器头与时长。"""
    if path.suffix.lower() == ".ogg":
        return measure_ogg(path)
    with wave.open(str(path)) as handle:
        rate = handle.getframerate()
        channels = handle.getnchannels()
        width = handle.getsampwidth() * 8
        frames = handle.getnframes()
        samples = np.frombuffer(handle.readframes(frames), dtype="<i2").astype(np.float32) / 32768.0
    seconds = frames / rate if rate else 0.0
    peak = float(np.max(np.abs(samples))) if samples.size else 0.0
    rms = float(np.sqrt(np.mean(samples**2))) if samples.size else 0.0
    return {
        "seconds": round(seconds, 3),
        "rate": rate,
        "channels": channels,
        "bits": width,
        "peak": round(peak, 4),
        "rms_db": round(20 * np.log10(max(rms, 1e-9)), 1),
    }


def measure_ogg(path: Path) -> dict:
    """读 Ogg 页头的采样率/声道，按最后一页的 granule 位置估时长。"""
    data = path.read_bytes()
    if not data.startswith(b"OggS"):
        raise ValueError("不是 Ogg 容器")
    rate = channels = 0
    last_granule = 0
    offset = 0
    while offset + 27 <= len(data):
        if data[offset : offset + 4] != b"OggS":
            break
        granule = int.from_bytes(data[offset + 6 : offset + 14], "little", signed=True)
        segments = data[offset + 26]
        if granule > 0:
            last_granule = granule
        body = offset + 27 + segments
        if rate == 0 and body + 16 <= len(data) and data[body : body + 1] == b"\x01":
            # 第一个包是 identification header：\x01vorbis + version + channels + rate
            channels = data[body + 11]
            rate = int.from_bytes(data[body + 12 : body + 16], "little")
        table = data[offset + 27 : offset + 27 + segments]
        offset = body + sum(table)
    seconds = last_granule / rate if rate else 0.0
    return {
        "seconds": round(seconds, 3),
        "rate": rate,
        "channels": channels,
        "bits": None,
        "peak": None,
        "rms_db": None,
    }


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    wanted = referenced()
    records = read(ROOT / "content/audio/sources.json")["records"]
    previews = read(ROOT / "content/presentation/character_sounds.json")["sounds"]
    for sound in previews.values():
        path = ROOT / sound["path"].removeprefix("res://")
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != sound["sha256"]:
            errors.append("离线试听文件缺失或哈希不符：" + sound["path"])
    pending = {row["path"] for row in records if row.get("runtime_status") == "pending_install"}
    required = wanted | pending
    videos = video_sources(records)
    if videos["missing"] or videos["mismatched"]:
        warnings.append(f"Flow 原视频共 {videos['total']} 个，缺失 {len(videos['missing'])} 个，"
                        f"哈希不符 {len(videos['mismatched'])} 个。保留对应的制作音频。")

    excluded = tuple("res://" + marker.parent.relative_to(ROOT).as_posix() + "/"
                     for marker in AUDIO_ROOT.rglob(".gdignore"))
    for path in sorted(required):
        if not (ROOT / path.removeprefix("res://")).is_file():
            errors.append("清单引用但文件不存在：" + path)
        elif path.startswith(excluded):
            errors.append("运行或待装音频被 .gdignore 排除：" + path)

    on_disk = {
        "res://" + p.relative_to(ROOT).as_posix()
        for p in AUDIO_ROOT.rglob("*")
        if p.suffix.lower() in (".wav", ".ogg", ".mp3")
    }
    verified = production_paths(on_disk - wanted, [*records, *previews.values()])
    pending_only = pending & verified
    production = verified - pending
    orphans = sorted(on_disk - wanted - verified)
    for path in orphans:
        warnings.append("未匹配运行引用或制作台账哈希，需复核用途：" + path)

    metrics: list[dict] = []
    formats: Counter = Counter()
    by_kind: defaultdict[str, list] = defaultdict(list)
    runtime = read(ROOT / "content/audio/runtime.json")
    kinds = {sid: str(item.get("kind", "sfx")) for sid, item in runtime.get("sounds", {}).items()}
    paths_by_id = {sid: str(item.get("path", "")) for sid, item in runtime.get("sounds", {}).items()}

    for path in sorted(on_disk):
        local = ROOT / path.removeprefix("res://")
        try:
            data = measure(local)
        except Exception as error:  # noqa: BLE001 - 任何解码失败都要报出来
            errors.append(f"读取失败 {path}: {error}")
            continue
        data["path"] = path
        metrics.append(data)
        formats[(data["rate"], data["channels"], data["bits"])] += 1
        if path not in wanted:
            continue
        # OGG 没有解码器，peak/rms 为 None，跳过波形判据。
        if data["peak"] is not None:
            if data["peak"] < SILENT_PEAK:
                errors.append(f"近乎无声：{path} peak={data['peak']}")
            if data["peak"] > CLIPPED_PEAK:
                errors.append(f"削波：{path} peak={data['peak']}")
        if data["seconds"] < MIN_SECONDS:
            errors.append(f"过短：{path} {data['seconds']}s")
        for sid, item_path in paths_by_id.items():
            if item_path == path:
                if data["rms_db"] is not None:
                    by_kind[kinds[sid]].append((sid, data["rms_db"]))
                break

    if len(formats) > 1:
        summary = ", ".join(f"{rate}Hz/{ch}ch/{bits}bit×{n}" for (rate, ch, bits), n in formats.most_common())
        warnings.append("音频格式不统一：" + summary)

    spreads = {}
    for kind, rows in by_kind.items():
        values = [db for _, db in rows]
        if not values:
            continue
        spread = max(values) - min(values)
        spreads[kind] = round(spread, 1)
        if spread > LOUDNESS_SPREAD_DB:
            warnings.append(f"{kind} 类响度极差 {spread:.1f}dB 超过 {LOUDNESS_SPREAD_DB}dB")

    report = {
        "files": len(metrics),
        "referenced": len(wanted),
        "pending_install": sorted(pending_only),
        "production": sorted(production),
        "video_sources": videos,
        "orphans": orphans,
        "formats": {f"{r}Hz/{c}ch/{b}bit": n for (r, c, b), n in formats.items()},
        "loudness_spread_db": spreads,
        "errors": errors,
        "warnings": warnings,
        "note": "pending_install 仅列未被运行清单复用的待装文件。production 为台账路径和 SHA-256 均匹配的制作素材。orphans 仅供复核，不能据此批删。波形检查不代替听审。",
    }
    output = ROOT / "reports/audio-manifest.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"音频文件 {len(metrics)}，运行引用 {len(wanted)}，仅待装 {len(pending_only)}，制作素材 {len(production)}，待复核 {len(orphans)}")
    for message in errors:
        print("错误:", message)
    for message in warnings:
        print("提示:", message)
    print("AUDIO_MANIFEST " + ("PASS" if not errors else "FAIL"))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
