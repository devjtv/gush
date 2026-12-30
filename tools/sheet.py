"""Puts several pictures side by side in one:  python tools/sheet.py out.png WIDTH name name ..."""
import sys
from PIL import Image
out, w, names = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
ims = [Image.open(n).convert("RGB") for n in names]
ims = [i.resize((w, int(i.height * w / i.width)), Image.LANCZOS) for i in ims]
rows = (len(ims) + 1) // 2; h = max(i.height for i in ims)
s = Image.new("RGB", (w * 2 + 16, rows * h + (rows - 1) * 16), (255, 0, 160))
for k, i in enumerate(ims): s.paste(i, ((k % 2) * (w + 16), (k // 2) * (h + 16)))
s.save(out)
