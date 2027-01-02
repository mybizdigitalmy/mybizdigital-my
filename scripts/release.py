"""Assemble and verify a local, deployment-blocked website candidate."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ("site", "services/newsletter")
CONTROL_FILES = (
    "firebase.json",
    "netlify.toml",
    "config/production-plan.json",
    "scripts/block-deploy.mjs",
    "LICENSE",
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(root, expected, *, package=False):
    """Match the reviewed inventory in both directions, including hidden files."""
    found = set()
    for folder in (("",) if package else INPUTS):
        base = root / folder
        if base.is_symlink() or not base.is_dir():
            raise ValueError("Missing or linked input directory")
        for path in base.rglob("*"):
            if path.is_symlink() or not (path.is_dir() or path.is_file()):
                raise ValueError("Linked and special files are excluded")
            if path.is_file():
                found.add(path.relative_to(root).as_posix())
    if not package:
        found.update(CONTROL_FILES)
    if found != set(expected):
        raise ValueError("File inventory differs from the reviewed manifest")
    for name in found:
        path = root / name
        if path.resolve() != path or not path.is_file():
            raise ValueError("Missing or indirect file")
        if digest(path.read_bytes()) != expected[name]:
            raise ValueError(f"Content differs from the reviewed manifest: {name}")


def copy_inputs(source, destination, expected):
    for name in expected:
        dest = destination / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source / name, dest)
    verify(destination, expected, package=True)


def run_checks(work):
    test_dir = ROOT / "tests"
    shutil.copytree(test_dir, work / "tests", ignore=shutil.ignore_patterns("__pycache__"))
    commands = [
        ["node", "--test", "tests/newsletter.test.mjs", "tests/hosting.test.mjs"],
        *(
            [sys.executable, "-B", f"tests/{name}.py"]
            for name in ("links", "routes", "website", "enquiries")
        ),
    ]
    for command in commands:
        subprocess.run(command, cwd=work, check=True, timeout=240)


def main():
    if not __debug__ or os.getenv("PYTHONOPTIMIZE") or len(sys.argv) != 1:
        raise SystemExit("Use Python without optimization and no release arguments.")
    raw = (ROOT / "config/release-manifest.json").read_bytes()
    manifest = json.loads(raw)
    expected = manifest["files"]
    subprocess.run([sys.executable, "-B", "tests/package.py"], cwd=ROOT, check=True, timeout=30)
    verify(ROOT, expected)
    if (ROOT / ".firebaserc").exists():
        raise ValueError("Use a clean checkout without Firebase account bindings")
    output = ROOT / "build"
    if output.is_symlink():
        raise ValueError("Refusing linked output")
    output.mkdir(exist_ok=True)
    target = output / digest(raw)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        work = Path(tmp) / "check"
        copy_inputs(ROOT, work, expected)
        run_checks(work)
        # Copy only the exact files that passed, excluding all test code.
        candidate = Path(tmp) / "candidate"
        copy_inputs(work, candidate, expected)
        if target.exists() or target.is_symlink():
            verify(target, expected, package=True)
        else:
            candidate.rename(target)
    print(f"PASS {len(expected)} verified files, baseline {manifest['source']}")
    print(f"Local review only. Deployment disabled. {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
