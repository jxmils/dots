"""Pack the generated portraits, movement drawings and hatches for the December collection."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
RES = HERE.parents[2] / "Resources"
SOURCE = HERE / "PoseSources"
DEST = RES / "MoodPoses"
RECIPE = json.loads((SOURCE / "recipe.json").read_text())
MOODS = list(RECIPE["moods"])
CELL = (384, 416)
BASE = 372
ALPHA = 32


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bounds(image):
    return image.getchannel("A").point(lambda a: 255 if a >= ALPHA else 0).getbbox()


def cuts(projection, count):
    step = len(projection) / count
    breaks = [0]
    for i in range(1, count):
        candidates = np.arange(round((i - .38) * step), round((i + .38) * step))
        costs = projection[candidates] + abs(candidates - i * step) / step
        breaks.append(int(candidates[np.argmin(costs)]))
    return breaks + [len(projection)]


def drawings(path, cols, rows):
    sheet = Image.open(path).convert("RGBA")
    alpha = np.asarray(sheet.getchannel("A"))
    # Some transparent exports leave a translucent matte in the gutters. Use
    # the opaque plush silhouette to keep a soft antialiased edge around it.
    if (alpha < 10).mean() < .12:
        if (alpha < 180).mean() < .15 or (alpha > 225).mean() < .12:
            raise ValueError(f"Expected separable transparent gutters: {path}")
        edge = ndimage.distance_transform_edt(alpha < 200)
        alpha = np.rint(alpha * np.clip(1 - edge / 2.5, 0, 1)).astype("uint8")
        sheet.putalpha(Image.fromarray(alpha))
    ys = cuts((alpha >= ALPHA).sum(axis=1), rows)
    poses = []
    for top, bottom in zip(ys, ys[1:]):
        xs = cuts((alpha[top:bottom] >= ALPHA).sum(axis=0), cols)
        for left, right in zip(xs, xs[1:]):
            tile = sheet.crop((left, top, right, bottom))
            a = np.asarray(tile.getchannel("A"))
            regions, count = ndimage.label(a >= 16)
            sizes = np.bincount(regions.ravel())
            if count == 0 or sizes[1:].max() < a.size * .08:
                raise ValueError(f"Missing drawing {len(poses)} in {path}")
            keep = sizes >= max(12, sizes[1:].max() * .015)
            keep[0] = False
            mask = ndimage.binary_dilation(keep[regions], iterations=2)
            tile.putalpha(Image.fromarray(np.where(mask, a, 0).astype("uint8")))
            poses.append(tile.crop(tile.getbbox()))
    return poses


def register(image, envelope, canvas=CELL, baseline=BASE, center=None):
    l,t,r,b = bounds(image)
    scale = min(envelope[0] / (r-l), envelope[1] / (b-t))
    size = tuple(max(1, round(n*scale)) for n in image.size)
    scaled = image.resize(size, Image.Resampling.LANCZOS)
    l,t,r,b = bounds(scaled)
    frame = Image.new("RGBA", canvas)
    frame.alpha_composite(scaled, (round((center or canvas[0]/2) - (l+r)/2), baseline-b))
    return frame


def put(atlas, index, image, cols=3):
    x = (index % cols)*512 + 64
    y = (index // cols)*512 + 48
    atlas.paste(image, (x,y))


def build(name):
    kind = name.lower()
    approved = Image.open(HERE / f"{name}.png").convert("RGBA")
    anchor = register(approved.crop(approved.getbbox()), (324,319))
    l,t,r,b = bounds(anchor)
    envelope = (r-l,b-t)
    static = Image.new("RGBA", (1536,1536))
    touch = Image.new("RGBA", (1536,1024))
    record = {"sources": {}, "files": {}}
    for j,mood in enumerate(MOODS):
        source = SOURCE / f"{name}-{mood}.png"
        poses = drawings(source, 5, 4)
        record["sources"][source.name] = digest(source)
        frames = []
        for i,pose in enumerate(poses):
            lift = 34 if i == 8 else 0
            size = tuple(round(n*.94) for n in envelope) if i==7 else envelope
            cx = 204 if i==5 else 180 if i==6 else 192
            frame = register(pose,size,baseline=BASE-lift,center=cx)
            if i==0 and mood=="happy":
                frame=anchor
            frames.append(frame)
            if i:
                target = DEST / f"{kind}-{mood}-{i}.webp"
                frame.save(target, "WEBP", quality=91, method=4)
                record["files"][str(target.relative_to(RES))] = digest(target)
        put(static,j,frames[0])
        if mood=="happy":
            for i,k in enumerate([0,1,2,2,1,0]):
                put(touch,i,frames[k])
    source = SOURCE / f"{name}-hatch.png"
    record["sources"][source.name] = digest(source)
    hatch = drawings(source,3,2)
    finish = SOURCE / f"{name}-reveal.png"
    record["sources"][finish.name] = digest(finish)
    settled = drawings(finish, 3, 2)
    cracked = Image.open(RES / "EggCrackingStrip.png").convert("RGBA").crop((2560,0,3072,600))
    reveal = Image.new("RGBA",(6144,600))
    opening = [register(pose, (293,344), (512,600), 474) for pose in hatch[:5]]
    finish_frames = [register(pose, (293,344), (512,600), 474) for pose in settled[1:]]
    sequence = [cracked, *opening, opening[-1], *finish_frames]
    for i,image in enumerate(sequence):
        reveal.paste(image,(i*512,0))
    for asset,image in [(f"Companion{name}Atlas",static),(f"Companion{name}TouchAtlas",touch),(f"EggHatch{name}Strip",reveal)]:
        path=RES / (asset+".png")
        image.save(path)
        record["files"][path.name]=digest(path)
    return record


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    manifest = HERE/"manifest.json"
    data = json.loads(manifest.read_text()) if manifest.exists() else {}
    for name in sys.argv[1:] or RECIPE["names"]:
        data[name.lower()] = build(name)
        manifest.write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
        print(f"Packed {name}",flush=True)
