"""Tries every command of `gush` against the real engine with pretend agents.

    python tools/cli_check.py out/gush-standin.exe          all of it, about a minute

Also runs every example in the guide and in the help pages, so none of them can be wrong.
Everything happens in a throwaway folder. No real agent is started.
"""
import json, os, re, shutil, subprocess, sys, tempfile, threading, time

ROOT = os.path.realpath(tempfile.mkdtemp(prefix="gush-cli-"))
# On its own: with the window's program beside it, `gush` alone would open that on someone's screen.
os.makedirs(os.path.join(ROOT, "bin")); EXE = shutil.copy(sys.argv[1], os.path.join(ROOT, "bin", "gush-standin" + os.path.splitext(sys.argv[1])[1]))
fails, count, stops = [], 0, []


def place(name):
    """A folder with its own engine, a project called ferry and nothing else."""
    at = os.path.join(ROOT, name); home = os.path.join(at, "ferry"); os.makedirs(os.path.join(home, "src", "deep"))
    subprocess.run(["git", "init", "-q", home], check=True)
    for f in ("notes.md", "shot.png"): open(os.path.join(home, f), "w").write("x")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "GUSH_"))}
    env.update(GUSH_DATA=os.path.join(at, "data"), HOME=at, USERPROFILE=at, PATH=os.path.dirname(EXE) + os.pathsep + os.environ["PATH"])
    def run(*words, put=None, cwd=home, seconds=60):
        p = subprocess.run([EXE, *words], cwd=cwd, env=env, input=(put or "").encode(), capture_output=True, timeout=seconds)
        return p.returncode, p.stdout.decode("utf-8").replace("\r\n", "\n"), p.stderr.decode("utf-8").replace("\r\n", "\n")
    stops.append(run)
    return run, home, env


def ok(what, true, seen=""):
    global count
    count += 1
    if not true: fails.append(what); len(fails) < 16 and print("FAILED ", what, "\n    ", repr(seen)[:700])


def threads():
    run, home, env = place("threads")
    r = run("ls"); ok("no threads yet", r[0] == 0 and "gush new" in r[1], r)
    r = run("new", "hello", "there"); ok("new waits and answers", r[0] == 0 and r[1].strip() == "you said: hello there" and r[2].startswith("t1  "), r)
    r = run("new", "--bg", "--title", "Counting", "count 40 50"); ok("new --bg names the thread", r[0] == 0 and r[1].startswith("t2  ") and "gush wait t2" in r[2], r)
    r = run("ls"); ok("ls shows both", r[0] == 0 and re.search(r"t2 +working +claude +ferry +now +Counting", r[1]) and re.search(r"t1 +done ", r[1]), r)
    r = run("send", "t2", "and then this"); ok("a busy one reads it later", r[0] == 0 and "busy" in r[1], r)
    r = run("wait", "t2", "--timeout", "1"); ok("wait gives up in time", r[0] == 3 and "gush wait t2" in r[2], r)
    r = run("wait", "t2"); ok("wait ends with the answer", r[0] == 0 and r[1].strip() == "you said: and then this", r)
    r = run("read", "t2", "--all"); ok("read --all has everything", r[0] == 0 and "> count 40 50" in r[1] and "w40" in r[1] and "> and then this" in r[1], r)
    r = run("ls"); ok("read counts as seen", re.search(r"t2 +idle ", r[1]), r)
    r = run("read", "counting", "--max", "5"); ok("by its title, and cut", r[0] == 0 and "Cut here" in r[1] and "--max 0" in r[1], r)
    # It asks.
    r = run("new", "ask"); ok("new ends when it asks", r[0] == 2 and 'make "all"' in r[1] and "gush answer t3 yes" in r[2], r)
    r = run("send", "t3", "hello"); ok("nothing is sent past a question", r[0] == 1 and "Nothing was sent" in r[2], r)
    r = run("wait", "t3", "--json"); j = json.loads(r[1]); ok("json says what it asks", r[0] == 2 and j["state"] == "needs you" and 'make "all"' in j["asks"], r)
    r = run("answer", "t3", "maybe"); ok("a wrong answer", r[0] == 1 and "yes, no or always" in r[2], r)
    r = run("answer", "t3", "yes"); ok("answer", r[0] == 0 and 'Allowed: make "all"' in r[1], r)
    r = run("wait", "t3"); ok("it goes on", r[0] == 0 and "got" in r[1], r)
    r = run("answer", "t3", "yes"); ok("nothing to answer", r[0] == 1 and "isn't asking" in r[2], r)
    # It goes wrong, it's stopped, and it's put away.
    r = run("new", "die"); ok("a failure says why", r[0] == 1 and "out of cheese" in r[1], r)
    run("new", "--bg", "count 400 50"); r = run("stop", "t5"); ok("stop", r[0] == 0 and "t5 stopped" in r[1], r)
    r = run("wait", "t5"); ok("a stopped one says so", r[0] == 0 and "stopped before it was done" in r[2], r)
    r = run("stop", "t5"); ok("stop twice", r[0] == 0 and "isn't doing anything" in r[1], r)
    r = run("close", "t5"); ok("close", r[0] == 0, r)
    r = run("ls"); ok("closed ones aren't listed", "t5" not in r[1], r)
    r = run("ls", "--all", "--json"); ok("but --all has them", [t["state"] for t in json.loads(r[1]) if t["thread"] == "t5"] == ["closed"], r)
    # Text that would do something to a terminal.
    r = run("new", "a\x1b]0;title\x07b\x1b[31mc"); ok("no control codes come out", r[0] == 0 and "\x1b" not in r[1] and "\x07" not in r[1], r)
    r = run("engine", "stop"); ok("the engine stops", r[0] == 0 and "stopped" in r[1], r)
    r = run("ls"); ok("and starts again by itself, with the same names", r[0] == 0 and re.search(r"t2 +idle .*Counting", r[1]), r)
    run("engine", "stop")


