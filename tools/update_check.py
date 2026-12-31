"""Updates a real Gush from a made-up release page on this computer, forwards and back, and tries what can go wrong.

    python tools/update_check.py out/gush.exe [NEWER NEWEST]

NEWER and NEWEST are the same program with a higher version each. Without them it builds them, in out/update-check.

Everything happens in a throwaway folder with its own engine. Nothing that's installed here is touched, and no window opens.
"""
import hashlib, http.server, json, os, platform, re, shutil, subprocess, sys, tarfile, tempfile, threading, time

start = time.time()
ROOT = os.path.realpath(tempfile.mkdtemp(prefix="gush-update-")); WIN = os.name == "nt"; MAC = sys.platform == "darwin"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); EXE = ".exe" if WIN else ""
SYSTEM = "windows" if WIN else "mac" if MAC else "linux"; CHIP = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
NAME = "gush-%s-%s" % (SYSTEM, CHIP); 
VERSION = re.search(r'VERSION: str = "([\d.]+)"', open(os.path.join(HERE, "core/version.blood"), encoding="utf-8").read())[1]
PARTS = lambda v: [int(n) for n in v.split(".")]
LATER = ["%d.%d.%d" % (*PARTS(VERSION)[:2], PARTS(VERSION)[2] + n) for n in (1, 2)]
fails, count, files = [], 0, {}


def build(version):
    """The same program with another number: a copy of the source, so nothing here changes."""
    at = os.path.join(HERE, "out", "update-check", version); shutil.rmtree(at, ignore_errors=True)
    for f in subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=HERE, capture_output=True, text=True, check=True).stdout.split("\n"):
        if f and not f.startswith(("docs/", "assets/")) and os.path.exists(os.path.join(HERE, f)): os.makedirs(os.path.dirname(os.path.join(at, f)), exist_ok=True); shutil.copy(os.path.join(HERE, f), os.path.join(at, f))
    v = os.path.join(at, "core/version.blood"); s = open(v, encoding="utf-8").read(); open(v, "w", encoding="utf-8", newline="\n").write(s.replace('"%s"' % VERSION, '"%s"' % version)); os.makedirs(os.path.join(at, "out"))
    line = "blood build gush.cli.main -o out/gush" + EXE
    subprocess.run(["powershell.exe", "-NoProfile", "-Command", ". .\\toolchain.ps1; Use-Toolchain; " + line] if WIN else ["sh", "-c", line], cwd=at, check=True, capture_output=True, env=os.environ if WIN else dict(os.environ, BLOOD_CPU="generic"))
    return os.path.join(at, "out", "gush" + EXE)


from concurrent.futures import ThreadPoolExecutor
programs = {VERSION: sys.argv[1], **dict(zip(LATER, sys.argv[2:4] if len(sys.argv) > 3 else ThreadPoolExecutor(2).map(build, LATER)))}


def ok(what, true, seen=""):
    global count
    count += 1; os.environ.get("SHOW") and print("%5.1f" % (time.time() - start), what, flush=True)
    if not true: fails.append(what); print("FAILED ", what, "\n    ", repr(seen)[:700])


def package(version, runs=True):
    """The whole download."""
    at = os.path.join(ROOT, "made", version, NAME); os.makedirs(os.path.join(at, "assets", "app"))
    put = lambda name, b: (os.makedirs(os.path.dirname(os.path.join(at, name)), exist_ok=True), open(os.path.join(at, name), "wb").write(b), os.chmod(os.path.join(at, name), 0o755))
    put("gush" + EXE, open(programs[version], "rb").read() if runs else b"not a program"); put("assets/app/blood.png", b"picture of " + version.encode())
    if MAC:
        subprocess.run(["codesign", "--force", "--sign", "-", os.path.join(at, "gush")], check=runs, capture_output=True)
        put("Gush.app/Contents/version", version.encode())
    else: put("gush-window" + EXE, b"window of " + version.encode())
    if SYSTEM == "linux": put("lib/x.so", b"x")
    script = "install.ps1" if WIN else "install.sh"; shutil.copy(os.path.join(HERE, "tools", script), at)
    sums = []
    for d, _, names in os.walk(at):
        for n in names:
            f = os.path.join(d, n); r = os.path.relpath(f, at); sums.append("%s  %s" % (hashlib.sha256(open(f, "rb").read()).hexdigest(), r if WIN else "./" + r))
    open(os.path.join(at, "SHA256SUMS"), "w", encoding="utf-8").write("\n".join(sums) + "\n")
    tar = os.path.join(ROOT, version + ".tar.gz")
    with tarfile.open(tar, "w:gz", compresslevel=1) as t: t.add(at, NAME)
    return at, open(tar, "rb").read()


