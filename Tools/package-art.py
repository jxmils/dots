"""Stage the same source bytes for Xcode and verify the final nested iOS bundle."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Resources"
ART = "DotlingArt"
LIMIT = 300_000_000


def destination(path):
    name = path.name
    if path.parent.name == "MoodPoses":
        return "Dots" if path.stem.rsplit("-", 1)[1] in ("1", "2") else "download"
    if path.parent.name == "MoodMotion":
        return "Dots" if name.endswith("-idle.webp") else "download"
    if "TouchAtlas" in name:
        return "unused"
    if name.startswith("Egg"):
        return "Dots"
    if "Motion" in name and not name.endswith("MotionIdle.png"):
        return "download"
    return "DotsWidget"


def files():
    for pattern in ("*.png", "MoodPoses/*.webp", "MoodMotion/*.webp"):
        yield from sorted(SOURCE.glob(pattern))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def catalog():
    revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    return {
        "revision": revision,
        "files": {
            p.relative_to(SOURCE).as_posix(): digest(p)
            for p in files()
            if destination(p) == "download"
        },
    }


def stage(target, bundle):
    folder = bundle / ART
    folder.mkdir(parents=True, exist_ok=True)
    expected = set()
    for source in files():
        if destination(source) == target:
            path = folder / source.relative_to(SOURCE)
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, path)
            expected.add(path)
    if target == "Dots":
        manifest = folder / "catalog.json"
        manifest.write_text(json.dumps(catalog(), separators=(",", ":")))
        expected.add(manifest)
    for path in folder.rglob("*"):
        if path.is_file() and path not in expected:
            path.unlink()


def verify(bundle):
    widget = bundle / "PlugIns/DotsWidget.appex"
    expected = set()
    for source in files():
        target = destination(source)
        if target in ("Dots", "DotsWidget"):
            path = (
                (widget if target == "DotsWidget" else bundle)
                / ART
                / source.relative_to(SOURCE)
            )
            assert digest(path) == digest(source), path
            expected.add(path)
    for base in (bundle, widget):
        actual = {p for p in (base / ART).rglob("*") if p.suffix in (".webp", ".png")}
        assert actual == {p for p in expected if p.is_relative_to(base / ART)}, base
    assert json.loads((bundle / ART / "catalog.json").read_text()) == catalog()
    size = sum(p.stat().st_size for p in bundle.rglob("*") if p.is_file())
    print(f"{size:,} bytes including the embedded widget. Limit {LIMIT:,}.")
    if size > LIMIT:
        raise ValueError("App exceeds its installed bundle budget")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["Dots", "DotsWidget", "verify"])
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    if args.operation == "verify":
        verify(args.bundle)
    else:
        stage(args.operation, args.bundle)
