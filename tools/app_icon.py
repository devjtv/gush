"""Draws the app's own pictures with code: the printed moon of the Blood theme, in the colours of every theme.

    python tools/app_icon.py [--sheet FILE]

writes assets/app/NAME.png for each (512 by 512, for the Dock), all.png with them side by side for the settings, small-SIZE.png
for Windows, where the moon has nothing behind it, app/mac/gush.iconset with every size for the Mac's app, and app/win/gush.ico. Sizes under 103 show
the same moon without the dots: dots that fine would only turn to mush.
"""
import os, sys
import numpy as np
from PIL import Image
import scenes
from scenes import ease, printed, rgb
scenes.MOON = (146., 130., 120.)      # as large as it can be painted; every size is made from this
SIDE = 103                            # dots across. A Mac's pictures of 128, 256, 512 and 1024 have exactly 1, 2, 4 and 8 pixels for each
# What Windows shows at every usual scale: 16 points in a window's corner, and 24 in the taskbar.
SMALL = (16, 20, 24, 28, 30, 32, 36, 42, 48, 60, 72)
FILL = .74                            # how much of the picture the moon takes
# What's behind it, and four inks from the shade to the light.
INKS = {
    "grey": (0x1A1B1D, 0x3C3E42, 0x74787E, 0xBCC0C6, 0xF6F7F8), "contrast": (0x000000, 0x3A3A3A, 0x8E8E8E, 0xF2F2F2, 0xFFFFFF),
    "navy": (0x0C1730, 0x17306A, 0x2C5BC4, 0x5B92FF, 0xBBD4FF), "moss": (0x141D17, 0x2B4A24, 0x4F8A3C, 0x8FD66A, 0xDDF7C4),
    "coffee": (0x1E1611, 0x4F3020, 0x9A623C, 0xDDA06A, 0xFBE0BE), "plum": (0x1D1224, 0x4A1F5C, 0x8E3FA8, 0xD27BEA, 0xF7D0FF),
    "mountains": (0x111C2B, 0x2A4460, 0x5E86AC, 0xA9CCE8, 0xF4FAFF), "sea": (0x0A1430, 0x123E66, 0x1C7FA6, 0x45C4DA, 0xC9F6F5),
    "forest": (0x101B17, 0x1B4034, 0x2F7D5C, 0x62C393, 0xD6F5C9), "northern-lights": (0x0B1D28, 0x2C3080, 0x1E8F87, 0x4BE3A8, 0xD5FFE6),
    "dunes": (0x1D1724, 0x5C2A2E, 0xB5553A, 0xF2955A, 0xFFDDA8), "sky": (0x120F26, 0x37307A, 0x6C62CF, 0xA9A2FF, 0xF0EDFF),
    "black-hole": (0x0C0A15, 0x4A1660, 0xB23A6A, 0xF58A3A, 0xFFE7B8), "blood": (0x0A0A0A, 0x4A0713, 0xA5142A, 0xDC1F3A, 0xFF6A72)}

from scipy.ndimage import gaussian_filter
from functools import lru_cache

light = lru_cache(None)(scenes.moon_light)

@lru_cache(None)
def moon(n):
    """The moon `n` pixels across in the middle of a square: how light it is, and where."""
    v, on = light(); v, on = v[10:250, 26:266], on[10:250, 26:266]; d = max(4, round(n * FILL)); fit = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((d, d), Image.LANCZOS))
    if n < 100: v = gaussian_filter(v, 240 / d * .22)
    v = fit(v); v = np.clip(v + (v - gaussian_filter(v, .9)) * .7, 0, 1); at = (n - d) // 2; a, b = np.zeros((n, n), np.float32), np.zeros((n, n), np.float32)
    a[at:at + d, at:at + d] = v; b[at:at + d, at:at + d] = np.clip(fit(on), 0, 1); return a, b

def ball(n, inks, fill=.97):
    """The moon alone with nothing behind it, for Windows, `n` pixels across. Without the dots: painted as large as it can be, and made small once, by how much light there is."""
    v, on = light(); v, on = v[10:250, 26:266], np.clip(on[10:250, 26:266], 0, 1); v = np.clip(.10 + gaussian_filter(v, 240 / (n * fill) * .18) * 1.18, 0, 1)
    stops = (0., .20, .46, .74, 1.0); tones = np.stack([rgb(inks[0]) * .25 + rgb(inks[1]) * .75] + [rgb(c) for c in inks[1:]]); side = round(240 / fill); at = (side - 240) // 2
    # Colours are weighed by how much of the moon there is, so nothing dark creeps in along the edge.
    whole = np.zeros((side, side, 4)); whole[at:at + 240, at:at + 240, 3] = on; whole[at:at + 240, at:at + 240, :3] = np.stack([np.interp(v, stops, tones[:, c]) for c in range(3)], -1) ** 2.2 * on[..., None]
    a = np.stack([np.asarray(Image.fromarray(whole[..., c].astype(np.float32)).resize((n, n), Image.BOX if n > 100 else Image.LANCZOS)) for c in range(4)], -1); there = np.clip(a[..., 3], 0, 1)
    out = np.clip(a[..., :3] / np.maximum(there, .02)[..., None], 0, 1) ** (1 / 2.2); m = there[..., None]; near = gaussian_filter(out * m, (.8, .8, 0)) / np.maximum(gaussian_filter(m, (.8, .8, 0)), .02)
    return Image.fromarray((np.clip(np.dstack([out + (out - near) * .25, there]), 0, 1) * 255 + .5).astype("uint8"), "RGBA")

