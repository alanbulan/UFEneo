"""检查现用图鉴和本地导入缓存。默认只预览，--clean 只删除已忽略的派生文件。"""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
CACHE_NAME = re.compile(r".+-([0-9a-f]{32})\.(?:ctex|md5|sample|oggvorbisstr|fontdata)")
IMPORT_PATH = re.compile(r'''res://\.godot/imported/([^/"'\r\n]+)''')


def digest(path):
    if not path.is_relative_to(ROOT) or path.resolve() != path or not path.is_file():
        raise ValueError(f"拒绝越界、链接或无效路径 {path}")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def catalogue_counts():
    catalogue = ROOT / "content/roster/catalogue_display.json"
    entries = json.loads(catalogue.read_text("utf-8-sig"))["entries"]
    counts = Counter()
    for character, entry in entries.items():
        for field in ("image", "strip"):
            if field == "strip" and not entry.get(field):
                continue
            path = ROOT / entry[field].removeprefix("res://")
            if not path.is_relative_to(ROOT / "assets") or digest(path) != entry[field + "_sha256"]:
                raise ValueError(f"{character} 图鉴文件不匹配 {path}")
            counts[field] += 1
    return dict(counts)


def live_imports():
    protected = set()
    for folder, directories, files in ROOT.walk(on_error=raise_scan_error):
        directories[:] = [name for name in directories if not name.startswith(".") and name != "__pycache__"]
        if ".gdignore" in files:
            directories.clear()
            continue
        for name in files:
            path = folder / name
            if path.suffix in {".import", ".gd", ".tscn", ".tres", ".godot", ".json"}:
                text = path.read_text("utf-8-sig")
                for target in IMPORT_PATH.findall(text):
                    protected.add(target)
                    protected.add(Path(target).with_suffix(".md5").name)
            if path.suffix != ".import":
                resource = "res://" + path.relative_to(ROOT).as_posix()
                protected.add(hashlib.md5(resource.encode()).hexdigest())
    return protected


def raise_scan_error(error):
    raise error


def cleanup_candidates():
    candidates = {}
    for name in ("tools", "tests"):
        for path in (ROOT / name).rglob("__pycache__/*.pyc"):
            candidates[path] = "python_bytecode"
    for name in ("art", "reports"):
        folder = ROOT / name
        if (folder / ".gdignore").is_file():
            for path in folder.rglob("*.import"):
                candidates[path] = "excluded_import"

    cache = ROOT / ".godot/imported"
    if cache.is_dir():
        protected = live_imports()
        stale = set()
        for path in cache.iterdir():
            match = CACHE_NAME.fullmatch(path.name)
            if match and path.name not in protected and match[1] not in protected:
                candidates[path] = "stale_import"
                stale.add(path.name)
        for path in (ROOT / ".godot/editor").glob("*-folding-*.cfg"):
            if path.name.rsplit("-folding-", 1)[0] in stale:
                candidates[path] = "stale_folding"
    return candidates


def plan_cleanup():
    candidates = cleanup_candidates()
    if not candidates:
        return []
    names = [path.relative_to(ROOT).as_posix() for path in sorted(candidates)]
    result = subprocess.run(["git", "check-ignore", "--stdin", "-z"], cwd=ROOT,
                            input=("\0".join(names) + "\0").encode(), capture_output=True)
    if result.returncode not in (0, 1):
        result.check_returncode()
    ignored = set(result.stdout.decode().split("\0"))
    return [{"path": name, "reason": candidates[ROOT / name], "sha256": digest(ROOT / name),
             "bytes": (ROOT / name).stat().st_size} for name in names if name in ignored]


def clean(records):
    bytecode_dirs = set()
    for record in records:
        path = ROOT / record["path"]
        if digest(path) != record["sha256"]:
            raise ValueError(f"清理期间文件已变化 {path}")
        path.unlink()
        if record["reason"] == "python_bytecode":
            bytecode_dirs.add(path.parent)
    for directory in bytecode_dirs:
        if not any(directory.iterdir()):
            directory.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clean", action="store_true", help="执行缓存清理")
    parser.add_argument("--index", action="store_true", help="在输出中列出清理项及 SHA-256")
    args = parser.parse_args()
    if args.clean:
        if str(ROOT / "tools") not in sys.path:
            sys.path.insert(0, str(ROOT / "tools"))
        import godot_lock

        try:
            parent_holds_lock = godot_lock.LOCK.read_text().strip() == str(os.getppid())
        except FileNotFoundError:
            parent_holds_lock = False
        if not parent_holds_lock:
            command = [sys.executable, "-B", godot_lock.__file__, "--", sys.executable, "-B", __file__, *sys.argv[1:]]
            raise SystemExit(subprocess.call(command, cwd=ROOT))
    catalogue = catalogue_counts() if (ROOT / "assets/ui/fonts/fusion-pixel-12px.otf").is_file() else None
    records = plan_cleanup()
    if args.clean:
        clean(records)
    summary = {"mode": "clean" if args.clean else "preview", "catalogue": catalogue,
               "files": len(records), "bytes": sum(record["bytes"] for record in records),
               "by_reason": Counter(record["reason"] for record in records)}
    if args.index:
        summary["items"] = records
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
