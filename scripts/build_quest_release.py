"""Build a separate Quest RC with commit/input provenance; never installs or replaces APKs."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from dotenv import dotenv_values

from scripts.quest_production_config import production_account, run_editor


def validate_package(badging):
    if (
        not re.search(r"package: name='org\.worldoutloud\.quest'", badging)
        or "native-code: 'arm64-v8a'" not in badging
    ):
        raise ValueError("QUEST_PACKAGE_OR_ABI_MISMATCH")


def check_private_assets(path, secrets):
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            data = archive.read(info)
            if any(secret.encode() in data for secret in secrets):
                raise ValueError("PRIVATE_CREDENTIAL_PACKAGED")
        if "lib/arm64-v8a/libil2cpp.so" not in archive.namelist():
            raise ValueError("IL2CPP_LIBRARY_MISSING")


def source_inputs(root):
    names = subprocess.check_output(
        ["git", "ls-files", "quest/WorldOutLoud"], cwd=root, text=True
    ).splitlines()
    selected = [
        name
        for name in names
        if any(
            x in name
            for x in (
                "/Assets/WorldOutLoud/",
                "/Assets/Plugins/Android/",
                "/Assets/Scenes/",
                "/Packages/",
            )
        )
        or name.endswith("/ProjectVersion.txt")
    ]
    inputs = {}
    for name in selected:
        data = (root / name).read_bytes().replace(b"\r\n", b"\n")
        committed = subprocess.check_output(
            ["git", "show", "HEAD:" + name], cwd=root
        ).replace(b"\r\n", b"\n")
        if data != committed:
            raise ValueError("COMMIT_QUEST_SOURCE_BEFORE_RELEASE_BUILD")
        inputs[name] = hashlib.sha256(data).hexdigest()
    return inputs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--editor",
        type=Path,
        default=Path("C:/Program Files/Unity/Hub/Editor/6000.3.0f1/Editor/Unity.exe"),
    )
    parser.add_argument("--integrated", action="store_true")
    parser.add_argument("--hil", action="store_true")
    parser.add_argument(
        "--gemini-only",
        action="store_true",
        help="Build the fixed final Gemini-only filename without replacing an existing APK",
    )
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    inputs = source_inputs(root)
    original = root / "quest/WorldOutLoud/Builds/WorldOutLoud.apk"
    original_hash = hashlib.sha256(original.read_bytes()).hexdigest()
    prefix = (
        "WorldOutLoud-Hardware-Test-"
        if args.hil
        else "WorldOutLoud-Final-Integrated-"
        if args.integrated
        else "WorldOutLoud-Final-"
    )
    output = root / (
        "quest/WorldOutLoud/Builds/Release/"
        + (
            "WorldOutLoud-Final-Gemini-Only.apk"
            if args.gemini_only
            else prefix + stamp + ".apk"
        )
    )
    if output.exists():
        raise ValueError("OUTPUT_ALREADY_EXISTS")
    output.parent.mkdir(parents=True, exist_ok=True)
    log = root / ("tmp/release-unity-" + stamp + ".log")
    diagnostic = root / ("tmp/release-environment-" + stamp + ".json")
    env = {
        **os.environ,
        "WORLDOUTLOUD_HIL_BUILD": "true" if args.hil else "false",
        "WORLDOUTLOUD_APK_OUTPUT": str(output),
        "WORLDOUTLOUD_BUILD_DIAGNOSTICS": str(diagnostic),
    }
    result, account = run_editor(
        [
            str(args.editor),
            "-batchmode",
            "-quit",
            "-buildTarget",
            "Android",
            "-projectPath",
            str(root / "quest/WorldOutLoud"),
            "-executeMethod",
            "WorldOutLoud.Editor.BuildQuest.Build",
            "-logFile",
            str(log),
        ],
        env,
        root,
        args.hil,
    )
    if (
        result.returncode
        or not output.exists()
        or "Build Finished, Result: Success"
        not in log.read_text(encoding="utf-8", errors="replace")
    ):
        failure = {
            "status": "BLOCKED",
            "source_commit": commit,
            "requested_apk": output.relative_to(root).as_posix(),
            "apk_created": output.exists(),
            "unity_exit_code": result.returncode,
            "log": log.relative_to(root).as_posix(),
            "environment": json.loads(diagnostic.read_text(encoding="utf-8"))
            if diagnostic.exists()
            else None,
            "installed": False,
        }
        Path("evidence/test-results/final-quest-build-attempt.json").write_text(
            json.dumps(failure, indent=2), encoding="utf-8"
        )
        raise RuntimeError(
            "UNITY_PLAYER_BUILD_FAILED; inspect recorded target availability and licensing diagnostics"
        )
    if source_inputs(root) != inputs:
        raise ValueError("QUEST_SOURCE_CHANGED_DURING_BUILD")
    tools = args.editor.parent / "Data/PlaybackEngines/AndroidPlayer"
    env["JAVA_HOME"] = str(tools / "OpenJDK")
    bt = tools / "SDK/build-tools/36.0.0"
    badging = subprocess.check_output(
        [str(bt / "aapt.exe"), "dump", "badging", str(output)],
        env=env,
        text=True,
        encoding="utf-8",
    )
    validate_package(badging)

    def signer(path):
        signature = subprocess.check_output(
            [
                str(bt / "apksigner.bat"),
                "verify",
                "--verbose",
                "--print-certs",
                str(path),
            ],
            env=env,
            text=True,
        )
        return next(
            line.split(": ", 1)[1]
            for line in signature.splitlines()
            if "certificate SHA-256 digest:" in line
        )

    cert = signer(output)
    if cert != signer(original):
        raise ValueError("UPDATE_SIGNER_MISMATCH")
    secrets = []
    for file in (
        ".env",
        ".env.disposable",
        ".env.gemini",
        ".env.hardware-test",
        ".env.quest-production",
    ):
        secrets += [
            v
            for k, v in dotenv_values(file).items()
            if v
            and len(v) > 12
            and any(
                x in k
                for x in (
                    "SECRET",
                    "PASSWORD",
                    "TOKEN",
                    "API_KEY",
                    "CREDENTIAL",
                    "WOL_HIL_EMAIL",
                )
            )
            and "PUBLISHABLE" not in k
        ]
    if account:
        private = production_account(root)
        secrets.extend(private[key] for key in ("email", "password"))
    check_private_assets(output, secrets)
    if hashlib.sha256(original.read_bytes()).hexdigest() != original_hash:
        raise ValueError("ORIGINAL_APK_CHANGED")
    model_root = (
        root
        / "quest/WorldOutLoud/Assets/OfficialMeta/PassthroughCameraApiSamples/MultiObjectDetection/SentisInference/Model"
    )
    report = {
        "status": "PASS",
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
        "source_commit": commit,
        "source_inputs_sha256_lf": inputs,
        "generated_inputs": "BuildQuest generates a temporary scene from the pinned official sample and preserves the existing scene",
        "models": {
            name: hashlib.sha256((model_root / name).read_bytes()).hexdigest()
            for name in ("yolov9onnx.onnx", "yolov9sentis.sentis")
        },
        "apk": output.relative_to(root).as_posix(),
        "bytes": output.stat().st_size,
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "package": "org.worldoutloud.quest",
        "signature": "PASS",
        "certificate_sha256": cert,
        "arm64_il2cpp": True,
        "manifest": [
            line
            for line in badging.splitlines()
            if line.startswith(
                (
                    "package:",
                    "sdkVersion:",
                    "targetSdkVersion:",
                    "uses-permission:",
                    "launchable-activity:",
                )
            )
        ],
        "original_apk_sha256": original_hash,
        "credential_asset_scan": "PASS all decoded ZIP entries",
        "unity_exit_code": result.returncode,
        "log": log.relative_to(root).as_posix(),
        "installed": "APPROVAL-PENDING",
        "physical_acceptance": "NOT-RUN",
    }
    report["production_mode"] = bool(account)
    if account:
        report["production_config"] = {
            k: account[k] for k in ("project_ref", "discovery_url")
        }
    output.with_suffix(".json").write_text(json.dumps(report, indent=2))
    Path(
        "evidence/test-results/hil-quest-apk.json"
        if args.hil
        else "evidence/test-results/release-quest-apk.json"
    ).write_text(json.dumps(report, indent=2))
    print(
        json.dumps(
            {k: v for k, v in report.items() if k != "source_inputs_sha256_lf"},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