def choosing():
    run, home, env = place("choosing")
    r = run("agents"); ok("agents lists all six", r[0] == 0 and all(re.search(r"^%s +" % a, r[1], re.M) for a in ("claude", "codex", "opencode", "omp", "pi", "agy")), r)
    r = run("agents", "codex"); ok("models with their efforts", r[0] == 0 and re.search(r"pretend-one +low high max", r[1]) and "plan " in r[1], r)
    r = run("agents", "codex", "--json"); j = json.loads(r[1])[0]; ok("the same as JSON", j["models"][0]["efforts"] == ["low", "high", "max"] and j["default_permission"] == "full", r)
    r = run("agents"); ok("one isn't installed", re.search(r"^agy +Antigravity +not installed", r[1], re.M), r)
    r = run("install", "agy"); ok("install says what it would run", r[0] == 1 and "https://antigravity.google/" in r[2] and "--yes" in r[2], r)
    r = run("install", "codex", "--yes"); ok("already installed", r[0] == 0 and "already" in r[1], r)
    top = os.path.dirname(home); block = os.path.join(top, "no-install"); open(block, "w").close()
    r = run("install", "agy", "--yes", seconds=90); ok("why it didn't work", r[0] == 1 and r[2].strip() == "The download didn't work.", r); os.remove(block)
    r = run("install", "agy", "--yes", seconds=90); ok("installed and found by itself", r[0] == 0 and "is installed" in r[1], r)
    r = run("agents"); ok("then it's there", not re.search(r"^agy .*not installed", r[1], re.M), r)
    # Accounts. Signing in needs a person, so that's in open_check.
    r = run("account", "ls"); ok("accounts", r[0] == 0 and "claude" in r[1] and "in use" in r[1], r)
    at = os.path.join(env["GUSH_DATA"], "settings.json"); s = json.loads(open(at, encoding="utf-8").read()) if os.path.exists(at) else {}
    s["accounts"] = [{"agent": "Claude", "used": "", "kept": [{"id": "abc", "name": "Work"}]}]; open(at, "w", encoding="utf-8").write(json.dumps(s))
    folder = os.path.join(env["GUSH_DATA"], "private", "accounts", "claude-abc"); os.makedirs(folder); open(os.path.join(folder, "signed-in.txt"), "w").write("work@example.com,Max,12,34")
    r = run("account", "ls", "--json"); j = json.loads(r[1]); ok("an added one", any(x["name"] == "Work" and x["who"] == "work@example.com" and not x["in_use"] for x in j), r)
    r = run("account", "use", "claude", "WORK@example.com"); ok("used by its address", r[0] == 0 and "uses Work" in r[1], r)
    ok("both know it", json.loads(open(at, encoding="utf-8").read())["accounts"][0]["used"] == "abc" and "abc" in open(os.path.join(env["GUSH_DATA"], "accounts.json")).read())
    r = run("account", "use", "claude", "nobody"); ok("no such account", r[0] == 1 and "There are:" in r[2] and "Work" in r[2], r)
    r = run("account", "add", "claude"); ok("adding needs a person", r[0] == 1 and "person at a terminal" in r[2], r)
    r = run("account", "use", "pi", "first"); ok("only two have accounts", r[0] == 1 and "claude and codex" in r[2], r)
    r = run("account", "rm", "claude", "first", "--yes"); ok("the first one stays", r[0] == 1 and "stays" in r[2], r)
    r = run("account", "rm", "claude", "work"); ok("asks before it's gone", r[0] == 1 and "--yes" in r[2] and os.path.exists(folder), r)
    r = run("account", "rm", "claude", "work", "--yes"); ok("taken out", r[0] == 0 and not os.path.exists(folder) and json.loads(open(at, encoding="utf-8").read())["accounts"][0]["used"] == "", r)
    # The guide as a skill, the version, and starting with the computer. No real place for that is touched.
    r = run("--version"); ok("version", r[0] == 0 and re.match(r"gush \d", r[1]), r)
    r = run("guide", "--install", "claude"); ok("no agent, no skill", r[0] == 1 and "Start it once" in r[2], r)
    os.makedirs(os.path.join(env["HOME"], ".claude")); r = run("guide", "--install", "claude"); skill = os.path.join(env["HOME"], ".claude", "skills", "gush", "SKILL.md"); ok("the skill", r[0] == 0 and open(skill, encoding="utf-8").read().startswith("---\nname: gush"), r)
    ok("again", run("guide", "--install", "claude")[0] == 0); open(skill, "w").write("mine"); r = run("guide", "--install", "claude"); ok("someone's own skill stays", r[0] == 1 and open(skill).read() == "mine", r)
    if os.name == "nt": env["GUSH_RUN_KEY"] = "HKCU\\Software\\GushCheck%d" % os.getpid()
    else:
        fake = os.path.join(env["HOME"], "fake"); os.makedirs(fake); env["PATH"] = fake + os.pathsep + env["PATH"]
        for n in ("systemctl", "loginctl", "launchctl"): open(os.path.join(fake, n), "w").write('#!/bin/sh\necho "$0 $*" >> "%s/said"\n' % fake); os.chmod(os.path.join(fake, n), 0o755)
    r = run("service", "status"); ok("off at first", r[0] == 0 and r[1].startswith("off"), r)
    r = run("service", "on"); ok("turned on", r[0] == 0 and "on: the engine starts" in r[1], r)
    r = run("service", "status"); ok("it's on", r[1].startswith("on"), r)
    if os.name == "nt":
        line = subprocess.run(["reg", "query", env["GUSH_RUN_KEY"], "/v", "Gush"], capture_output=True, text=True).stdout.split("REG_SZ")[1].strip(); run("engine", "stop")
        subprocess.run(line, env={k: v for k, v in env.items() if k != "GUSH_DATA"}, timeout=30); time.sleep(3)
        r = run("engine", "status"); ok("what Windows would run starts it", "running" in r[1] and "not" not in r[1].split("\n")[0], (line, r))
    r = run("service", "off"); r2 = run("service", "status"); ok("turned off", r[0] == 0 and r2[1].startswith("off"), (r, r2))
    if os.name == "nt": subprocess.run(["reg", "delete", env["GUSH_RUN_KEY"], "/f"], capture_output=True)
    import struct, zlib
    def png(path, w, h):
        part = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
        open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + part(b"IDAT", zlib.compress(b"".join(b"\0" + b"\x30\x60\xf0\xff" * w for _ in range(h)))) + part(b"IEND", b""))
    run("project", "add"); png(os.path.join(home, "wide.png"), 900, 60); png(os.path.join(home, "square.png"), 300, 300); png(os.path.join(home, "screenshot.png"), 300, 300)
    r = run("project", "show"); ok("a screenshot isn't a logo", r[0] == 0 and "no logo" in r[1], r)
    r = run("project", "set", "--picture", "square.png"); ok("a picture is set", r[0] == 0 and "was chosen" in r[1] and r[2] == "", r)
    r = run("project", "set", "ferry", "--picture", "wide.png", "--name", "Ferry"); ok("a wide one works and says how it looks", r[0] == 0 and r[1].startswith("Ferry shows") and "900x60" in r[2], r)
    r = run("project", "show", "Ferry", "--json"); ok("shown as JSON", json.loads(r[1])["chosen"] and json.loads(r[1])["name"] == "Ferry", r)
    r = run("project", "set", "--picture", "notes.md"); ok("not a picture", r[0] == 1 and "PNG" in r[2], r)
    png(os.path.join(home, "logo.png"), 64, 64); r = run("project", "set", "--picture", "found", "--name", "ferry"); ok("back to the one in its folder", r[0] == 0 and "logo.png from its folder" in r[1], r)
    for f in ("wide", "square", "screenshot", "logo"): os.remove(os.path.join(home, f + ".png"))
    r = run("agents", "opencode", "--search", "free"); ok("search", r[0] == 0 and "(free)" not in r[1] and r[1].count("free") >= 40, r)
    r = run("agents", "opencode"); ok("a long list says how to narrow it", "--search" in r[1] and r[1].count("\n") < 60, r)
    r = run("agents", "cloud"); ok("no such agent", r[0] == 1 and "claude, codex" in r[2], r)
    r = run("new", "--agent", "codex", "--model", "pretend-one5", "--permission", "root", "x"); ok("everything wrong at once, and nothing starts", r[0] == 1 and "Closest: pretend-one" in r[2] and "full   never asks" in r[2] and "Nothing was started" in r[2], r)
    r = run("new", "--agent", "codex", "--model", "pretend-one", "--effort", "extreme", "x"); ok("a wrong effort lists the right ones", r[0] == 1 and "low, high, max" in r[2], r)
    r = run("new", "--agent", "opencode", "--model", "pretend/m0", "--effort", "high", "x"); ok("a model without levels", r[0] == 1 and "no effort levels" in r[2], r)
    r = run("ls"); ok("none of those made a thread", "No threads yet" in r[1], r)
    r = run("new", "--agent", "Codex", "--model", "Pretend One", "--effort", "HIGH", "--permission", "full", "--json", "hi"); j = json.loads(r[1]); ok("names are taken as people write them", (j["agent"], j["model"], j["effort"], j["permission"], j["answer"]) == ("codex", "pretend-one", "high", "full", "you said: hi"), r)
    r = run("new", "--agent", "codex", "--model", "two", "--json", "hi"); ok("a part of a name, when only one fits", json.loads(r[1])["model"] == "pretend-two", r)
    r = run("new"); ok("no task", r[0] == 1 and "gush new" in r[2], r)
    r = run("new", "-", put="from a pipe\nin two lines"); ok("from standard input", r[0] == 0 and "in two lines" in r[1], r)
    r = run("new", "--file", "nope.md", "x"); ok("a file that isn't there", r[0] == 1 and "nope.md" in r[2], r)
    r = run("new", "--json", "deep", cwd=os.path.join(home, "src", "deep")); ok("a folder inside a project is that project", os.path.realpath(json.loads(r[1])["folder"]) == os.path.realpath(home), r)
    r = run("nwe", "x"); ok("a typing mistake", r[0] == 1 and "new" in r[2], r)
    r = run("wait", "t99"); ok("no such thread", r[0] == 1 and "gush ls" in r[2], r)
    r = run("open", "t1"); ok("open never waits for a person who isn't there", r[0] == 1 and "gush read t1" in r[2], r)
    r = run(); ok("gush by itself explains itself", r[0] == 0 and "gush new" in r[1], r)
    r = run("project", "rm", "ferry"); ok("a project with threads is removed, and its chats are kept", r[0] == 0 and "chats are kept" in r[1] + r[2], r); r = run("project", "ls"); ok("it's not in the list", "ferry" not in r[1], r); r = run("project", "add", os.path.join(ROOT, "examples", "code", "ferry")); ok("and it's back when it's added", r[0] == 0 and "ferry" in run("project", "ls")[1], r)
    run("engine", "stop")


