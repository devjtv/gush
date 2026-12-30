"""Checks that words can be read on every scene, from the pixels Gush really draws.

    python tools/scene_contrast.py out/gush-window.exe FOLDER

Draws each scenic theme with an empty sidebar, dark and light, at several moments of its movement. Then, for
every place words or buttons can be, it takes each point of the picture (2 by 2 pixels) and works out the
contrast with the faintest ink used there, by the web's accessibility rules. 4.5 is the least allowed.
"""
import concurrent.futures as cf, os, re, subprocess, sys
import numpy as np
from PIL import Image
exe, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True)
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rgb = lambda h: np.array([h >> 16 & 255, h >> 8 & 255, h & 255]) / 255
light = lambda c: (np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4) * [.2126, .7152, .0722]).sum(-1)
def contrast(a, b): return (np.maximum(a, b) + .05) / (np.minimum(a, b) + .05)
MOMENTS = [0, 3, 7.5, 16, 41]
# What's written where, in points: left, top, right, bottom, and which inks. Rows can be scrolled anywhere from
# 120 down, and are still fading in for the first few points, so every height counts from there. A picked or hovered row has its own solid colour: the tests check it.
# The first words under a scene begin 130 points down.
PLACES = [("name", 14, 10, 62, 36, ("ink",)), ("buttons", 220, 6, 284, 38, ("quiet",)),
          ("rows", 8, 129, 284, 260, ("quiet", "faint", "needs"))]
themes, name, scenic = [], None, False
for m in re.finditer(r'name: "([^"]+)"(, scene: \.Some)?|(dark|light): looks\((?:true|false), \[([^\]]+)\], \[([^\]]+)\]', open(os.path.join(here, "app/themes.blood"), encoding="utf-8").read()):
    if m[1]: name, scenic = m[1], bool(m[2])
    elif scenic:
        c = [int(x, 16) for x in (m[4] + "," + m[5]).split(",")]; themes.append((name, m[3], dict(ink=c[4], quiet=c[5], faint=c[6], needs=c[7])))
def draw(job):
    (name, look, _), t = job; path = os.path.join(out, f"{name.replace(' ', '-')}-{look}-{t}.png")
    subprocess.run([exe, "--shot", "bare", "--theme", name, "--" + look, "--small", "--at", str(t), "--to", path], check=True, cwd=here); return path
bad = 0
with cf.ThreadPoolExecutor(4) as pool: paths = dict(zip([(n, l, t) for n, l, _ in themes for t in MOMENTS], pool.map(draw, [(x, t) for x in themes for t in MOMENTS])))
for name, look, inks in themes:
    said = []
    for what, x0, y0, x1, y1, used in PLACES:
        worst = 99
        for t in MOMENTS:
            p = np.asarray(Image.open(paths[name, look, t]).convert("RGB"), np.float32)[y0 * 2:y1 * 2, x0 * 2:x1 * 2] / 255
            p = p.reshape(y1 - y0, 2, x1 - x0, 2, 3).mean((1, 3))
            worst = min(worst, min(float(contrast(light(p), light(rgb(inks[i]))).min()) for i in used))
        said.append(f"{what} {worst:.2f}"); bad += worst < 4.5
    print(f"{name:16}{look:6} " + "   ".join(said))
print(f"{bad} too faint" if bad else "all of it reads"); sys.exit(bool(bad))