def release(version, data, **odd):
    d = dict(system=SYSTEM, chip=CHIP, file=NAME + ".tar.gz", size=len(data), sum=hashlib.sha256(data).hexdigest()); d.update(odd)
    news = [dict(version=v, date="", lines=["News of " + v]) for v in reversed([VERSION] + LATER) if PARTS(v) <= PARTS(version)]
    text = json.dumps(dict(version=version, downloads=[d], news=news)).encode()
    files["/latest/download/latest.json"] = files["/download/v%s/latest.json" % version] = text; files["/download/v%s/%s.tar.gz" % (version, NAME)] = data


class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        b = files.get(self.path); asked.append(self.path)
        if b is None: self.send_error(404); return
        self.send_response(200); self.send_header("Content-Length", str(len(b) if not cut[0] or b[:1] == b"{" else len(b) + 5000)); self.end_headers()
        try: self.wfile.write(b)
        except OSError: pass
    def log_message(self, *_): pass


asked, cut = [], [False]
page = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page); threading.Thread(target=page.serve_forever, daemon=True).start()
home = os.path.join(ROOT, "home"); os.makedirs(home)
env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "GUSH_", "XDG_"))}
env.update(GUSH_DATA=os.path.join(ROOT, "data"), GUSH_UPDATES="http://127.0.0.1:%d" % page.server_port, HOME=home, USERPROFILE=home)


