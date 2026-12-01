"""Inspect application env files/overrides without reporting any variable values."""

import json
import os
import re
from pathlib import Path

from dotenv import dotenv_values

MODELS = {
    "GEMINI_VISION_MODEL": "gemini-3.5-flash-lite",
    "GEMINI_LIVE_MODEL": "gemini-3.8-live",
}
RETIRED = re.compile(
    r"VOSK|PIPER|ALLOW_LOCAL_SPEECH|LOCAL_STT|LOCAL_TTS|OFFLINE_SPEECH|ENABLE_FALLBACK_VOICE",
    re.I,
)


def retired_names(values):
    return [
        key
        for key, value in values.items()
        if key == "GEMINI_MODEL"
        or RETIRED.search(key)
        or value
        and re.search(r"vosk|piper", str(value), re.I)
        and re.search(r"MODEL|VOICE|SPEECH|EXECUTABLE|STT|TTS", key, re.I)
    ]


def windows_overrides():
    rows = [{"scope": "Process", "name": name} for name in retired_names(os.environ)]
    if os.name != "nt":
        return rows
    import winreg

    for scope, hive, key in [
        ("User", winreg.HKEY_CURRENT_USER, "Environment"),
        (
            "Machine",
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
        ),
    ]:
        values = {}
        try:
            with winreg.OpenKey(hive, key, 0, winreg.KEY_READ) as handle:
                index = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(handle, index)
                        values[name] = value
                        index += 1
                    except OSError:
                        break
        except FileNotFoundError:
            continue
        rows.extend({"scope": scope, "name": name} for name in retired_names(values))
    return rows


def audit(root, overrides=None):
    root = Path(root)
    paths = set(root.glob(".env*"))
    for folder in ("web", "deploy", "worker"):
        base = root / folder
        if base.is_dir():
            paths.update(base.glob(".env*"))
            paths.update(base.glob(".dev.vars*"))
    paths.update(root.glob(".dev.vars*"))
    expected = [
        ".env",
        ".env.example",
        ".env.local",
        ".env.development",
        ".env.production",
        ".env.gemini",
    ]
    rows = []
    for path in sorted(paths):
        if not path.is_file():
            continue
        config = dotenv_values(path)
        required = path.parent == root and path.name in (
            ".env",
            ".env.example",
            ".env.gemini",
        )
        mismatches = [
            key
            for key, value in MODELS.items()
            if (required or key in config) and config.get(key) != value
        ]
        rows.append(
            {
                "file": path.relative_to(root).as_posix(),
                "inspected": True,
                "obsolete_fields": retired_names(config),
                "model_fields_not_matching": mismatches,
                "model_declarations_required": required,
            }
        )
    absent = [name for name in expected if not (root / name).is_file()]
    overrides = windows_overrides() if overrides is None else overrides
    clean = all(
        not row["obsolete_fields"] and not row["model_fields_not_matching"]
        for row in rows
    )
    if not (root / ".env").is_file():
        clean = False
    return {
        "ok": clean and not overrides,
        "actual_private_env_inspected": (root / ".env").is_file(),
        "files": rows,
        "optional_or_required_absent": absent,
        "retired_environment_overrides": overrides,
        "values_reported": False,
        "persistent_environment_modified": False,
    }


if __name__ == "__main__":
    report = audit(Path(__file__).resolve().parents[1])
    print(json.dumps(report, indent=2))
    raise SystemExit(not report["ok"])
