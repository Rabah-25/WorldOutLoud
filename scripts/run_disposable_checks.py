"""Explicit real tests in the authorized disposable project; production remains untouched."""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

from dotenv import dotenv_values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="Explicitly permit project-wide disposable expiration cleanup",
    )
    parser.add_argument(
        "--scoped-cleanup",
        action="store_true",
        help="Lease and purge only a newly generated fixture, never run project-wide cleanup_claim",
    )
    parser.add_argument("--pipeline", action="store_true")
    parser.add_argument(
        "--read-only",
        action="store_true",
        help="Read existing two-user fixtures only; no multimedia writes",
    )
    parser.add_argument("--semantic-only", action="store_true")
    parser.add_argument("--environment", default=".env.disposable")
    parser.add_argument(
        "--account",
        choices=("A", "B"),
        default="A",
        help="Existing disposable account used as the primary test user; no account/config mutation",
    )
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    path = Path(args.environment)
    if not path.is_file():
        raise SystemExit(
            "Create/configure an explicitly authorized disposable project first; never use production credentials"
        )
    private = {k: v for k, v in dotenv_values(path).items() if v is not None}
    assets = path.resolve().parent
    production = dotenv_values(assets / ".env")
    ref = private.get("SUPABASE_TEST_PROJECT_REF")
    if (
        not production.get("SUPABASE_URL")
        or private.get("DISPOSABLE_AUTHORIZED") != "true"
        or not ref
        or private.get("SUPABASE_URL") == production.get("SUPABASE_URL")
        or private.get("SUPABASE_URL") != "https://" + ref + ".supabase.co"
    ):
        raise SystemExit("Separate authorized disposable target required")
    if args.account == "B":
        for field in ("EMAIL", "PASSWORD"):
            a, b = "SUPABASE_TEST_" + field + "_A", "SUPABASE_TEST_" + field + "_B"
            private[a], private[b] = private[b], private[a]
    env = {
        **os.environ,
        **private,
        "CLEANUP_ENABLED": "false",
        "ALLOW_CLOUD_IMAGES": "false",
        "ALLOW_GEMINI_LIVE": "false",
        "GEMINI_API_KEY": "",
        "PYTHONIOENCODING": "utf-8",
    }
    if args.scoped_cleanup:
        env.update(
            RUN_SUPABASE_SCOPED_CLEANUP_INTEGRATION="1",
            RUN_SUPABASE_CLEANUP_INTEGRATION="0",
        )
    if not args.cleanup and not args.scoped_cleanup:
        env.update(
            RUN_SUPABASE_CLEANUP_INTEGRATION="0",
            SUPABASE_SECRET_KEY="",
            SUPABASE_SERVICE_ROLE_KEY="",
        )
    if args.pipeline:
        for key in ("YOLO_MODEL", "YOLO_LABELS", "TESSDATA_DIR"):
            env[key] = (
                str((assets / production[key]).resolve()) if production.get(key) else ""
            )
        env.update(
            ENABLE_SEMANTIC_SEARCH="true",
            EMBEDDING_MODEL_DIR=str(assets / "models/multilingual-minilm"),
        )
        command = [sys.executable, "-m", "scripts.evaluate_pipeline"]
        log = "disposable-pipeline.txt"
    else:
        import httpx

        for letter in ("A", "B"):
            response = httpx.post(
                private["SUPABASE_URL"] + "/auth/v1/token",
                params={"grant_type": "password"},
                headers={"apikey": private["SUPABASE_PUBLISHABLE_KEY"]},
                json={
                    "email": private["SUPABASE_TEST_EMAIL_" + letter],
                    "password": private["SUPABASE_TEST_PASSWORD_" + letter],
                },
                timeout=20,
            )
            if response.status_code != 200:
                raise SystemExit("Disposable test user login failed")
            env["SUPABASE_TEST_TOKEN_" + letter] = response.json()["access_token"]
        if args.read_only:
            env["RUN_SUPABASE_READONLY_INTEGRATION"] = "1"
        command = [
            sys.executable,
            "-m",
            "pytest",
            *(
                ["tests/test_supabase_readonly_live.py"]
                if args.read_only
                else ["tests/test_supabase_semantic_live.py"]
                if args.semantic_only
                else [
                    "tests/test_supabase_semantic_live.py",
                    "tests/test_supabase_live.py",
                    "tests/test_chronology_live.py",
                ]
                + (["tests/test_scoped_cleanup_live.py"] if args.scoped_cleanup else [])
            ),
            "-q",
            "--tb=short",
            "-p",
            "no:cacheprovider",
            "--basetemp=tmp/disposable-" + str(os.getpid()),
        ]
        log = (
            "disposable-readonly-tests.txt"
            if args.read_only
            else "disposable-semantic-tests.txt"
            if args.semantic_only
            else "disposable-cloud-tests-final.txt"
        )
    result = subprocess.run(
        command,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
    )
    text = result.stdout + result.stderr
    for value in private.values():
        if len(value) > 12:
            text = text.replace(value, "<PRIVATE>")
    text = re.sub(r"eyJ[A-Za-z0-9_.-]{12,}", "<JWT>", text)
    text = re.sub(r'(?i)(Bearer\s+)[^\s"\']+', r"\1<REDACTED>", text)
    text = text.replace(str(root), "<WORKSPACE>").replace(str(Path.home()), "<USER>")
    Path("evidence/logs/" + log).write_text(text, encoding="utf-8")
    print(text)
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
