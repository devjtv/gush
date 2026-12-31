"""A whole update with two real builds: the installed Gush is open, finds a newer one, fetches it, and changes over by itself.

    python tools/whole_update_check.py OLDER.tar.gz NEWER.tar.gz NEWER_VERSION

For Windows. Everything happens in a folder of its own, on a desktop nobody sees."""
import ctypes as c, ctypes.wintypes as w, hashlib, http.server, json, os, shutil, subprocess, sys, tarfile, tempfile, threading, time

older, newer, version = sys.argv[1:4]; ROOT = tempfile.mkdtemp(prefix="gush-whole-"); u, k = c.WinDLL("user32"), c.WinDLL("kernel32"); bad = []
def ok(what, right, more=""): print(("ok      " if right else "WRONG   ") + what + ("" if right else ": %s" % (more,)), flush=True); right or bad.append(what)
def unpack(path, name): at = os.path.join(ROOT, name); tarfile.open(path).extractall(at, filter="data"); return os.path.join(at, "gush-windows-x64")

data = open(newer, "rb").read(); name = "gush-windows-x64.tar.gz"
latest = json.dumps(dict(version=version, downloads=[dict(system="windows", chip="x64", file=name, size=len(data), sum=hashlib.sha256(data).hexdigest())], news=[dict(version=version, date="", lines=["A made-up update"])])).encode()
files = {"/latest/download/latest.json": latest, "/download/v%s/latest.json" % version: latest, "/download/v%s/%s" % (version, name): data}
class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        b = files.get(self.path)
        if b is None: self.send_error(404); return
        self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *_): pass
page = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page); threading.Thread(target=page.serve_forever, daemon=True).start()

to = os.path.join(ROOT, "Programs", "Gush"); gush = os.path.join(to, "gush.exe"); store = os.path.join(ROOT, "data"); os.makedirs(store); work = os.path.join(ROOT, "ferry"); os.makedirs(work)
open(os.path.join(store, "settings.json"), "w").write('{"welcomed":true,"colours":"Dark","agent":"Claude"}')
json.dump({"projects": [{"name": "ferry", "folder": work, "awake": True}]}, open(os.path.join(store, "desk.json"), "w"))
env = {n: v for n, v in os.environ.items() if not n.startswith(("CLAUDE", "GUSH_")) and "KEY" not in n and "TOKEN" not in n}
env.update(GUSH_DATA=store, GUSH_UPDATES="http://127.0.0.1:%d" % page.server_port)
def run(*a): return subprocess.run([gush, *a], env=env, capture_output=True, text=True, encoding="utf-8", timeout=90, creationflags=0x08000000).stdout.strip()
def engine(): return json.load(open(os.path.join(store, "private", "engine.json")))["process"]
class SI(c.Structure): _fields_ = [("cb", w.DWORD), ("r", w.LPWSTR), ("desktop", w.LPWSTR), ("title", w.LPWSTR)] + [(n, w.DWORD) for n in ("x", "y", "xs", "ys", "xc", "yc", "fill", "flags")] + [("show", w.WORD), ("n", w.WORD), ("p", c.c_void_p), ("i", w.HANDLE), ("o", w.HANDLE), ("e", w.HANDLE)]
class PI(c.Structure): _fields_ = [("process", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]
u.CreateDesktopW.restype = w.HANDLE
def windows(desk):
    found = []
    def one(h, _):
        t = c.create_unicode_buffer(200); u.GetWindowTextW(c.c_void_p(h), t, 200); p = w.DWORD(); u.GetWindowThreadProcessId(c.c_void_p(h), c.byref(p)); r = w.RECT(); u.GetWindowRect(c.c_void_p(h), c.byref(r))
        cloaked = c.c_int(0); c.WinDLL("dwmapi").DwmGetWindowAttribute(c.c_void_p(h), 14, c.byref(cloaked), 4)
        if t.value.startswith("Gush") and u.IsWindowVisible(c.c_void_p(h)) and not cloaked.value: found.append((h, p.value, (r.left, r.top, r.right, r.bottom)))
        return True
    u.EnumDesktopWindows(w.HANDLE(desk), c.WINFUNCTYPE(c.c_bool, c.c_void_p, c.c_void_p)(one), 0); return found

desk = 0
try:
    r = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(unpack(older, "old"), "install.ps1"), "-To", to, "-NoPath"], env=env, capture_output=True, text=True, creationflags=0x08000000)
    ok("the older one installs", os.path.exists(gush), r.stdout + r.stderr); was = run("--version"); run("engine", "start"); first = engine()
    desk = u.CreateDesktopW("gush-whole", None, None, 0, 0x10000000, None); si = SI(cb=c.sizeof(SI), desktop="gush-whole"); pi = PI()
    block = c.create_unicode_buffer("\0".join("%s=%s" % x for x in env.items()) + "\0\0")
    ok("its window starts", k.CreateProcessW(os.path.join(to, "gush-window.exe"), None, None, None, False, 0x400, block, ROOT, c.byref(si), c.byref(pi)))
    began = time.time(); start = None; none = 0.0; last = began; swapped = False
    while time.time() - began < 60:
        now = windows(desk); t = time.time()
        if start is None and now: start = now[0]; print("        window there after %.1f s" % (t - began))
        elif start and not now: none += t - last
        if start and len(now) == 1 and now[0][1] != start[1]: swapped = True; break
        last = t; time.sleep(0.01)
    ok("a new window took its place", swapped, windows(desk)); print("        after %.1f s, and %.0f ms without a window" % (time.time() - began, none * 1000))
    if swapped: ok("in exactly the same place", now[0][2] == start[2], (now[0][2], start[2])); ok("never without a window", none == 0, none)
    until = time.time() + 30
    while time.time() < until and engine() == first: time.sleep(0.1)
    ok("a new engine took over", engine() != first); time.sleep(3); status = run("engine", "status")
    ok("the new window talks to it", "1 window" in status, status); ok("gush is the new one", run("--version") == "gush " + version != was, run("--version"))
    ok("only one window is left", len(windows(desk)) == 1, windows(desk)); ok("nothing is left of the change", not os.path.exists(os.path.join(store, "takeover")) or not os.listdir(os.path.join(store, "takeover")))
    print("        " + run("update").replace("\n", "\n        "))
finally:
    if desk:
        for h, p, _ in windows(desk): u.PostMessageW(c.c_void_p(h), 0x10, 0, 0)
        time.sleep(1.5)
    if os.path.exists(gush): run("engine", "stop")
    time.sleep(1); shutil.rmtree(ROOT, ignore_errors=True)
print("all good" if not bad else "%d wrong" % len(bad)); sys.exit(bool(bad))
