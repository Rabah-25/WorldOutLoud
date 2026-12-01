"""Run local checks and save sanitized outputs. Never runs cloud calls or hardware claims."""

import json
import os
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    target = root / "evidence/logs"
    target.mkdir(parents=True, exist_ok=True)
    run_id = str(time.time_ns())
    (root / "tmp").mkdir(exist_ok=True)
    npm = "npm.cmd" if os.name == "nt" else "npm"
    commands = {
        "python-tests": [
            sys.executable,
            "-m",
            "pytest",
            "tests",
            "-q",
            "-p",
            "no:cacheprovider",
            "--basetemp=tmp/evidence-" + run_id,
        ],
        "native-core": ["dotnet", "run", "--project", "quest/CoreChecks"],
        "unity-source-syntax": ["dotnet", "run", "--project", "quest/SourceChecks"],
        "web-tests": [npm, "test"],
        "web-build": [npm, "run", "build"],
        "frame-experiment": [sys.executable, "-m", "scripts.evaluate_frames"],
        "model-inspection": [sys.executable, "-m", "scripts.inspect_quest_model"],
    }
    commands["credential-scan"] = [sys.executable, "-m", "scripts.check_secrets"]
    commands["python-compile"] = [
        sys.executable,
        "-m",
        "compileall",
        "-q",
        "backend",
        "scripts",
    ]
    commands["supabase-migration-syntax"] = [
        sys.executable,
        "-m",
        "scripts.check_supabase_migration",
    ]
    summary = {
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.system(),
        "python": platform.python_version(),
        "kind": "local automated and synthetic checks only",
        "checks": {},
    }
    environment = {**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1"}
    for name, command in commands.items():
        start = time.perf_counter()
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=180, env=environment
        )
        output = result.stdout + result.stderr
        output = output.replace(str(root), "<WORKSPACE>").replace(
            str(Path.home()), "<USER>"
        )
        output = re.sub(r'(?i)(Bearer\s+)[^\s"\']+', r"\1<REDACTED>", output)
        (target / (name + ".txt")).write_text(
            output or f"Exit code: {result.returncode}\n", encoding="utf-8"
        )
        summary["checks"][name] = {
            "exit_code": result.returncode,
            "wall_seconds": round(time.perf_counter() - start, 3),
        }
        print(name, result.returncode)
    (root / "evidence/test-results/local-summary.json").write_text(
        json.dumps(summary, indent=2)
    )
    if any(item["exit_code"] for item in summary["checks"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
