"""Scan tracked/staged sources and built assets for configured private credentials."""

import subprocess
from pathlib import Path

from dotenv import dotenv_values


def main():
    values = {}
    for path in (
        ".env",
        ".env.disposable",
        ".env.gemini",
        ".env.hardware-test",
        ".env.quest-production",
    ):
        for key, value in dotenv_values(path).items():
            values[path + ":" + key] = value
    secrets = [
        value
        for name, value in values.items()
        if value
        and len(value) > 12
        and any(
            word in name
            for word in (
                "SECRET",
                "PASSWORD",
                "TOKEN",
                "API_KEY",
                "CREDENTIAL",
                "WOL_HIL_EMAIL",
                "WOL_PRODUCTION_EMAIL",
            )
        )
        and "PUBLISHABLE" not in name
    ]
    paths = [
        Path(p)
        for p in subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"], text=True
        ).splitlines()
    ]
    paths += list(Path("dist").rglob("*")) if Path("dist").exists() else []
    matches = []
    for path in paths:
        if not path.is_file():
            continue
        data = path.read_bytes()
        if any(secret.encode() in data for secret in secrets):
            matches.append(str(path))
    print(
        "Private credential scan:",
        "PASS" if not matches else "FAIL",
        "files:",
        len(paths),
    )
    if matches:
        raise SystemExit(
            "Configured private credential found in: " + ", ".join(matches)
        )


if __name__ == "__main__":
    main()
