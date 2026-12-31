"""Paints the scenes at the top of the sidebar. No photographs: every one is drawn here, in layers of shape, light and haze.

    python tools/scenes.py [name-look ...]          writes assets/scenes
    python tools/scenes.py --sheet FILE             also puts them all on one picture, to look at

Each scene is darkened or lightened behind words the way a graduated filter on a lens would do it, row by row, so
nothing shows. It's saved with a second picture that says where things move: see `moves`. Needs numpy, scipy and Pillow.
"""
import concurrent.futures as cf, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates, shift
MID, SIDE = 292, 80                   # the sidebar's usual width in points, and how much more there is on each side of it
UP = 80                               # and how much more sky there is above, for the narrow sidebar: there the moon hangs lower
W, H = 2 * (MID + 2 * SIDE), 2 * (260 + UP)         # two pixels for every point: 452 by 340
S = 2; w, h = W * S, H * S            # painted twice as large, so edges are smooth
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AIM = 5.45                            # the contrast to aim for; the check asks for 4.5

rgb = lambda c: np.array([(c >> s & 255) / 255 for s in (16, 8, 0)], np.float32)
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, None) ** (1 / 2.4) - .055)
light = lambda c: (lin(c) * [.2126, .7152, .0722]).sum(-1)
def ease(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def soft(a, r): return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
def blur(a, r): return gaussian_filter(a.astype(np.float32), r, mode="nearest")
Yp = np.arange(H)[:, None] / 2 - UP   # points from the top of the usual part
Xp = np.arange(W)[None, :] / 2 - SIDE # and from where the usual width begins, so what's further left is below 0
mid = slice(SIDE * 2 * S, (SIDE + MID) * 2 * S)     # the usual width in the large picture
col = lambda x: (x + SIDE) * 2 * S    # which of its columns a point is in
row = lambda y: (y + UP) * 2 * S      # and which of its rows
def band(a, b, c, d): return ease(a, b, Yp) * (1 - ease(c, d, Yp))
# The large picture, in points.
Y, X = np.mgrid[0:h, 0:w].astype(np.float32) / (2 * S); X -= SIDE; Y -= UP

# Everything random is drawn for the usual width first, and then for the sides from numbers of their own. So the middle stays what
# it was when the sides change.
def sides(seed): return np.random.default_rng([seed, 292])
def sky_of(seed): return np.random.default_rng([seed, 260])

def noise(seed, sx, sy, layers=5, keep=.5):
    """Soft noise from 0 to 1. `sx` and `sy` are how large its largest shapes are, in points."""
    g = np.random.default_rng(seed); more_ = sides(seed); up_ = sky_of(seed); out = np.zeros((h, w), np.float32); k = 1; all = 0
    for i in range(layers):
        nx, ny = max(2, int(MID / sx * 2 ** i) + 3), max(2, int(260 / sy * 2 ** i) + 3); more = int(np.ceil(SIDE * nx / MID)) + 2; one = MID * 2 * S / nx
        grid = np.concatenate([more_.random((ny, more)), g.random((ny, nx)), more_.random((ny, more))], 1).astype(np.float32); from_ = more - SIDE * nx / MID
        high = int(np.ceil(UP * ny / 260)) + 2; grid = np.concatenate([up_.random((high, grid.shape[1])).astype(np.float32), grid]); top_ = high - UP * ny / 260
        out += k * np.asarray(Image.fromarray(grid).resize((w, h), Image.BICUBIC, box=(from_, top_, from_ + w / one, high + ny))); all += k; k *= keep
    return np.clip(out / all, 0, 1)
def line(seed, size, layers=6, keep=.5, straight=False):
    """The same along one line, from -1 to 1. A straight one has corners, as rock does."""
    g = np.random.default_rng(seed); more_ = sides(seed); out = np.zeros(w); k = 1; x = np.arange(w) / (2 * S) - SIDE
    for i in range(layers):
        more = int(SIDE / size * 2 ** i) + 3; p = np.concatenate([more_.random(more), g.random(int(MID / size * 2 ** i) + 4), more_.random(more)]) * 2 - 1; at = x / size * 2 ** i + more; j = at.astype(int); t = at - j; t = t if straight else t * t * (3 - 2 * t); out += k * (p[j] * (1 - t) + p[j + 1] * t); k *= keep
    return out.astype(np.float32)
def fade(*stops):
    """Colours from top to bottom: (points, colour), ..."""
    ys = [s[0] for s in stops]; c = np.array([lin(rgb(s[1])) for s in stops]); y = Y[:, 0]
    k = np.stack([np.interp(y, ys, c[:, i]) for i in range(3)], -1); return np.repeat(srgb(k)[:, None], w, 1).astype(np.float32)
def over(a, color, k):
    c = rgb(color) if isinstance(color, int) else color; return a + (c - a) * np.clip(k, 0, 1)[..., None]
def glow(a, color, k): return 1 - (1 - a) * (1 - rgb(color) * np.clip(k, 0, 1)[..., None])
def disc(x, y, r, edge=.35): return 1 - ease(r - edge, r + edge, np.hypot(X - x, Y - y))
def below(top): return ease(-.2, .2, Y - top[None, :])

def beside(f): return f * 2 * SIDE - SIDE if f < .5 else MID + (f - .5) * 2 * SIDE

def stars(a, seed, n, top=130, bright=1.0, color=(0xFFFFFF, 0xCFE0FF, 0xFFE6C8), free=None):
    first, more_, up_ = np.random.default_rng(seed), sides(seed), sky_of(seed); there = n + n * 2 * SIDE // MID
    for i in range(there + int(there * UP / top * 1.1)):
        g = first if i < n else more_ if i < there else up_; x = g.random() * MID if i < n else beside(g.random()) if i < there else g.random() * (MID + 2 * SIDE) - SIDE
        y = g.random() ** 1.2 * top if i < there else -UP * g.random(); r = .28 + .75 * g.random() ** 7; k = bright * (.25 + .75 * g.random() ** 2.5)
        if free and np.hypot((x - free[0]) / free[2], (y - free[1]) / free[3]) < 1: continue
        x0, x1, y0, y1 = [int(max(0, q)) for q in (col(x - 7), col(x + 7), row(y - 7), row(y + 7))]; d = np.hypot(X[y0:y1, x0:x1] - x, Y[y0:y1, x0:x1] - y)
        a[y0:y1, x0:x1] = glow(a[y0:y1, x0:x1], color[g.integers(len(color))], k * (np.exp(-(d / r) ** 2) + .16 * r * np.exp(-d / 1.5)))
        spots[y0:y1, x0:x1] = np.maximum(spots[y0:y1, x0:x1], np.exp(-(d / (r + .5)) ** 2))
    return a

# Where stars and clouds were painted, for what moves: filled while a scene is painted, and emptied before the next.
spots, cloudy, trees = (np.zeros((h, w), np.float32) for _ in range(3))

def range_(a, seed, base, tall, size, lit, shade, snow=None, snowy=16, haze=None, hazy=0, sun=1, rough=.5):
    """A mountain range: each side of a ridge catches the light or lies in shade, and snow holds on near the top."""
    n = line(seed, size * .55, 7, rough, True); n = np.clip((n - n[mid].min()) / (np.ptp(n[mid]) + 1e-6), 0, 1.12); top = base - tall * (.15 + .85 * n ** 1.25)
    depth = Y - top[None, :]; wander = (noise(seed + 50, 26, 34, 4) - .5) * 34 * np.clip(depth / 30, 0, 1.4) + (noise(seed + 51, 6, 9, 3) - .5) * 6
    slope = np.gradient(np.convolve(np.pad(top, 40, "edge"), np.hanning(26 * S) / np.hanning(26 * S).sum(), "same")[40:-40]) * 2 * S
    at = np.clip(col(X + wander), 0, w - 1).astype(int); face = ease(-.22, .22, slope[at] * -sun + (noise(seed + 52, 9, 16, 3) - .5) * .5)
    c = rgb(shade) + (rgb(lit) - rgb(shade)) * face[..., None]
    if snow:
        hold = ease(-3, 4, snowy * (.55 + .9 * noise(seed + 53, 12, 7, 4)) - depth - (top[None, :] - top[mid].min()) * .55); c = over(c, rgb(snow[1]) + (rgb(snow[0]) - rgb(snow[1])) * face[..., None], hold)
    if haze is not None: c = over(c, haze, hazy + (1 - hazy) * ease(4, 62, depth))
    return over(a, c, below(top)), top

def firs(a, seed, base, tall, gap, color, haze=None, hazy=0, low=.55):
    """A row of fir trees, each one its own."""
    first, more_ = np.random.default_rng(seed), sides(seed); m = Image.new("L", (w, h)); d = ImageDraw.Draw(m); ground = base + line(seed + 9, 90, 4) * 5; q = 2 * S
    for g, x, end in ((more_, -8. - SIDE, -8. - gap * .5), (first, -8., 300), (more_, 300. + gap * .5, 308 + SIDE)):
      while x < end:
        t = tall * (low + (1 - low) * g.random() ** .8); y0 = ground[int(np.clip(col(x), 0, w - 1))] + 3; wide = t * (.17 + .06 * g.random()); tiers = int(7 + t / 7); pts = []
        for i in range(tiers):
            f = i / tiers; r = wide * (f ** .85) * (.8 + .4 * g.random()); y = y0 - t * (1 - f); pts.append((r * .42 + .15, y)); pts.append((r + .55, y + t / tiers * (.9 + .35 * g.random())))
        lean = g.normal() * .25; d.polygon([((x + p + lean * (y0 - y) * .04 + SIDE) * q, (y + UP) * q) for p, y in pts] + [((x + wide * .3 + SIDE) * q, (y0 + 20 + UP) * q), ((x - wide * .3 + SIDE) * q, (y0 + 20 + UP) * q)] + [((x - p * (.85 + .3 * g.random()) + lean * (y0 - y) * .04 + SIDE) * q, (y + UP) * q) for p, y in pts[::-1]], fill=255)
        x += gap * (.45 + 1.1 * g.random())
    k = np.maximum(np.asarray(m, np.float32) / 255, below(ground)); k = blur(k, .9); trees[:] = np.maximum(trees, k * np.clip((base - Y) / tall + .08, 0, 1) * (.4 + .6 * tall / 84))
    c = np.broadcast_to(rgb(color), a.shape)
    if haze is not None: c = over(c, haze, hazy + (1 - hazy) * ease(base - tall * .55, base + 26, Y))
    return over(a, c, k)

def water(a, sky, y0, tint, deep, seed, sun=None, path=0.0, calm=1.0):
    """Water below `y0`: the sky upside down, broken into flat strokes, darker towards you."""
    d = np.clip(Y - y0, 0, None); near = 2.2 + d * .09
    ripple = noise(seed, 60, 3.2, 4) - .5; fine = noise(seed + 1, 22, 1.3, 3) - .5; shift = (ripple * 26 + fine * 14) * np.clip(d / 26, .12, 1.6) * calm
    src = np.clip(row(y0 - d * .95 + shift), 0, h - 1).astype(int); side = np.clip(col(X + ripple * near * 2), 0, w - 1).astype(int); c = sky[src, side]
    c = over(c * rgb(tint), deep, ease(0, 130, d) * .85); strokes = ease(.06, .16, fine + ripple * .6)
    c = over(c, c * rgb(tint) * .82 if rgb(tint).mean() < .85 else c * np.float32([.90, .89, .97]), strokes * .5)
    if sun:
        x, color = sun; wide = 3 + d * .2; dash = ease(.50, .60, noise(seed + 2, 11, 1.5, 3)); c = glow(c, color, path * np.exp(-((X - x + ripple * 14) / wide) ** 2) * (.25 + .95 * dash) * ease(0, 5, d) * (1 - ease(60, 120, d)))
    return over(a, c, ease(-.15, .15, Y - y0))

def clouds(a, seed, y, tall, lit, shade, sun, thick=.5, size=70, k=1.0):
    """Heaps of cloud with a flat foot: bright where they face the light."""
    n = noise(seed, size, size * .5, 6, .5); shape = ease(thick, thick + .1, n + (1 - np.abs(Y - y) / tall) * .24 - .12 - .5 * ease(y + tall * .45, y + tall * .8, Y)) * (1 - ease(tall * .8, tall * 1.25, np.abs(Y - y)))
    dx, dy = sun; r = int(5 * S); up = shift(blur(n, 5), (int(dy * r), int(dx * r)), order=0, mode="nearest"); rim = ease(-.05, .07, blur(n, 2) - up); cloudy[:] = np.maximum(cloudy, np.clip(blur(shape, 5) * 1.7, 0, 1))
    return over(a, rgb(shade) + (rgb(lit) - rgb(shade)) * rim[..., None], shape * k)

def lights(a, seed, y, bend, tall, low, high, k=1.0, x0=0):
    """A curtain of northern light: sharp at its foot, thin rays reaching up."""
    foot = y + line(seed, 120, 3) * bend + (X[0] - 146) * x0; ray = .45 + .55 * (line(seed + 1, 7, 4, .7) * .5 + .5) * (line(seed + 2, 46, 3) * .5 + .75); reach = tall * (.55 + .5 * (line(seed + 3, 34, 4) * .5 + .5))
    d = foot[None, :] - Y; f = np.clip(d / reach[None, :], 0, 3); body = ease(-1.6, 1.2, d) * np.exp(-f * 2.1) * ray[None, :]; t = np.clip(f * 1.15, 0, 1)
    c = rgb(low) + (rgb(high) - rgb(low)) * t[..., None]; body = blur(body, 1.4) + .35 * blur(body, 14); return 1 - (1 - a) * (1 - c * np.clip(body * k, 0, 1)[..., None])

def dunes(a, seed, base, tall, size, lit, shade, sun=1, haze=None, hazy=0, ripples=.0):
    """One crest: a clean, wandering edge between the side in the light and the side in the shade."""
    top = base - tall * (line(seed, size, 2, .35) * .5 + .5); d = Y - top[None, :]; edge = (line(seed + 5, size * .7, 3, .4) * 26 + 6)
    crest = np.interp(X[0], X[0], top); peak = np.argmin(crest[mid]) / (2 * S); s = (X - peak) * sun + d * .75 + (noise(seed + 6, 70, 40, 3) - .5) * 26; face = ease(-1.2, 1.2, s) * (1 - .55 * ease(10, 90, s))
    c = rgb(shade) + (rgb(lit) - rgb(shade)) * face[..., None]; c = c * (1 + ripples * np.sin(d * 2.4 + (noise(seed + 7, 50, 30, 3)) * 30)[..., None] * ease(3, 20, d)[..., None] * face[..., None])
    c = over(c, lit, np.exp(-(d / 1.1) ** 2) * .45)
    if haze is not None: c = over(c, haze, hazy + (1 - hazy) * ease(8, 80, d) * .8)
    return over(a, c, below(top))

HOLE = (147., 70., 11.0)              # where the black hole is, and how many points its horizon's radius is
INNER, OUTER = 2.5, 13.0             # the disc, in the same radii

def trace(high=5.2, roll=-10.0, far=30.0):
    """Follows the light of every point back to where it came from, past a black hole that doesn't spin. In units of its horizon's
    radius light turns by 1.5 h^2 / r^4 towards it, which is exact. Gives each time a path meets the disc: how far out, how far
    round, and how much the gas there brightens (1 when it stands still), then which paths fall in."""
    x0, y0, k = HOLE; c, q = np.cos(np.radians(roll)), np.sin(np.radians(roll)); sx, sy = (X - x0) / k, (Y - y0) / k; sx, sy = sx * c + sy * q, -sx * q + sy * c
    near = (np.abs(sx) < OUTER + 2) & (np.abs(sy) < 8); a, b = sx[near], sy[near]; n = a.size; e = np.radians(high)
    eye = np.array([0, np.sin(e), -np.cos(e)]) * far; ahead = -eye / far; up = np.array([0, np.cos(e), np.sin(e)]); right = np.array([1., 0, 0])
    # Parallel paths, as from very far away: then a point's place says how close it would pass.
    p = eye + a[:, None] * right - b[:, None] * up; v = np.repeat(ahead[None], n, 0); h2 = (np.cross(p, v) ** 2).sum(1); hits = []; gone = np.zeros(n, bool); on = np.arange(n)
    pull = lambda p, h2: -1.5 * h2[:, None] * p / ((p * p).sum(1) ** 2.5)[:, None]
    for _ in range(900):
        if not on.size: break
        P, V, H2 = p[on], v[on], h2[on]; r = np.sqrt((P * P).sum(1)); d = np.clip(.045 * r, .012, .7)[:, None]
        k1 = pull(P, H2); m = V + k1 * d / 2; k2 = pull(P + V * d / 2, H2); P2 = P + V * d + k1 * d * d / 2; V2 = V + pull(P + m * d / 2, H2) * d; V2 = V + (k1 + 4 * k2 + pull(P2, H2)) * d / 6
        cross = P[:, 1] * P2[:, 1] < 0
        if cross.any():
            t = (P[cross, 1] / (P[cross, 1] - P2[cross, 1]))[:, None]; at = P[cross] + (P2[cross] - P[cross]) * t; rr = np.hypot(at[:, 0], at[:, 2]); ok = (rr > INNER * .9) & (rr < OUTER)
            if ok.any():
                w_ = V2[cross][ok]; w_ = w_ / np.linalg.norm(w_, axis=1)[:, None]; at, rr = at[ok], rr[ok]; speed = np.sqrt(.5 / (rr - 1)); gas = np.stack([at[:, 2] / rr, 0 * rr, -at[:, 0] / rr], 1) * speed[:, None]
                g = np.sqrt(1 - 1 / rr) * np.sqrt(1 - speed ** 2) / (1 + (gas * w_).sum(1)); hits.append((on[cross][ok], rr, np.arctan2(at[:, 2], at[:, 0]) / (2 * np.pi) % 1, g))
        p[on], v[on] = P2, V2; r2 = (P2 * P2).sum(1); fell = r2 < 1.02; gone[on[fell]] = True; on = on[~fell & ((r2 < (far + 2) ** 2) | (_ < 40))]
    return near, hits, gone, np.hypot(sx, sy)

def hole(a, colors, ring, dark, k=1.0):
    """The hole with its disc, over what's behind it. Gives the picture, and how far round, how far out and how strongly gas moves at each place."""
    global traced
    if not traced: traced.append(trace())
    near, hits, gone, away = traced[0]; n = int(near.sum()); light_, through = np.zeros((n, 3), np.float32), np.ones(n, np.float32); turn, out, much = (np.zeros(n, np.float32) for _ in range(3)); g_ = np.random.default_rng(5)
    bands = np.convolve(g_.random(260), np.hanning(5) / np.hanning(5).sum(), "same") * .65 + np.convolve(g_.random(260), np.hanning(31) / np.hanning(31).sum(), "same") * .35; stops = np.array([lin(rgb(c)) for c in colors])
    for who, r, round_, g in hits:
        f = (r - INNER) / (OUTER - INNER); edge = ease(-.03, .07, f) * (1 - ease(.42, 1.0, f)); rings = .15 + 1.6 * np.interp(np.clip(f, 0, 1) * 200, np.arange(260), bands)
        # Hotter further in and on the side that comes towards us. In full, that side would drown the other one.
        heat = np.clip((INNER / r) ** 1.05 * g ** .8 * 1.28, 0, 1.2); shade = np.clip(1.12 - heat, 0, 1) * (len(stops) - 1); i = np.minimum(shade.astype(int), len(stops) - 2); t = (shade - i)[:, None]; c = stops[i] * (1 - t) + stops[i + 1] * t
        power = np.clip(edge * rings * (INNER / r) ** .7 * g ** 1.25 * 1.55, 0, 2); solid = np.clip(edge * rings * 1.25, 0, .96)
        first = much[who] < .04; use = who[first]; turn[use], out[use] = round_[first], np.clip(f[first], 0, 1); much[who] = np.maximum(much[who], through[who] * np.clip(edge * 1.5, 0, 1))
        light_[who] += (through[who] * solid * (power if dark else 1))[:, None] * c; through[who] *= 1 - solid
    full = np.zeros((h, w, 3), np.float32); full[near] = light_; left = np.ones((h, w), np.float32); left[near] = through; void = np.zeros((h, w), np.float32); void[near] = gone; void = blur(void, .7)
    back = lin(np.clip(a, 0, 1)) * (1 - void[..., None]) + lin(rgb(0 if dark else 0x1E1638)) * void[..., None]
    # Light that went round once or more before it got away: a hair-thin ring right at the edge of the shadow.
    thin = np.exp(-((away - 2.63) / .045) ** 2) * left; b = back * left[..., None] + full * k + lin(rgb(ring)) * thin[..., None] * (.9 if dark else .75)
    if dark:
        # Bright gas shines a little over everything around it.
        for r, m in ((5, .16), (18, .15), (56, .16)): b = b + gaussian_filter(full, (r * S / 2, r * S / 2, 0)) * m * (1 - .9 * void * left)[..., None]
        b = 1 - np.exp(-b * 1.2)
    maps = []
    for m in (turn, out, much): z = np.zeros((h, w), np.float32); z[near] = m; maps.append(z)
    return srgb(np.clip(b, 0, 1)), maps
traced = []

def bent(a):
    """What's behind the hole, as its pull shows it: pushed outwards, and drawn out into arcs close by."""
    x0, y0, k = HOLE; dx, dy = X - x0, Y - y0; d = np.hypot(dx, dy) + 1e-3; true = d - (3.4 * k) ** 2 / d; f = true / d; c = [map_coordinates(a[..., i], [row(y0 + dy * f), col(x0 + dx * f)], order=1, mode="reflect") for i in range(3)]
    spots[:] = map_coordinates(spots, [row(y0 + dy * f), col(x0 + dx * f)], order=1, mode="reflect"); return np.stack(c, -1)

# --- the scenes: each gives the picture and where things move

def mountains(dark):
    if dark:
        a = fade((0, 0x0B1626), (45, 0x16293F), (88, 0x2B4A66), (120, 0x46708C)); a = stars(a, 3, 150, 90, .8); a = glow(a, 0xBFD6F2, .5 * np.exp(-np.hypot(X - 168, Y - 36) / 17)); a = over(a, 0xF3EBD6, disc(168, 36, 8.6)); a = over(a, 0xD9CFB8, disc(168, 36, 8.6) * ease(.5, .62, noise(4, 9, 9, 3)) * .5)
        a, _ = range_(a, 11, 108, 34, 62, 0x5F88A6, 0x3E6483, (0xC9DEEE, 0x7FA3BF), 12, rgb(0x4A7391), .35); a, _ = range_(a, 24, 126, 52, 84, 0x40657F, 0x213C54, (0xE6F1FA, 0x6F93B2), 22, rgb(0x34566F), .08); a, _ = range_(a, 37, 150, 40, 70, 0x24425A, 0x12263A, None, 0, rgb(0x1C3448), 0)
        a = firs(a, 5, 160, 17, 4.6, 0x0B1826, rgb(0x142637), 0)
    else:
        a = fade((0, 0xA9CBEA), (45, 0xCFE3F4), (90, 0xF3EEE6), (120, 0xFBEFE0)); a = over(a, 0xFFF9EA, .85 * np.exp(-np.hypot(X - 176, Y - 44) / 20)); a = over(a, 0xFFFDF5, disc(176, 44, 8, .6)); a = clouds(a, 8, 28, 15, 0xFFFFFF, 0xDCE9F5, (-1, 1), .56, 60, .8)
        a, _ = range_(a, 11, 108, 34, 62, 0xC4D8EA, 0xA8C3DC, (0xFFFFFF, 0xCFE0EF), 13, rgb(0xDDE8F2), .3); a, _ = range_(a, 24, 128, 54, 84, 0x9FBCD8, 0x7096BC, (0xFFFFFF, 0xA9C4DE), 24, rgb(0xC9DBEB), .04); a, _ = range_(a, 37, 152, 40, 70, 0x86A9C9, 0x5E87AF, None, 0, rgb(0xC3D7E9), 0)
        a = firs(a, 5, 164, 17, 4.6, 0x57809F, rgb(0xC6D9E9), 0)
    return a, dict(mist=(84, 112, 165, 215), much=.8, still=((168, 36, 9),) if dark else ((176, 44, 9),))

def sea(dark):
    y0 = 74
    if dark:
        a = fade((0, 0x0A1230), (40, 0x1A2A5C), (62, 0x3A4C8C), (74, 0x6A74B4)); a = stars(a, 12, 120, 60, .8); a = clouds(a, 15, 52, 15, 0x7C86C4, 0x34427E, (-1, 1), .5, 80, .75); a = glow(a, 0xCBD8FF, .55 * np.exp(-np.hypot(X - 150, Y - 40) / 16)); a = over(a, 0xF4F1E4, disc(150, 40, 8.2))
        sky = a.copy(); land = 74 - np.clip(line(31, 34, 5) * 5 + 8 - np.abs(X[0] - 268) * .13, 0, 40); a = over(a, 0x141F48, below(land)); return water(a, sky, y0, 0xA9B4E4, 0x0C1530, 21, (150, 0xE6ECFF), .8), dict(water=y0, glint=(.03, .16), still=((150, 40, 9),))
    a = fade((0, 0xAFB9EA), (30, 0xD9C9EA), (56, 0xF8D3CE), (74, 0xFFE3BE)); a = clouds(a, 15, 40, 17, 0xFFF1E4, 0xD9B9D8, (-1, -1), .5, 80, .8); a = over(a, 0xFFF3D2, .75 * np.exp(-np.hypot(X - 152, Y - 66) / 18)); a = over(a, 0xFFF8E2, disc(152, 65, 10, .6))
    sky = a.copy(); land = 74 - np.clip(line(31, 34, 5) * 5 + 8 - np.abs(X[0] - 268) * .13, 0, 40); a = over(a, 0xA79CCB, below(land)); return water(a, sky, y0, 0xF2EEFF, 0xE8E6F4, 21, (152, 0xFFF6DC), .7), dict(water=y0, glint=(.75, .97), still=((152, 65, 11),))

def forest(dark):
    if dark:
        a = fade((0, 0x0C1C1B), (40, 0x1B3A36), (80, 0x3B6A5E), (125, 0x5A8C7A)); a = stars(a, 41, 60, 50, .55); a = glow(a, 0xD8F2DA, .5 * np.exp(-np.hypot(X - 158, Y - 46) / 24)); a = over(a, 0xEAF3DC, disc(158, 46, 7.6, .5))
        for seed, base, tall, gap, c, hz, k in ((1, 92, 34, 6, 0x3E6E63, 0x4C7F70, .35), (2, 108, 48, 9, 0x27504A, 0x3F6F62, .12), (3, 128, 66, 15, 0x143230, 0x2A5049, 0), (4, 156, 84, 30, 0x081A19, 0x12302C, 0)): a = firs(a, seed, base, tall, gap, c, rgb(hz), k)
    else:
        a = fade((0, 0xBFDCD6), (45, 0xDDEDE2), (90, 0xF6F3DE), (125, 0xF3F6EC)); a = over(a, 0xFFFBE6, .8 * np.exp(-np.hypot(X - 158, Y - 48) / 26)); a = over(a, 0xFFFEF4, disc(158, 48, 8, .7))
        for seed, base, tall, gap, c, hz, k in ((1, 92, 34, 6, 0xB9D6CB, 0xDCEAE0, .3), (2, 108, 48, 9, 0x93BDAE, 0xD2E5DA, .08), (3, 128, 66, 15, 0x6BA08E, 0xC6DED2, 0), (4, 156, 84, 30, 0x44796A, 0xC2DACE, 0)): a = firs(a, seed, base, tall, gap, c, rgb(hz), k)
    return a, dict(mist=(46, 84, 170, 220), much=.8, still=((158, 46, 8),))

def northern(dark):
    y0 = 112
    if dark:
        a = fade((0, 0x07121F), (50, 0x0D2436), (112, 0x1A4250)); a = stars(a, 52, 170, 105, .8); a = lights(a, 61, 74, 15, 62, 0x3BF0A0, 0x3F6BD8, .75, -.05); a = lights(a, 71, 92, 11, 70, 0x57F5B4, 0x8A5BE0, .9, .07); a = lights(a, 83, 60, 9, 36, 0x7CE8D0, 0x6C62E0, .4)
        sky = a.copy(); a, _ = range_(a, 14, 122, 24, 84, 0x1F4654, 0x0D222D, (0x8FC4C4, 0x3B6B78), 9, rgb(0x16323E), .0); mirror = a.copy(); return water(a, mirror, y0, 0x9AC4CC, 0x0B1D28, 23, None, 0, .5), dict(sky=112)
    a = fade((0, 0xB4B8EA), (50, 0xD6D4F3), (112, 0xF7E9EC)); a = over(a, 0xFFFFFF, .0 * X)
    for seed, y, bend, tall, lo, hi, k, lean in ((61, 74, 15, 62, 0x7FE3C4, 0xA9B8F2, .8, -.05), (71, 92, 11, 70, 0x8CEBCB, 0xC9A9EE, .9, .07)):
        z = lights(np.zeros_like(a), seed, y, bend, tall, 0xFFFFFF, 0xFFFFFF, k, lean)[..., 0]; t = np.clip((y - Y) / tall, 0, 1); a = a + (rgb(lo) + (rgb(hi) - rgb(lo)) * t[..., None] - a) * np.clip(z * 1.25, 0, 1)[..., None]
    a, _ = range_(a, 14, 122, 24, 84, 0xB4BCE4, 0x8F99CE, (0xFFFFFF, 0xC3CAEA), 10, rgb(0xD9DBF0), .0); mirror = a.copy(); return water(a, mirror, y0, 0xF6F6FF, 0xEAE9F6, 23, None, 0, .5), dict(sky=112)

def dune(dark):
    if dark:
        a = fade((0, 0x15122A), (40, 0x35264A), (70, 0x6E4560), (92, 0xB4707A)); a = stars(a, 91, 120, 62, .75); a = glow(a, 0xFFC9A0, .32 * np.exp(-np.hypot((X - 170) / 1.8, Y - 84) / 20)); a = over(a, 0xF6E6D2, disc(160, 38, 6.6)); a = over(a, 0x2E2344, disc(163, 36.6, 5.9))
        L = ((3, 92, 15, 120, 0xA9696F, 0x6B4560, .4), (8, 112, 26, 170, 0xB87266, 0x4F3350, .1), (13, 146, 38, 210, 0x7E4E56, 0x33233C, 0)); hz = 0x3A2A44
    else:
        a = fade((0, 0xBBD3E6), (40, 0xE6E2DC), (72, 0xFFE3BE), (92, 0xFFD6A2)); a = over(a, 0xFFF6DD, .8 * np.exp(-np.hypot(X - 164, Y - 44) / 22)); a = over(a, 0xFFFCF0, disc(164, 44, 8.4, .6))
        L = ((3, 92, 15, 120, 0xFBD9AE, 0xE2B08A, .35), (8, 112, 26, 170, 0xFBD3A0, 0xD69A74, .05), (13, 146, 38, 210, 0xF9DBB4, 0xDDAA84, 0)); hz = 0xF5E3D0
    for i, (seed, base, tall, size, lit, shade, k) in enumerate(L): a = dunes(a, seed, base, tall, size, lit, shade, 1, rgb(hz), k, (0, .015, .03)[i])
    return a, dict(mist=(66, 84, 100, 150), much=.45)

def sky(dark):
    if dark:
        a = fade((0, 0x0C0A22), (60, 0x1D1845), (120, 0x352A68)); along = (Y - 66) + (X - 146) * .34; body = np.exp(-(along / 26) ** 2); n = noise(33, 60, 40, 6, .55); m = noise(34, 24, 18, 5)
        a = glow(a, 0x6E5FD0, body * ease(.3, .75, n) * .65); a = glow(a, 0xE08CC8, np.exp(-(along / 13) ** 2) * ease(.45, .75, m) * .5); a = glow(a, 0xBFD0FF, np.exp(-(along / 9) ** 2) * ease(.4, .8, n) * .5); a = over(a, 0x140F30, np.exp(-((along + 3) / 9) ** 2) * ease(.52, .68, noise(35, 38, 16, 5)) * .75)
        a = stars(a, 36, 330, 150, .9); a, _ = range_(a, 77, 140, 26, 70, 0x181238, 0x161034, None, 0, rgb(0x171334), 0); return a, dict()
    a = fade((0, 0x9FB4EC), (55, 0xC9CEF5), (100, 0xF8DDE6), (130, 0xFFF0E2)); a = over(a, 0xFFFBEF, .6 * np.exp(-np.hypot(X - 176, Y - 40) / 26))
    for seed, y, tall, lit, shade, thick, size in ((101, 34, 15, 0xFFFFFF, 0xC9CDF0, .55, 90), (102, 70, 22, 0xFFFDFB, 0xC3C2EA, .46, 74), (103, 112, 30, 0xFFFFFF, 0xDCD3EE, .36, 96)): a = clouds(a, seed, y, tall, lit, shade, (-1, 1), thick, size, .96)
    return a, dict(mist=(84, 116, 160, 215), much=.35)

def folded(seed, size, much=46):
    """Soft noise that has been stirred, as gas in a nebula is: long folds and wisps instead of round blots."""
    n = noise(seed, size, size * .8, 7, .56); u, v = noise(seed + 1, size * .9, size * .9, 4) - .5, noise(seed + 2, size * .9, size * .9, 4) - .5; at = [np.clip(row(Y + v * much * 2), 0, h - 1), np.clip(col(X + u * much * 2.4), 0, w - 1)]
    n = map_coordinates(n, at, order=1); known = n[UP * 2 * S:, mid]; return (n - known.mean()) / (known.std() + 1e-6)

def nebula(a, clouds_, strands, dust, k=1.0, shine=False):
    """Clouds of coloured gas in a band across the sky, with bright strands where it folds and lanes of dust in front."""
    along = (Y - 62) + (X - 146) * .30; body = np.exp(-(along / 58) ** 2) * .9 + .1; put = glow if shine else over
    for i, (seed, color, high, much) in enumerate(clouds_): a = put(a, color, ease(high, high + 1.7, folded(seed, 92 - i * 9)) * body * much * k)
    n = folded(311, 110, 60); a = put(a, strands, blur(np.exp(-(n / .42) ** 2), 7) * ease(-.6, 1.2, folded(317, 80)) * body * .62 * k)
    return over(a, dust, ease(.5, 1.7, folded(331, 66)) * np.exp(-((along - 6) / 34) ** 2) * .5 * k * (1 - ease(70, 105, Y)))

def black_hole(dark):
    if dark:
        a = fade((0, 0x05040C), (60, 0x0B0818), (130, 0x120E24)); a = nebula(a, ((301, 0x3A2C8C, -.5, .55), (303, 0x9A3474, .1, .42), (307, 0x1F5E8E, .5, .34)), 0x8C74D8, 0x06040E, .72, True); a = bent(stars(a, 203, 300, 190, .95))
        a, maps = hole(a, (0xFFFFFF, 0xFFEBC4, 0xFFBE6A, 0xF5803A, 0xC23E4E, 0x6A2468, 0x2A1450), 0xFFF3DC, True)
    else:
        a = fade((0, 0xC4C2F0), (60, 0xDDD8F6), (130, 0xEFE8F6)); a = nebula(a, ((301, 0x9DAAF2, -.4, .85), (303, 0xF5AECB, -.1, .9), (307, 0xFFD3B0, .35, .85), (309, 0xA9E3EA, .7, .7)), 0xFFFFFF, 0x9A86CC); a = bent(stars(a, 203, 190, 150, 1.0, (0xFFFFFF,)))
        a, maps = hole(a, (0xFFFFFF, 0xFFF0CF, 0xFFC983, 0xF79A62, 0xE4789A, 0xB684CC, 0xC9BBEA), 0xFFFFFF, False)
    return a, dict(disc=maps)

MOON = (146., 67., 47.)              # its middle and its radius; `moves` and `Air.Rain` in app/scenes.blood know it too

def printed(v, seed, rough=.34):
    """Turns a lightness into dots, as a coarse print does: one dot for every point, in a woven pattern with some grain."""
    m = np.array([[0]])
    for _ in range(3): m = np.block([[4 * m, 4 * m + 2], [4 * m + 3, 4 * m + 1]])
    g, more_ = np.random.default_rng(seed), sides(seed); at = np.tile((m + .5) / 64, (v.shape[0] // 8 + 1, v.shape[1] // 8 + 1))[:v.shape[0], :v.shape[1]]
    # The pattern repeats every 8 points, and so many fit in what was added on the left.
    grain = g.random((260, MID)); grain = np.concatenate([more_.random((260, SIDE)), grain, more_.random((260, SIDE))], 1); grain = np.concatenate([sky_of(seed).random((UP, grain.shape[1])), grain]); return v > at * (1 - rough) + grain * rough

def moon_light(fine=False):
    """How light every point of the moon is, from 0 to 1, and where it is; `fine` is four times as large. Craters are worn into a ball, and then one light shines on it."""
    x0, y0, r = MOON; k = 4; y, x = (np.mgrid[0:260 * k, 0:292 * k] + .5) / k; px, py = (x - x0) / r, (y - y0) / r; d2 = px * px + py * py; on = d2 < 1; pz = np.sqrt(np.clip(1 - d2, 0, 1)); g = np.random.default_rng(23); high = np.zeros(px.shape); pale = np.zeros(px.shape)
    large = [(-.36, -.22, .20), (.30, .26, .17), (-.10, .52, .15), (.44, -.34, .13), (.02, -.62, .13), (-.66, .24, .12), (.08, .02, .10), (-.62, -.50, .09)]
    for i in range(150):
        if i < len(large): cx, cy, size = large[i]
        else:
            q, f = np.sqrt(g.random()) * .97, g.random() * 6.2832; cx, cy, size = q * np.cos(f), q * np.sin(f), .018 + .075 * g.random() ** 3.2
        cz = np.sqrt(1 - cx * cx - cy * cy); d = np.sqrt((px - cx) ** 2 + (py - cy) ** 2 + (pz - cz) ** 2) / size; bowl = np.where(d < 1, (d * d - 1) * .55, 0); high += size * (np.maximum(bowl, -.36) + .26 * np.exp(-((d - 1.04) / .2) ** 2) + (.10 * np.exp(-(d / .22) ** 2) if size > .12 else 0))
        if i == 0: spread = np.arctan2(py - cy, px - cx); pale += np.exp(-np.maximum(d - 1, 0) / 1.1) * (d > .96) * (.45 + .4 * np.sin(spread * 9 + 2 * np.sin(spread * 4)))
    n = noise(61, 26, 22, 5)[UP * 2 * S:, mid]; n = np.asarray(Image.fromarray(n).resize((292 * k, 260 * k), Image.BICUBIC)); high = gaussian_filter(high + (n - .5) * .05, 1.2); gy, gx = np.gradient(high * k * r / k); nx, ny, nz = px - gx * 1.5, py - gy * 1.5, pz + .02; q = np.sqrt(nx * nx + ny * ny + nz * nz)
    lit = np.clip((nx * -.74 + ny * -.40 + nz * .54) / q, 0, 1) ** 1.15; seas = ease(.42, .62, n); v = lit * (.92 - .36 * seas) + pale * .4 * lit + .02
    small_ = lambda z: z if fine else z.reshape(260, k, 292, k).mean((1, 3)); wide = lambda z: z if fine else np.pad(z, ((UP, 0), (SIDE, SIDE))); return np.clip(wide(small_(np.where(on, v, 0))), 0, 1), wide(small_(on.astype(np.float32)))

def blood(dark):
    """A moon as Blood's own site prints them, in its red, over its black. In the light look it's the same ink on paper."""
    v, on = moon_light(); x0, y0, r = MOON; y, x = np.mgrid[0:H // 2, 0:W // 2] + .5; x -= SIDE; y -= UP; away = np.hypot(x - x0, y - y0) - r; g, more_ = np.random.default_rng(9), sides(9); out = np.zeros((H // 2, W // 2, 3), np.float32); solid = on > .5
    if dark:
        out[:] = rgb(0x0A0A0A); steps = ((.0, 1.15, 0x4A0713), (.16, .62, 0xA5142A), (.36, .95, 0xDC1F3A), (.74, 1.25, 0xFF6A72))
        # Its light hangs in the air around it, most on the side that's lit.
        side = np.clip(((x - x0) * -.74 + (y - y0) * -.45) / np.hypot(x - x0, y - y0) * .5 + .5, 0, 1); hang = np.exp(-np.maximum(away, 0) / 15) * (.05 + .22 * side); out[printed(hang, 3, .6) & ~solid] = rgb(0x5E0B1B)
    else:
        # Ink on paper: the paper shows between the dots everywhere, least where no light falls.
        out[:] = rgb(0xF4ECE8); steps = ()
        # A red sky in the same coarse print: long banks of cloud, thick at the top and thinner towards the words.
        n = noise(71, 96, 22, 5, .55)[row(0) - UP:row(0) + 260, col(0) - SIDE:col(0) + MID + SIDE]; known = n[UP:, SIDE:-SIDE]; n = np.clip((n - known.min()) / (known.max() - known.min()), 0, 1)
        low = 1 - ease(84, 128, y); bank = ease(.30, .80, n + .16 * np.exp(-((y - 20) / 26) ** 2) + .10 * np.exp(-((y - 88) / 16) ** 2)) * low * ease(0, 9, away)
        for much, c, seed in ((.78, 0xEFA9A8, 21), (.52, 0xDE6E78, 22), (.26, 0xB21B33, 23)): out[printed(ease(0, 1, bank) * much, seed, .3) & ~solid] = rgb(c)
        side = np.clip(((x - x0) * -.74 + (y - y0) * -.45) / np.hypot(x - x0, y - y0) * .5 + .5, 0, 1); hang = np.exp(-np.maximum(away, 0) / 22) * (.13 + .24 * side); out[printed(hang, 3, .6) & ~solid] = rgb(0xDE6E78)
        ink_ = 1 - ease(.0, 1.0, v); out[solid] = rgb(0xF7D6D1); out[solid & printed(.26 + .72 * ink_, 11, .22)] = rgb(0xDC1F3A); out[solid & printed(ease(.42, .98, ink_) * .80, 12, .22)] = rgb(0x8E0E24); out[solid & printed(ease(.80, 1.05, ink_) * .8, 13, .3)] = rgb(0x3E0611)
    if not dark:
        # Its ink runs: from the lower edge, thick where it leaves the moon, thin on its way, with a bead at the end.
        for i, (at, far) in enumerate(((-.78, 9), (-.60, 21), (-.42, 12), (-.27, 27), (-.10, 16), (.06, 22), (.22, 12), (.36, 25), (.52, 17), (.68, 26), (.84, 13))):
            cx = int(x0 + at * r) + SIDE; top = y0 + r * np.sqrt(1 - at * at) - 3; end = min(top + far, 127)
            for yy in range(int(top), int(end)):
                k = (yy - top) / (end - top); wide = 2 if k < .22 or (i % 2 and k < .5) else 1; c = rgb(0x5E0B1B) * (1 - k) + rgb(0xC41832) * k
                for dx in range(wide): out[yy + UP, cx + dx] = c
            for dy, dx in ((0, 0), (0, 1), (1, 0), (1, 1), (0, -1), (1, -1), (2, 0)): out[int(end) + UP + dy - 1, cx + dx] = rgb(0xC41832)
    for i, (low, high, c) in enumerate(steps): out[solid & printed(ease(low, high, v) if i else np.clip((v - low) / (high - low) * 2.4, 0, 1), 11 + i)] = rgb(c)
    # Specks all round, now and then a cross.
    twinkle = np.zeros((H // 2, W // 2), np.float32); first, up_ = g, sky_of(9); there = 150 + 150 * 2 * SIDE // MID
    for i in range(there + there * UP // 130):
        g = first if i < 150 else more_ if i < there else up_; sx = SIDE + int(g.random() * MID if i < 150 else beside(g.random())); sy = UP + int(g.random() ** 1.15 * 150) if i < there else int(g.random() * UP)
        if away[sy, sx] < 4: continue
        c = rgb(0xDC1F3A if g.random() < .35 else (0xBDB6B3 if dark else 0x8A7672)); k = .25 + .75 * g.random() ** 2; b = rgb(0x0A0A0A if dark else 0xF4ECE8); out[sy, sx] = b + (c - b) * k; twinkle[sy, sx] = 1
        if i % 14 == 0 and 0 < sy < H // 2 - 1 and 0 < sx < W // 2 - 1:
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): out[sy + dy, sx + dx] = b + (c - b) * k * .4; twinkle[sy + dy, sx + dx] = 1
    big = lambda z: np.repeat(np.repeat(z, 2 * S, 0), 2 * S, 1); spots[:] = big(twinkle); return big(out), dict(moon=on)

SCENES = {"mountains": mountains, "sea": sea, "forest": forest, "northern-lights": northern, "dunes": dune, "sky": sky, "black-hole": black_hole, "blood": blood}

def inks():
    """The inks of every scenic look, read from the themes themselves so the two can't drift apart."""
    out, name = {}, None
    for m in re.finditer(r'name: "([^"]+)"|(dark|light): looks\((?:true|false), \[([^\]]+)\]', open(os.path.join(HERE, "app/themes.blood"), encoding="utf-8").read()):
        if m[1]: name = m[1].lower().replace(" ", "-")
        elif name in SCENES: out[name + "-" + m[2]] = [int(x, 16) for x in m[3].split(",")]
    return out

def small(a):
    """From the size it's painted at to the size it's kept at, in light and not in numbers, so fine points stay bright."""
    b = lin(np.clip(a, 0, 1)); return srgb(b.reshape(H, S, W, S, -1).mean((1, 3)))

fills = [0]
def words():
    """1 wherever words or buttons can be, easing to 0 around them. A picture that fills the whole space gets it up to the words."""
    z = np.zeros((H, W), np.float32)
    at = lambda x: int(x + SIDE) * 2
    up = 2 * UP; z[:up - 26] = 1; z[:up + 72, :at(100)] = 1; z[:up + 54, :at(110)] = 1; z[:up + 72, at(180):] = 1
    if fills[0] == 224: z[:up + 68, at(168):] = 1       # the tip of the disc is right behind a button
    if fills[0]: z[:up + 80, :at(62)] = 1; z[:up + 86, at(201):] = 1; z[up + fills[0]:] = 1; return soft(z, 6 if fills[0] == 246 else 11)
    z[:up + 92, :at(75)] = 1; z[:up + 100, at(196):] = 1; z[up + 164:] = 1; return soft(z, 13)

def readable(a, dark, colors):
    """Where words can be, it's held to a brightness that leaves AIM between it and the faintest ink there."""
    faint, quiet = light(rgb(colors[6])), light(rgb(colors[5])); lim = lambda ink: (ink + .05) / AIM - .05 if dark else 1 - ((ink + .05) * AIM - .05)
    v = light(a) if dark else 1 - light(a); near = soft(v, 1.5); need = np.zeros(H, np.float32)
    def ask(y0, y1, x0, x1, limit):
        top = np.percentile(near[y0:y1, x0:x1], 97, axis=1); need[y0:y1] = np.maximum(need[y0:y1], 1 - np.minimum(1, limit / np.maximum(top, 1e-4)))
    ask(2 * UP + max(200, fills[0] + 6), 2 * UP + 508, 2 * SIDE + 12, 2 * (SIDE + MID), lim(faint))
    reach, fall = (12, 10.) if fills[0] == 246 else (14, 22.) if fills[0] else (26, 24.); wide = np.array([need[max(0, i - reach):i + reach + 1].max() for i in range(H)]); k = np.exp(-(np.arange(-60, 61) / fall) ** 2); k /= k.sum(); g = 1 - np.convolve(np.pad(wide, 60, mode="edge"), k, "valid")[:, None]
    v2 = v * g; limit = np.where(Yp < 60, lim(quiet), lim(faint)); knee = np.where(v2 > limit * .8, limit * .8 + limit * .2 * (1 - np.exp(-(v2 - limit * .8) / (limit * .2))), v2); v3 = v2 + (knee - v2) * words()
    # Towards the sidebar's own colour, not just towards black or white, so it doesn't turn grey.
    own = lin(rgb(colors[0])); aim = own * .8 if dark else own + (1 - own) * .6; k = (np.minimum(v3, v) / np.maximum(v, 1e-5))[..., None]
    return np.clip(srgb(lin(a) * k + aim * (1 - k)), 0, 1)

def moves(a, r):
    """What moves where: red for mist, green for what bends, blue for what glints, and the fourth for clouds that drift by."""
    y, m = light(a), np.zeros((H, W, 4), np.float32); half = lambda z: z.reshape(H, S, W, S).mean((1, 3)); high = y - soft(y, 6)
    if "mist" in r: m[..., 0] = band(*r["mist"]) * r["much"]
    m[..., 1] = soft(half(trees), 5); m[..., 3] = half(cloudy) * ease(-SIDE, 12 - SIDE, Xp) * (1 - ease(MID + SIDE - 12, MID + SIDE, Xp)); dots_ = half(spots) * ease(.004, .03, high)
    # The sun and the moon stay where they are.
    for x, y0, size in r.get("still", ()): m[..., 3] *= ease(size + 1, size + 9, np.hypot(Xp - x, Yp - y0)); m[..., 1] *= ease(size, size + 5, np.hypot(Xp - x, Yp - y0)); dots_ *= ease(size, size + 4, np.hypot(Xp - x, Yp - y0))
    # Every star twinkles by itself. One that something was painted over isn't bright any more, so it's left out.
    m[..., 2] = dots_
    if "water" in r: wet = ease(r["water"], r["water"] + 6, Yp); m[..., 1] = ease(r["water"] + 1, r["water"] + 70, Yp) * (1 - ease(215, 250, Yp)); m[..., 2] = np.maximum(m[..., 2] * (1 - wet), ease(*r["glint"], y) * wet)
    if "sky" in r:
        glows = soft(ease(.04, .3, a.max(-1) - a.min(-1)), 6); m[..., 1] = glows * (1 - ease(r["sky"] - 18, r["sky"] - 4, Yp)); m[..., 2] = glows * (1 - .5 * ease(r["sky"] - 10, r["sky"], Yp)) * (1 - ease(r["sky"] + 20, r["sky"] + 50, Yp))
    if "disc" in r:
        # Round a black hole: how far out in green, how far round in red and, finer, in the fourth, and how solid the gas is in blue.
        # Where green is 0 there's no gas, and red is for how much the nebula billows.
        turn, out, much = (q[S // 2::S, S // 2::S] for q in r["disc"]); on = (much > .04) & (np.abs(np.hypot(Xp - HOLE[0], Yp - HOLE[1]) / HOLE[2] - 2.63) > .1); fine = np.minimum(turn * 65536, 65535).astype(int)
        m[..., 0] = np.where(on, fine // 256 / 255, (1 - ease(120, 190, Yp)) * ease(0, 6, np.hypot(Xp - HOLE[0], Yp - HOLE[1]) - 2.7 * HOLE[2])); m[..., 3] = np.where(on, fine % 256 / 255, 0); m[..., 1] = np.where(on, (1 + out * 254) / 255, 0); m[..., 2] = np.where(on, much * (1 - words() * (Yp < 40)), m[..., 2]); m[..., 0] *= np.where(on, 1, 1 - .85 * words()); m[..., 2] *= np.where(on, 1, 1 - .8 * words()); return m
    if "moon" in r:
        # Its dots flicker as old film does, and dark clouds pass in front of it.
        on = np.repeat(np.repeat(r["moon"], 2, 0), 2, 1); m[..., 2] = np.maximum(m[..., 2] * (1 - on), on * .55); m[..., 0] = soft(on, 3) * on
    # Glints brighten what they touch, so there are next to none behind words.
    m[..., 2] *= 1 - .9 * words(); return m

def one(name, dark, colors):
    """Paints one look of one scene and saves both of its files. Gives how it melts into the sidebar, for the overview."""
    both = name + ("-dark" if dark else "-light"); spots[:] = 0; cloudy[:] = 0; trees[:] = 0; fills[0] = {"black-hole": 224, "blood": 246}.get(name, 0); a, r = SCENES[name](dark); a = readable(small(a), dark, colors); m = moves(a, r)
    # A trace of grain keeps long, soft gradients from showing steps.
    out = os.path.join(HERE, "assets/scenes", both); p = Image.fromarray((np.clip(a + np.random.default_rng(7).normal(0, .5 / 255, a.shape), 0, 1) * 255 + .5).astype("uint8")); up = 2 * UP
    # The sky above is a picture of its own: only the narrow sidebar needs it, and nothing in it moves.
    p.crop((0, 0, W, up)).save(out + "-air.jpg", quality=93, subsampling=0, optimize=True); p.crop((0, up, W, H)).save(out + ".jpg", quality=93, subsampling=0, optimize=True)
    # Not a JPEG: what's next to each other in there can be very different on purpose.
    Image.fromarray((np.clip(m[up:], 0, 1) * 255 + .5).astype("uint8")).save(out + "-moves.png", optimize=True); print(both, os.path.getsize(out + ".jpg") // 1024, "KB +", os.path.getsize(out + "-moves.png") // 1024, "KB", flush=True)
    k = (1 - ease(120, 258, Yp))[..., None]; return Image.fromarray(((np.asarray(p) / 255 * k + rgb(colors[0]) * (1 - k)) * 255).astype("uint8"))

def main():
    args = sys.argv[1:]; sheet = args.pop(args.index("--sheet") + 1) if "--sheet" in args else None; only = [x for x in args if x != "--sheet"]; colors = inks()
    jobs = [(name, look == "dark", colors[name + "-" + look]) for name in SCENES for look in ("dark", "light") if not only or name in only or name + "-" + look in only]
    with cf.ProcessPoolExecutor(4) as pool: seen = list(pool.map(one, *zip(*jobs)))
    if sheet:
        across = 4; o = Image.new("RGB", (across * (W + 12), (len(seen) + across - 1) // across * (H + 12)), (128, 128, 128))
        for i, p in enumerate(seen): o.paste(p, (i % across * (W + 12), i // across * (H + 12)))
        o.save(sheet)
if __name__ == "__main__": main()
