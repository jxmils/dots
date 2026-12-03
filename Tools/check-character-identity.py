"""Independent checks on decoded shipping art. Run with Pillow installed."""

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

ROOT = Path(__file__).resolve().parents[1]
SEASON = ROOT / "Art/NewCompanions/December-2026"
RES = ROOT / "Resources"
MOODS = (
    "happy",
    "calm",
    "sleepy",
    "sad",
    "overwhelmed",
    "focused",
    "sick",
    "studious",
    "workingOut",
)
# Approved eye centres and safe inner-eye sample radius. These refer to the shipped 384x416 canvas.
EYES = {
    "Bao": (139, 244, 257, 12),
    "Frond": (149, 234, 248, 10),
    "Prickle": (149, 240, 226, 11),
    "Wisp": (147, 242, 157, 14),
    "Clover": (143, 224, 215, 9),
    "Teddy": (138, 248, 213, 12),
    "Miette": (144, 239, 216, 11),
}
POSE = [
    (0, 0, 0),
    (0, 0, 0),
    (0, 0, 0),
    (0, -1, -1.2),
    (0, -2, -2.5),
    (9, -3, -3),
    (-9, -3, 3),
    (0, 2, 0),
    (0, -28, 1),
    (0, 2, 1.5),
    (0, 0, -1.2),
    (0, 1, 1.1),
    (0, 2, -1.5),
    (0, -2, 0),
    (2, -2, -1),
    (4, 0, -2),
    (2, 1, -1.2),
    (0, 2, 0),
    (-2, 1, 1.2),
    (-3, -1, 1.4),
]


def check(value, where, why):
    if not value:
        raise ValueError(f"{where}: {why}")


def cell(atlas, index):
    x = index % 3 * 512 + 64
    y = index // 3 * 512 + 48
    return atlas.crop((x, y, x + 384, y + 416))


def silhouette(a, b):
    a = a.getchannel("A").point(lambda v: int(v >= 96) * 255)
    b = b.getchannel("A").point(lambda v: int(v >= 96) * 255)
    return ImageChops.darker(a, b).histogram()[255] / ImageChops.lighter(a, b).histogram()[255]


def eye_boxes(name):
    left, right, y, r = EYES[name]
    return [(x - r, y - r, x + r + 1, y + r + 1) for x in (left, right)]


def check_rest(name, mood, anchor, rest):
    where = f"{name}/{mood}"
    body = anchor
    if mood == "studious":
        with Image.open(SEASON / "Reading" / (name + ".png")) as master:
            body = master.convert("RGBA")
    check(
        silhouette(body, rest) > 0.98,
        where,
        "body outline differs from the approved happy portrait",
    )
    if mood in ("happy", "overwhelmed", "studious", "workingOut"):
        for box in eye_boxes(name):
            check(
                anchor.crop(box).tobytes() == rest.crop(box).tobytes(),
                where,
                "iris or catchlight replaced",
            )
    # Outside face and declared accessory zones, the coat, crown, ears, shell and limbs
    # must be pixel-identical. This rejects a new torso even if its outer width happens to fit.
    left, right, y, _ = EYES[name]
    protected = Image.new("L", rest.size, 255)
    draw = ImageDraw.Draw(protected)
    draw.rectangle((left - 34, y - 52, right + 34, y + 47), fill=0)
    if mood == "sick":
        draw.rectangle((182, y, 261, y + 66), fill=0)
    if mood == "workingOut":
        draw.rectangle((54, y - 99, 330, y - 10), fill=0)
        draw.rectangle((25, y + 4, 155, 357), fill=0)
        draw.rectangle((224, y + 4, 369, 357), fill=0)
    diff = ImageChops.difference(body.convert("RGB"), rest.convert("RGB"))
    check(
        not ImageChops.multiply(diff, protected.convert("RGB")).getbbox(),
        where,
        "pixels changed outside face and props",
    )


