"""Makes a release: tests, builds for every system, looks through it, and puts it on the releases page.

    python tools/release.py "What's new, one line" "Another line"      or  .\\build.ps1 release "What's new"
    python tools/release.py --dry "..."                                everything except putting it anywhere

It stops at the first problem, and nothing has left this computer by then. `release.local.json` says how to reach the other computers
and which words may never be in a release. It stays out of the repo:

    {"private": ["my name"], "builders": {"gush-mac-arm64": {"build": ["ssh", "mac", "bash ~/pack.sh"], "take": ["ssh", "mac", "cat ~/x.tar.gz"]}}}

`build` gets the source as a tar on its standard input, tests and packs it. `take` writes the package to its standard output."""
import datetime, hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, threading, time

REPO = "devjtv/gush"; PAGE = "https://github.com/%s/releases" % REPO
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(HERE)
WINDOWS = "gush-windows-x64"; OUT = os.path.join("out", "release"); PLACES = ["core/version.blood", "app/package.blood", "cli/package.blood"]
quiet = dict(creationflags=0x08000000) if os.name == "nt" else {}


def stop(why): sys.exit("Stopped: " + why)


def run(words, what, data=None, show=False):
    r = subprocess.run(words, input=data, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **quiet)
    text = r.stdout.decode("utf-8", "replace")
    if r.returncode: stop("%s failed.\n%s" % (what, text[-3000:]))
    if show: print(text.strip()[-600:])
    return text


def get(words, what):
    r = subprocess.run(words, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **quiet)
    if r.returncode: stop("%s failed. %s" % (what, r.stderr.decode("utf-8", "replace")[-800:]))
    return r.stdout


def git(*words): return get(["git", *words], "git " + words[0]).decode("utf-8", "replace").strip()
def number(v): return tuple(int(x) for x in v.split("."))


def version_now(): return re.search(r'VERSION: str = "([\d.]+)"', open(PLACES[0], encoding="utf-8").read()).group(1)


def write_version(old, new):
    for p in PLACES:
        s = open(p, encoding="utf-8").read(); key = "VERSION: str = " if p.startswith("core") else "    version: "
        if s.count('%s"%s"' % (key, old)) != 1: stop("%s doesn't have version %s once." % (p, old))
        open(p, "w", encoding="utf-8", newline="\n").write(s.replace('%s"%s"' % (key, old), '%s"%s"' % (key, new)))


