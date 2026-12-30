"""Draws the picture at the top of the README, and the logo in it, with code: the printed moon of the Blood theme.

    python tools/readme_art.py

writes docs/pictures/head.png and docs/pictures/logo.png.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates
import app_icon, scenes
from scenes import ease, rgb

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, DOT = 1280, 480, 2              # in dots, and how many pixels each of them is
MOON = (936., 222., 184.)             # its middle and its radius, in dots
GROUND = rgb(0x0A0A0A)
INKS = [(.0, 0x0A0A0A), (.10, 0x2A060D), (.26, 0x5E0B1B), (.48, 0xA5142A), (.80, 0xDC1F3A), (1.12, 0xFF6470)]

def face(size, weight):
    f = ImageFont.truetype(os.path.join(HERE, "docs/fonts/SpaceGrotesk.ttf"), size); f.set_variation_by_axes([weight]); return f

def head():
    g = np.random.default_rng(12); y, x = np.mgrid[0:H, 0:W] + .5; cx, cy, r = MOON; far = np.hypot(x - cx, y - cy)
    v, on = scenes.moon_light(fine=True); mx, my, mr = (4 * m for m in scenes.MOON)
    at = np.stack([(y - cy) / r * mr + my, (x - cx) / r * mr + mx]); take = lambda a: map_coordinates(gaussian_filter(a.astype(np.float32), mr / r * .45), at, order=1, mode="constant")
    lit, there = take(v), np.clip(take(on), 0, 1)
    # The side away from the light goes all the way into the dark.
    turn = ((x - cx) * -.80 + (y - cy) * -.60) / r; lit = np.clip(lit, 0, 1) ** 1.12 * ease(-.78, .42, turn)
    # Below, the moon comes apart into grains that fall.
    fallen = np.zeros((H, W), np.float32)
    for i in range(5200):
        a = g.normal(0, .52); px = cx + a * r
        if abs(a) >= .99: continue
        edge = cy + r * np.sqrt(1 - a * a); py = edge - 12 + g.normal(0, 13) + g.exponential(48)
        if py < H - 1 and 0 < px < W - 1: fallen[int(py), int(px)] = max(fallen[int(py), int(px)], (.16 + .5 * g.random() ** 2) * np.exp(-max(py - edge, 0) / 70) * np.clip(.95 - .85 * (a + .35), 0, 1))
    light = np.where(there > .5, lit, 0)
    hang = np.exp(-np.maximum(far - r, 0) / 60) * .13 * np.clip(turn / np.maximum(far / r, 1) * .5 + .5, 0, 1) ** 1.5 * (there < .5)
    # Every dot takes one of the inks: the nearest, with grain deciding between two.
    tone = np.clip(light + hang, 0, 1); stops = np.array([s for s, _ in INKS]); tones = np.stack([rgb(c) for _, c in INKS])
    low = np.clip(np.searchsorted(stops, tone, "right") - 1, 0, len(INKS) - 2); part = (tone - stops[low]) / (stops[low + 1] - stops[low])
    out = tones[low + (g.random((H, W)) < part)].astype(np.float32); m = fallen > out.max(2) * .8
    out[m] = GROUND + (rgb(0xDC1F3A) - GROUND) * fallen[m][:, None] * 1.4
    for i in range(150):
        sx, sy = int(g.random() * W), int(g.random() * H)
        if far[sy, sx] > r + 12: out[sy, sx] = GROUND + (rgb(0xDC1F3A if g.random() < .3 else 0xCFC8C5) - GROUND) * (.12 + .6 * g.random() ** 3)
    im = Image.fromarray((np.clip(np.repeat(np.repeat(out, DOT, 0), DOT, 1), 0, 1) * 255 + .5).astype("uint8")); d = ImageDraw.Draw(im)
    left = 190; name = face(276, 700)
    d.text((left - name.getmask("G", anchor="ls").getbbox()[0], 484), "Gush", font=name, fill=(247, 243, 241), anchor="ls")
    d.text((left, 592), "All your coding agents in one window", font=face(55, 400), fill=(172, 164, 161), anchor="ls")
    d.text((left, 670), "Built in Blood", font=face(55, 600), fill=(240, 62, 84), anchor="ls")
    return im

if __name__ == "__main__":
    to = os.path.join(HERE, "docs/pictures"); os.makedirs(to, exist_ok=True)
    head().quantize(200, dither=Image.Dither.NONE).save(os.path.join(to, "head.png"), optimize=True)
    app_icon.tile(app_icon.SIDE * 4, app_icon.INKS["blood"]).save(os.path.join(to, "logo.png"), optimize=True)
