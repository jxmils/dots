"""Animate local features of one approved portrait. Coordinates are in the registered 384x416 cell."""

from functools import lru_cache
from pathlib import Path
import runpy

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
# Left/right eye centres and radius, eyebrow height, mouth centre/width, band centre/width.
FEATURES = {
    "Bao": ((139, 257), (244, 257), 19, 223, (192, 275, 37), (192, 192, 230)),
    "Frond": ((149, 248), (234, 248), 16, 221, (192, 262, 28), (192, 201, 201)),
    "Prickle": ((149, 226), (240, 226), 17, 197, (195, 243, 33), (193, 176, 171)),
    "Wisp": ((147, 157), (242, 157), 21, None, (195, 180, 30), (192, 111, 175)),
    "Clover": ((143, 215), (224, 216), 15, None, (183, 221, 18), (185, 176, 177)),
    "Teddy": ((138, 213), (248, 213), 19, 179, (192, 235, 31), (192, 157, 197)),
    "Miette": ((144, 216), (239, 216), 18, 186, (192, 231, 34), (192, 169, 178)),
}
# Eyelid coverage, rotation of the left brow (right is mirrored), smile curvature.
EXPRESSIONS = {
    "happy": (0, 0, None),
    "calm": (0.20, 0, 4),
    "sleepy": (0.82, 0, 2),
    "sad": (0.16, 19, -5),
    "overwhelmed": (0, 29, -7),
    "focused": (0.12, -19, 0),
    "sick": (0.50, 14, -3),
    "studious": (0, -5, 2),
    "workingOut": (0, -10, 4),
}
# Gentle registered motion, in screen pixels and degrees, relative to the one resting pose.
MOTION = [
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


@lru_cache(None)
def accessories():
    # Use the original collection strip extractor, including its matte and separated-pose checks.
    extract = runpy.run_path(str(ART / "CollectionMotion/v001/build.py"))["extract"]
    _, rgba, boxes = extract(HERE / "Accessories.png", 4)
    sheet = Image.fromarray(rgba)
    return [sheet.crop(box) for box in boxes]


def line(image, points, color, width):
    """Subpixel antialiased stroke for lids, mouth and thin spectacles."""
    cv2.polylines(
        image,
        [np.rint(np.array(points) * 16).astype(np.int32)],
        False,
        color,
        width,
        cv2.LINE_AA,
        shift=4,
    )


def curve(image, x, y, w, bend, width, color):
    t = np.linspace(-1, 1, 32)
    line(image, list(zip(x + w * t, y + bend * (1 - t * t))), color, width)


def composite_prop(image, prop, width, center):
    item = prop.resize((width, round(prop.height * width / prop.width)), Image.Resampling.LANCZOS)
    image.alpha_composite(
        item, (round(center[0] - item.width / 2), round(center[1] - item.height / 2))
    )


def ellipse(mask, centre, axes):
    cv2.ellipse(mask, centre, axes, 0, 0, 360, 255, -1, cv2.LINE_AA)


class Portrait:
    def __init__(self, name, anchor):
        self.name, self.anchor = name, anchor
        self.left, self.right, self.radius, self.brow, self.mouth, self.band = FEATURES[name]
        self.rgb = np.asarray(anchor.convert("RGB")).copy()
        self.alpha = anchor.getchannel("A")
        self.yy, self.xx = np.indices(self.rgb.shape[:2])
        self.eye_mask = np.zeros(self.rgb.shape[:2], np.uint8)
        for x, y in [self.left, self.right]:
            ellipse(self.eye_mask, (x, y), (self.radius + 3, self.radius + 4))
        self.lid_skin = cv2.inpaint(self.rgb, self.eye_mask, 5, cv2.INPAINT_TELEA)
        self.brow_mask = np.zeros_like(self.eye_mask)
        if self.brow:
            for x, _ in [self.left, self.right]:
                ellipse(self.brow_mask, (x, self.brow), (17, 8))
        self.mouth_mask = np.zeros_like(self.eye_mask)
        mx, my, mw = self.mouth
        cv2.rectangle(
            self.mouth_mask, (mx - mw // 2 - 3, my - 15), (mx + mw // 2 + 3, my + 16), 255, -1
        )
        if name == "Teddy":
            self.mouth_mask[:225] = 0  # preserve muzzle and stitched nose
        self.clean_mouth = cv2.inpaint(self.rgb, self.mouth_mask, 5, cv2.INPAINT_TELEA)
        self.clean_brows = cv2.inpaint(self.rgb, self.brow_mask, 4, cv2.INPAINT_TELEA)

    def expression(self, mood, index):
        lid, angle, smile = EXPRESSIONS[mood]
        if index == 1:
            lid = max(0.55, lid)
        if index == 2:
            lid = 1
        rgb = self.rgb.copy()
        if smile is not None and self.name != "Clover":
            mask = self.mouth_mask > 0
            rgb[mask] = self.clean_mouth[mask]
            x, y, w = self.mouth
            curve(rgb, x, y + (2 if smile < 0 else -2), w * 0.37, smile, 3, (78, 42, 32))
        if angle and self.brow:
            rgb[self.brow_mask > 0] = self.clean_brows[self.brow_mask > 0]
            for direction, (x, _) in zip((1, -1), (self.left, self.right)):
                mask = self.brow_mask.copy()
                mask[:, x + 20 :] = 0
                mask[:, : x - 20] = 0
                # Only move the original painted brow, retaining the surrounding fur.
                mask = cv2.GaussianBlur(mask, (7, 7), 1.4)
                matrix = cv2.getRotationMatrix2D((x, self.brow), direction * angle, 1)
                rotated = cv2.warpAffine(self.rgb, matrix, self.anchor.size)
                opacity = (
                    cv2.warpAffine(mask, matrix, self.anchor.size).astype(float)[:, :, None] / 255
                )
                rgb = np.uint8(rgb * (1 - opacity) + rotated * opacity)
        if not self.brow and mood in ("sad", "overwhelmed", "focused", "sick"):
            for side, (x, y) in zip((1, -1), (self.left, self.right)):
                slope = side * (-0.35 if mood != "focused" else 0.24)
                t = np.linspace(-8, 8, 17)
                line(
                    rgb,
                    list(zip(x + t, y - self.radius - 10 + slope * t + 0.02 * t * t)),
                    (99, 74, 68),
                    2,
                )
        if lid:
            for x, y in (self.left, self.right):
                r = self.radius
                t = (self.xx - x) / r
                lid_y = y - r - 2 + (2 * r + 4) * lid + 3 * np.maximum(0, 1 - t * t)
                opacity = (
                    np.clip(lid_y + 0.5 - self.yy, 0, 1)
                    * (self.eye_mask / 255)
                    * (abs(self.xx - x) < r + 5)
                )
                if lid == 1:
                    opacity = (self.eye_mask / 255) * (abs(self.xx - x) < r + 5)
                rgb = np.uint8(
                    rgb * (1 - opacity[:, :, None]) + self.lid_skin * opacity[:, :, None]
                )
                if lid >= 0.12:
                    half = r * (0.82 if lid == 1 else np.sqrt(max(0.18, 1 - (2 * lid - 1) ** 2)))
                    curve(
                        rgb,
                        x,
                        y + (r * 0.22 if lid == 1 else (2 * lid - 1) * (r + 2)),
                        half,
                        2.8,
                        2,
                        (70, 42, 34),
                    )
        # Studious begins with the registered lower-body painting. The face and
        # eyelids above the hands still come from the approved portrait.
        result = Image.fromarray(rgb).convert("RGBA")
        result.putalpha(self.alpha)
        return self.accessorize(result, mood)

    def accessorize(self, image, mood):
        if mood not in ("sick", "studious", "workingOut"):
            return image
        thermometer, book, weight, band = accessories()
        x, y, _ = self.mouth
        if mood == "sick":
            p = thermometer.rotate(-18, Image.Resampling.BICUBIC, expand=True)
            composite_prop(image, p, 53, (x + 33, y + 9))
        elif mood == "studious":
            # Keep the lenses clear so the reference eyes and catchlights show through.
            scale = 3
            overlay = Image.new("RGBA", (image.width * scale, image.height * scale))
            draw = ImageDraw.Draw(overlay)
            r = self.radius + 8
            for cx, cy in (self.left, self.right):
                draw.ellipse(
                    tuple(round(v * scale) for v in (cx - r, cy - r, cx + r, cy + r)),
                    outline=(108, 69, 40, 255),
                    width=3 * scale,
                )
            lx, ly = self.left
            rx, ry = self.right
            draw.arc(
                ((lx + r - 1) * scale, (ly - 4) * scale, (rx - r + 1) * scale, (ry + 8) * scale),
                175,
                365,
                fill=(108, 69, 40, 255),
                width=2 * scale,
            )
            image.alpha_composite(overlay.resize(image.size, Image.Resampling.LANCZOS))
            with Image.open(HERE / "Reading" / (self.name + ".png")) as reading:
                original = np.asarray(self.anchor)
                painted = np.asarray(reading.convert("RGBA"))
                changed = np.any(painted != original, axis=2)
                image.paste(reading, mask=Image.fromarray(np.uint8(changed) * 255))
        else:
            bx, by, bw = self.band
            composite_prop(
                image, band.resize((band.width, round(band.height * 0.58))), bw, (bx, by)
            )
            for side in (-1, 1):
                p = weight if side == 1 else ImageOps.mirror(weight)
                composite_prop(
                    image,
                    p,
                    36,
                    (
                        x
                        + side
                        * {
                            "Bao": 109,
                            "Frond": 124,
                            "Prickle": 96,
                            "Wisp": 127,
                            "Clover": 64,
                            "Teddy": 133,
                            "Miette": 137,
                        }[self.name],
                        {
                            "Bao": 307,
                            "Frond": 280,
                            "Prickle": 275,
                            "Wisp": 221,
                            "Clover": 281,
                            "Teddy": 267,
                            "Miette": 252,
                        }[self.name],
                    ),
                )
        return image


# Drive a wave from an existing arm. Bao greets with a tip of the dumpling.
ARM = {
    "Frond": (320, 281),
    "Prickle": (73, 240),
    "Wisp": (315, 223),
    "Clover": (235, 284),
    "Teddy": (325, 264),
    "Miette": (334, 251),
}

# Shift the painted face on its original surface to turn the gaze. The interior
# moves as a unit, keeping the eye spacing, pupils, highlights and glasses intact.
GAZE = {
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
}


def turn(image, name, dx, dy):
    left, right, r, _, mouth, _ = FEATURES[name]
    yy, xx = np.indices((image.height, image.width), dtype=np.float32)
    outside_x = np.maximum(left[0] - r - 15 - xx, xx - (right[0] + r + 15))
    outside_y = np.maximum(left[1] - r - 30 - yy, yy - (mouth[1] + 19))
    fade = np.clip(1 - np.maximum(outside_x, outside_y) / 36, 0, 1)
    # A turn moves texture only in the opaque interior. Leave the outline fixed even
    # where a large head, ear, or petal meets the face rectangle.
    opaque = np.uint8(np.asarray(image.getchannel("A")) >= 250)
    edge_distance = cv2.distanceTransform(opaque, cv2.DIST_L2, 3)
    fade *= np.clip((edge_distance - 14) / 12, 0, 1)
    fade = fade * fade * (3 - 2 * fade)
    pixels = np.asarray(image.convert("RGBa"))
    remap = cv2.remap(pixels, xx - fade * dx, yy - fade * dy, cv2.INTER_CUBIC)
    return Image.fromarray(remap, "RGBa").convert("RGBA")


def move(image, index, name, mood):
    if index in GAZE:
        image = turn(image, name, *GAZE[index])
    if index in (3, 4) and name in ARM and mood != "studious":
        x, y = ARM[name]
        yy, xx = np.indices((image.height, image.width), dtype=np.float32)
        local = np.exp(-(((xx - x) / 28) ** 2) - ((yy - y) / 33) ** 2)
        displacement = 4 if index == 3 else 8
        # Premultiply before sampling translucent fur at the moving edge.
        pixels = np.asarray(image.convert("RGBa"))
        warped = cv2.remap(pixels, xx, yy + displacement * local, cv2.INTER_CUBIC)
        image = Image.fromarray(warped, "RGBa").convert("RGBA")
    dx, dy, angle = MOTION[index]
    if not (dx or dy or angle):
        return image
    return image.rotate(angle, Image.Resampling.BICUBIC, center=(192, 345), translate=(dx, dy))
