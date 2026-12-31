"""Tries what holds the passwords the way Gush and ssh use it, with made-up passwords in a folder of its own.

    python tools/keys_check.py out/gush.exe             on Windows and Linux
    python3 tools/keys_check.py mackeys/gush-keys       on a Mac, and not over ssh: macOS gives nothing there

It speaks the lines itself instead of using Gush, so it also shows that a gush-keys that's years old is still understood."""
import json, os, shutil, socket, subprocess, sys, tempfile, time

PROGRAM = os.path.abspath(sys.argv[1]); WIN = os.name == "nt"; MAC = sys.platform == "darwin"
WORD = "serve" if "gush-keys" in os.path.basename(PROGRAM) else "hold-keys"
root = tempfile.mkdtemp(prefix="gush-keys-"); private = os.path.join(root, "private"); os.mkdir(private, 0o700)
bad = 0; held = None


def ok(what, right, more=""):
    global bad
    print(("ok      " if right else "WRONG   ") + what + ("" if right else ": " + str(more))); bad += not right


def start():
    p = subprocess.Popen([PROGRAM, WORD, root], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=0x08000000 if WIN else 0)
    for _ in range(500):
        try: contact(); return p
        except (OSError, ValueError): time.sleep(0.02)
        if p.poll() is not None: break
    sys.exit("it didn't start: " + p.stdout.read().decode())


def contact():
    c = json.load(open(os.path.join(private, "keys.json"), encoding="utf-8")); dial(c).close(); return c


def dial(c):
    if c.get("socket"): s = socket.socket(socket.AF_UNIX); s.connect(c["socket"])
    else: s = socket.create_connection(("127.0.0.1", c["port"]), 5)
    s.settimeout(130); return s


def ask(what, key=None):
    c = json.load(open(os.path.join(private, "keys.json"), encoding="utf-8")); s = dial(c); f = s.makefile("rb")
    s.sendall(((key or c["key"]) + "\n").encode()); proof = f.readline().decode().strip()
    if proof != c["proof"]: return None
    s.sendall((json.dumps(what) + "\n").encode()); a = json.loads(f.readline()); s.close(); return a


def as_ssh(name, prompt, **more):
    env = dict(os.environ, GUSH_KEYS_DATA=root, GUSH_KEYS_NAME=name, **more)
    r = subprocess.run([PROGRAM, prompt], env=env, capture_output=True, timeout=130); return r.returncode, r.stdout.decode("utf-8").replace("\r\n", "\n")


def save(name, secret): return ask({"Save": {"name": name, "secret": secret}})
def give(name): return ask({"Give": {"name": name}})


try:
    held = start()
    ok("nothing in it at first", ask("List") == {"why": "", "secret": "", "names": []}, ask("List"))
    ok("a wrong key gets nothing", ask("List", "0" * 64) is None)
    a = save("one", 'made up "ä" 1'); ok("saves one", a and not a["why"], a)
    save("two", "made up 2"); save("one", "made up 3")
    ok("gives it back", give("one")["secret"] == "made up 3" and give("two")["secret"] == "made up 2")
    ok("says which there are", ask("List")["names"] == ["one", "two"])
    ok("says when there's none", give("three")["why"] and not give("three")["secret"])
    ok("ssh gets the password", as_ssh("two", "me@host's password: ") == (0, "made up 2\n"), as_ssh("two", "me@host's password: "))
    ok("ssh gets no yes", as_ssh("two", "Are you sure you want to continue connecting (yes/no)? ")[0] == 1)
    ok("ssh gets nothing for a key file", as_ssh("two", "Enter passphrase for key 'x': ") == (1, ""))
    ok("ssh gets nothing else either", as_ssh("two", "me@host's password: ", SSH_ASKPASS_PROMPT="confirm") == (1, ""))
    everything = b"".join(open(os.path.join(private, n), "rb").read() for n in os.listdir(private) if not n.endswith(".sock"))
    ok("no file has a password in it", b"made up" not in everything and b"two" not in everything)
    twice = subprocess.run([PROGRAM, WORD, root], capture_output=True, timeout=20); ok("only one at a time", twice.returncode == 1, twice)
    s = dial(contact()); began = time.time(); ok("someone who says nothing doesn't block it for long", give("one")["secret"] == "made up 3" and time.time() - began < 8); s.close()
    held.kill(); held.wait(); held = start()
    ok("everything is there after it was ended roughly", give("one")["secret"] == "made up 3")
    locked = os.path.join(private, "keys.locked"); whole = open(locked, "rb").read()
    open(locked, "wb").write(whole[:-9]); a = save("four", "made up 4")
    ok("a damaged file is left alone", a["why"] and open(locked, "rb").read() == whole[:-9], a); open(locked, "wb").write(whole)
    ok("and works again once it's whole", give("two")["secret"] == "made up 2")
    if not MAC:
        key = os.path.join(private, "keys.key"); had = open(key, "rb").read(); os.remove(key); a = save("four", "made up 4")
        ok("without its key nothing is written over", a["why"] and open(locked, "rb").read() == whole, a); open(key, "wb").write(had)
    ask({"Remove": {"name": "one"}}); ok("takes one out", ask("List")["names"] == ["two"])
    ask("Forget"); ok("forgets everything", ask("List")["names"] == [] and not os.path.exists(locked))
    a = ask("Leave"); ok("leaves when it's told to", held.wait(10) == 0 and not os.path.exists(os.path.join(private, "keys.json")), a)
finally:
    if held and held.poll() is None:
        try: ask("Forget")
        except Exception: pass
        held.kill(); held.wait()
    shutil.rmtree(root, ignore_errors=True)
print("all good" if not bad else "%d wrong" % bad); sys.exit(bad != 0)
