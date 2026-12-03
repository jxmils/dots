"""Fit the first painted reading grip to each registered portrait. Run from any directory."""

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import label, binary_dilation
from build import HERE, CELL, anchor_for


def grip_study(name):
    source = Image.open(HERE / "PoseSources" / f"{name}-studious.png").convert("RGBA")
    tile = source.crop((0, 0, source.width // 5, source.height // 4))
    alpha = np.asarray(tile.getchannel("A"))
    groups, _ = label(alpha > 47)
    sizes = np.bincount(groups.ravel())
    sizes[0] = 0
    mask = binary_dilation(groups == sizes.argmax(), iterations=2)
    tile.putalpha(Image.fromarray(np.where(mask, alpha, 0).astype("uint8")))
    tile = tile.crop(tile.getbbox())
    tile.thumbnail((308, 315), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", CELL)
    canvas.alpha_composite(tile, ((384 - tile.width) // 2, 372 - tile.height))
    return np.asarray(canvas)


# Retain just the hand-painted reading assembly, from the old single reading pose.
# Source and destination lower-face heights are chosen strictly below the eyes.
sources = {
    "Bao": 295,
    "Frond": 299,
    "Prickle": 286,
    "Wisp": 269,
    "Clover": 282,
    "Teddy": 280,
    "Miette": 261,
}
starts = {
    "Bao": 294,
    "Frond": 275,
    "Prickle": 263,
    "Wisp": 195,
    "Clover": 237,
    "Teddy": 252,
    "Miette": 250,
}
arms = {
    "Frond": (249, 315),
    "Wisp": (176, 266),
    "Teddy": (219, 310),
    "Miette": (227, 278),
}
folder = HERE / "Reading"
folder.mkdir(exist_ok=True)
for n, sy in sources.items():
    im = grip_study(n)
    anchor = np.array(anchor_for(n))
    start = starts[n]
    h, w = anchor.shape[:2]
    alpha = anchor[:, :, 3]
    srcalpha = im[:, :, 3]

    def edges(mask):
        bounds = np.zeros((h, 2))
        for y, row in enumerate(mask):
            xs = np.flatnonzero(row > 32)
            bounds[y] = [xs[0], xs[-1]] if len(xs) > 1 else (192, 193)
        return bounds

    dst = edges(alpha)
    src = edges(srcalpha)
    if n in arms:
        begin, end = arms[n]
        for j in range(2):
            dst[begin:end, j] = np.linspace(
                dst[begin - 1, j], dst[end, j], end - begin + 2
            )[1:-1]
    # Preserve crown, face and the original base. Both paws and both covers move as one piece.
    # A smooth lateral fit maps the lower half of the painter's study onto the resting torso.
    yy, xx = np.indices((h, w), dtype=np.float32)
    v = np.interp(np.arange(h), [start, 370], [sy, 369])
    v = np.clip(v, 0, 415)
    l = np.interp(v, np.arange(h), src[:, 0])
    r = np.interp(v, np.arange(h), src[:, 1])
    u = l[:, None] + (xx - dst[:, 0, None]) * (r - l)[:, None] / np.maximum(
        1, dst[:, 1, None] - dst[:, 0, None]
    )
    remap = cv2.remap(
        im,
        u.astype("float32"),
        np.broadcast_to(v[:, None], (h, w)).astype("float32"),
        cv2.INTER_CUBIC,
    )
    # Replace only the forepaws and book. Remove outward-facing paws where they joined the torso.
    mix = np.clip((yy - start) / 8, 0, 1) * np.clip((373 - yy) / 6, 0, 1)
    if n in arms:
        begin, end = arms[n]
        within = (yy >= begin) & (yy < end)
        taper = np.minimum(xx - dst[:, 0, None], dst[:, 1, None] - xx)
        anchor[:, :, 3] = np.minimum(
            alpha, np.where(within, np.clip(taper + 1, 0, 1) * 255, 255)
        ).astype("uint8")
        width = dst[:, 1] - dst[:, 0]
        edgefrac = np.minimum(xx - dst[:, 0, None], dst[:, 1, None] - xx) / np.maximum(
            width[:, None], 1
        )
        # Old paw shading also disappears on the inside of the new arm edge.
        armblend = (
            np.clip((yy - begin) / 8, 0, 1)
            * np.clip((end - yy) / 8, 0, 1)
            * np.clip((0.23 - edgefrac) / 0.1, 0, 1)
        )
        mix = np.maximum(mix, armblend * np.clip((yy - start + 13) / 12, 0, 1))
    # Keep the reference coat at the edge where the body is at rest.
    weight = mix * np.minimum(remap[:, :, 3].astype(float) / 255, 1)
    anchor[:, :, :3] = np.rint(
        anchor[:, :, :3] * (1 - weight[:, :, None])
        + remap[:, :, :3] * weight[:, :, None]
    ).astype("uint8")
    Image.fromarray(anchor).save(folder / (n + ".png"))
