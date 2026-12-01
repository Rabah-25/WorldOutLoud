"""Read-only OSV advisory query; package names/versions only, never project secrets."""

import importlib.metadata
import json
import re
from pathlib import Path

import httpx


def audit(packages, client):
    response = client.post(
        "https://api.osv.dev/v1/querybatch",
        json={
            "queries": [
                {"package": {"name": name, "ecosystem": "PyPI"}, "version": version}
                for name, version in packages
            ]
        },
    )
    response.raise_for_status()
    results = response.json()["results"]
    if len(results) != len(packages):
        raise ValueError("INCOMPLETE_ADVISORY_RESPONSE")
    findings = [
        {"package": name, "version": version, "advisory": v["id"]}
        for (name, version), result in zip(packages, results)
        for v in result.get("vulns", [])
    ]
    return {
        "status": "PASS" if not findings else "FAIL",
        "packages_checked": len(packages),
        "findings": findings,
        "scope": "OSV metadata, installed and declared PyPI pins; not a binary/exploit audit",
    }


def main():
    packages = {
        (d.metadata["Name"].lower().replace("_", "-"), d.version)
        for d in importlib.metadata.distributions()
    }
    for file in Path(".").glob("requirements*.txt"):
        for line in file.read_text().splitlines():
            match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([^ ;]+)", line.strip())
            if match:
                packages.add((match[1].lower().replace("_", "-"), match[2]))
    with httpx.Client(timeout=30) as client:
        report = audit(sorted(packages), client)
    Path("evidence/test-results/release-python-audit.json").write_text(
        json.dumps(report, indent=2)
    )
    print(json.dumps(report, indent=2))
    raise SystemExit(report["status"] != "PASS")


if __name__ == "__main__":
    main()
