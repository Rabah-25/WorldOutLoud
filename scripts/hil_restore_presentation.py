"""Restore the already verified normal app after a hardware-only build; never rebuilds."""

import hashlib
import json
import os
import re
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from scripts.build_quest_release import validate_package

ROOT = Path(__file__).resolve().parents[1]


def main():
    os.chdir(ROOT)
    (ROOT / "quest/STOCK_DEVICE_POLICY.md").read_text()
    sdk = Path(
        "C:/Program Files/Unity/Hub/Editor/6000.3.0f1/Editor/Data/PlaybackEngines/AndroidPlayer/SDK"
    )
    bt = sdk / "build-tools/36.0.0"
    os.environ["JAVA_HOME"] = str(sdk.parent / "OpenJDK")
    base = [str(sdk / "platform-tools/adb.exe"), "-s", "340YC20G7L00MF"]
    folder = (
        ROOT
        / "tmp"
        / (
            "presentation-restore-"
            + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        )
    )
    folder.mkdir()

    def run(cmd):
        return subprocess.run(
            [str(x) for x in cmd],
            capture_output=True,
            text=True,
            check=True,
            timeout=50,
        ).stdout

    assert (
        run(base + ["get-state"]).strip() == "device"
        and run(base + ["shell", "getprop", "ro.product.model"]).strip() == "Quest 3S"
    )
    receipt = json.loads(
        (ROOT / "evidence/test-results/release-quest-apk.json").read_text()
    )
    apk = ROOT / receipt["apk"]
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    if sha(apk) != receipt["sha256"]:
        raise RuntimeError("NORMAL_APK_HASH_MISMATCH")
    validate_package(run([bt / "aapt.exe", "dump", "badging", apk]))

    def signer(p):
        return re.search(
            r"certificate SHA-256 digest: ([0-9a-f]+)",
            run([bt / "apksigner.bat", "verify", "--print-certs", p]),
        ).group(1)

    def current():
        return next(
            x[8:]
            for x in run(
                base + ["shell", "pm", "path", "org.worldoutloud.quest"]
            ).splitlines()
            if x.endswith("/base.apk")
        )

    run(base + ["pull", current(), str(folder / "before.apk")])
    if (
        signer(apk) != signer(folder / "before.apk")
        or signer(apk) != receipt["certificate_sha256"]
    ):
        raise RuntimeError("SIGNER_MISMATCH")

    def perms(p):
        return set(
            re.findall(
                r"uses-permission: name='([^']+)'",
                run([bt / "aapt.exe", "dump", "permissions", p]),
            )
        )

    if perms(apk) != perms(folder / "before.apk"):
        raise RuntimeError("PERMISSION_REVIEW_REQUIRED")
    with zipfile.ZipFile(apk) as archive:
        metadata = [n for n in archive.namelist() if n.endswith("global-metadata.dat")]
        if not metadata or any(
            b"QuestHardwareTest" in archive.read(n) for n in metadata
        ):
            raise RuntimeError("HARDWARE_BRIDGE_PRESENT")
    if sha(folder / "before.apk") != receipt["sha256"]:
        run(base + ["shell", "am", "force-stop", "org.worldoutloud.quest"])
        if "Success" not in run(base + ["install", "-r", str(apk)]):
            raise RuntimeError("NORMAL_UPDATE_FAILED")
    run(base + ["pull", current(), str(folder / "after.apk")])
    if sha(folder / "after.apk") != receipt["sha256"]:
        raise RuntimeError("INSTALLED_HASH_MISMATCH")
    (ROOT / ".env.hardware-test").write_text("WOL_HIL_EMAIL=\nWOL_HIL_PASSWORD=\n")
    report = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "status": "PHYSICAL TEST PASS normal application identity/update only",
        "package": "org.worldoutloud.quest",
        "serial": "340YC20G7L00MF",
        "apk": receipt["apk"],
        "sha256": receipt["sha256"],
        "certificate_sha256": receipt["certificate_sha256"],
        "hardware_bridge_in_metadata": False,
        "data_cleared": False,
        "permissions_changed": False,
        "system_settings_changed": False,
        "temporary_credentials_cleared": True,
        "camera_tests_after_restore": "NOT TESTED",
    }
    (ROOT / "evidence/test-results/hil-presentation-restored.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(
        "Normal app verified; hardware bridge absent; test credential values cleared. No data clear, uninstall or system changes."
    )


if __name__ == "__main__":
    main()
