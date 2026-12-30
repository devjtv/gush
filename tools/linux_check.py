"""Uses the real window on Linux, on a screen nobody sees (Xvfb), with real keys and a real mouse.

    python3 tools/linux_check.py FOLDER_WITH_GUSH PICTURES      FOLDER has gush-window, gush-standin, lib and assets
"""
import ctypes as c, glob, json, os, shutil, struct, subprocess, sys, tempfile, time

src, pics = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); os.makedirs(pics, exist_ok=True)
at = tempfile.mkdtemp(prefix="gush-linux-"); data, place, fb, bin_ = (os.path.join(at, n) for n in ("data", "ferry", "fb", "bin"))
for d in (data, place, fb, bin_): os.makedirs(d)
shutil.copy(src + "/gush-window", bin_); shutil.copy(src + "/gush-standin", bin_ + "/gush"); shutil.copy(src + "/gush-standin", bin_); shutil.copytree(src + "/lib", bin_ + "/lib"); shutil.copytree(src + "/assets", bin_ + "/assets")
json.dump({"projects": [{"name": "ferry", "folder": place, "awake": False}]}, open(data + "/desk.json", "w"))
json.dump({"welcomed": True, "colours": "Dark", "agent": "Claude", "agents": [{"agent": "Claude", "model": "pretend"}]}, open(data + "/settings.json", "w"))
show = ":%d" % (70 + os.getpid() % 900); W, H = 1440, 900; fails = []
env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "GUSH_", "WAYLAND"))}
env.update(DISPLAY=show, GUSH_DATA=data, GUSH_COPY_TO=data + "/copied.txt", HOME=at, PATH=bin_ + ":" + env["PATH"])
x = subprocess.Popen(["Xvfb", show, "-screen", "0", "%dx%dx24" % (W, H), "-fbdir", fb, "-nolisten", "tcp"], stderr=subprocess.DEVNULL); win = None
try:
    X, T = c.CDLL("libX11.so.6"), c.CDLL("libXtst.so.6"); X.XOpenDisplay.restype = c.c_void_p
    for f in (X.XFlush, X.XKeysymToKeycode, X.XDefaultRootWindow, X.XSync): f.argtypes = [c.c_void_p] + [c.c_ulong] * (1 if f in (X.XKeysymToKeycode, X.XSync) else 0)
    X.XDefaultRootWindow.restype = c.c_ulong
    X.XQueryTree.argtypes = [c.c_void_p, c.c_ulong] + [c.c_void_p] * 4; X.XSetInputFocus.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_ulong]; X.XMoveResizeWindow.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_int, c.c_uint, c.c_uint]
    T.XTestFakeKeyEvent.argtypes = [c.c_void_p, c.c_uint, c.c_int, c.c_ulong]; T.XTestFakeMotionEvent.argtypes = [c.c_void_p, c.c_int, c.c_int, c.c_int, c.c_ulong]; T.XTestFakeButtonEvent.argtypes = [c.c_void_p, c.c_uint, c.c_int, c.c_ulong]
    d = None
    for _ in range(50):
        d = X.XOpenDisplay(show.encode())
        if d: break
        time.sleep(0.1)
    def children():
        r, p, k, n = c.c_ulong(), c.c_ulong(), c.POINTER(c.c_ulong)(), c.c_uint(); X.XQueryTree(d, X.XDefaultRootWindow(d), c.byref(r), c.byref(p), c.byref(k), c.byref(n)); return [k[i] for i in range(n.value)]
    def key(sym, *held):
        for s in held + (sym,): T.XTestFakeKeyEvent(d, X.XKeysymToKeycode(d, s), 1, 0)
        for s in (sym,) + held: T.XTestFakeKeyEvent(d, X.XKeysymToKeycode(d, s), 0, 0)
        X.XFlush(d); time.sleep(0.03)
    def text(t):
        for ch in t: key(ord(ch.lower()), *([0xFFE1] if ch.isupper() else []))
        time.sleep(0.3)
    def move(a, b): T.XTestFakeMotionEvent(d, -1, a, b, 0); X.XFlush(d); time.sleep(0.05)
    def press(down, button=1): T.XTestFakeButtonEvent(d, button, down, 0); X.XFlush(d); time.sleep(0.05)
    def click(a, b): move(a, b); press(1); press(0); time.sleep(0.5)
    def shot(name):
        from PIL import Image
        b = open(glob.glob(fb + "/*")[0], "rb").read(); h = struct.unpack(">25I", b[:100]); start = h[0] + h[19] * 12
        im = Image.frombuffer("RGB", (h[4], h[5]), b[start:start + h[12] * h[5]], "raw", "BGRX", h[12], 1); im.save(os.path.join(pics, name + ".png")); print(name, "drawn", flush=True); return im
    def copied():
        key(ord("c"), 0xFFE3); time.sleep(0.5); p = data + "/copied.txt"; out = open(p, encoding="utf-8").read() if os.path.exists(p) else ""; os.path.exists(p) and os.remove(p); return out
    def expects(what, got, good): good(got) or fails.append("%s: %r" % (what, got))
    def open_window():
        t = time.time(); p = subprocess.Popen([bin_ + "/gush-window"], env=env, cwd=at, stderr=open(data + "/err.txt", "a"))
        while time.time() - t < 15 and not children() and p.poll() is None: time.sleep(0.05)
        print("window after %.2f s" % (time.time() - t)); time.sleep(1.5); w = children()
        if w: X.XMoveResizeWindow(d, w[-1], 0, 0, W, H); X.XSetInputFocus(d, w[-1], 1, 0); X.XFlush(d); time.sleep(0.8)
        else: fails.append("no window: " + open(data + "/err.txt").read()[-400:])
        return p
    win = open_window(); a = shot("1-start"); len(a.getcolors(1 << 24)) > 300 or fails.append("the first picture is empty")
    text("The first ferry leaves at seven"); shot("2-typed"); key(0xFF0D); time.sleep(3); shot("3-said")
    move(495, 135); press(1); [move(495 + i * 40, 135) for i in range(1, 8)]; press(0); shot("4-selected"); expects("selected and copied", copied(), lambda t: t.startswith("you said") and len(t) > 20)
    text("typed"); time.sleep(0.8); expects("typing", json.load(open(data + "/desk.json"))["threads"][0]["draft"], lambda t: t == "typed")
    key(ord("k"), 0xFFE3); time.sleep(0.8); shot("5-search"); key(0xFF1B); time.sleep(0.4)
    move(860, 400); [(press(1, 5), press(0, 5)) for _ in range(3)]
    win.poll() is None or fails.append("the window stopped by itself: %s %s" % (win.returncode, open(data + "/err.txt").read()[-400:]))
    win.terminate(); win.wait(10); win = open_window(); shot("6-again"); expects("after opening it again", open(data + "/desk.json").read(), lambda t: "first ferry" in t)
finally:
    if win and win.poll() is None: win.terminate(); win.wait(10)
    subprocess.run([bin_ + "/gush", "engine", "stop"], env=env, capture_output=True, timeout=30); x.terminate(); x.wait(); shutil.rmtree(at, ignore_errors=True)
print("FAILED: " + "; ".join(fails) if fails else "all good"); sys.exit(bool(fails))
