"""Match the blue square and white ink in a frontal BGRA camera frame."""
from pathlib import Path
import numpy as np
from PIL import Image


def templates():
    return np.stack([np.asarray(Image.open(Path('templates') / f'sign_{n}.png')
                                .convert('RGB'))[:, :, 0] > 150 for n in range(12)])


def recognise(image, distance, masks):
    rgb = np.asarray(image, dtype=np.int16)
    r, g, b = rgb.transpose(2, 0, 1)
    blue = (b > r * 1.55) & (b > g * 1.22) & (b > 45)
    ys, xs = np.where(blue)
    if len(xs) < 200:
        return None
    # The blue interior is 112/128 of the printed width. The wall surface
    # lies 2 mm behind the sign. Focal length follows the 0.84 rad horizontal FOV.
    expected = 179 * .08 / (distance + .002)
    left, right = np.percentile(xs, [1, 99])
    width = (right - left + 1) * 128 / 110
    if not .70 * expected < width < 1.25 * expected:
        return None
    cx = (right + left) / 2
    if left < 2:
        cx = right - expected * .4375
    elif right > 157:
        cx = left + expected * .4375
    white = (r > .60 * b) & (g > .65 * b) & (r > 34)
    # Camera is below the centre of the sign. Compare visible pixels only.
    best = np.zeros(12)
    yy, xx = np.mgrid[32:96:2, 9:119:2]
    for size in (expected, width, .96 * expected, 1.04 * expected):
        for shift in (-2, 0, 2):
            u = np.rint(cx + shift + (xx - 63.5) * size / 128).astype(int)
            v = np.rint(ys.max() + (yy - 119.5) * size / 128).astype(int)
            valid = (v >= 0) & (v < 120) & (u >= 0) & (u < 160)
            observed = white[v[valid], u[valid]]
            model = masks[:, yy[valid], xx[valid]]
            dice = 2 * (model & observed).sum(1) / (1 + model.sum(1) + observed.sum())
            best = np.maximum(best, dice)
    second, top = np.argsort(best)[-2:]
    if best[top] > .72 and best[top] - best[second] > .035:
        return int(top), float(best[top])
    return None


def ice_ahead(frame):
    """Test the projected near-floor strip, excluding distant signs and sky."""
    b, g, r = np.frombuffer(frame, np.uint8).reshape(120, 160, 4)[86:108, 20:140, :3].astype(int).transpose(2, 0, 1)
    ice = (b > r + 9) & (g > r + 5) & (b > 120)
    return bool(ice.sum() > 470)