def hosts(at, env):
    """A pretend ssh, and a folder for each computer it can reach. The commands run in a real shell."""
    ext = os.path.splitext(EXE)[1]; ssh = os.path.join(at, "ssh"); os.makedirs(ssh)
    env.update(GUSH_SSH=shutil.copy(EXE, os.path.join(ssh, "pretend-ssh" + ext)), PRETEND_HOSTS=os.path.join(at, "hosts"))
    # The other computers aren't in this one's home folder, or their folders would be taken for ones in it.
    me = os.path.join(at, "me"); os.makedirs(me, exist_ok=True); env.update(HOME=me, USERPROFILE=me)
    shutil.copy(EXE, os.path.join(ssh, "gush-standin" + ext))
    if os.name == "nt": env["PRETEND_SH"] = next(p for up in (2, 3) for p in [os.path.join(*[os.path.abspath(shutil.which("git"))] + [".."] * up, "usr", "bin", "sh.exe")] if os.path.exists(p)); env["PRETEND_SH"] = os.path.abspath(env["PRETEND_SH"]); env["PATH"] = os.path.dirname(env["PRETEND_SH"]) + os.pathsep + env["PATH"]
    def host(name):
        home = os.path.join(at, "hosts", name); os.makedirs(os.path.join(home, "tools")); os.makedirs(os.path.join(home, "code", "ferry"))
        for tool, says in (("uname", "Darwin arm64" if sys.platform == "darwin" else "Linux x86_64"),):
            f = os.path.join(home, "tools", tool); open(f, "w", newline="\n").write("#!/bin/sh\necho %s\n" % says); os.chmod(f, 0o755)
        return home
    # What a real one finds beside it for another system.
    beside = os.path.join(os.path.dirname(EXE), "gush-linux-x64")
    if os.name == "nt" and not os.path.exists(beside): shutil.copy(EXE, beside)
    def end(*_):
        for name in os.listdir(os.path.join(at, "hosts")): subprocess.run([EXE, "engine", "stop"], env=dict(env, GUSH_DATA=os.path.join(at, "hosts", name, "data")), capture_output=True, timeout=60)
    stops.append(end)
    def started(name):
        # Windows only starts files called .exe, so there the engine of a pretend Linux computer has to run already.
        if os.name == "nt": subprocess.run([os.path.join(ssh, "gush-standin" + ext), "engine", "start"], env=dict(env, GUSH_DATA=os.path.join(at, "hosts", name, "data"), HOME=os.path.join(at, "hosts", name), PATH=ssh + os.pathsep + env["PATH"]), capture_output=True)
    host.started = started
    return host


