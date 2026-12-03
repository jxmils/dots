"""Build the seven December characters from their approved portraits."""

import hashlib
import json
import runpy
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from identity import EXPRESSIONS, FEATURES, Portrait, move

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RES = ROOT / "Resources"
DEST = RES / "MoodPoses"
REGISTER = runpy.run_path(str(ROOT / "Art/MoodPortraits/v001/build.py"))["register_portrait"]
PACK_EGG = runpy.run_path(str(ROOT / "Tools/artwork/build-egg-strips.py"))["strip"]
CELL = (384, 416)
MOODS = list(EXPRESSIONS)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def anchor_for(name):
    # Retain the exact approved Happy image, down to its rasterized baseline.
    source = Image.open(HERE / f"{name}.png").convert("RGBA")
    source = source.crop(source.getbbox())

    def bounds(im):
        return im.getchannel("A").point(lambda a: 255 if a >= 32 else 0).getbbox()

    l, t, r, b = bounds(source)
    scale = min(324 / (r - l), 319 / (b - t))
    source = source.resize(tuple(round(n * scale) for n in source.size), Image.Resampling.LANCZOS)
    l, t, r, b = bounds(source)
    image = Image.new("RGBA", CELL)
    image.alpha_composite(source, (round(192 - (l + r) / 2), 372 - b))
    return image


def put(atlas, index, image):
    atlas.paste(image, (index % 3 * 512 + 64, index // 3 * 512 + 48))


def hatch(name, portrait):
    cracked = Image.open(RES / "EggCrackingStrip.png").convert("RGBA").crop((2560, 0, 3072, 600))
    # Split the original shell along its painted seam. Only the approved character appears inside.
    seam = [
        (0, 281),
        (133, 281),
        (167, 259),
        (185, 283),
        (228, 263),
        (258, 282),
        (291, 264),
        (337, 285),
        (355, 267),
        (380, 282),
        (511, 281),
    ]
    mask = Image.new("L", cracked.size)
    ImageDraw.Draw(mask).polygon([*seam, (511, 599), (0, 599)], fill=255)
    base = Image.new("RGBA", cracked.size)
    base.paste(cracked, mask=mask)
    cap = cracked.copy()
    cap.paste((0, 0, 0, 0), (0, 0, *cap.size), mask)
    opened = Image.open(HERE / "OpenShell.png").convert("RGBA")
    frames = [cracked]
    # Peek join appears twice because the app uses it at the boundary of two strips.
    timeline = [
        (0.09, 0),
        (0.25, 0),
        (0.50, 0),
        (0.76, 0),
        (0.90, 0),
        (0.90, 0),
        (1, 0),
        (1, 1),
        (1, 2),
        (1, 1),
        (1, 0),
    ]
    for progress, blink in timeline:
        pet = portrait.expression("happy", blink)
        canvas = Image.new("RGBA", cracked.size)
        pet = REGISTER(
            pet, canvas=cracked.size, envelope=(235, 212), baseline=round(474 - 128 * progress)
        )
        # Contain the emerging pet behind the lower shell until it reaches the rim.
        canvas.alpha_composite(pet)
        shell = Image.blend(
            base.convert("RGBa"), opened.convert("RGBa"), min(1, progress / 0.48)
        ).convert("RGBA")
        canvas.alpha_composite(shell)
        if progress < 0.76:
            lifted = cap.rotate(
                -27 * progress,
                Image.Resampling.BICUBIC,
                center=(365, 278),
                translate=(round(85 * progress), round(-116 * progress)),
            )
            lifted.putalpha(
                lifted.getchannel("A").point(lambda a: round(a * max(0, 1 - progress / 0.76)))
            )
            canvas.alpha_composite(lifted)
        frames.append(canvas)
    path = RES / f"EggHatch{name}Strip.png"
    PACK_EGG(frames, path)
    return path


def build(name):
    anchor = anchor_for(name)
    portrait = Portrait(name, anchor)
    static = Image.new("RGBA", (1536, 1536))
    touch = Image.new("RGBA", (1536, 1024))
    files = {}
    for index, mood in enumerate(MOODS):
        rest = portrait.expression(mood, 0)
        # The entire original alpha must survive. Accessories may cover or extend it.
        if mood != "studious" and np.any(np.asarray(rest.getchannel("A")) < np.asarray(anchor.getchannel("A"))):
            raise ValueError(f"{name}/{mood}: lost approved silhouette")
        put(static, index, rest)
        partial = portrait.expression(mood, 1)
        closed = portrait.expression(mood, 2)
        if mood == "happy":
            if rest.tobytes() != anchor.tobytes():
                raise ValueError("Changed approved Happy art")
            for i, im in enumerate([rest, partial, closed, closed, partial, rest]):
                put(touch, i, im)
        for slot in range(1, 20):
            pose = partial if slot == 1 else closed if slot == 2 else move(rest, slot, name, mood)
            path = DEST / f"{name.lower()}-{mood}-{slot}.webp"
            pose.save(path, "WEBP", quality=94, method=4)
            files[str(path.relative_to(RES))] = digest(path)
    for suffix, image in [("Atlas", static), ("TouchAtlas", touch)]:
        path = RES / f"Companion{name}{suffix}.png"
        image.save(path)
        files[path.name] = digest(path)
    path = hatch(name, portrait)
    files[path.name] = digest(path)
    return {
        "reference": digest(HERE / f"{name}.png"),
        "reading": digest(HERE / "Reading" / f"{name}.png"),
        "accessories": digest(HERE / "Accessories.png"),
        "shell": digest(HERE / "OpenShell.png"),
        "files": files,
    }


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    manifest = HERE / "manifest.json"
    records = json.loads(manifest.read_text()) if manifest.exists() else {}
    for name in sys.argv[1:] or FEATURES:
        records[name.lower()] = build(name)
        manifest.write_text(json.dumps(records, indent=2, sort_keys=True) + "\n")
        print(f"Packed {name}", flush=True)