def check_pose(name, mood, index, rest, pose):
    where = f"{name}/{mood}/pose {index}"
    dx, dy, angle = POSE[index]
    expected = rest.rotate(angle, Image.Resampling.BICUBIC, center=(192, 345), translate=(dx, dy))
    check(silhouette(expected, pose) > 0.985, where, "motion changed the body or grew an appendage")
    diff = ImageChops.difference(expected.convert("RGB"), pose.convert("RGB"))
    mask = expected.getchannel("A").point(lambda a: 255 if a > 240 else 0)
    gx, gy = {
        5: (12, -1),
        6: (-12, -1),
        12: (0, 3),
        13: (0, -5),
        14: (6, -4),
        15: (10, 0),
        16: (6, 3),
        17: (0, 5),
        18: (-6, 3),
        19: (-7, -3),
    }.get(index, (0, 0))
    if gx or gy:
        left, right, y, _ = EYES[name]
        ImageDraw.Draw(mask).rectangle((left - 67, y - 85, right + 67, y + 93), fill=0)
    if index in (1, 2):
        left, right, y, r = EYES[name]
        draw = ImageDraw.Draw(mask)
        for x in (left, right):
            draw.rectangle((x - r - 15, y - r - 16, x + r + 15, y + r + 16), fill=0)
    if index in (3, 4) and name != "Bao":
        arm = {
            "Frond": (320, 281),
            "Prickle": (73, 240),
            "Wisp": (315, 223),
            "Clover": (235, 284),
            "Teddy": (325, 264),
            "Miette": (334, 251),
        }[name]
        x, y = arm
        ImageDraw.Draw(mask).ellipse((x - 44, y - 54, x + 44, y + 54), fill=0)
    # Compare at phone scale to tolerate WebP chroma subsampling on the bright green leaves.
    phone = (192, 208)
    visible_diff = ImageChops.difference(
        expected.convert("RGB").resize(phone, Image.Resampling.BOX),
        pose.convert("RGB").resize(phone, Image.Resampling.BOX),
    )
    check(
        max(ImageStat.Stat(visible_diff, mask.resize(phone, Image.Resampling.NEAREST)).mean) < 3.6,
        where,
        "coat, face or body was redrawn during movement",
    )
    if index == 2 and mood != "sleepy":
        for box in eye_boxes(name):
            dark = pose.crop(box).convert("L").histogram()
            check(sum(dark[:80]) < 0.50 * sum(dark), where, "blink still shows an open dark eye")
    if index not in (1, 2):
        translated = ImageChops.offset(rest, gx, gy)
        gaze_ref = translated.rotate(
            angle, Image.Resampling.BICUBIC, center=(192, 345), translate=(dx, dy)
        ).convert("RGB")
        for box in eye_boxes(name):
            box = (box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy)
            # Compare the actual moving eye to the reference eye at its intended gaze offset.
            moved_box = (box[0] + gx, box[1] + gy, box[2] + gx, box[3] + gy)
            eye_diff = ImageChops.difference(
                gaze_ref.crop(moved_box), pose.convert("RGB").crop(moved_box)
            )
            check(
                max(ImageStat.Stat(eye_diff).mean) < 5, where, "moving eye differs from resting eye"
            )


def check_regressions(anchor):
    fixtures = ROOT / "Tests/ArtworkFixtures"

    def must_reject(test, *args):
        try:
            test(*args)
        except ValueError:
            return
        raise AssertionError("Accepted an artwork regression: " + str(args[:2]))

    with Image.open(fixtures / "bao-overwhelmed-1.0.4.png") as old:
        must_reject(check_rest, "Bao", "overwhelmed", anchor, old.convert("RGBA"))
    with Image.open(fixtures / "bao-happy-stride-1.0.4.webp") as old:
        must_reject(check_pose, "Bao", "happy", 6, anchor, old.convert("RGBA"))
    with Image.open(fixtures / "bao-floating-book.png") as old:
        must_reject(check_rest, "Bao", "studious", anchor, old.convert("RGBA"))
    changed = anchor.copy()
    ImageDraw.Draw(changed).ellipse(eye_boxes("Bao")[0], fill="white")
    must_reject(check_rest, "Bao", "overwhelmed", anchor, changed)


def main():
    locks = json.loads((SEASON / "approved.json").read_text())
    check(set(locks) == set(EYES), "approved.json", "expected seven approved characters")
    for name, lock in locks.items():
        check(
            hashlib.sha256((SEASON / (name + ".png")).read_bytes()).hexdigest() == lock["portrait"],
            name,
            "approved source changed",
        )
        check(hashlib.sha256((SEASON / "Reading" / (name + ".png")).read_bytes()).hexdigest() == lock["reading"], name, "approved reading grip changed")
        atlas = Image.open(RES / f"Companion{name}Atlas.png").convert("RGBA")
        anchor = cell(atlas, 0)
        check(
            hashlib.sha256(anchor.tobytes()).hexdigest() == lock["happyRGBA"],
            name,
            "approved happy pixels changed",
        )
        if name == "Bao":
            check_regressions(anchor)
        for j, mood in enumerate(MOODS):
            rest = cell(atlas, j)
            check_rest(name, mood, anchor, rest)
            for i in range(1, 20):
                with Image.open(RES / f"MoodPoses/{name.lower()}-{mood}-{i}.webp") as pose:
                    check_pose(name, mood, i, rest, pose.convert("RGBA"))
    print("Verified seven approved portraits, 63 mood cells, and 1,197 decoded motion poses.")


if __name__ == "__main__":
    main()