def smooth(n, inks):
    """The same on its background, for the Mac's small pictures."""
    t = np.asarray(ball(n, inks, .86 if n < 40 else .82)).astype(np.float32) / 255; return rgb(inks[0]) * (1 - t[..., 3:]) + t[..., :3] * t[..., 3:]

def dots(inks):
    v, on = moon(SIDE); y, x = np.mgrid[0:SIDE, 0:SIDE] + .5; dx, dy = x - SIDE / 2, y - SIDE / 2; far = np.hypot(dx, dy); r = SIDE * FILL / 2; g = np.random.default_rng(9); solid = on > .5; ground = rgb(inks[0]); out = np.broadcast_to(ground, (SIDE, SIDE, 3)).astype(np.float32).copy()
    side = np.clip((dx * -.74 + dy * -.45) / np.maximum(far, 1) * .5 + .5, 0, 1); out[printed(np.exp(-np.maximum(far - r, 0) / 7) * (.04 + .26 * side), 3, .5) & ~solid] = rgb(inks[1])
    out[solid] = ground * .5 + rgb(inks[1]) * .5
    # Less grain than in the theme: the shapes have to stay sharp.
    for i, (low, high) in enumerate(((.02, .16), (.14, .44), (.34, .72), (.70, 1.1))): out[solid & printed(ease(low, high, v), 11 + i, .10)] = rgb(inks[i + 1])
    for i in range(46):
        sx, sy = 4 + int(g.random() * (SIDE - 8)), 4 + int(g.random() * (SIDE - 8))
        if far[sy, sx] > r + 2: out[sy, sx] = ground + (rgb(inks[3] if g.random() < .4 else 0xE8E6E4) - ground) * (.3 + .6 * g.random() ** 2)
    return out

def tile(n, inks):
    """The picture without room around it, `n` pixels across, with round corners."""
    k = n // SIDE; a = np.repeat(np.repeat(dots(inks), k, 0), k, 1) if k else smooth(n, inks); n = a.shape[0]; s = 4; y, x = np.mgrid[0:n * s, 0:n * s] + .5
    inside = ((1 - ((np.abs(np.stack([x, y]) - n * s / 2) / (n * s / 2)) ** 5).sum(0) ** .2) * n / 2); small_ = lambda z: z.reshape(n, s, n, s).mean((1, 3)); solid = small_((inside > 0).astype(np.float32)); edge = small_((inside < max(1, n / 200)).astype(np.float32))
    a = a + (1 - a) * np.linspace(.06, 0, n)[:, None, None]; a = a + (1 - a) * edge[..., None] * (.15 if k else .07); return Image.fromarray((np.clip(np.dstack([a, solid]), 0, 1) * 255 + .5).astype("uint8"), "RGBA")

def with_room(size, inks):
    """The same in a square of `size` pixels, with the room around it that pictures have on a Mac."""
    t = tile(round(size * SIDE / 128), inks); o = Image.new("RGBA", (size, size)); at = (size - t.width) // 2; o.paste(t, (at, at)); return o

def beside(tiles): n = tiles[0].width; o = Image.new("RGBA", (n * len(tiles), n)); [o.paste(t, (i * n, 0)) for i, t in enumerate(tiles)]; return o

def main():
    to = os.path.join(scenes.HERE, "assets/app"); os.makedirs(to, exist_ok=True); own = os.path.join(scenes.HERE, "app/mac/gush.iconset"); os.makedirs(own, exist_ok=True); red = INKS["blood"]
    for name, inks in INKS.items(): with_room(512, inks).quantize(64, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(os.path.join(to, name + ".png"), optimize=True)
    beside([tile(SIDE, i) for i in INKS.values()]).save(os.path.join(to, "all.png"), optimize=True); [beside([ball(n, i) for i in INKS.values()]).save(os.path.join(to, "small-%d.png" % n), optimize=True) for n in SMALL + (SIDE,)]
    for n in (16, 32, 128, 256, 512):
        for by in (1, 2): with_room(n * by, red).save(os.path.join(own, "icon_%dx%d%s.png" % (n, n, "@2x" if by > 1 else "")), optimize=True)
    sizes = [ball(n, red) for n in (16, 20, 24, 30, 32, 36, 40, 48, 64, 128, 256)]
    sizes[-1].save(os.path.join(scenes.HERE, "app/win/gush.ico"), sizes=[t.size for t in sizes], append_images=sizes[:-1])
    if "--sheet" in sys.argv:
        o = Image.new("RGB", (1840, 620), (40, 42, 46))
        for i, inks in enumerate(INKS.values()): q = tile(SIDE * 2, inks); o.paste(q, (10 + i % 7 * 216, 10 + i // 7 * 216), q)
        x = 10
        for t in sizes[:-1] + [ball(n, INKS[c]) for c in ("grey", "sea", "black-hole") for n in (24, 48)]: o.paste(t, (x, 460), t); x += t.width + 16
        z = sizes[4].resize((256, 256), Image.NEAREST).resize((150, 150), Image.LANCZOS); o.paste(z, (1100, 450), z); o.save(sys.argv[sys.argv.index("--sheet") + 1])
if __name__ == "__main__": main()