def computers():
    run, home, env = place("computers"); at = os.path.dirname(home); host = hosts(at, env); far = host("hub")
    r = run("computer", "ls"); ok("no computers yet", r[0] == 0 and "gush computer add" in r[1], r)
    r = run("computer", "add", "nowhere"); ok("ssh's own reason", r[0] == 1 and "Could not resolve hostname nowhere" in r[2] and "ssh nowhere" in r[2], r)
    r = run("computer", "add", "-oProxyCommand=calc"); ok("never an option for ssh", r[0] == 1 and "resolve" not in r[2], r)
    r = run("computer", "add", "hub"); ok("without a person it doesn't install unasked", r[0] == 1 and "--install" in r[2] and not os.path.exists(os.path.join(far, ".local")), r)
    r = run("computer", "add", "hub", "--install"); ok("add", r[0] == 0 and "Added hub" in r[1] and os.path.exists(os.path.join(far, ".local", "bin", "gush")), r)
    host.started("hub")
    r = run("computer", "add", "hub"); ok("add again", r[0] == 0 and "Copying" not in r[2], r)
    r = run("computer", "update", "hub"); ok("nothing to update", r[0] == 0 and "already" in r[1], r)
    r = run("ls", "--on", "hub"); ok("ls there", r[0] == 0 and "No threads yet" in r[1], r)
    r = run("ls", "--on", "hbu"); ok("a wrong name lists the right ones", r[0] == 1 and "There are: hub" in r[2], r)
    r = run("new", "--on", "hub", "hi"); ok("no such project there", r[0] == 1 and '"ferry"' in r[2] and "--on hub" in r[2], r)
    r = run("project", "add", os.path.join(far, "code", "ferry"), "--on", "hub"); ok("a project there", r[0] == 0 and "Added ferry" in r[1], r)
    r = run("project", "add", os.path.join(at, "me", "code", "ferry"), "--on", "hub"); ok("a shell here filled in ~, and it still means the home folder there", r[0] == 0 and "ferry" in r[1], r)
    odd = "it's \"odd\" $HOME `date` \\ %PATH% & é ; (x) *"
    r = run("new", "--on", "hub", odd); ok("odd text arrives as it was, in the project of the same name", r[0] == 0 and r[1].strip() == "you said: " + odd and r[2].startswith("hub/t1  "), r)
    r = run("new", "--on=hub", "--bg", "count 40 50"); ok("its name says where it is", r[0] == 0 and r[1].startswith("hub/t2  ") and "gush wait hub/t2" in r[2], r)
    r = run("wait", "hub/t2", "--timeout", "1"); ok("codes come back", r[0] == 3 and "gush wait hub/t2" in r[2], r)
    r = run("wait", "HUB/t2"); ok("wait there", r[0] == 0 and "w40" in r[1], r)
    r = run("read", "hub/t2", "--json"); ok("JSON with the full name", json.loads(r[1])["thread"] == "hub/t2", r)
    r = run("new", "--on", "hub", "-", put="from a pipe\nin two lines"); ok("from a pipe", r[0] == 0 and "in two lines" in r[1], r)
    r = run("wait", "t1", "hub/t2"); ok("not two computers at once", r[0] == 1 and "each computer" in r[2], r)
    r = run("ls"); ok("nothing of it is in the list here", "No threads yet" in r[1], r)
    if os.name == "nt": run("engine", "stop", "--on", "hub"); return
    # A newer one goes there only whole, and doesn't cut off an agent.
    old = os.path.join(far, ".local", "bin", "gush"); new = open(old, "rb").read() + b"\0"; os.remove(old); open(old, "wb").write(new); os.chmod(old, 0o755)
    run("new", "--on", "hub", "--bg", "count 60 50"); r = run("computer", "update", "hub"); ok("update while an agent works", r[0] == 0 and "Updated hub" in r[1] and "still working" not in r[2], r)
    r = run("wait", "hub/t4"); ok("which goes on", r[0] == 0 and "w60" in r[1], r)
    r = run("computer", "rm", "hub"); ok("rm", r[0] == 0, r)
    r = run("read", "hub/t2"); ok("then it's unknown", r[0] == 1, r)
    run("computer", "add", "hub"); r = run("engine", "stop", "--on", "hub"); ok("stop the engine there", r[0] == 0 and "stopped" in r[1], r)


