"""Types in `gush open` and `gush new` the way a person does, in a real terminal. Mac and Linux only.

    python3 tools/open_check.py out/gush-standin
"""
import fcntl, os, pty, re, select, shutil, signal, struct, subprocess, sys, tempfile, termios, time

at = os.path.realpath(tempfile.mkdtemp(prefix="gush-open-")); os.makedirs(at + "/bin"); EXE = shutil.copy(sys.argv[1], at + "/bin/gush-standin"); home = os.path.join(at, "ferry"); os.makedirs(home)
env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "GUSH_", "DISPLAY", "WAYLAND"))}
env.update(GUSH_DATA=os.path.join(at, "data"), HOME=at, CLAUDE_CONFIG_DIR=at + "/first", PATH=os.path.dirname(EXE) + ":" + os.environ["PATH"], TERM="xterm-256color")
os.makedirs(at + "/first"); fails = []


class Typed:
    def __init__(self, *words):
        self.pid, self.fd = pty.fork()
        if self.pid == 0: os.chdir(home); os.execve(EXE, [EXE, *words], env)
        self.all = ""; self.seen = 0; self.size(24, 90)
    def size(self, rows, cols):
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0)); self.rows = rows
        try: os.kill(self.pid, signal.SIGWINCH)
        except ProcessLookupError: pass
    def until(self, what, seconds=15):
        end = time.time() + seconds; start = self.seen
        while time.time() < end:
            m = re.search(what, self.all[start:])
            if m: self.seen = start + m.end(); return self.all[start:]
            if select.select([self.fd], [], [], 0.1)[0]:
                try: got = os.read(self.fd, 65536)
                except OSError: got = b""
                if not got: break
                self.all += got.decode("utf-8", "replace").replace("\r\n", "\n")
        m = re.search(what, self.all[start:])
        if m: self.seen = start + m.end(); return self.all[start:]
        fails.append("%r never came; it had: %r" % (what, self.all[-500:])); return ""
    def type(self, text): os.write(self.fd, (text + "\n").encode())
    def code(self):
        end = time.time() + 10
        while time.time() < end:
            # On a Mac a program only ends once everything it wrote has been read.
            if select.select([self.fd], [], [], 0)[0]:
                try: self.all += os.read(self.fd, 65536).decode("utf-8", "replace").replace("\r\n", "\n")
                except OSError: pass
            p, s = os.waitpid(self.pid, os.WNOHANG)
            if p: return os.waitstatus_to_exitcode(s)
            time.sleep(0.05)
        fails.append("it never ended: %r" % self.all[-300:]); os.kill(self.pid, 9)


t = Typed("new", "count 5 100")
t.until(r"w5"); t.until(r"\n> $"); t.type("hello you"); t.until(r"you said: hello you"); t.until(r"\n> $")
t.type("ask"); t.until(r"yes, no or always\? $"); t.type("perhaps"); t.until(r"Please answer"); t.until(r"always\? $"); t.type("no"); t.until("got Reply.No"); t.until(r"\n> $")
t.type(""); t.code() == 0 or fails.append("leaving didn't end well")
t = Typed("open", "t1")
seen = t.until(r"\n> $"); ("> count 5 100" in seen and "you said: hello you" in seen) or fails.append("open didn't show what was said: %r" % seen)
t.type("and again"); t.until("you said: and again"); t.until(r"\n> $"); os.write(t.fd, b"\x04"); t.code() == 0 or fails.append("Ctrl+D didn't leave")
# Leaving in the middle of something: the agent goes on.
t = Typed("new", "count 30 100"); t.until("w3"); os.write(t.fd, b"\x03"); time.sleep(0.3); t.code()
r = subprocess.run([EXE, "wait", "t2"], cwd=home, env=env, capture_output=True, text=True); "w30" in r.stdout or fails.append("the agent didn't go on: %r" % (r,))
# The agent's own terminal: what it shows, keys, another size, and leaving. Then the conversation goes on in words.
t = Typed("terminal", "t1"); t.until("Pretend"); t.until(r"n[^é]{0,20}é[^漢]{0,20}漢字"); time.sleep(0.5)
os.write(t.fd, b"hello\r"); t.until("you said hello")
t.size(30, 100); t.until(r"\x1b\[30;1H.*Ctrl\+\] leaves"); os.write(t.fd, "né\r".encode()); t.until(r"you said n[^é]{0,20}é")
os.write(t.fd, b"\x1b[200~pasted words\x1b[201~\r"); t.until("you said .*pasted words")
time.sleep(1.8); os.write(t.fd, b"\x1d"); t.until(r"Carry on in words: gush open t1"); t.code() == 0 or fails.append("leaving its terminal didn't end well")
"\x1b[?1049l" in t.all or fails.append("the screen from before wasn't put back")
r = subprocess.run([EXE, "send", "t1", "--wait", "back in words"], cwd=home, env=env, capture_output=True, text=True); "you said: back in words" in r.stdout or fails.append("no words after its terminal: %r" % (r,))
# Signing in with the agent's own sign-in: first where nobody was yet, then to another account.
t = Typed("account", "add", "claude"); t.until(r"who\?"); t.type("first@example.com"); t.until("Signed in"); t.code() == 0 or fails.append("the first sign-in failed")
os.path.exists(at + "/first/signed-in.txt") or fails.append("nobody was signed in, and it made a second account")
t = Typed("account", "add", "claude", "--name", "Work"); t.until(r"sign-in-(far|here): who\?"); t.type("work@example.com"); t.until("Signed in"); t.code() == 0 or fails.append("signing in failed")
r = subprocess.run([EXE, "account", "ls"], cwd=home, env=env, capture_output=True, text=True); re.search(r"Work +in use", r.stdout) or fails.append("the new account isn't used: %r" % (r,))
t = Typed("account", "add", "claude"); t.until(r"who\?"); t.type(""); t.until("Nobody signed in"); t.code() == 1 or fails.append("no sign-in should fail")
t = Typed("account", "rm", "claude", "work"); t.until(r"\[y/N\]"); t.type("n"); t.until("Nothing was changed"); t.code()
t = Typed("account", "rm", "claude", "work"); t.until(r"\[y/N\]"); t.type("y"); t.until("Took out Work"); t.code() == 0 or fails.append("taking it out failed")
# One that ends by itself, and one that nobody can look at.
t = Typed("terminal", "t1"); t.until("Pretend"); time.sleep(0.5); os.write(t.fd, b"bye\r"); t.code()
r = subprocess.run([EXE, "terminal", "t1"], cwd=home, env=env, capture_output=True, text=True); (r.returncode == 1 and "gush read t1" in r.stderr) or fails.append("without a terminal: %r" % (r,))
t = Typed(); seen = t.until(r"gush --help"); "t2" in seen or fails.append("gush by itself: %r" % seen)
subprocess.run([EXE, "engine", "stop"], env=env, capture_output=True); shutil.rmtree(at, ignore_errors=True)
for f in fails: print("FAILED ", f)
print("all good" if not fails else "%d FAILED" % len(fails)); sys.exit(bool(fails))
