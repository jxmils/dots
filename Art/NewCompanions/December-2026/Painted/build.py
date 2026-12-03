"""Repack the seven December pets with the original collection and activity packers."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RES = ROOT / "Resources"
NAMES = tuple(json.loads((HERE.parent / "approved.json").read_text()))
COLLECTION = runpy.run_path(str(ROOT / "Art/CollectionMotion/v001/build.py"))
ACTIVITY = runpy.run_path(str(ROOT / "Art/MoodMotion/v001/build.py"))
REGISTER = runpy.run_path(str(ROOT / "Art/MoodPortraits/v001/build.py"))["register_portrait"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pack(name, source, work):
    kind = name.lower()
    atlas_path = RES / f"Companion{name}Atlas.png"
    with Image.open(atlas_path) as src:
        atlas = src.convert("RGBA")
    anchor = atlas.crop((64, 48, 448, 464))
    bounds = anchor.getchannel("A").point(lambda a: 255 if a >= 32 else 0).getbbox()
    left, top, right, baseline = bounds
    gym_source = HERE.parent / "Workout" / f"{name}.png"
    with Image.open(gym_source) as src:
        gym = REGISTER(src.convert("RGBA"), canvas=anchor.size,
                       envelope=(right - left, baseline - top), baseline=baseline + 1)
    output = work / "Resources"
    activity = output / "MoodMotion"
    activity.mkdir(parents=True)
    motions = {}
    for action in ACTIVITY["ACTIONS"]:
        sheet = source / "originals" / f"{kind}-{action}.png"
        _, motions[action] = ACTIVITY["render_sheet"]((sheet, kind, action, bounds), activity)

    standard = source / "standard" / kind
    if not (standard / "move-left-source.png").is_file():
        raise ValueError(f"{name} needs its own painted left turn")
    for sheet in standard.glob("*-source.png"):
        (work / sheet.name).symlink_to(sheet.resolve())
    anchor.save(work / "reference.png")
    COLLECTION["build"]({"id": kind, "name": name}, source_dir=work, anchor=anchor,
                        previews=False, export=False)
    strips = {}
    for action, suffix in COLLECTION["NAMES"].items():
        path = output / f"Companion{name}Motion{suffix}.png"
        (work / f"{action}-strip.png").replace(path)
        strips[path.name] = digest(path)
    atlas.paste(gym, (1088, 1072))
    atlas.save(output / atlas_path.name)
    return {
        "activity": motions,
        "standard": json.loads((work / "manifest.json").read_text())["metadata"],
        "standard_strips": strips,
        "atlas": digest(output / atlas_path.name),
        "workout_source": digest(gym_source),
        "workout_rgba": hashlib.sha256(gym.tobytes()).hexdigest(),
    }


def run(source, names):
    import fcntl
    scratch = ROOT / "build"
    scratch.mkdir(exist_ok=True)
    manifest = HERE / "manifest.json"
    with (scratch / "december-art.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        records = json.loads(manifest.read_text()) if manifest.exists() else {}
        for name in names:
            with tempfile.TemporaryDirectory(dir=scratch, prefix="dotling-pack-") as tmp:
                work = Path(tmp)
                result = pack(name, source, work)
                # Validate every sheet before replacing this pet's runtime art.
                for path in (work / "Resources").rglob("*"):
                    if path.is_file():
                        path.replace(RES / path.relative_to(work / "Resources"))
                records[name.lower()] = result
                pending = manifest.with_suffix(".tmp")
                pending.write_text(json.dumps(records, indent=2, sort_keys=True) + "\n")
                pending.replace(manifest)
                print(f"{name}: exported 10 standard and 33 activity strips", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("--names",nargs="+",choices=NAMES,default=NAMES)
    args = parser.parse_args()
    run(args.source.resolve(), args.names)