def examples():
    """Runs every line that starts with `gush` in the guide and the help pages."""
    run, home, env = place("examples"); host = hosts(os.path.dirname(home), env); far = host("hub")
    run("computer", "add", "hub", "--install"); host.started("hub"); run("project", "add", os.path.join(far, "code", "ferry"), "--on", "hub"); run("new", "--on", "hub", "hello")
    pages = {"guide " + t: run("guide", *t.split())[1] for t in ("", "handing-over", "choosing", "computers", "scripts")}
    for c in ("new", "ls", "open", "send", "wait", "read", "answer", "stop", "close", "agents", "install", "account", "project", "computer", "service", "guide", "terminal", "engine", "update"):
        r = run(c, "--help"); ok("help for " + c, r[0] == 0 and "Examples:" in r[1], r); pages[c + " --help"] = r[1].split("Examples:")[1]
    r = run("--help"); ok("help", r[0] == 0 and "gush guide" in r[1], r); pages["--help"] = r[1]
    ok("no page is too long for one look", all(p.count("\n") < 60 for p in pages.values()), {k: p.count("\n") for k, p in pages.items()})
    os.makedirs(os.path.join(ROOT, "examples", "code", "ferry"), exist_ok=True)
    for d in (home, os.path.join(ROOT, "examples", "code", "ferry")): open(os.path.join(d, "logo.png"), "w").write('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="64" height="64" fill="#36f"/></svg>')
    for i in range(6): run("new", "--bg", "ask" if i in (2, 3) else "hello")
    done = set()
    for page, text in pages.items():
        for line in text.split("\n"):
            # "gush x      what it does": the words end where two spaces are.
            m = re.match(r"\s*(?:echo (\".*?\") \| )?(gush .*?)(?:   *.*)?$", line)
            if not m or m.group(2) in done or line.strip().startswith("gush runs"): continue
            done.add(m.group(2))
            words = [a or b for a, b in re.findall(r'"([^"]*)"|(\S+)', m.group(2))][1:]
            if words[:1] in (["engine"], ["open"], ["install"], ["terminal"], ["service"], ["update"]) or (words[:1] == ["account"] and words[1] != "ls") or "--install" in words[:2]: continue
            words = [w.replace("MODEL", "pretend-one").replace("~", os.path.join(ROOT, "examples")) for w in words]
            if words[:2] == ["project", "rm"]: run("project", "add", "--name", "lone", os.path.join(ROOT, "examples", "code", "ferry")); words[2] = "lone"
            # Any thread can be in any state here. What counts is that the words are understood.
            code, out, err = run(*words, put=m.group(1))
            state = re.search(r"isn't asking|waits for an answer|isn't doing", err)
            why = [run("read", t) for t in re.findall(r"^(t\d+) +failed", out, re.M)] if code == 1 else ""
            ok("%s: %s" % (page, m.group(2)), code in (0, 2, 3) or state, (code, out, err, why))
            if words[:1] == ["close"] or "error:" in err: ok("understood", "error:" not in err, err)
    run("engine", "stop", "--on", "hub")
    ok("there are enough of them", len(done) > 25, sorted(done))
    run("engine", "stop")


def main():
    start = time.time()
    all = [threading.Thread(target=t) for t in (threads, choosing, computers, examples)]
    def safe(f):
        def g():
            try: f()
            except Exception as e: fails.append(f.__name__); print("FAILED ", f.__name__, "broke off:", repr(e)[:600])
        return g
    all = [threading.Thread(target=safe(t)) for t in (threads, choosing, computers, examples)]
    for t in all: t.start()
    for t in all: t.join()
    # Also after something broke off, no engine stays behind.
    for run in stops: run("engine", "stop")
    shutil.rmtree(ROOT, ignore_errors=True)
    print("%d tried in %d s: %s" % (count, time.time() - start, "all good" if not fails else "%d FAILED" % len(fails)))
    sys.exit(1 if fails else 0)


main()
