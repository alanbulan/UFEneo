"""Runtime regression suite for the clean repository; no historical art pools required."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

_TOOLS_DIR = Path(__file__).resolve().parent
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))
from check.registry import verify_stems
from runtime.environment import ROOT, godot_path, isolated_test_environment

MAIN_REVIEWS = {
    "main_ui_controls": ("--review-ui-controls", "800x600", 610, "trace.json"),
    "main_ui_pages": ("--review-pages", "960x540", 2700, "navigation-evidence.json"),
}


def discover_cases() -> dict[str, Path]:
    cases = {}
    for path in sorted((ROOT / "tests").rglob("*.gd")):
        if not re.search(r"^extends\s+SceneTree\b", path.read_text("utf-8-sig"), re.MULTILINE):
            continue
        if path.stem in cases:
            raise ValueError(f"Duplicate test name: {cases[path.stem]} and {path}")
        cases[path.stem] = path.relative_to(ROOT)
    if not cases:
        raise ValueError("No SceneTree regression tests found")
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep-going", action="store_true")
    parser.add_argument("--only", nargs="+", help="Specific existing test stems")
    parser.add_argument("--skip-import", action="store_true")
    args = parser.parse_args()
    cases = discover_cases()
    if args.only:
        checks = set(verify_stems())
        unknown = set(args.only) - cases.keys() - MAIN_REVIEWS.keys() - checks - {"check." + stem for stem in checks} - {"repository_audit", "main-startup"}
        if unknown:
            parser.error(f"Unknown tests: {sorted(unknown)}")
    output = ROOT / "reports/verification"
    runs = output / "runs"
    logs = output / "logs"
    for directory in (runs, logs):
        if directory.resolve() != directory:
            raise ValueError(f"Unexpected verification directory: {directory}")
        directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=runs) as temporary:
        run_suite(args, cases, Path(temporary), logs)


def run_suite(args, cases, run_output: Path, logs: Path):
    env = isolated_test_environment(run_output)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    executable = godot_path()
    outcomes = []

    def run(name, command, timeout=240, review_result=None):
        try:
            result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True,
                                    text=True, encoding="utf-8", errors="replace", timeout=timeout)
            log = result.stdout + result.stderr
            passed = result.returncode == 0 and not re.search(r"(?:SCRIPT ERROR:|^ERROR:)", log, re.M)
            if name == "main-startup" and not re.search(r"^UFEneo 2D \|", log, re.M):
                log += "\n主场景未输出启动标记，请检查 app/game_app.gd 的 _ready()。\n"
                passed = False
            if name.startswith("main_shutdown_"):
                marker = "MAIN_MENU_EXIT " if name == "main_shutdown_menu_exit" else "MAIN_SHUTDOWN_LOGIC "
                summaries = [line.removeprefix(marker) for line in log.splitlines() if line.startswith(marker)]
                passed = passed and len(summaries) == 1 and not json.loads(summaries[0]).get("failures", [])
            if review_result is not None:
                review = json.loads(review_result.read_bytes()) if review_result.is_file() else {}
                checks = review.get("checks", {})
                log += "\nUI_CHECKS " + json.dumps(checks, ensure_ascii=False) + "\n"
                passed = passed and review.get("all_passed") is True and bool(checks) and all(checks.values())
            code = result.returncode
        except json.JSONDecodeError as error:
            log += f"\nInvalid test result: {error}"
            passed, code = False, result.returncode
        except subprocess.TimeoutExpired as error:
            log = str(error)
            passed, code = False, None
        (logs / (name + ".log")).write_text(log, encoding="utf-8")
        outcomes.append({"name": name, "status": "passed" if passed else "failed", "exit": code})
        summary = {"directory": logs.relative_to(ROOT).as_posix(), "results": outcomes}
        (logs.parent / "latest-run.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(name + (": PASS" if passed else ": FAIL"), flush=True)
        if not passed:
            print(log[-3500:], flush=True)
            if not args.keep_going:
                raise SystemExit(1)

    def run_check(stem):
        command = [sys.executable, str(ROOT / "tools/check" / (stem + ".py"))]
        if stem == "fx_audio":
            command += ["--output-dir", str(run_output)]
        label = {"fx_audio": "fx-audio-resources", "pixel_ui": "pixel-ui-resources", "seven_demo_pipeline": stem}
        run(label.get(stem, stem.replace("_", "-")), command)

    if not args.skip_import:
        run("import", [executable, "--headless", "--path", str(ROOT), "--editor", "--import", "--quit"], 600)
    for case in args.only or ["main-startup", *cases, *MAIN_REVIEWS]:
        if case == "main-startup":
            run(case, [executable, "--headless", "--path", str(ROOT), "--quit-after", "120"])
            continue
        if case in MAIN_REVIEWS:
            flag, size, frames, filename = MAIN_REVIEWS[case]
            folder = run_output / case
            folder.mkdir()
            run(case, [executable, "--path", str(ROOT), "--resolution", size, "--fixed-fps", "60", "--",
                       "--harness=res://tests/review/cli_harness.gd", flag, f"--capture-size={size}",
                       f"--review-trace={folder / 'trace.json'}", f"--auto-quit={frames + 5}"],
                review_result=folder / filename)
            continue
        if case == "repository_audit":
            run(case, [sys.executable, str(ROOT / "tools/maintenance/repository_audit.py")])
            continue
        if case not in cases:
            run_check(case.removeprefix("check."))
            continue
        command = [executable]
        if case != "main_shutdown_menu_exit":
            command.append("--headless")
        command += ["--path", str(ROOT), "--script", "res://" + cases[case].as_posix()]
        case_output = run_output / case
        if case.startswith("phase3_") or case in ("air_only_start", "projectile_ground_expiry", "projectile_ground_clip", "projectile_frame_hitboxes", "gate_b_patch", "zetton_counter"):
            case_output.mkdir()
            command += ["--", "--test-out=" + str(case_output)]
        elif case in ("crouch_guard_resume", "hit_crouch_guard_resume"):
            command += ["--", "--out=" + str(case_output)]
        elif case == "melee_hit_groups":
            command += ["--", "--report-dir=" + str(case_output)]
        elif case == "ko_grounded_ceremony":
            command += ["--", "--grounded-ko-output=" + str(case_output.with_suffix(".json"))]
        elif case in ("throw_hold_point_overrides", "transform_mechanism"):
            command += ["--", "--regression-out=" + str(case_output)]
        elif case in ("hit_pushback_bounds", "chase_interrupt", "projectile_contact_direction", "projectile_air_knockdown_direction", "projectile_move_isolation", "projectile_beam_reflection", "capture_mechanism", "frame_guard"):
            command += ["--", "--test-out=" + str(case_output)]
        elif case == "replay_match_loading":
            command += ["--", "--replay-test-out=" + str(case_output)]
        elif case == "training_input_audit":
            command += ["--", "--audit-test-out=" + str(case_output)]
        elif case == "capture_receiver_availability":
            command += ["--", "--expect-fixed", "--output=" + str(run_output / "capture-receivers.json")]
        elif case.startswith("main_shutdown_"):
            command += ["--", "--shutdown-out=" + str(case_output)]
        run(case, command)
        if case in ("capture_mechanism", "melee_hit_groups") and outcomes[-1]["status"] == "passed":
            run(case + "_replay", command + ["--replay"])
    if args.only is None:
        run("repository-audit", [sys.executable, str(ROOT / "tools/maintenance/repository_audit.py")])
        for stem in verify_stems():
            run_check(stem)
    if any(row["status"] != "passed" for row in outcomes):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