def look_through(name, data, words):
    """No file may have someone's name, folder or computer in it."""
    t = tarfile.open(fileobj=io.BytesIO(data)); files = {m.name: t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
    for path, b in files.items():
        for w in words:
            for form in (w.encode(), w.encode("utf-16-le")):
                at = b.lower().find(form.lower())
                if at >= 0: stop("%s in %s has private words in it, near byte %d." % (path, name, at))
    # Exactly the files its own list names, each whole.
    top = name + "/"; sums = dict(reversed(l.strip().split("  ", 1)) for l in files[top + "SHA256SUMS"].decode("utf-8-sig").splitlines() if l.strip())
    sums = {k.replace("\\", "/").removeprefix("./"): v.lower() for k, v in sums.items()}
    have = {p[len(top):]: hashlib.sha256(b).hexdigest() for p, b in files.items() if p != top + "SHA256SUMS"}
    if sums != have: stop("%s isn't complete: %s" % (name, sorted(set(sums.items()) ^ set(have.items()))[:3]))
    if "mac" in name:
        kept = open("mackeys/gush-keys.sha256").read().split()[0]
        if have.get("Gush.app/Contents/MacOS/gush-keys") != kept: stop("the gush-keys in %s isn't the one that never changes." % name)


def main():
    args = sys.argv[1:]; dry = "--dry" in args; news = [a.strip() for a in args if a != "--dry" and a.strip()]
    if not news: stop('say what\'s new: .\\build.ps1 release "One line" "Another"')
    if not os.path.exists("release.local.json"): stop("release.local.json is missing. tools/release.py says what's in it.")
    local = json.load(open("release.local.json", encoding="utf-8")); words = local["private"]
    if git("status", "--porcelain"): stop("there are changes that aren't committed.")
    git("fetch", "-q", "origin", "refs/heads/main", "--tags")
    if subprocess.run(["git", "merge-base", "--is-ancestor", "FETCH_HEAD", "HEAD"]).returncode: stop("GitHub has something this doesn't have.")
    for text, what in ((git("log", "-p", "--format=%an %ae %B", "FETCH_HEAD..HEAD"), "what would be pushed"), ("\n".join(news), "the news")):
        for w in words:
            if w.lower() in text.lower(): stop("%s has private words in it." % what)

    old = version_now(); before = json.loads(get(["gh", "release", "list", "-R", REPO, "--json", "tagName,isDraft"], "looking at the releases"))
    out_there = [r["tagName"][1:] for r in before if not r["isDraft"]]; new = old
    if old in out_there: a, b, c = number(old); new = "%d.%d.%d" % (a, b, c + 1)
    if out_there and number(new) <= max(map(number, out_there)): stop("%s isn't newer than what's out there." % new)
    earlier = []
    if out_there: earlier = json.loads(get(["gh", "release", "download", "-R", REPO, "-p", "latest.json", "-O", "-"], "reading the last release"))["news"]
    print("Gush %s" % new)
    done = False
    if new != old: write_version(old, new)
    try:
        # The same files for everyone, also where they aren't committed yet.
        source = get(["git", "archive", "--format=tar", git("stash", "create") or "HEAD"], "packing the source")
        shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT); made, wrong = {}, []

        def elsewhere(name, how):
            try:
                run(how["build"], "building " + name, source); made[name] = get(how["take"], "fetching " + name); print("built " + name, flush=True)
            except SystemExit as e: wrong.append(str(e))

        others = [threading.Thread(target=elsewhere, args=x) for x in local["builders"].items()]
        for t in others: t.start()
        try:
            ps = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "build.ps1"]
            for step in ("check", "lint", "test", "build", "pack"): run(ps + [step], step); print("done: " + step, flush=True)
            run([sys.executable, "tools/cli_check.py", "out/gush-standin.exe"], "the command line's checks"); run([sys.executable, "tools/update_check.py", "out/gush.exe"], "the updates' checks")
            run([sys.executable, "tools/keys_check.py", "out/gush.exe"], "the passwords' checks"); print("done: checks", flush=True)
        finally:
            for t in others: t.join()
            if wrong: print("\n".join(wrong))
        if wrong: stop("\n".join(wrong))
        made[WINDOWS] = open("out/pack/%s.tar.gz" % WINDOWS, "rb").read()
        downloads = []
        for name in sorted(made):
            look_through(name, made[name], words); _, system, chip = name.split("-"); file = name + ".tar.gz"
            open(os.path.join(OUT, file), "wb").write(made[name])
            downloads.append(dict(system=system, chip=chip, file=file, size=len(made[name]), sum=hashlib.sha256(made[name]).hexdigest()))
            print("%s, %.1f MB" % (file, len(made[name]) / 1e6))
        shutil.copy("out/pack/%s.zip" % WINDOWS, OUT)
        today = datetime.date.today().isoformat()
        latest = dict(version=new, downloads=downloads, news=[dict(version=new, date=today, lines=news)] + earlier[:49])
        json.dump(latest, open(os.path.join(OUT, "latest.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
        open(os.path.join(OUT, "notes.md"), "w", encoding="utf-8", newline="\n").write("\n".join("- " + n for n in news) + "\n")
        if dry: print("Everything is in %s. Nothing was put anywhere." % OUT); return
        if new != old: git("commit", "-q", "-m", "Gush %s\n\n%s\n\n%s" % (new, "\n".join(news), local.get("trailer", "")), *PLACES)
        done = True
    finally:
        if not done and new != old: write_version(new, old)
    commit = git("rev-parse", "HEAD"); git("push", "-q", "origin", "HEAD:refs/heads/main")
    # A draft is seen by nobody, so no Gush can find half a release.
    files = [os.path.join(OUT, f) for f in os.listdir(OUT) if f != "notes.md"]
    run(["gh", "release", "create", "v" + new, *files, "-R", REPO, "--draft", "--target", commit, "--title", "Gush " + new, "--notes-file", os.path.join(OUT, "notes.md")], "uploading")
    show = ["gh", "release", "edit", "v" + new, "-R", REPO, "--draft=false", "--latest"]
    # Everything is there by now, so it's worth more than one try.
    for wait in (5, 15, 30):
        if subprocess.run(show, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **quiet).returncode == 0: break
        time.sleep(wait)
    else: run(show, "showing it. The draft is complete, so this can be done again by hand: " + " ".join(show) + ". It")
    print("It's out: %s/tag/v%s" % (PAGE, new))


main()