def run(at, *words, **more):
    p = subprocess.run([at, *words], env=dict(env, **more), cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    return p.returncode, p.stdout.decode("utf-8", "replace").replace("\r\n", "\n"), p.stderr.decode("utf-8", "replace").replace("\r\n", "\n")


def main():
    first, data0 = package(VERSION); later = {v: package(v)[1] for v in LATER}
    if WIN:
        to = os.path.join(ROOT, "Programs", "Gush"); gush = os.path.join(to, "gush.exe")
        put = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(first, "install.ps1"), "-To", to, "-NoPath"], env=env, capture_output=True)
        beside = lambda: open(os.path.join(to, "gush-window.exe"), "rb").read().decode()[10:] + open(os.path.join(to, "assets/app/blood.png"), "rb").read().decode()[11:]
    else:
        gush = os.path.join(home, ".local/bin/gush")
        # So a Mac's own Applications is never touched.
        if MAC: os.makedirs(os.path.join(home, "Applications/Gush.app"))
        put = subprocess.run(["sh", os.path.join(first, "install.sh")], env=env, capture_output=True)
        beside = (lambda: open(os.path.join(home, "Applications/Gush.app/Contents/version")).read() * 2) if MAC else (lambda: open(os.path.join(home, ".local/lib/gush/gush-window")).read()[10:] + open(os.path.join(home, ".local/lib/gush/assets/app/blood.png")).read()[11:])
    ok("installed", put.returncode == 0 and run(gush, "--version")[1] == "gush %s\n" % VERSION, (put.stdout, put.stderr))
    same = lambda: run(gush, "--version")[1] == "gush %s\n" % VERSION and beside() == VERSION * 2
    a, b = LATER

    r = run(gush, "update"); ok("no release yet", r[0] == 1 and "nothing to download yet" in r[2], r)
    release(VERSION, data0); r = run(gush, "update"); ok("already the newest", r[0] == 0 and "is the newest" in r[1], r)
    r = run(gush, "update", "now"); ok("nothing to do", r[0] == 0 and "is the newest" in r[1], r)
    r = run(gush, "update", "back"); ok("nothing to go back to", r[0] == 1 and "no Gush from before" in r[2], r)
    r = run(gush, "update", "soon"); ok("a word it doesn't know", r[0] == 1 and "gush update now" in r[2], r)

    # Everything that can be wrong leaves the old one as it was.
    good = later[a]
    release(a, good); r = run(gush, "update"); ok("says what's new", r[0] == 0 and "%s is out. You have %s" % (a, VERSION) in r[1] and "- News of " + a in r[1] and "News of " + VERSION not in r[1], r)
    r = json.loads(run(gush, "update", "--json")[1]); ok("as JSON", r["newer"] and r["newest"] == a and r["version"] == VERSION and len(r["news"]) == 1, r)
    ok("looking changes nothing", same())
    r = run(gush, "update", "now", GUSH_THREAD="t1.abc"); ok("not for agents", r[0] == 1 and "Only a person" in r[2] and same(), r)
    release(a, good, sum="ab" * 32); r = run(gush, "update", "now"); ok("a changed file", r[0] == 1 and "damaged" in r[2] and same(), r)
    release(a, good, size=1000); r = run(gush, "update", "now"); ok("larger than it says", r[0] == 1 and same(), r)
    release(a, good); cut[0] = True; r = run(gush, "update", "now"); ok("cut off halfway", r[0] == 1 and "halfway" in r[2] and same(), r); cut[0] = False
    release(a, good, system="amiga"); r = run(gush, "update", "now"); ok("not for this computer", r[0] == 1 and "for this computer" in r[2] and same(), r)
    release(a, good, file="../../x.tar.gz"); r = run(gush, "update", "now"); ok("a file somewhere else", r[0] == 1 and "can't be right" in r[2] and same(), r)
    release(a, later[b]); r = run(gush, "update", "now"); ok("another version than it says", r[0] == 1 and "nothing was changed" in r[2] and same(), r)
    release(a, b"no archive at all"); r = run(gush, "update", "now"); ok("not an archive", r[0] == 1 and "unpacked" in r[2] and same(), r)
    release(a, package("9.9.9", runs=False)[1]); r = run(gush, "update", "now"); ok("one that doesn't start", r[0] == 1 and "doesn't run" in r[2] and same(), r)
    files["/latest/download/latest.json"] = b"<html>sorry</html>"; r = run(gush, "update"); ok("a page that isn't a release", r[0] == 1 and "isn't a release" in r[2], r)
    r = run(gush, "update", GUSH_UPDATES="http://127.0.0.1:1"); ok("no network", r[0] == 1 and "Are you online" in r[2], r)
    left = [f for f in os.listdir(os.path.join(ROOT, "data", "updates")) if f.startswith(("open-", "latest-")) or re.search(r"gz\.\d+$", f)]; ok("nothing half left behind", not left, left)
    alone = os.path.join(ROOT, "carried"); os.makedirs(alone); own = shutil.copy(sys.argv[1], os.path.join(alone, "gush" + EXE))
    release(a, good); r = run(own, "update", "now"); ok("one that wasn't installed stays as it is", r[0] == 1 and "wasn't put here by its installer" in r[2] and run(own, "--version")[1] == "gush %s\n" % VERSION, r)

    # And now for real, with an engine running.
    run(gush, "engine", "start"); was = re.search(r"process (\d+)", run(gush, "engine", "status")[1])
    r = run(gush, "update", "now"); ok("the newer one is in place", r[0] == 0 and "Gush is now " + a in r[1] and run(gush, "--version")[1] == "gush %s\n" % a and beside() == a * 2, r)
    now = re.search(r"process (\d+)", run(gush, "engine", "status")[1]); ok("the engine is the new one", was and now and was[1] != now[1], (was, now))
    release(b, later[b]); r = run(gush, "update", "now"); ok("and the one after it", r[0] == 0 and run(gush, "--version")[1] == "gush %s\n" % b and beside() == b * 2, r)
    asked.clear(); r = run(gush, "update", "back"); ok("back, without the network", r[0] == 0 and not asked and run(gush, "--version")[1] == "gush %s\n" % a and beside() == a * 2, (r, asked))
    r = run(gush, "update", "back"); ok("only one step back", r[0] == 1 and run(gush, "--version")[1] == "gush %s\n" % a, r)
    asked.clear(); r = run(gush, "update", "now"); ok("forward again, from what was kept", r[0] == 0 and run(gush, "--version")[1] == "gush %s\n" % b and not [x for x in asked if x.endswith("gz")], (r, asked))
    for f in os.listdir(os.path.join(ROOT, "data", "updates")): f.endswith(".tar.gz") and os.remove(os.path.join(ROOT, "data", "updates", f))
    r = run(gush, "update", "back"); ok("back, from the page", r[0] == 0 and run(gush, "--version")[1] == "gush %s\n" % a and beside() == a * 2, r)
    kept = [f for f in os.listdir(os.path.join(ROOT, "data", "updates")) if f.endswith(".gz")]; ok("old downloads are thrown away", len(kept) <= 2, kept)
    if not WIN:
        # A server has the command and nothing else, and it stays that way.
        run(gush, "engine", "stop"); shutil.rmtree(os.path.join(home, ".local")); shutil.rmtree(os.path.join(home, "Applications"), ignore_errors=True); os.makedirs(os.path.dirname(gush)); shutil.copy(sys.argv[1], gush)
        if not (MAC and os.path.exists("/Applications/Gush.app")):
            r = run(gush, "update", "now"); ok("only the command", r[0] == 0 and run(gush, "--version")[1] == "gush %s\n" % b and not os.path.exists(os.path.join(home, ".local/lib")) and not os.path.exists(os.path.join(home, "Applications")), r)
    run(gush, "engine", "stop")



try: main()
except Exception as e: fails.append("broke off"); print("FAILED  broke off:", repr(e)[:600]); raise
finally:
    for _ in range(20):
        shutil.rmtree(ROOT, ignore_errors=True)
        if not os.path.exists(ROOT): break
        time.sleep(.2)
    print("%d tried in %d s: %s" % (count, time.time() - start, "all good" if not fails else "%d FAILED" % len(fails)))
sys.exit(1 if fails else 0)
