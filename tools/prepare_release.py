#!/usr/bin/env python3
"""Build and verify local release artifacts. Never publish, tag or modify Git."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_ROOTS = {"src", "sources", "schemas", "skills", "licenses", "tests"}
# Hatch includes the public VCS exclusion file when rebuilding from an sdist.
ALLOWED_FILES = {"pyproject.toml", "README.md", "LICENSE", "NOTICE", "THIRD_PARTY_DATA.yml", "PKG-INFO", ".gitignore"}


def check_sdist(path: Path) -> None:
    with tarfile.open(path) as archive:
        for member in archive.getmembers():
            if (Path(member.name).is_absolute() or ".." in Path(member.name).parts
                    or not (member.isfile() or member.isdir())):
                raise ValueError("source archive contains an unsafe member")
            parts = Path(member.name).parts[1:]
            if not parts:
                continue
            if parts[0] not in ALLOWED_ROOTS and "/".join(parts) not in ALLOWED_FILES:
                raise ValueError(f"source archive contains unexpected path: {parts[0]}")
            if parts[0] == "tests" and len(parts) > 1 and parts[1] != "fixtures":
                raise ValueError("only recorded fixtures belong under tests in the source archive")


def check_wheel(path: Path) -> None:
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if any(".." in Path(name).parts or name.startswith("/") for name in names):
            raise ValueError("wheel contains an unsafe path")
        if any(not (name.startswith("doe_mcp/") or name.split("/", 1)[0].endswith(".dist-info")) for name in names):
            raise ValueError("wheel contains an unexpected package")
        for prefix in ("doe_mcp/_sources/", "doe_mcp/_skills/", "doe_mcp/_fixtures/", "doe_mcp/_schemas/"):
            if not any(name.startswith(prefix) for name in names):
                raise ValueError(f"wheel is missing packaged assets: {prefix}")
        forbidden = {"research", "design", ".claude", ".git", ".env", "credentials.env"}
        # The source registry has a public research domain; only private roots are forbidden.
        for name in names:
            relative = Path(name).parts
            if len(relative) > 1 and relative[1] in forbidden:
                raise ValueError("wheel contains private workspace content")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="new local artifact directory")
    args = parser.parse_args()
    output = args.output.absolute()
    if output.exists() or output.is_symlink():
        parser.error("output already exists; choose a new directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    with (tempfile.TemporaryDirectory(prefix=".doe-release-", dir=output.parent) as staging,
          tempfile.TemporaryDirectory(prefix="doe-release-checks-") as temporary):
        root = Path(temporary)
        artifacts = Path(staging) / "artifacts"
        # Build's default builds a wheel from the sdist, checking the source package as well.
        subprocess.run([sys.executable, "-m", "build", "--outdir", str(artifacts), str(ROOT)], check=True)
        wheel, = artifacts.glob("*.whl")
        sdist, = artifacts.glob("*.tar.gz")
        check_sdist(sdist)
        check_wheel(wheel)
        environment = dict(os.environ)
        environment.pop("PYTHONPATH", None)
        subprocess.run([sys.executable, str(ROOT / "tools/check_preflight_wheel.py"), str(wheel)],
                       check=True, cwd=root, env=environment)
        venv = root / "installed"
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
        binary = venv / ("Scripts" if os.name == "nt" else "bin")
        python = binary / ("python.exe" if os.name == "nt" else "python")
        subprocess.run([str(python), "-m", "pip", "install", "--disable-pip-version-check", str(wheel) + "[energy-tech]"],
                       check=True, cwd=root, env=environment)
        subprocess.run([str(python), str(ROOT / "tools/check_installed.py")], check=True, cwd=root, env=environment)
        subprocess.run([str(python), "-m", "pip", "check"], check=True, cwd=root, env=environment)
        receipt = {"status": "verified_local_artifacts", "published": False,
                   "checks": ["sdist_allowlist", "wheel_assets", "wheel_built_from_sdist", "base_and_extra_preflight",
                              "installed_workflows_and_applications", "first_run_cli", "local_mcp_round_trip", "dependency_consistency"],
                   "artifacts": [{"file": p.name, "bytes": p.stat().st_size,
                                  "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(artifacts.iterdir())]}
        (artifacts / "release-check.json").write_text(json.dumps(receipt, indent=2) + "\n")
        output.mkdir()
        try:
            os.rename(artifacts, output)
        except BaseException:
            output.rmdir()
            raise
    print(output / "release-check.json")


if __name__ == "__main__":
    main()
