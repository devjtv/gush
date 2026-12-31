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
# The sidebar can be this wide, and 0 is the narrow strip it collapses to.
WIDTHS = [0, 232, 262, 292, 360, 440]
if "--widths" in sys.argv: WIDTHS = [int(x) for x in sys.argv[sys.argv.index("--widths") + 1].split(",")]
def places(wide):
    # What's drawn of a button is in the middle of its 28 points.
    tool = lambda name, x: (name, x + 6, 14, x + 22, 30, ("quiet",))
    if not wide: return [tool("open", 18), ("tools", 24, 118, 40, 166, ("quiet",)), ("rows", 8, 180, 56, 260, ("quiet", "faint", "needs"))]
    tight = wide < 284; low = round(8 * min(1, max(0, (292 - wide) / 60)))
    return [tool("collapse", 18), tool("filter", 50 if tight else wide - 102)] + ([] if tight else [("name", 50, 13, 88, 32, ("ink",))]) + [
        tool("search", wide - 70), tool("new", wide - 38), ("rows", 8, 129 + low, wide - 8, 260, ("quiet", "faint", "needs"))]
themes, name, scenic = [], None, False
for m in re.finditer(r'name: "([^"]+)"(, scene: \.Some)?|(dark|light): looks\((?:true|false), \[([^\]]+)\], \[([^\]]+)\]', open(os.path.join(here, "app/themes.blood"), encoding="utf-8").read()):
    if m[1]: name, scenic = m[1], bool(m[2])
    elif scenic:
        c = [int(x, 16) for x in (m[4] + "," + m[5]).split(",")]; themes.append((name, m[3], dict(ink=c[4], quiet=c[5], faint=c[6], needs=c[7])))
def draw(job):
    (name, look, _), t, wide = job; path = os.path.join(out, f"{name.replace(' ', '-')}-{look}-{t}-{wide}.png")
    subprocess.run([exe, "--shot", "bare", "--theme", name, "--" + look, *(["--small"] if wide <= 360 else []), "--at", str(t), "--side", str(wide), "--to", path], check=True, cwd=here); return path
bad = 0
with cf.ThreadPoolExecutor(5) as pool:
    jobs = [(x, t, w) for x in themes for t in MOMENTS for w in WIDTHS]; paths = dict(zip([(x[0], x[1], t, w) for x, t, w in jobs], pool.map(draw, jobs)))
for name, look, inks in themes:
    for wide in WIDTHS:
        said = []
        for what, x0, y0, x1, y1, used in places(wide):
            worst = 99
            for t in MOMENTS:
                p = np.asarray(Image.open(paths[name, look, t, wide]).convert("RGB"), np.float32)[y0 * 2:y1 * 2, x0 * 2:x1 * 2] / 255
                p = p.reshape(y1 - y0, 2, x1 - x0, 2, 3).mean((1, 3)); worst = min(worst, min(float(contrast(light(p), light(rgb(inks[i]))).min()) for i in used))
            said.append(f"{what} {worst:.2f}{'  <--' if worst < 4.5 else ''}"); bad += worst < 4.5
        print(f"{name:16}{look:6}{wide:4}  " + "   ".join(said))
print(f"{bad} too faint" if bad else "all of it reads"); sys.exit(bool(bad))
