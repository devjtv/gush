"""Opens the real window on a hidden desktop, clicks and types in it, and takes pictures.

    python tools/live_check.py out/gush-window.exe out/live
    python tools/live_check.py out/gush-window.exe out/live --cost "Grey" "Sea"    what each theme costs to run
        --chat                                                              real threads, with the pretend agent
        --chat --real Claude                                                the same with a real agent (uses a little of its plan)
        --chat --real Claude --screen                                       and then its own screen, in the same conversation
        --chat --empty                                                      just the window with no projects
        --chat --projects FOLDER...                                         real folders in the list, and what looking at them costs
        --chat --folders                                                    project folders, closing threads, and the system's folder window
        --chat --list                                                       dragging projects to another place, and sorting them
        --chat --tabs                                                       tabs: opening, going to, dragging, naming and closing them, and still there next time
        --chat --beside                                                     the terminal and the changes in a place of their own, and back
        --chat --files                                                      looking through a project's files, reading, selecting and copying, and as a part
        --chat --git                                                        the Git tab and the whole Git screen, on a made-up repository
        --chat --gitmore                                                    merging and putting it back, a new branch, deleting one, and a conflict
        --chat --splits                                                     chats beside and below each other: dragging them there, and the lines between them
        --chat --four                                                       what it costs when one chat writes, and when four beside each other do
        --chat --fields                                                     selecting, copying and replacing words in a small text box
        --chat --left                                                       the old window goes away in the middle of an update: nothing may stay behind
        --chat --menu                                                       a project's own menu: name, picture and letters
        --chat --models                                                     choosing from 450 models, by hand and by typing
        --chat --writing                                                    a message of many lines, and messages that wait
        --chat --past                                                       earlier chats: searching, opening one, and carrying on
        --chat --real Claude --past FOLDER                                  only looks at the real list for a folder
        --chat --accounts                                                   how full the plan is, changing the account, and a used up limit
        --chat --terminal                                                   the agent's own screen and a shell, typed in for real
        --chat --changes                                                    looking at changes, committing and pushing
        --chat --swap                                                       a new window takes the old one's place, as after an update
        --real NAME --on HOST --say TEXT                                    with --chat: a real agent on a real computer
        --old ENGINE                                                        with --changes: an older engine is running already
        --busy                                                              the same, with an agent working

Nothing appears on your screen, and your mouse and keyboard aren't touched: input is posted straight to
Gush's own window. Only the program this script started is stopped at the end.
"""
import math, hashlib, ctypes as c, ctypes.wintypes as w, json, os, re, shutil, struct, subprocess, sys, threading, time, zlib
u, k, g = c.WinDLL("user32", use_last_error=True), c.WinDLL("kernel32", use_last_error=True), c.WinDLL("gdi32")
u.CreateDesktopW.restype = w.HANDLE; u.CreateDesktopW.argtypes = [w.LPCWSTR, c.c_void_p, c.c_void_p, w.DWORD, w.DWORD, c.c_void_p]
u.SetThreadDesktop.argtypes = [w.HANDLE]; u.EnumDesktopWindows.argtypes = [w.HANDLE, c.c_void_p, w.LPARAM]
u.GetDC.restype = w.HDC; u.GetDC.argtypes = [w.HWND]; u.PrintWindow.argtypes = [w.HWND, w.HDC, w.UINT]
u.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]; u.GetClientRect.argtypes = [w.HWND, c.POINTER(w.RECT)]
u.SendMessageTimeoutW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM, w.UINT, w.UINT, c.c_void_p]
u.GetDpiForWindow.argtypes = [w.HWND]; u.ClientToScreen.argtypes = [w.HWND, c.POINTER(w.POINT)]
g.CreateCompatibleDC.restype = w.HDC; g.CreateCompatibleDC.argtypes = [w.HDC]
g.CreateDIBSection.restype = w.HBITMAP; g.CreateDIBSection.argtypes = [w.HDC, c.c_void_p, w.UINT, c.POINTER(c.c_void_p), w.HANDLE, w.DWORD]
g.SelectObject.argtypes = [w.HDC, w.HANDLE]; g.DeleteObject.argtypes = [w.HANDLE]; g.DeleteDC.argtypes = [w.HDC]
class SI(c.Structure): _fields_ = [("cb", w.DWORD), ("r", w.LPWSTR), ("desk", w.LPWSTR), ("title", w.LPWSTR)] + [(n, w.DWORD) for n in "x y xs ys xc yc fill flags".split()] + [("show", w.WORD), ("r2", w.WORD), ("r3", c.c_void_p), ("i", w.HANDLE), ("o", w.HANDLE), ("e", w.HANDLE)]
class PI(c.Structure): _fields_ = [("p", w.HANDLE), ("t", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]
k.CreateProcessW.argtypes = [w.LPCWSTR, w.LPWSTR, c.c_void_p, c.c_void_p, w.BOOL, w.DWORD, c.c_void_p, w.LPCWSTR, c.POINTER(SI), c.POINTER(PI)]
k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]; k.TerminateProcess.argtypes = [w.HANDLE, w.UINT]; k.GetExitCodeProcess.argtypes = [w.HANDLE, c.POINTER(w.DWORD)]
exe, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True)
fails = []; more = []; started = []
k.OpenProcess.restype = w.HANDLE; k.GetThreadTimes.argtypes = k.GetProcessTimes.argtypes = [w.HANDLE] + [c.POINTER(w.FILETIME)] * 4

SC = [1.0]; SAID = [321, 731]
def png(path, W, H, bgra):
    rows = bytearray()
    for y in range(H):
        r = bytearray(bgra[y * W * 4:(y + 1) * W * 4]); r[0::4], r[2::4] = r[2::4], r[0::4]; r[3::4] = b"\xff" * W
        rows += b"\0" + r
    part = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0)) + part(b"IDAT", zlib.compress(bytes(rows), 1)) + part(b"IEND", b""))

def work():
    data = os.path.join(out, "data-%d" % os.getpid()); os.makedirs(data, exist_ok=True); os.environ["GUSH_DATA"] = data
    os.environ["GUSH_OPEN_TO"] = os.path.join(os.environ["GUSH_DATA"], "opened.txt")
    os.environ["GUSH_PASTE_FROM"] = os.path.join(os.environ["GUSH_DATA"], "paste.txt")
    os.environ["GUSH_COPY_TO"] = os.path.join(os.environ["GUSH_DATA"], "copied.txt")
    os.environ["GUSH_TELL_TO"] = os.path.join(os.environ["GUSH_DATA"], "told.txt")
    c.cdll.msvcrt._wputenv("GUSH_DATA=" + data)
    # Nothing here asks the real page for updates.
    os.environ["GUSH_UPDATES"] = "off"; c.cdll.msvcrt._wputenv("GUSH_UPDATES=off")
    # The clicks through the first start are in `steps`. Everything else begins with it done, in dark colours.
    first = not more and "--motion" not in sys.argv and "--chat" not in sys.argv; saves = os.path.join(data, "settings.json")
    if first: os.path.exists(saves) and os.remove(saves)
    elif not (chats and ("--folders" in sys.argv or "--accounts" in sys.argv or "--side" in sys.argv)): open(saves, "w", encoding="utf-8").write('{"welcomed":true,"colours":"Dark","agent":"%s","agents":[{"agent":"Claude","model":"Haiku 5.5","effort":"Low"},{"agent":"Codex","effort":"Low"},{"agent":"OpenCode","model":"%s","effort":"Low"},{"agent":"OhMyPi","model":"%s","effort":"Low"},{"agent":"Pi","model":"%s","effort":"Low"},{"agent":"Antigravity","model":"gemini-helium","effort":"Low"}]}' % (real or ("OpenCode" if "--models" in sys.argv else "Codex"), *[sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else ""] * 3))
    if "--side" in sys.argv and not chats: kept = json.load(open(saves, encoding="utf-8")); kept["theme"] = "Blood"; json.dump(kept, open(saves, "w", encoding="utf-8"))
    if "--past" in sys.argv and not real and not chats: kept = open(saves, encoding="utf-8").read(); open(saves, "w", encoding="utf-8").write(kept.replace("Haiku 5.5", "pretend"))
    if "--folders" in sys.argv:
        # A made-up home, so nobody's real folders are looked through.
        home = os.path.join(data, "home"); made = os.path.join(home, "projects")
        for p in ("alpha/.git", "beta/.git", "papers", "alpha-copy"): os.makedirs(os.path.join(made, p), exist_ok=True)
        open(os.path.join(made, "alpha-copy", ".git"), "w").write("gitdir: ../alpha/.git"); os.makedirs(os.path.join(home, "elsewhere"), exist_ok=True)
        # What a project's row shows: its branch and its logo.
        os.makedirs(os.path.join(home, "elsewhere", ".git"), exist_ok=True)
        for p in ("alpha", "beta", "../elsewhere"):
            open(os.path.join(made, p, ".git", "HEAD"), "w").write("ref: refs/heads/night-boats\n"); open(os.path.join(made, p, "logo.svg"), "w").write("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 30 30'><rect width='30' height='30' fill='#1d5fd1'/><circle cx='15' cy='15' r='8' fill='#fff'/></svg>")
        os.environ["USERPROFILE"] = home; c.cdll.msvcrt._wputenv("USERPROFILE=" + home); c.cdll.msvcrt._wputenv("HOME=" + home)
    if "--accounts" in sys.argv:
        # Two made-up accounts of Claude Code, one as if it had signed in through Gush before.
        first = os.path.join(data, "first"); work = os.path.join(data, "private", "accounts", "claude-work")
        if not chats:
            for p, who in ((first, "sam@example.com,max,15,86"), (work, "work@example.com,team,2,40")):
                os.makedirs(p); open(os.path.join(p, "signed-in.txt"), "w").write(who)
            os.makedirs(os.path.join(first, "projects")); kept = json.load(open(saves, encoding="utf-8")); kept["accounts"] = [{"agent": "Claude", "used": "", "kept": [{"id": "work", "name": ""}]}]
            kept["agent"] = "Claude"; kept["agents"][0]["model"] = "pretend"; json.dump(kept, open(saves, "w", encoding="utf-8")); accounts_kept.append(saves)
        for n in ("CLAUDE_CONFIG_DIR", "CODEX_HOME"): c.cdll.msvcrt._wputenv(n + "=" + first)
    if "--chat" in sys.argv and not chats and "--empty" not in sys.argv and "--folders" not in sys.argv:
        place = os.path.join(data, "ferry"); os.makedirs(place, exist_ok=True)
        if "--far" in sys.argv: far_away(data)
        if "--on" in sys.argv: far_host = sys.argv[sys.argv.index("--on") + 1]; json.dump({"computers": [{"name": far_host, "host": far_host, "system": "linux"}]}, open(os.path.join(data, "computers.json"), "w"))
        if "--past" in sys.argv:
            if real: place = os.path.abspath(sys.argv[sys.argv.index("--past") + 1])
            else:
                # A made-up home with three chats of Claude Code in it.
                home = os.path.join(data, "home"); at = os.path.join(home, ".claude", "projects", "".join(ch if ch.isascii() and ch.isalnum() else "-" for ch in place)); os.makedirs(at)
                for i, t in enumerate(("Mend the ticket printer", "Paint the pier", "Count the seats")):
                    f = os.path.join(at, "claude-%d.jsonl" % i)
                    open(f, "w").write("".join(json.dumps(x, separators=(",", ":")) + "\n" for x in ({"type": "user", "timestamp": "2026-12-01T10:00:00Z", "message": {"role": "user", "content": t}}, {"type": "assistant", "timestamp": "2026-12-01T10:00:09Z", "message": {"role": "assistant", "model": "claude-opus-5-6", "content": [{"type": "text", "text": "That's done: " + t.lower() + "."}]}})))
                    os.utime(f, (time.time() - 3600 * (i + 1),) * 2)
                os.environ["USERPROFILE"] = home; c.cdll.msvcrt._wputenv("USERPROFILE=" + home); c.cdll.msvcrt._wputenv("HOME=" + home)
        json.dump({"projects": [{"name": os.path.basename(place), "folder": place, "awake": "--menu" in sys.argv}]}, open(os.path.join(data, "desk.json"), "w"))
    if "--projects" in sys.argv:
        # Real folders, awake and folded: only looked at, and only in this check's own list.
        them = [os.path.abspath(p) for p in sys.argv[sys.argv.index("--projects") + 1:]]
        json.dump({"projects": [{"name": os.path.basename(p), "folder": p, "awake": True, "folded": True} for p in them]}, open(os.path.join(data, "desk.json"), "w"))
    if "--list" in sys.argv:
        them = [os.path.join(data, "code", n) for n in ("ferry", "boat", "tide", "pier")]
        for p in them: os.makedirs(p)
        json.dump({"projects": [{"name": os.path.basename(p), "folder": p, "awake": True, "folded": True} for p in them]}, open(os.path.join(data, "desk.json"), "w"))
    if "--old" in sys.argv and not chats: print("the old engine:", subprocess.run([os.path.abspath(sys.argv[sys.argv.index("--old") + 1]), "start"], capture_output=True, text=True).stdout.strip())
    u.SetProcessDpiAwarenessContext(c.c_void_p(-4))
    name = "gush-check-%d" % os.getpid(); desk = u.CreateDesktopW(name, None, None, 0, 0x10000000, None)
    if not desk or not u.SetThreadDesktop(desk): fails.append("no hidden desktop"); return
    si, pi = SI(), PI(); si.cb = c.sizeof(SI); si.desk = "WinSta0\\" + name
    if not k.CreateProcessW(None, c.create_unicode_buffer(" ".join('"%s"' % a for a in [exe] + ([] if "--chat" in sys.argv else ["--sample"]) + more)), None, None, False, 0x08000000, None, os.getcwd(), c.byref(si), c.byref(pi)): fails.append("didn't start"); return
    started[:] = [pi.p, pi.pid, pi.t, pi.tid]
    try:
        hwnd = None; t0 = time.time(); found = []
        cb = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)(lambda h, _: (u.IsWindowVisible(h) and found.append(h), True)[1])
        while time.time() - t0 < 20 and not found: u.EnumDesktopWindows(desk, cb, 0); time.sleep(0.05)
        if not found: fails.append("no window after 20 s"); return
        hwnd = found[0]; print("window after %.2f s" % (time.time() - t0)); time.sleep(1.2)
        r = w.RECT(); u.GetClientRect(hwnd, c.byref(r)); W, H = r.right, r.bottom; sc = u.GetDpiForWindow(hwnd) / 96; SC[:] = [sc]
        print("size %dx%d at scale %.2f" % (W, H, sc))
        def shot(n):
            u.SendMessageTimeoutW(hwnd, 0, 0, 0, 2, 3000, None); time.sleep(0.35)
            dc = u.GetDC(None); mem = g.CreateCompatibleDC(dc); bits = c.c_void_p()
            head = struct.pack("<IiiHHIIiiII", 40, W, -H, 1, 32, 0, 0, 0, 0, 0, 0)
            bmp = g.CreateDIBSection(dc, head, 0, c.byref(bits), None, 0); g.SelectObject(mem, bmp)
            ok = u.PrintWindow(hwnd, mem, 3); data = c.string_at(bits, W * H * 4)
            g.DeleteDC(mem); g.DeleteObject(bmp); png(os.path.join(out, n + ".png"), W, H, data)
            flat = len(set(data[i:i + 3] for i in range(0, len(data), 4 * 997))) < 4
            print(n, "drawn" if ok and not flat else "BLANK"); (not ok or flat) and fails.append(n + " blank"); return data
        at = lambda x, y: (int(y * sc) << 16) | (int(x * sc) & 0xFFFF)
        def click(x, y, wait=0.45, right=False):
            if x < 0: x += W / sc
            if y < 0: y += H / sc
            # Posted clicks skip the question every real one begins with: is this a button, or a place to drag the window by?
            p = w.POINT(int(x * sc), int(y * sc)); u.ClientToScreen(hwnd, c.byref(p))
            u.SendMessageW(hwnd, 0x84, 0, (p.y & 0xFFFF) << 16 | (p.x & 0xFFFF)) == 2 and fails.append("a click at %d, %d would drag the window" % (x, y))
            u.PostMessageW(hwnd, 0x200, 0, at(x, y)); time.sleep(0.05); u.PostMessageW(hwnd, 0x204 if right else 0x201, 2 if right else 1, at(x, y)); time.sleep(0.04); u.PostMessageW(hwnd, 0x205 if right else 0x202, 0, at(x, y)); time.sleep(wait)
        def drag(x, y, x2, y2):
            if x < 0: x += W / sc; x2 += W / sc
            if y < 0: y += H / sc; y2 += H / sc
            u.PostMessageW(hwnd, 0x200, 0, at(x, y)); time.sleep(0.1); u.PostMessageW(hwnd, 0x201, 1, at(x, y)); time.sleep(0.05)
            for i in range(1, 9): u.PostMessageW(hwnd, 0x200, 1, at(x + (x2 - x) * i / 8, y + (y2 - y) * i / 8)); time.sleep(0.03)
            u.PostMessageW(hwnd, 0x202, 0, at(x2, y2)); time.sleep(0.5)
        def use(h):
            nonlocal hwnd
            hwnd = h; pid = w.DWORD(); u.GetWindowThreadProcessId(c.c_void_p(h), c.byref(pid)); pi.p = k.OpenProcess(0x101401, False, pid.value)
        def hover(x, y): u.PostMessageW(hwnd, 0x200, 0, at(x, y)); time.sleep(0.4)
        def text(s):
            for ch in s: u.PostMessageW(hwnd, 0x102, ord(ch), 1); time.sleep(0.012)
            time.sleep(0.3)
        def key(vk, wait=0.35): u.PostMessageW(hwnd, 0x100, vk, 1); time.sleep(0.03); u.PostMessageW(hwnd, 0x101, vk, 0xC0000001 - (1 << 32)); time.sleep(wait)
        def frames(act, box, secs=0.5):
            """What a part of the window looks like, as often as it can be read, from just before `act`."""
            dc = u.GetDC(None); mem = g.CreateCompatibleDC(dc); bits = c.c_void_p()
            head = struct.pack("<IiiHHIIiiII", 40, W, -H, 1, 32, 0, 0, 0, 0, 0, 0)
            bmp = g.CreateDIBSection(dc, head, 0, c.byref(bits), None, 0); g.SelectObject(mem, bmp)
            x0, y0, x1, y1 = [int(n * sc) for n in (box[0] if box[0] >= 0 else W / sc + box[0], box[1] if box[1] >= 0 else H / sc + box[1], box[2] if box[2] > 0 else W / sc + box[2], box[3] if box[3] > 0 else H / sc + box[3])]
            def grab():
                u.PrintWindow(hwnd, mem, 3)
                return b"".join(c.string_at(bits.value + (y * W + x0) * 4, (x1 - x0) * 4) for y in range(y0, y1))
            out = [grab()]; act(); t = time.time()
            while time.time() - t < secs: out.append(grab())
            g.DeleteDC(mem); g.DeleteObject(bmp); u.ReleaseDC(None, w.HDC(dc)); out.append((x1 - x0, y1 - y0)); return out
        try:
            DESK[:] = [name]
            if "--same" in sys.argv: same(hwnd, shot, click, drag, text, key)
            elif more: cost(shot)
            elif "--swap" in sys.argv: swapping(desk, hwnd, use, shot, click, text, key)
            elif "--drop" in sys.argv: dropping(hwnd, shot, click, text, key)
            elif "--paste" in sys.argv: pasting(hwnd, shot, click, text, key)
            elif "--small" in sys.argv: small_things(hwnd, shot, click, hover, text, key)
            elif "--looks" in sys.argv: looks(hwnd, shot, click, text, key)
            elif "--find" in sys.argv: finding(hwnd, shot, click, text, key)
            elif "--empty" in sys.argv: shot("e%d-no-projects" % len(chats)); chats.append(1)
            elif "--side" in sys.argv: the_side(hwnd, pi, shot, click, drag, hover, text, key)
            elif "--fields" in sys.argv: fields(hwnd, shot, click, drag, text, key)
            elif "--left" in sys.argv: left_over(hwnd, text)
            elif "--four" in sys.argv: four(hwnd, shot, click, text, key)
            elif "--splits" in sys.argv: splits(hwnd, shot, click, drag, text, key)
            elif "--beside" in sys.argv: beside_chat(hwnd, shot, click, drag, text, key)
            elif "--files" in sys.argv: the_files(hwnd, shot, click, drag, text, key)
            elif "--gitmore" in sys.argv: git_careful(hwnd, shot, click, text, key)
            elif "--git" in sys.argv: git_screen(hwnd, shot, click, hover, text, key)
            elif "--tabs" in sys.argv: tabs(hwnd, shot, click, drag, text, key)
            elif "--list" in sys.argv: the_list(hwnd, shot, click, drag, key)
            elif "--projects" in sys.argv:
                if not chats: chats.append(1); time.sleep(9); shot("j1-projects"); cost(shot)
            elif "--size" in sys.argv: sizes(hwnd, shot, click)
            elif "--menu" in sys.argv: project_menu(desk, hwnd, shot, click, text, key)
            elif "--folders" in sys.argv: folders(desk, hwnd, shot, click, hover, text, key)
            elif "--models" in sys.argv: models(hwnd, shot, click, text, key)
            elif "--accounts" in sys.argv: accounts(shot, click, text, key)
            elif "--on" in sys.argv: on_host(shot, click, text, key)
            elif "--far" in sys.argv: hub["window"] = hwnd; far(shot, click, hover, text, key)
            elif "--past" in sys.argv: past(shot, click, text, key)
            elif "--names" in sys.argv: names(shot, click, hover, text, key)
            elif "--tell" in sys.argv: telling(hwnd, shot, click, text, key)
            elif "--stream" in sys.argv: streaming(shot, text, key)
            elif "--fast" in sys.argv: fast(hwnd, shot, text, key)
            elif "--writing" in sys.argv: writing(hwnd, shot, click, drag, text, key)
            elif "--select" in sys.argv: selecting(hwnd, shot, click, drag, text, key)
            elif "--reading" in sys.argv: reading(hwnd, shot, click, drag, text, key)
            elif "--terminal" in sys.argv: terminals(hwnd, shot, click, drag, text, key)
            elif "--changes" in sys.argv: changes(shot, click, text, key)
            elif real: really(shot, click, text, key)
            elif "--helpers" in sys.argv: helpers(shot, click, text, key)
            elif "--chat" in sys.argv: chat(shot, click, text, key)
            elif "--themes" in sys.argv: all_themes(shot, click, key, W)
            elif "--motion" in sys.argv: motion(frames, click, text, key)
            else: steps(shot, click, hover, text, key, drag)
        except Exception as e: fails.append("the check itself broke: %r" % e)
        code = w.DWORD(); k.GetExitCodeProcess(pi.p, c.byref(code)); code.value != 259 and "--left" not in sys.argv and fails.append("the program stopped by itself: %d" % code.value)
        u.PostMessageW(hwnd, 0x10, 0, 0)
        if k.WaitForSingleObject(pi.p, 5000) != 0: fails.append("didn't close when asked")
    finally:
        k.TerminateProcess(pi.p, 1)

def steps(shot, click, hover, text, key, drag):
    def differs(a, b, what): a == b and fails.append(what)
    a = shot("00-welcome"); click(720, 239, 0.7); b = shot("00b-light"); light(b) > 180 or fails.append("picking light changed nothing")
    click(776, 239, 0.7); c2 = shot("00c-dark"); light(c2) < 90 or fails.append("picking dark changed nothing"); key(0x0D, 0.6); shot("00d-agent"); key(0x0D, 0.6); shot("00e-new-thread"); '"welcomed":true' in saved() or fails.append("the first start isn't remembered")
    click(100, 204, 0.6)
    a = shot("01-start"); time.sleep(0.4); b = shot("02-moments-later"); differs(a, b, "nothing moves while an agent works")
    text("Also check the 21:15 ferry"); shot("03-typed"); key(0x0D); shot("04-sent")
    click(238, 22); text("photo"); shot("05-search"); key(0x28); key(0x0D); shot("06-opened-from-search")
    click(100, 100); shot("07-needs-you"); click(1199, -162, 0.7); shot("08-allowed")
    click(268, 22); text("Show tide times"); shot("09-new-thread")
    a = light(shot("10a-before")); click(1119, 329); m = shot("10b-menu"); key(0x1B); n = shot("10c-menu-closed")
    differs(m, n, "Escape didn't close the menu")
    dark = light(n); click(268, -26, 0.6); click(1063, 110, 0.6); a = shot("11-light"); lit = light(a)
    if lit < dark + 60: fails.append("the colours didn't switch")
    click(724, 446, 0.6); b = shot("11b-mountains"); differs(a, b, "picking a theme changed nothing"); click(854, 536, 0.6); a = shot("11c-sky"); differs(a, b, "picking another theme changed nothing")
    time.sleep(0.6); b = shot("11d-sky-later"); differs(a, b, "the scene doesn't move"); click(600, 196, 0.6)
    click(100, 204); shot("12-other-thread"); text("still readable in light"); shot("13-typed-in-light")
    shut = shot("14-side-shut"); click(-162, 22, 0.9); side = shot("15-side-open"); differs(shut, side, "the right side didn't open")
    click(-340, 22, 0.8); shot("16-files"); click(-380, 116); click(-290, 22, 0.8); shot("17-site")
    drag(-460, 500, -620, 500); wide = shot("18-dragged-wider"); click(-162, 22, 0.9); again = shot("19-side-shut-again")
    click(268, -26, 0.6); shot("20-settings"); click(400, 159, 0.6); shot("21-subagents")
    before = saved(); click(1132, 175, 0.5); shot("22-one-more"); "\"at_once\":7" in saved() or fails.append("the new limit wasn't saved: %s" % saved()[:200])
    click(400, 291, 0.6); shot("23-shortcuts"); click(700, 339, 0.6); shot("24-press-keys"); key(0x75, 0.6); shot("25-after-f6"); "F6" in saved() or fails.append("the new shortcut wasn't saved")
    click(100, 359, 0.6); a = shot("26-before-f6"); key(0x75, 0.8); differs(a, shot("27-f6-opens-files"), "the new shortcut doesn't work")
    if light(again) != light(shut): print("note: shutting the right side doesn't give exactly the picture from before")

chats = []
DESK = []
data_folder = lambda: os.environ["GUSH_DATA"]
def tabs(hwnd, shot, click, drag, text, key):
    """Tabs of one project, with clicks and with keys. A second start has to show the same ones."""
    at = os.path.join(os.environ["GUSH_DATA"], "desk.json")
    def now():
        time.sleep(0.7); d = json.load(open(at, encoding="utf-8")); name = {t["id"]: t["title"] for t in d["threads"]}
        b = (d.get("boards") or [{"tabs": [], "at": 0}])[0]
        return [[name[p["thread"]] for col in t["columns"] for p in col["parts"]] for t in b["tabs"]], b["at"], [name[x] for x in d["shown"]]
    def expects(what, want): got = now(); got == want or fails.append("%s: %r, not %r" % (what, got, want))
    if chats: shot("t9-next-time"); expects("next time", ([["Low tide"], ["one"]], 0, ["Low tide"])); return
    chats.append(1); text("one"); key(0x0D, 1.6); a = shot("t0-one")
    held(hwnd, 0x54); time.sleep(0.5); b = shot("t1-new"); a == b and fails.append("Ctrl+T did nothing")
    text("two"); key(0x0D, 1.6); shot("t2-two"); expects("a second tab", ([["one"], ["two"]], 1, ["two"]))
    click(690, 22, 0.7); shot("t3-plus"); text("three"); key(0x0D, 1.6); expects("the plus", ([["one"], ["two"], ["three"]], 2, ["three"]))
    click(380, 22, 0.6); shot("t4-first"); expects("a click", ([["one"], ["two"], ["three"]], 0, ["one"]))
    held(hwnd, 0x09); expects("Ctrl+Tab", ([["one"], ["two"], ["three"]], 1, ["two"])); held(hwnd, 0x33); expects("Ctrl+3", ([["one"], ["two"], ["three"]], 2, ["three"]))
    drag(720, 22, 340, 24); shot("t5-dragged"); expects("dragged to the front", ([["three"], ["one"], ["two"]], 0, ["three"]))
    click(360, 22, 0.6); shot("t6-naming"); held(hwnd, 0x41); text("Low tide"); key(0x0D, 0.8); shot("t7-named"); expects("a new name", ([["Low tide"], ["one"], ["two"]], 0, ["Low tide"]))
    p = lambda x, y: (int(y * SC[0]) << 16) | int(x * SC[0])
    def middle(x, y): u.PostMessageW(hwnd, 0x200, 0, p(x, y)); time.sleep(0.1); u.PostMessageW(hwnd, 0x207, 0x10, p(x, y)); time.sleep(0.05); u.PostMessageW(hwnd, 0x208, 0, p(x, y)); time.sleep(0.5)
    middle(720, 22); expects("the middle button on a tab", ([["Low tide"], ["one"]], 0, ["Low tide"]))
    # The threads in the list: the newest is at the top.
    held(hwnd, 0x32); held(hwnd, 0x57); shot("t8-closed"); expects("Ctrl+W", ([["Low tide"]], 0, ["Low tide"]))
    for y in (113, 146, 179):
        middle(150, y)
        if len(now()[0]) == 2: break
    got = now()[0]; len(got) == 2 or fails.append("the middle button on a thread opened nothing: %r" % got)
    if got[-1] == ["two"]: held(hwnd, 0x57); middle(150, 146 if y != 146 else 179)
    got = now()[0]; got == [["Low tide"], ["one"]] or fails.append("then: %r" % got); click(380, 22, 0.6)

def splits(hwnd, shot, click, drag, text, key):
    """Chats beside and below each other. The list is 290 points wide, and the threads in it are 33 apart from 114."""
    at = os.path.join(os.environ["GUSH_DATA"], "desk.json")
    def now():
        time.sleep(0.8); d = json.load(open(at, encoding="utf-8")); name = {t["id"]: t["title"] for t in d["threads"]}
        b = (d.get("boards") or [{"tabs": [], "at": 0}])[0]
        return [[[name[p["thread"]] for p in col["parts"]] for col in t["columns"]] for t in b["tabs"]], b
    def expects(what, want): got = now()[0]; got == want or fails.append("%s: %r, not %r" % (what, got, want))
    def widths(): return [c["share"] for c in now()[1]["tabs"][0]["columns"]]
    p = lambda x, y: (int(y * SC[0]) << 16) | int(x * SC[0])
    def carry(x, y, x2, y2, name=None):
        u.PostMessageW(hwnd, 0x200, 0, p(x, y)); time.sleep(0.12); u.PostMessageW(hwnd, 0x201, 1, p(x, y)); time.sleep(0.08)
        for i in range(1, 13): u.PostMessageW(hwnd, 0x200, 1, p(x + (x2 - x) * i / 12, y + (y2 - y) * i / 12)); time.sleep(0.03)
        time.sleep(0.35); name and shot(name); u.PostMessageW(hwnd, 0x202, 0, p(x2, y2)); time.sleep(0.6)
    if chats: shot("p9-next-time"); expects("next time", [[["one", "four"], ["two"]]]); return
    chats.append(1)
    for i, t in enumerate(("one", "two", "three")): i and (held(hwnd, 0x4E), time.sleep(0.4)); text(t); key(0x0D, 1.5)
    row = {"one": 114, "two": 147, "three": 180}; click(150, row["one"], 0.6)
    carry(150, row["two"], 1380, 450, "p1-in-the-air"); a = shot("p2-beside"); expects("dragged beside", [[["one"], ["two"]]])
    carry(150, row["three"], 1150, 860); shot("p3-below"); expects("dragged below", [[["one"], ["two", "three"]]])
    w0 = widths(); drag(866, 250, 720, 250); b = shot("p4-narrower"); w1 = widths(); w1[0] < w1[1] or fails.append("the line didn't move: %r to %r" % (w0, w1))
    drag(1100, 450, 1100, 600); shot("p5-higher"); h = [x["share"] for x in now()[1]["tabs"][0]["columns"][1]["parts"]]; h[0] > h[1] or fails.append("the line across didn't move: %r" % h)
    click(400, 864, 0.3); text("to one"); key(0x0D, 1.5); click(1000, 864, 0.4); text("to three"); key(0x0D, 1.6); shot("p6-both-said")
    said = lambda t: any(t in open(os.path.join(r, "history.jsonl"), encoding="utf-8").read() for r, _, n in os.walk(os.path.join(os.environ["GUSH_DATA"], "threads")) if "history.jsonl" in n)
    said("to one") and said("to three") or fails.append("a message box in a split didn't send")
    held(hwnd, 0x57); expects("Ctrl+W takes one away", [[["one"], ["two"]]])
    click(400, 864, 0.3); u.PostMessageW(hwnd, 0x200, 0, p(400, 700)); held_shift(hwnd, 0xBD); time.sleep(0.7); shot("p7-new-below"); text("four"); key(0x0D, 1.8); shot("p8-four"); expects("a new one below", [[["one", "four"], ["two"]]])

def four(hwnd, shot, click, text, key):
    if chats: return
    chats.append(1); text("count 900 25"); key(0x0D, 3.0); costs("one chat writes", 5)
    for vk in (0xDC, 0xBD): held_shift(hwnd, vk); time.sleep(0.7); text("count 1500 25"); key(0x0D, 1.0)
    click(500, 300, 0.4); click(500, 864, 0.4); held_shift(hwnd, 0xBD); time.sleep(0.7); text("count 1500 25"); key(0x0D, 2.0)
    shot("r1-four"); costs("four chats write", 5); shot("r2-later")

def fields(hwnd, shot, click, drag, text, key):
    """Selecting in a small text box: by dragging both ways, two and three clicks, and Shift, and typing over it."""
    if chats: return
    from PIL import Image
    chats.append(1); click(60, -26, 0.8); text("sam@studio.example.com"); y = 386
    def blue(name):
        shot(name); im = Image.open(os.path.join(out, name + ".png")).convert("RGB").crop((400, y - 12, 900, y + 12))
        hits = [i % 500 for i, (r, g, b) in enumerate(im.getdata()) if b > 120 and b > r + 60]
        xs = [x for x in set(hits) if hits.count(x) > 12]; return (min(xs) + 400, max(xs) + 400) if xs else (0, 0)
    def want(name, a, b): got = blue(name); (abs(got[0] - a) > 6 or abs(got[1] - b) > 6) and fails.append("%s: selected %s, not about %d to %d" % (name, got, a, b))
    want("f1-typed", 0, 0); drag(440, y, 520, y); time.sleep(0.4); want("f2-dragged", 440, 520)
    drag(540, y, 470, y); time.sleep(0.4); want("f3-back", 470, 540)
    click(480, y, 0.6); want("f4-clicked", 0, 0)
    click(480, y, 0.06); click(480, y, 0.6); got = blue("f5-word"); (got[0] < 455 or got[1] > 510 or got[0] == 0) and fails.append("two clicks chose %s" % (got,))
    time.sleep(0.6); [click(480, y, 0.06) for _ in range(3)]; time.sleep(0.5); got = blue("f6-all"); (got[0] > 436 or got[1] < 590) and fails.append("three clicks chose %s" % (got,))
    text("new"); want("f7-typed-over", 0, 0)

def held_shift(hwnd, vk):
    """Ctrl and Shift with a key, for this window only."""
    mine, theirs = k.GetCurrentThreadId(), u.GetWindowThreadProcessId(c.c_void_p(hwnd), None); u.AttachThreadInput(mine, theirs, True); keys = (c.c_ubyte * 256)()
    u.GetKeyboardState(keys)
    for x in (0x10, 0xA0, 0x11, 0xA2): keys[x] = 0x80
    u.SetKeyboardState(keys); u.PostMessageW(hwnd, 0x100, vk, 1); time.sleep(0.15); u.PostMessageW(hwnd, 0x101, vk, 0xC0000001 - (1 << 32)); time.sleep(0.05)
    for x in (0x10, 0xA0, 0x11, 0xA2): keys[x] = 0
    u.SetKeyboardState(keys); u.AttachThreadInput(mine, theirs, False)

def the_list(hwnd, shot, click, drag, key):
    """Drags projects to other places, and sorts them. Each folded project is 55 points high, the first one's middle is at 74."""
    chats.append(1); at = os.path.join(os.environ["GUSH_DATA"], "settings.json")
    def kept(): time.sleep(0.5); return json.load(open(at, encoding="utf-8")).get("list", {})
    def order(want, what): got = [os.path.basename(p) for p in kept().get("order", [])]; got == want or fails.append("%s: the order is %s" % (what, got))
    shot("q0-list"); drag(150, 74, 152, 190); shot("q1-first-dragged-down"); order(["boat", "tide", "ferry", "pier"], "down")
    drag(150, 239, 150, 60); shot("q2-last-dragged-up"); order(["pier", "boat", "tide", "ferry"], "up")
    drag(150, 74, 150, 420); order(["boat", "tide", "ferry", "pier"], "to the end")
    p = lambda x, y: (int(y * SC[0]) << 16) | int(x * SC[0])
    u.PostMessageW(hwnd, 0x200, 0, p(150, 74)); time.sleep(0.1); u.PostMessageW(hwnd, 0x201, 1, p(150, 74)); time.sleep(0.05)
    for y in range(80, 180, 10): u.PostMessageW(hwnd, 0x200, 1, p(150, y)); time.sleep(0.03)
    time.sleep(0.3); shot("q3-in-the-air"); key(0x1B); u.PostMessageW(hwnd, 0x202, 0, p(150, 170)); time.sleep(0.4); shot("q4-escaped"); order(["boat", "tide", "ferry", "pier"], "Escape")
    a = shot("q5-before-a-click"); click(150, 74, 0.7); a == shot("q6-opened") and fails.append("a click doesn't open a project any more"); click(150, 74, 0.7)
    click(198, 22, 0.6); shot("q7-menu"); click(80, 188, 0.6); key(0x1B, 0.6); shot("q8-by-name"); kept().get("sort") == "Name" or fails.append("it's sorted by %s" % kept().get("sort"))

real = sys.argv[sys.argv.index("--real") + 1] if "--real" in sys.argv else ""
def really(shot, click, text, key):
    """A short talk with a real agent: it asks before running a command, gets a yes, and says how it went."""
    hist = lambda: "".join(open(os.path.join(r, "history.jsonl"), encoding="utf-8").read() for r, _, n in os.walk(os.path.join(os.environ["GUSH_DATA"], "threads")) if "history.jsonl" in n)
    def until(word, secs):
        t = time.time()
        while time.time() - t < secs:
            if word in hist() or '"Ended"' in hist(): break
            time.sleep(0.3)
        time.sleep(0.8); return word in hist()
    if chats: chats.append(1); time.sleep(2); shot("r5-back-again"); return
    chats.append(1); text(sys.argv[sys.argv.index("--say") + 1] if "--say" in sys.argv else "Use your shell tool to run exactly this command: mkdir tides. Then answer with one short sentence."); shot("r1-typed"); key(0x0D, 1.0); shot("r2-sent")
    if until('"Asked"', 60): shot("r3-asked"); print("in the folder while it asks:", os.listdir(os.path.join(os.environ["GUSH_DATA"], "ferry"))); key(0x09, 0.2); allow(shot, click, hist)
    until('"Ended"', 60) or fails.append("no end after a minute"); shot("r4-ended")
    place = os.path.join(os.environ["GUSH_DATA"], "ferry"); print("in the folder now:", os.listdir(place))
    "--say" in sys.argv or os.path.isdir(os.path.join(place, "tides")) or fails.append("the agent didn't do it")
    for line in hist().splitlines(): what = json.loads(line)["entry"]["what"]; print("  ", json.dumps(what)[:230])
    if "--screen" in sys.argv:
        # Opening its own screen asks the model nothing.
        before = shot("s0-chat"); click(-198, 22, 9.0); shot("s1-own-screen") == before and fails.append("its own screen didn't open"); time.sleep(2); click(-198, 22, 1.5); shot("s2-back")
        t = time.time()
        while time.time() - t < 6 and "open in its terminal" not in hist(): time.sleep(0.2)
        "open in its terminal" in hist() or fails.append("going back to the chat left its screen open")
def allow(shot, click, hist):
    """The question is as high as its command, so look for the only wide light button."""
    data = shot("r3b"); W = 1440
    for y in range(400, 860):
        row = [i for i in range(1160, 1250) if min(data[(y * W + i) * 4:(y * W + i) * 4 + 3]) > 225]
        if len(row) > 45: click(row[0] + 20, y + 14, 0.8); break
    '"Answered"' in hist() or fails.append("the yes didn't arrive")
def chat(shot, click, text, key):
    """A real thread from start to end. The first window is closed while the agent works; the second one picks it up."""
    kept = lambda: open(os.path.join(os.environ["GUSH_DATA"], "desk.json"), encoding="utf-8").read()
    def says(*words):
        found = []
        for root, _, names in os.walk(os.path.join(os.environ["GUSH_DATA"], "threads")):
            for n in names:
                if n == "history.jsonl": found.append(open(os.path.join(root, n), encoding="utf-8").read())
        for x in words: x in "".join(found) or fails.append("the history doesn't have " + x)
    if not chats:
        chats.append(1); shot("c1-new-thread"); text("ask"); key(0x0D, 2.5); shot("c2-asked"); says('"ask"', "Asked")
        click(1199, -137, 1.2); shot("c3-allowed"); says("Answered", "got ")
        text("count 150 25"); key(0x0D, 1.5); shot("c4-working")
    else:
        chats.append(1); time.sleep(3.5); shot("c5-back-again"); says("w150"); "ask" in kept() or fails.append("the thread isn't kept")

def helpers(shot, click, text, key):
    """An agent starts three others: their cards while they work, once they're done, and after the window comes back."""
    def history(): return "".join(open(os.path.join(r, n), encoding="utf-8").read() for r, _, names in os.walk(os.path.join(os.environ["GUSH_DATA"], "threads")) for n in names if n == "history.jsonl")
    if chats: chats.append(1); time.sleep(2.5); shot("h5-back-again"); return
    chats.append(1); time.sleep(1.5)
    text('swarm 3 {"agent":"codex","task":"count 90 60"}'); key(0x0D, 2); shot("h0-asks"); click(1124, 680, 3); shot("h1-working")
    history().count('"HelperBegan"') == 3 or fails.append("not three helpers: %d" % history().count('"HelperBegan"'))
    time.sleep(6); shot("h2-done"); history().count('"HelperEnded"') == 3 or fails.append("not three ends")
    text('tool start_thread {"agent":"codex","task":"die"}'); key(0x0D, 4); shot("h3-failed")
    text('swarm 2 {"agent":"codex","task":"count 900 60"}'); key(0x0D, 3); shot("h4-list")

def models(hwnd, shot, click, text, key):
    kept = lambda: json.load(open(os.path.join(os.environ["GUSH_DATA"], "desk.json"), encoding="utf-8"))["threads"]
    if chats: chats.append(1); time.sleep(2); shot("m9-back-again"); return
    chats.append(1); time.sleep(2.5); shot("m1-new")
    # Nothing is chosen and the pretend agent has no usual model, so sending asks for one and keeps the words.
    text("count 2 10"); key(0x0D, 1.2); a = shot("m2-asks"); kept() == [] or fails.append("it was sent without a model")
    # What each letter costs the processor, drawing included, beyond what the open window uses by itself.
    who = w.DWORD(); u.GetWindowThreadProcessId(hwnd, c.byref(who)); k.OpenProcess.restype = w.HANDLE; h = k.OpenProcess(0x1000, False, who.value); k.GetProcessTimes.argtypes = [w.HANDLE] + [c.c_void_p] * 4
    def used():
        t = [c.c_ulonglong() for _ in range(4)]; k.GetProcessTimes(h, *[c.byref(x) for x in t]); return (t[2].value + t[3].value) / 10000
    a = used(); time.sleep(2); rest = (used() - a) / 2
    a, t0 = used(), time.time(); text("pretend 44"); time.sleep(1.2); each = (used() - a - rest * (time.time() - t0)) / 10
    print("  a letter costs %.1f ms of processor time; resting %.1f ms a second" % (each, rest)); each < 40 or fails.append("typing in the list is slow")
    time.sleep(0.5); shot("m3-typed"); key(0x28, 0.3); key(0x0D, 0.8); shot("m4-chosen"); key(0x0D, 2.5); shot("m5-sent")
    t = kept(); print("  the thread has", [(x["model"], x["effort"]) for x in t]); (len(t) == 1 and "44" in t[0]["model"]) or fails.append("the chosen model wasn't used")
    # The menu again, now with the one that was used on top, and the effort by keys.
    click(1119, -41, 1.2); before = shot("m6-again")
    # The wheel over the list, from both kinds of place the menu opens in.
    text("pretend"); time.sleep(0.5); before = shot("m6b-typed"); wheel(hwnd, 900, 600, -3); after = shot("m6c-wheel"); before != after or fails.append("the wheel doesn't move the list of models")
    for _ in range(7): key(0x08, 0.05)
    time.sleep(0.4); key(0x27, 0.6); shot("m7-effort"); key(0x1B, 0.5); time.sleep(0.5); print("  after the right arrow:", kept()[0]["effort"])

def names(shot, click, hover, text, key):
    """Names a file and another thread in a message, with keys and with the mouse."""
    data = os.environ["GUSH_DATA"]; place = os.path.join(data, "ferry")
    draft = lambda: (time.sleep(0.7), json.load(open(os.path.join(data, "desk.json"), encoding="utf-8"))["threads"][0]["draft"])[1]
    hist = lambda: "".join(open(os.path.join(r, "history.jsonl"), encoding="utf-8").read() for r, _, n in os.walk(os.path.join(data, "threads")) if "history.jsonl" in n)
    def expects(what, got, want): got == want or fails.append("%s: %r, not %r" % (what, got, want))
    if chats: chats.append(1); time.sleep(2.5); shot("n9-back-again"); return
    chats.append(1)
    for f in ("src/boats.ts", "src/tides.ts", "docs/how we sail.md"): os.makedirs(os.path.dirname(os.path.join(place, f)), exist_ok=True); open(os.path.join(place, f), "w").write("x")
    text("count 1 10"); key(0x0D, 2.0)
    subprocess.run([engine, "new", "--bg", "--project", "ferry", "--title", "Paint the pier green", "count 1 10"], cwd=place, capture_output=True); time.sleep(1.5)
    text("see @"); time.sleep(1.5); shot("n1-all"); text("boa"); time.sleep(0.4); shot("n2-file"); key(0x0D, 0.5); expects("a file", draft(), "see @src/boats.ts ")
    text("and #pain"); time.sleep(0.4); shot("n3-thread"); key(0x09, 0.5); expects("a thread", draft(), "see @src/boats.ts and #Paint the pier green "); shot("n4-both")
    key(0x08); key(0x08); expects("a thread taken out at once", draft(), "see @src/boats.ts and "); held_z = draft()
    text("#"); time.sleep(0.4); key(0x1B, 0.4); shot("n5-shut"); text("pain"); expects("shut with Escape", draft(), "see @src/boats.ts and #pain"); [key(0x08) for _ in range(5)]
    text("@sail"); time.sleep(0.4); hover(560, -93); time.sleep(0.4); shot("n6-pointed"); click(560, -93, 0.6); expects("picked with the mouse", draft(), 'see @src/boats.ts and @"docs/how we sail.md" ')
    text("#paint"); time.sleep(0.4); key(0x0D, 0.5); key(0x0D, 2.5); shot("n7-sent"); h = hist()
    ("- t2: Paint the pier green" in h and '#Paint the pier green' in h) or fails.append("the thread's number didn't go along")
    click(1100, 330, 1.2); shot("n8-clicked"); click(130, 115, 0.8)
    text("/ti"); time.sleep(2.0); shot("n10-commands"); key(0x0D, 0.5); text("at noon"); shot("n11-command"); key(0x0D, 2.0); hist().count("$tide at noon") or fails.append("the skill didn't go along: %r" % draft()); shot("n12-went")

def writing(hwnd, shot, click, drag, text, key):
    """Writes many lines, goes through them with keys and the mouse, and lets messages wait. The second window finds what waited."""
    kept = lambda: json.load(open(os.path.join(os.environ["GUSH_DATA"], "desk.json"), encoding="utf-8"))["threads"]
    hist = lambda: "".join(open(os.path.join(r, "history.jsonl"), encoding="utf-8").read() for r, _, n in os.walk(os.path.join(os.environ["GUSH_DATA"], "threads")) if "history.jsonl" in n)
    draft = lambda: (time.sleep(0.7), kept()[0]["draft"])[1]
    def expects(what, got, want): got == want or fails.append("%s: %r, not %r" % (what, got, want))
    if chats:
        chats.append(1); time.sleep(1.5); shot("w9-back-again"); time.sleep(4.5)
        h = hist(); shot("w10-went"); expects("messages that went", [t for t in ("count 200 30", "second", "third", "fourth") if '"Sent":{"id"' in h and any('"Sent"' in l and t in l for l in h.splitlines())], ["count 200 30", "second", "fourth"]); return
    chats.append(1); text("count 2 10"); key(0x0D, 2.0); one = shot("w1-sent")
    text("one two three"); shift(hwnd, 0x0D); text("four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen"); shot("w2-lines")
    expects("Shift and Enter", draft().split("\n")[0], "one two three"); before = draft()
    key(0x26); key(0x26); key(0x24); text("0 "); expects("up and to the start", draft(), "0 " + before)
    key(0x23); text("!"); expects("to the end of the line", draft(), ("0 " + before).replace("three", "three!"))
    click(545, -85, 0.15); click(545, -85, 0.5); shot("w3-word"); text("X"); expects("a word picked with the mouse", draft().split("\n")[0].count("X"), 1)
    drag(545, -85, 900, -41); shot("w4-dragged"); key(0x08); shot("w5-deleted"); len(draft()) < 40 or fails.append("dragging and deleting left %r" % draft())
    held(hwnd, 0x41); key(0x2E); expects("everything deleted", draft(), "")
    for i in range(12): text("line %d" % i); shift(hwnd, 0x0D)
    shot("w6-many"); held(hwnd, 0x41); key(0x2E)
    text("count 200 30"); key(0x0D, 1.0)
    for t in ("second", "third", "fourth"): text(t); key(0x0D, 0.5)
    a = shot("w7-waiting"); click(1187, -122, 0.9); b = shot("w8-one-back"); a == b and fails.append("taking one back changed nothing"); expects("the words that came back", draft(), "third"); held(hwnd, 0x41); key(0x2E, 0.8)

READING = {"link": (560, 441), "copy": (1213, 478), "cells": (504, 401, 608, 401)}
def reading(hwnd, shot, click, drag, text, key):
    """A table, a link and code in an answer: opens the link, copies the code with its button, and selects cells. Nothing opens or gets copied here."""
    copy, page = os.environ["GUSH_COPY_TO"], os.environ["GUSH_OPEN_TO"]
    def took(path):
        time.sleep(0.5); out = open(path, encoding="utf-8").read() if os.path.exists(path) else ""; os.path.exists(path) and os.remove(path); return out
    def expects(what, got, want): got == want or fails.append("%s: %r, not %r" % (what, got, want))
    if chats: return
    chats.append(1); lines = ["see", "| Boat | Seats |", "|--|--:|", "| Heron | 120 |", "Read [the guide](https://example.com/a) first", "```ts", "const a = 1", "let b = 2", "```"]
    for i, x in enumerate(lines): i and shift(hwnd, 0x0D); text(x)
    key(0x0D, 2.5); shot("d1-said")
    L = READING
    click(*L["link"], 0.3); expects("the link", took(page), "https://example.com/a")
    drag(*L["link"], L["link"][0] + 60, L["link"][1]); expects("a link that's dragged over", took(page), "")
    click(*L["copy"], 0.2); shot("d2-copied"); expects("the code", took(copy), "const a = 1\nlet b = 2")
    drag(*L["cells"]); shot("d3-cells"); held(hwnd, 0x43); expects("the cells", took(copy), "Heron\t120")
    time.sleep(1.5); shot("d4-after")

def selecting(hwnd, shot, click, drag, text, key):
    """Selects what was said with the mouse and copies it. It's written to a file here, not to anyone's clipboard."""
    copy = os.environ["GUSH_COPY_TO"]
    def copied(wait=0.4):
        held(hwnd, 0x43); time.sleep(wait); out = open(copy, encoding="utf-8").read() if os.path.exists(copy) else ""; os.path.exists(copy) and os.remove(copy); return out
    def expects(what, got, good): good(got) or fails.append("%s: %r" % (what, got))
    if chats: return
    chats.append(1); text("The first ferry leaves at **seven** and"); shift(hwnd, 0x0D); text("- the last one at ten"); key(0x0D, 2.5); a = shot("s1-said")
    expects("nothing selected", copied(), lambda t: t == "")
    click(600, 159, 0.05); click(600, 159, 0.5); shot("s2-word"); expects("a word", copied(), lambda t: t.isalpha())
    drag(300, 142, 900, 190); b = shot("s3-dragged"); a == b and fails.append("a selection doesn't show")
    expects("across the lines", copied(), lambda t: "ferry leaves at seven and" in t and "**" not in t and "\n- the last" in t)
    drag(1150, 80, 900, 300); shot("s4-both"); expects("two messages", copied(), lambda t: "ten\n\nyou said" in t or "\n\nyou said: The first" in t)
    # A slow drag over words, bold ones and code never goes back and forth, also in a chat with thousands of different words.
    for many in (0, 1):
        if many: text("count 2600 0"); key(0x0D, 4.0)
        text("Editing **the bold part** or `desk.json`/`list.json` gets overwritten by whatever runs right now, says everyone"); key(0x0D, 2.5); shot("s5-slow-%d" % many)
        lp = lambda x, y: int(x * SC[0]) & 0xFFFF | (int(y * SC[0]) & 0xFFFF) << 16
        y = SAID[many]; got = []
        for x in range(580, 1200, 26):
            u.PostMessageW(hwnd, 0x200, 0, lp(560, y)); u.PostMessageW(hwnd, 0x201, 1, lp(560, y)); time.sleep(0.05)
            u.PostMessageW(hwnd, 0x200, 1, lp(x, y)); time.sleep(0.06); u.PostMessageW(hwnd, 0x202, 0, lp(x, y)); time.sleep(0.12); got.append(copied(0.15))
        shot("s6-slow-%d" % many)
        back = [(a, b) for a, b in zip(got, got[1:]) if not b.startswith(a)]
        if many: click(1110, 859, 0.9); shot("s7-menu"); key(0x1B, 0.4)
        back and fails.append("%d: the selection went back: %r" % (many, back[:3])); len(set(got)) > 20 or fails.append("%d: only %d steps: %r" % (many, len(set(got)), got[-1:]))
    text("typed"); expects("typing goes on after it", (time.sleep(0.7), json.load(open(os.path.join(os.environ["GUSH_DATA"], "desk.json"), encoding="utf-8"))["threads"][0]["draft"])[1], lambda t: t == "typed")
    key(0x1B, 0.5); expects("Escape", copied(), lambda t: t == "")

def on_host(shot, click, text, key):
    """With --real NAME --on HOST: a new thread with a real agent on a real computer that has Gush and a project called ferry."""
    if chats: chats.append(1); time.sleep(5); shot("n5-back-again"); return
    chats.append(1); time.sleep(8); shot("n1-start"); click(268, 22, 1.0); click(570, 376, 0.8); shot("n2-where"); click(880, 725, 1.0); key(0x1B, 0.6); shot("n3-chosen")
    text(sys.argv[sys.argv.index("--say") + 1]); key(0x0D, 14.0); shot("n4-answered")

hub = {}
def far_away(data):
    """A pretend ssh that reaches two folders as if they were computers: hub has Gush and a thread already, bare has nothing."""
    ssh = os.path.join(data, "ssh"); os.makedirs(ssh); standin = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "gush-standin.exe")
    git = os.path.dirname(os.path.dirname(os.path.dirname(shutil.which("sh") or ""))) if "Git" in (shutil.which("sh") or "") else os.path.join(os.environ["PROGRAMFILES"], "Git")
    env = {"GUSH_SSH": shutil.copy(standin, os.path.join(ssh, "pretend-ssh.exe")), "PRETEND_HOSTS": os.path.join(data, "hosts"), "PRETEND_SH": os.path.join(git, "usr", "bin", "sh.exe"), "USERPROFILE": os.path.join(data, "home"), "HOME": os.path.join(data, "home")}
    shutil.copy(standin, ssh)
    for name in ("hub", "bare"):
        home = os.path.join(data, "hosts", name); os.makedirs(os.path.join(home, "tools")); os.makedirs(os.path.join(home, "code", "ferry"))
        open(os.path.join(home, "tools", "uname"), "w", newline="\n").write("#!/bin/sh\necho Linux x86_64\n")
    at = os.path.join(data, "hosts", "hub"); os.makedirs(os.path.join(at, ".local", "bin")); shutil.copy(standin, os.path.join(at, ".local", "bin", "gush"))
    os.makedirs(os.path.join(data, "home", ".ssh")); open(os.path.join(data, "home", ".ssh", "config"), "w").write("Host hub\n  User me\nHost bare\nHost github.com\n")
    hub["env"] = dict(os.environ, **env); hub["env"].update(GUSH_DATA=os.path.join(at, "data"), USERPROFILE=at, HOME=at, PATH=ssh + ";" + env["PRETEND_SH"][:-7] + ";" + os.environ["PATH"])
    hub["run"] = lambda *w: subprocess.run([os.path.join(ssh, "gush-standin.exe"), *w], env=hub["env"], cwd=at, capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout
    hub["ssh"] = env["GUSH_SSH"]
    hub["run"]("project", "add", os.path.join(at, "code", "ferry")); hub["run"]("new", "--project", "ferry", "--title", "Started over there", "hello from there")
    for n, v in env.items(): os.environ[n] = v; c.cdll.msvcrt._wputenv(n + "=" + v)
    p = env["PRETEND_SH"][:-7] + ";" + os.environ["PATH"]; os.environ["PATH"] = p; c.cdll.msvcrt._wputenv("PATH=" + p)
def far(shot, click, hover, text, key):
    """Adds a computer, reads and writes in a thread there, starts one there, and carries on after the link was cut."""
    hist = lambda: "".join(open(os.path.join(r, "history.jsonl"), encoding="utf-8").read() for r, _, n in os.walk(os.path.join(hub["env"]["GUSH_DATA"], "threads")) if "history.jsonl" in n)
    kept = lambda: json.load(open(os.path.join(os.environ["GUSH_DATA"], "desk.json"), encoding="utf-8"))
    said = lambda: "".join(re.findall(r'"more":"([^"]*)"', hist()))
    def cut():
        """Ends the pretend ssh, as a lost connection does. One that ended nothing would prove nothing."""
        n = subprocess.run(["powershell", "-NoProfile", "-Command", "$p = @(Get-CimInstance Win32_Process -Filter \"name='pretend-ssh.exe'\" | Where-Object { $_.ExecutablePath -like '*\\%s\\ssh\\*' }); $p | ForEach-Object { taskkill /T /F /PID $_.ProcessId | Out-Null }; $p.Count" % os.path.basename(os.environ["GUSH_DATA"])], capture_output=True, text=True).stdout.strip()
        n in ("", "0") and fails.append("there was no link to cut")
    if chats:
        chats.append(1); time.sleep(3.5); shot("j9-back-again"); hub["run"]("engine", "stop"); return
    chats.append(1); click(90, -26, 0.8); shot("j1-computers"); click(-225, 22, 0.9); shot("j2-adding")
    text("nowhere"); key(0x0D, 2.5); shot("j3-no-such"); key(0x1B, 0.4); click(-225, 22, 0.6)
    text("bare"); key(0x0D, 3.0); shot("j4-bare"); click(1150, 384, 0.6)
    subprocess.run([engine, "computer", "add", "hub"], capture_output=True); time.sleep(5); shot("j5-added")
    there = [t for t in kept()["threads"] if t.get("on") == "hub"]; (len(there) == 1 and there[0]["title"] == "Started over there") or fails.append("its thread isn't here: %r" % kept()["threads"])
    os.makedirs(os.path.join(os.environ["PRETEND_HOSTS"], "hub", "code", "pier", ".git")); click(1246, 307, 0.6); text("~/code/peir"); key(0x0D, 1.5); shot("j5-wrong-folder"); [key(0x08, 0.03) for _ in range(11)]; time.sleep(4); text("pier"); time.sleep(0.6); shot("j5-picked"); click(560, 440, 3.0); shot("j5-placed")
    any(p["name"] == "pier" and p.get("on") == "hub" for p in kept()["projects"]) or fails.append("the project wasn't added there: %r" % kept()["projects"])
    # Taking a computer out asks first, and the cross is there without looking for it.
    a = shot("j5-before-out"); click(1112, 307, 0.6); hover(700, 700); b = shot("j5-asks-out"); a != b or fails.append("the cross did nothing"); json.load(open(os.path.join(os.environ["GUSH_DATA"], "computers.json"), encoding="utf-8")) or fails.append("it was taken out without asking")
    click(130, 115, 1.2); shot("j6-opened"); text("and from here"); key(0x0D, 2.0); shot("j7-answered"); "you said: and from here" in said() or fails.append("it didn't get there: " + said())
    # Its files are read over there too.
    open(os.path.join(os.environ["PRETEND_HOSTS"], "hub", "code", "ferry", "boat.txt"), "w").write("lighthouse keeper\n"); held(hub["window"], 0x45); time.sleep(3.0); shot("j7-files"); click(1200, 103, 2.0); click(1060, 99, 0.05); click(1060, 99, 0.5); shot("j7-file")
    copy = os.environ["GUSH_COPY_TO"]; held(hub["window"], 0x43); time.sleep(0.5); got = open(copy, encoding="utf-8").read() if os.path.exists(copy) else ""; got == "lighthouse" or fails.append("a file over there: %r" % got); held(hub["window"], 0x45); time.sleep(0.5)
    # Everything in a project's menu works for one that's only over there. Its list is where that's kept.
    click(75, 73, 0.7, True); shot("j7-menu"); click(130, 193, 2.0); shot("j7-letters")
    theirs = json.load(open(os.path.join(hub["env"]["GUSH_DATA"], "list.json"), encoding="utf-8"))["projects"]; [p.get("picture") for p in theirs if p["name"] == "ferry"] == ["letters"] or fails.append("its letters weren't kept there: %r" % theirs)
    click(75, 73, 0.7, True); click(130, 127, 0.5); held(hub["window"], 0x41); text("harbour boats"); key(0x0D, 2.5); shot("j7-renamed")
    theirs = json.load(open(os.path.join(hub["env"]["GUSH_DATA"], "list.json"), encoding="utf-8"))["projects"]; any(p["name"] == "harbour boats" for p in theirs) or fails.append("its name didn't get there: %r" % theirs)
    # Cut in the middle of an answer. What's written meanwhile arrives once it's back.
    text("count 80 50"); key(0x0D, 1.5)
    cut(); text("written while away"); key(0x0D, 0.3); shot("j8-cut")
    time.sleep(7); shot("j8-back"); t = said(); ("w80" in t and t.count("you said: written while away") == 1) or fails.append("after the cut: " + t[-300:])
    # Nobody answers for a while.
    hosts = os.environ["PRETEND_HOSTS"]; open(os.path.join(hosts, "hub", "away"), "w").close(); cut(); time.sleep(4); shot("j8-away"); click(90, -26, 0.8); shot("j8-away-list"); os.remove(os.path.join(hosts, "hub", "away")); time.sleep(9); shot("j8-there-again")
    # A new thread there, chosen in the list of computers.
    there = [t.get("on") for t in json.load(open(os.path.join(os.environ["GUSH_DATA"], "desk.json"), encoding="utf-8"))["threads"]].count("hub")
    click(268, 22, 1.0); shot("j8-new"); click(570, 376, 0.8); shot("j8-where"); click(600, 471, 0.8); shot("j8-chosen")
    text("count 2 10"); key(0x0D, 4.0); shot("j8-runs-there"); on = [t.get("on") for t in json.load(open(os.path.join(os.environ["GUSH_DATA"], "desk.json"), encoding="utf-8"))["threads"]]; on.count("hub") > there or fails.append("the new thread isn't on the other computer: %r" % on)

def past(shot, click, text, key):
    kept = lambda: json.load(open(os.path.join(os.environ["GUSH_DATA"], "desk.json"), encoding="utf-8"))["threads"]
    hist = lambda: "".join(open(os.path.join(r, "history.jsonl"), encoding="utf-8").read() for r, _, n in os.walk(os.path.join(os.environ["GUSH_DATA"], "threads")) if "history.jsonl" in n)
    if chats:
        chats.append(1)
        if not real: time.sleep(2); shot("h7-back-again")
        return
    chats.append(1); time.sleep(6); shot("h1-list")
    if real: return
    click(1217, 426, 0.7); shot("h2-search"); text("pier"); a = shot("h3-found"); click(700, 460, 1.8); b = shot("h4-opened"); a == b and fails.append("it didn't open")
    t = kept(); (len(t) == 1 and t[0]["title"] == "Paint the pier" and t[0]["agent"] == "Claude") or fails.append("the thread is %r" % t)
    "That's done: paint the pier." in hist() or fails.append("what was said isn't there")
    text("session"); key(0x0D, 2.5); shot("h5-carried-on"); "claude-1" in hist().split('"m')[-1] or fails.append("the agent didn't carry on with it")
    click(268, 22, 1.5); shot("h6-list-again")

accounts_kept = []
def accounts(shot, click, text, key):
    """The bars and their switch (right on its knob), another account from the menu for the same thread, a name for it, and going on after a limit."""
    data = os.environ["GUSH_DATA"]; saved = lambda: json.load(open(os.path.join(data, "settings.json"), encoding="utf-8"))
    lines = lambda: [l for r, _, n in os.walk(os.path.join(data, "threads")) if "history.jsonl" in n for l in open(os.path.join(r, "history.jsonl"), encoding="utf-8")]
    said = lambda: "".join(re.findall(r'"more":"([^"]*)"', "".join(lines())))
    who = lambda: next(a for a in saved()["accounts"] if a["agent"] == "Claude")
    if chats: chats.append(1); time.sleep(2); shot("a9-back-again"); return
    chats.append(1); time.sleep(2.5); shot("a1-bars"); text("account"); key(0x0D, 2.5); said().endswith("on first ") or fails.append("the first account: " + said())
    click(120, -115, 0.8); shot("a2-menu"); click(120, -357, 1.2); shot("a3-changed"); who()["used"] == "work" or fails.append("the account wasn't changed")
    text("account"); key(0x0D, 3.0); said().endswith("on claude-work ") or fails.append("after the change: " + said())
    click(120, -115, 0.8); click(120, -357, 0.5, right=True); shot("a4-more"); click(296, -357, 0.6); text("Night shift"); shot("a5-naming"); key(0x0D, 0.6); who()["kept"][0]["name"] == "Night shift" or fails.append("the name wasn't kept: %r" % who()); key(0x1B, 0.6)
    a = shot("a6-named"); click(120, -115, 0.8); click(334, -159, 0.6); shot("a7-switch"); key(0x1B, 0.6); b = shot("a7-folded"); (a != b and saved()["usage_folded"]) or fails.append("it didn't fold")
    open(os.path.join(data, "private", "accounts", "claude-work", "signed-in.txt"), "w").write("work@example.com,team,100,40"); time.sleep(8)
    paused = lambda: [int(n) for n in re.findall(r'"Paused":{"until_ms":(\d+)}', "".join(lines()))]
    click(120, -70, 2.5); key(0x1B, 0.8); shot("a8-used-up"); click(*WAIT, 1.0); shot("a8-waits"); (paused() and paused()[-1] > time.time() * 1000) or fails.append("it doesn't wait: %r" % paused())
    text("account"); key(0x0D, 1.5); shot("a8-held"); said().endswith("on claude-work ") or fails.append("a message went out while it waits: " + said())
    click(*GO_ON, 3.0); shot("a8-went-on"); (who()["used"] == "" and said().endswith("on first ") and paused()[-1] == 0) or fails.append("it didn't go on: %s %s" % (who()["used"], said()))
    # The same change from the command line while the window is open, and then one in the window. Neither may undo the other.
    r = subprocess.run([engine, "account", "use", "claude", "Night shift"], capture_output=True, text=True); r.returncode == 0 or fails.append("gush account use: %r" % (r,))
    click(120, -70, 0.8); shot("a8-from-outside"); click(322, -114, 0.8); key(0x1B, 0.6); now = saved(); (who()["used"] == "work" and not now["usage_folded"]) or fails.append("one change undid the other: %s, folded %s" % (who()["used"], now["usage_folded"]))

GO_ON = (640, 392); WAIT = (840, 392)
def terminals(hwnd, shot, click, drag, text, key):
    """The conversation goes to the agent's own screen and back, and a shell works beside it. The second window finds the shell as it was."""
    place = os.path.join(os.environ["GUSH_DATA"], "ferry"); made = lambda n: os.path.isdir(os.path.join(place, n))
    hist = lambda: "".join(open(os.path.join(r, "history.jsonl"), encoding="utf-8").read() for r, _, n in os.walk(os.path.join(os.environ["GUSH_DATA"], "threads")) if "history.jsonl" in n)
    def until(good, secs, what):
        t = time.time()
        while time.time() - t < secs:
            if good(): return
            time.sleep(0.1)
        fails.append(what)
    if chats:
        time.sleep(2.0); held(hwnd, 0xC0); time.sleep(1.5); shot("t9-shell-again"); text("mkdir second-window"); key(0x0D); until(lambda: made("second-window"), 10, "the shell didn't come back in a new window"); chats.append(1); return
    chats.append(1); text("hello"); key(0x0D, 2.0); a = shot("t1-chat"); click(-198, 22, 1.5); b = shot("t2-agent-screen"); a == b and fails.append("the agent's screen didn't open")
    text("tide times"); shot("t3-typed"); key(0x0D, 0.6); c1 = shot("t4-answered"); b == c1 and fails.append("typing on the agent's screen changed nothing")
    time.sleep(1.6); click(-198, 22, 1.2); shot("t5-chat-again"); until(lambda: "open in its terminal" in hist(), 5, "the chat doesn't say where the conversation was")
    text("hello again"); key(0x0D, 1.5); hist().count('"Ended"') == 2 or fails.append("the chat didn't go on")
    held(hwnd, 0xC0); time.sleep(3.5); shot("t6-shell"); text("mkdir from-the-shell"); key(0x0D); until(lambda: made("from-the-shell"), 15, "the shell didn't run a command"); shot("t7-shell-ran")
    drag(-440, 60, -300, 60); shot("t8-selected")

def beside_chat(hwnd, shot, click, drag, text, key):
    """The terminal and the changes leave the right side for a place of their own, by button and by hand, and go back. What runs goes on."""
    data = os.environ["GUSH_DATA"]; place = os.path.join(data, "ferry"); made = lambda n: os.path.isdir(os.path.join(place, n))
    def until(good, what, secs=12):
        t = time.time()
        while time.time() - t < secs:
            if good(): return
            time.sleep(0.1)
        fails.append(what)
    def parts():
        d = json.load(open(os.path.join(data, "desk.json"), encoding="utf-8")); b = (d.get("boards") or [{"tabs": []}])[0]
        return [[[p.get("kind") or "chat" for p in col["parts"]] for col in t["columns"]] for t in b["tabs"]]
    def expects(what, want): until(lambda: parts() == want, "%s: %r, not %r" % (what, parts(), want), 4)
    if chats:
        time.sleep(2.0); shot("b9-next-time"); expects("next time", [[["chat", "terminal"], ["changes"]]]); click(600, 700, 0.5); text("mkdir next-time"); key(0x0D); until(lambda: made("next-time"), "the terminal in its part didn't come back"); return
    chats.append(1); subprocess.run(["git", "init", "-q", "-b", "main"], cwd=place); open(os.path.join(place, "tide.txt"), "w").write("high\n")
    text("hello"); key(0x0D, 2.0); held(hwnd, 0xC0); time.sleep(3.0); text("$tide = 'harbour'; mkdir first"); key(0x0D); until(lambda: made("first"), "the shell didn't run"); shot("b1-right-side")
    drag(980, 400, 900, 400); time.sleep(0.8); text("mkdir widened"); key(0x0D); until(lambda: made("widened"), "typing stopped after widening the right side"); drag(900, 400, 980, 400); time.sleep(0.8)
    click(1167, 22, 1.5); shot("b2-moved-out"); expects("the button", [[["chat", "terminal"]]])
    # It's the same shell, and what's typed goes there at once.
    text("mkdir $tide"); key(0x0D); until(lambda: made("harbour"), "the same shell didn't go on in its part"); shot("b3-typed")
    held(hwnd, 0xC0); time.sleep(0.4); text("to the agent"); key(0x0D, 1.6); said = lambda t: any(t in open(os.path.join(r, "history.jsonl"), encoding="utf-8").read() for r, _, n in os.walk(os.path.join(data, "threads")) if "history.jsonl" in n)
    said("to the agent") or fails.append("the key didn't go back to the chat")
    # Closed, it's on the right side again and still the same.
    click(1414, 471, 0.8); shot("b4-closed"); expects("closing it", [[["chat"]]]); held(hwnd, 0xC0); time.sleep(1.0); text("mkdir again-$tide"); key(0x0D); until(lambda: made("again-harbour"), "the shell was gone after closing its part"); shot("b5-right-side-again")
    drag(1150, 22, 600, 800); time.sleep(0.8); shot("b6-dragged-out"); expects("dragged by its name", [[["chat", "terminal"]]])
    click(600, 300, 0.4); held(hwnd, 0x44); time.sleep(1.5); shot("b7-changes"); click(1167, 22, 1.0); shot("b8-all-three"); expects("the changes too", [[["chat", "terminal"], ["changes"]]])

def the_files(hwnd, shot, click, drag, text, key):
    """A project with thousands of files: opening folders, searching, reading, selecting, and staying fresh. Then as a part of its own."""
    data = os.environ["GUSH_DATA"]; place = os.path.join(data, "ferry"); copy = os.environ["GUSH_COPY_TO"]
    def put(n, t): os.makedirs(os.path.dirname(os.path.join(place, n)), exist_ok=True); open(os.path.join(place, n), "wb").write(t if isinstance(t, bytes) else t.encode())
    def copied(wait=0.5):
        held(hwnd, 0x43); time.sleep(wait); out = open(copy, encoding="utf-8").read() if os.path.exists(copy) else ""; os.path.exists(copy) and os.remove(copy); return out
    # Only what's under the tabs on the right side counts, since a chat can move by itself.
    side = lambda d, x0=990, y0=90, y1=880: b"".join(d[(y * 1440 + x0) * 4:(y * 1440 + 1430) * 4] for y in range(y0, y1))
    def differs(what, a, b): a != b or fails.append(what)
    def turns(what, was, secs):
        t = time.time()
        while time.time() - t < secs:
            now = side(shot("t-wait"))
            if now != was: print(what, "after %.1f s" % (time.time() - t)); return now
            time.sleep(0.5)
        fails.append(what + ": nothing changed"); return was
    if chats: time.sleep(2.5); shot("t9-next-time"); return
    chats.append(1); subprocess.run(["git", "init", "-q", "-b", "main"], cwd=place)
    put(".gitignore", "secret.txt\n"); put("secret.txt", "harbour"); put("data.bin", b"ab\0cd"); put("src/boats.ts", "// Boats\nexport const seats = 40;\n\tlet left = seats;\n"); put("src/deep/tide.ts", "export const tide = 'high';\n")
    for i in range(3000): put("many/file%04d.ts" % i, "export const n = %d;\n" % i)
    put("long.ts", "".join("export const line%d = \"%s\"; // number %d\n" % (i, "tide " * (i % 30), i) for i in range(1, 9001)))
    png(os.path.join(place, "logo.png"), 300, 200, bytes((40, 120, 220, 255)) * 60000)
    text("hello"); key(0x0D, 2.0); held(hwnd, 0x45); time.sleep(3.0); a = side(shot("t1-folders"))
    click(1200, 131, 0.8); b = side(shot("t2-opened")); differs("the folder didn't open", a, b)
    click(1200, 187, 1.2); c1 = side(shot("t3-read")); differs("the file didn't open", b, c1)
    # It has the same words as the file, and a tab is four spaces.
    drag(1036, 100, 1400, 140); shot("t4-selected"); got = copied(); got == "// Boats\nexport const seats = 40;\n    let left = seats;" or fails.append("selected: %r" % got)
    click(1120, 120, 0.05); click(1120, 120, 0.5); got = copied(); got == "const" or fails.append("a word: %r" % got)
    click(1412, 61, 0.5); got = open(copy, encoding="utf-8").read() if os.path.exists(copy) else ""; got == os.path.join(place, "src", "boats.ts") or fails.append("the path: %r" % got); os.path.exists(copy) and os.remove(copy)
    click(1200, 800, 0.5); was = side(shot("t5-before")); put("src/boats.ts", "// Ferries\nexport const seats = 41;\n"); turns("a changed file", was, 9)
    was = side(shot("t5-changed")); os.remove(os.path.join(place, "src", "boats.ts")); turns("a file that's gone", was, 9); shot("t5-gone")
    click(1012, 61, 0.8); was = side(shot("t6-back")); put("src/added.ts", "new\n"); turns("a new file in the list", was, 20); shot("t6-added")
    # Folders shut again, and what can't be read says why.
    click(1200, 131, 0.9); click(1200, 187, 1.2); shot("t7-not-text"); click(1012, 61, 0.6); click(1200, 215, 2.0); shot("t7-picture"); click(1012, 61, 0.6)
    click(1200, 243, 2.0); a = side(shot("t8-long")); wheel(hwnd, int(1200 * SC[0]), int(500 * SC[0]), -40); time.sleep(1.0); b = side(shot("t8-scrolled")); differs("the file didn't scroll", a, b); len(set(b[i:i + 3] for i in range(0, len(b), 4))) > 20 or fails.append("nothing is drawn further down")
    click(1012, 61, 0.6); click(1200, 103, 1.2); wheel(hwnd, int(1200 * SC[0]), int(500 * SC[0]), -60); time.sleep(1.0); shot("t8-many")
    click(1200, 65, 0.4); text("tide"); time.sleep(0.8); shot("t9-found"); click(1200, 103, 1.2); shot("t9-tide")
    # Beside the chat, with the same file open.
    click(1167, 22, 1.5); click(980, 99, 0.05); click(980, 99, 0.5); shot("t10-beside"); got = copied(); got == "const" or fails.append("a word in the part: %r" % got)
    d = json.load(open(os.path.join(data, "desk.json"), encoding="utf-8")); kinds = [[p.get("kind") or "chat" for p in col["parts"]] for col in d["boards"][0]["tabs"][0]["columns"]]; kinds == [["chat"], ["files"]] or fails.append("the parts are %r" % kinds)

def made_up_history(place, server):
    """A repository with a few branches, a merge, a tag and a stash, and a pretend server."""
    clock = [int(time.time()) - 86400 * 9]
    def git(*a, who="Anna"):
        clock[0] += 5400; when = "%d +0000" % clock[0]; env = dict(os.environ, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when, GIT_AUTHOR_NAME=who, GIT_AUTHOR_EMAIL="%s@example.com" % who.lower(), GIT_COMMITTER_NAME=who, GIT_COMMITTER_EMAIL="%s@example.com" % who.lower())
        r = subprocess.run(["git", *a], cwd=place, capture_output=True, text=True, encoding="utf-8", env=env); r.returncode and fails.append("git %s: %s" % (" ".join(a), r.stderr.strip()[:200])); return r.stdout.strip()
    def put(n, t): os.makedirs(os.path.dirname(os.path.join(place, n)), exist_ok=True); open(os.path.join(place, n), "w", encoding="utf-8", newline="\n").write(t)
    def commit(n, t, says, who="Anna"): put(n, t); git("add", "-A"); git("commit", "-qm", says, who=who)
    lines = lambda *new: "".join("line %d%s\n" % (i, " changed" if i in new else "") for i in range(1, 41))
    git("init", "-q", "-b", "main"); git("config", "user.email", "check@example.com"); git("config", "user.name", "Check"); git("config", "core.autocrlf", "false"); git("init", "-q", "--bare", server); git("remote", "add", "origin", server)
    commit("fares.txt", lines(), "First version of the fares"); commit("src/boats.ts", "export const seats = 40;\n", "Boats have seats", "Ben")
    git("checkout", "-qb", "prices"); commit("src/prices.ts", "export const price = 12;\n", "Move prices out of the template", "Priya"); commit("src/prices.ts", "export const price = 13;\n", "Round prices the way the till does", "Priya")
    git("checkout", "-q", "main"); commit("readme.md", "# Ferry\n", "Say what this is"); git("merge", "-q", "--no-ff", "-m", "Merge branch 'prices'", "prices"); git("branch", "-qd", "prices"); git("tag", "v1.0"); git("push", "-q", "-u", "origin", "main")
    git("checkout", "-qb", "timetable"); commit("src/times.ts", "export const first = '06:10';\n", "Load the timetable in pieces", "Ben"); git("push", "-q", "-u", "origin", "timetable")
    git("checkout", "-q", "main"); git("checkout", "-qb", "last-boat"); commit("src/boats.ts", "export const seats = 41;\n", "Count seats from bookings"); git("push", "-q", "-u", "origin", "last-boat"); commit("src/lock.ts", "export const lock = true;\n", "Lock the sailing while someone books")
    put("fares.txt", lines(30)); git("stash", "push", "-qm", "Fares for the summer"); put("fares.txt", lines(4, 33)); put("src/new.ts", "export const one = 1;\n"); put("readme.md", "# Ferry\n\nBook a seat.\n"); git("add", "readme.md")
    return git, put

def git_screen(hwnd, shot, click, hover, text, key):
    """Looks at a made-up history in the small tab and on the whole screen, and does things with it."""
    if chats: time.sleep(2.5); shot("v99-next-time"); return
    data = os.environ["GUSH_DATA"]; git, put = made_up_history(os.path.join(data, "ferry"), os.path.join(data, "server.git")); chats.append(1)
    text("hello"); key(0x0D, 3.0); click(-162, 22, 2.0); shot("v1-tab")
    click(-24, 61, 2.0); shot("v2-whole")
    click(800, 148, 1.5); shot("v4-commit"); click(1150, 217, 1.0); shot("v5-lines")
    click(800, 108, 1.2); click(1150, 217, 1.2); shot("v6-work"); click(1385, 66, 0.6); text("prices"); time.sleep(1.5); shot("v7-found"); click(1385, 66, 1.0)
    click(380, 200, 1.0, right=True); shot("v8-menu"); key(0x1B)
    # From here on things are done for real, and git itself says whether they were.
    def until(what, good, secs=8):
        t = time.time()
        while time.time() - t < secs:
            if good(): return
            time.sleep(0.2)
        shot("v-failed-" + re.sub("[^a-z]", "", what)[:20]); fails.append(what)
    status = lambda: sorted(git("status", "--porcelain").splitlines())
    key(0x1B); click(1395, 185, 0.5); until("stage all did nothing: %r" % status(), lambda: not any(x[1] != " " for x in status()))
    time.sleep(1.0); shot("v9-staged"); click(1150, 754, 0.4); text("Fares for the last boat"); click(1150, 790, 0.4); text("Two of them went up."); key(0x0D); text("The rest stays."); time.sleep(0.5); shot("v10-written")
    click(1378, 871, 0.5); until("nothing was committed", lambda: git("log", "-1", "--format=%B") == "Fares for the last boat\n\nTwo of them went up.\nThe rest stays."); time.sleep(1.5); shot("v11-committed")
    click(1323, 66, 0.5); until("nothing was pushed", lambda: git("rev-parse", "HEAD") == git("rev-parse", "origin/last-boat"), 12); time.sleep(1.0); shot("v12-pushed")

def git_careful(hwnd, shot, click, text, key):
    """What can lose work: it asks first, "no" changes nothing, and it can be put back."""
    data = os.environ["GUSH_DATA"]; place = os.path.join(data, "ferry")
    if chats: time.sleep(1); return
    git, put = made_up_history(place, os.path.join(data, "server.git")); chats.append(1); git("add", "-A"); git("commit", "-qm", "Everything so far")
    def until(what, good, secs=8):
        t = time.time()
        while time.time() - t < secs:
            if good(): time.sleep(0.9); return True
            time.sleep(0.2)
        shot("w-failed-" + re.sub("[^a-z]", "", what)[:20]); fails.append(what)
    at = lambda: git("rev-parse", "HEAD"); names = lambda: git("branch", "--format=%(refname:short)").split()
    def menu(y, row): click(380, y, 0.7, right=True); click(430, y + 20 + 33 * row, 0.8)
    text("hello"); key(0x0D, 2.5); click(-162, 22, 1.5); click(-24, 61, 1.8); shot("w1-start"); was = at()
    menu(169, 1); until("the merge didn't happen", lambda: len(git("log", "-1", "--format=%P").split()) == 2); shot("w2-merged")
    click(-76, -50, 0.5); until("it wasn't put back", lambda: at() == was); shot("w3-put-back")
    # A branch with work nobody else has: no first, and then yes.
    git("checkout", "-qb", "night"); put("night.txt", "late\n"); git("add", "-A"); git("commit", "-qm", "Night boats"); git("checkout", "-q", "last-boat"); time.sleep(5.5); shot("w4-night")
    row = 138 + 31 * git("for-each-ref", "--sort=-committerdate", "--format=%(refname:short)", "refs/heads").split().index("night")
    menu(row, 7); time.sleep(0.8); shot("w5-sure"); "night" in names() or fails.append("deleted without asking")
    click(1310, 124, 1.2); "night" in names() or fails.append("no deleted it all the same")
    menu(row, 7); click(1384, 124, 0.5); until("yes didn't delete it", lambda: "night" not in names())
    # The same line changed on both sides.
    lines = lambda w: "".join("line %d%s\n" % (i, w if i == 20 else "") for i in range(1, 41))
    git("checkout", "-qb", "clash"); put("fares.txt", lines(" theirs")); git("commit", "-qam", "Theirs"); git("checkout", "-q", "last-boat"); put("fares.txt", lines(" mine")); git("commit", "-qam", "Mine"); time.sleep(5.5)
    row = 138 + 31 * git("for-each-ref", "--sort=-committerdate", "--format=%(refname:short)", "refs/heads").split().index("clash"); before = at()
    menu(row, 1); until("the merge didn't stop", lambda: os.path.exists(os.path.join(place, ".git", "MERGE_HEAD"))); time.sleep(1.0); shot("w6-stopped")
    # "Stop" puts everything back as it was. Then the same conflict for each of the three answers.
    halfway = lambda: os.path.exists(os.path.join(place, ".git", "MERGE_HEAD")); fares = lambda: open(os.path.join(place, "fares.txt"), encoding="utf-8").read()
    click(976, 170, 1.2); shot("w7-stop-sure")
    if halfway(): click(976, 170, 0.8)
    until("stopping didn't put it back", lambda: not halfway() and at() == before); shot("w8-stopped-back")
    for name, x, want in (("mine", 1115, ["line 20 mine"]), ("theirs", 1215, ["line 20 theirs"]), ("both", 1315, ["line 20 mine", "line 20 theirs"])):
        subprocess.run(["git", "merge", "-q", "clash"], cwd=place, capture_output=True); until("no conflict to answer", halfway); time.sleep(5.0); shot("w9-before-" + name)
        click(x, 172, 0.6); until("keeping " + name, lambda: "<<<<" not in fares() and [l for l in fares().splitlines() if l.startswith("line 20")] == want); shot("w9-" + name)
        if name == "both": click(972, 170, 0.5); until("the merge didn't finish", lambda: not halfway() and git("log", "-1", "--format=%P").split()[:1] == [before] and len(git("log", "-1", "--format=%P").split()) == 2); shot("w9-finished"); break
        git("merge", "--abort"); git("reset", "-q", "--hard", before); time.sleep(6.0)

def changes(shot, click, text, key):
    place = os.path.join(os.environ["GUSH_DATA"], "ferry"); server = os.path.join(os.environ["GUSH_DATA"], "server.git")
    git = lambda *a: subprocess.run(["git", *a], cwd=place, capture_output=True, text=True, encoding="utf-8").stdout.strip()
    put = lambda n, t: open(os.path.join(place, n), "w", encoding="utf-8", newline="\n").write(t)
    # The list of files: the part of the picture under the branch, on the right of a window that is 1440 wide.
    side = lambda data: b"".join(data[(y * 1440 + 990) * 4:(y * 1440 + 1430) * 4] for y in range(80, 190))
    def wait(what, test, secs=15):
        t = time.time()
        while time.time() - t < secs:
            if test(): return
            time.sleep(0.2)
        fails.append(what)
    if chats: chats.append(1); time.sleep(2); shot("g9-back-again"); return
    chats.append(1); git("init", "-q", "-b", "main"); git("config", "user.email", "check@example.com"); git("config", "user.name", "Check"); git("init", "-q", "--bare", server); git("remote", "add", "origin", server)
    put("fares.txt", "".join("line %d\n" % i for i in range(1, 30))); git("add", "-A"); git("commit", "-qm", "Fares")
    text("count 3 10"); key(0x0D, 2.5); shot("g1-nothing-changed")
    put("fares.txt", "".join("line %d%s\n" % (i, " changed" if i in (4, 20) else "") for i in range(1, 31))); put("new file.txt", "one\ntwo\n"); put("secret.txt", "keep out\n")
    text("count 2 10"); key(0x0D, 3.5); shot("g2-counts"); click(-162, 22, 1.5); shot("g3-open"); click(-300, 134, 1.2); shot("g4-lines"); click(-300, 134, 0.8)
    # The list is by name. The first two get staged, each from its menu, and the last one stays out.
    for n in ("fares.txt", "new file.txt"):
        y = 134 if n == "fares.txt" else 212
        click(1100, y, 0.8, right=True); shot("g4-menu"); click(1140, y + 20, 0.5); wait(n + " wasn't staged", lambda: any(x[0] in "MA" and n in x for x in subprocess.run(["git", "status", "--porcelain"], cwd=place, capture_output=True, text=True).stdout.splitlines()), 6); time.sleep(1.0)
    shot("g5-left-out"); click(1180, 754, 0.4); text("Night fares"); click(1378, 871, 0.5); wait("nothing was committed", lambda: git("log", "--format=%s", "-1") == "Night fares")
    time.sleep(1.5); shot("g6-committed"); git("show", "--name-only", "--format=", "HEAD") == "fares.txt\nnew file.txt" or fails.append("the commit has " + git("show", "--name-only", "--format=", "HEAD"))
    git("status", "--short") == "?? secret.txt" or fails.append("what's left is " + git("status", "--short"))
    click(1380, 61, 0.5); wait("nothing was pushed", lambda: git("rev-parse", "HEAD") == git("rev-parse", "origin/main")); time.sleep(1.5); pushed = side(shot("g7-pushed"))
    git("status", "--short") == "?? secret.txt" or fails.append("the file that was left out is gone from the list: " + git("status", "--short"))
    # A person's own change turns up by itself, and so does one that's gone again.
    put("fares.txt", "line 1\n"); time.sleep(7); own = side(shot("g8-own-change")); pushed != own or fails.append("a person's own change didn't turn up")
    os.remove(os.path.join(place, "secret.txt")); git("checkout", "-q", "fares.txt"); time.sleep(7); gone = side(shot("g8b-gone")); gone not in (own, pushed) or fails.append("a change that's gone is still listed")

def shift(hwnd, vk): held(hwnd, vk, (0x10, 0xA0))
def sizes(hwnd, shot, click):
    """Ctrl with plus, minus and 0 change how large everything is. The window itself stays as large as it was. Then another app icon."""
    path = os.path.join(os.environ["GUSH_DATA"], "settings.json"); saved = lambda k: json.load(open(path, encoding="utf-8"))[k]
    u.SendMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]; u.SendMessageW.restype = c.c_void_p
    def edge(): r = w.RECT(); u.GetWindowRect(hwnd, c.byref(r)); return r.left, r.top, r.right, r.bottom
    icon = lambda: u.SendMessageW(hwnd, 0x7F, 1, 0)
    was, first, seen = edge(), icon(), shot("size-100")
    for name, vk, times, want in (("size-130", 0xBB, 3, 130), ("size-back", 0x30, 1, 100), ("size-80", 0xBD, 4, 80), ("size-160", 0xBB, 9, 160)):
        for _ in range(times): held(hwnd, vk); time.sleep(0.25)
        time.sleep(0.5); now = shot(name)
        if saved("size") != want: fails.append("%s: the size is %s" % (name, saved("size")))
        if edge() != was: fails.append("%s: the window went from %s to %s" % (name, was, edge()))
        if (now == seen) != (want == 100) and want != 100: fails.append(name + ": nothing changed")
    held(hwnd, 0x30); time.sleep(0.4); held(hwnd, 0xBC); time.sleep(0.8); shot("size-settings"); click(700, 676, 1.0); shot("size-icon")
    print("the icon is", saved("icon"), "and the window's own", "changed" if icon() != first else "did not change")
    if saved("icon") == "Blood" or icon() == first: fails.append("the app icon didn't change")

def pointed(hwnd, x, y, look):
    """The pointer at a place. The real one isn't in this window, so Windows says at once that it left, unless a button is held: pressed on nothing first."""
    at = lambda x, y: (y << 16) | x
    u.PostMessageW(hwnd, 0x201, 1, at(900, 700)); time.sleep(0.1); u.PostMessageW(hwnd, 0x200, 1, at(x, y)); time.sleep(0.4); data = look()
    u.PostMessageW(hwnd, 0x200, 1, at(900, 700)); time.sleep(0.05); u.PostMessageW(hwnd, 0x202, 0, at(900, 700)); time.sleep(0.2); return data

def fast(hwnd, shot, text, key):
    """An answer that comes faster than the chat can glide is followed to its end, until someone scrolls up."""
    if chats: return
    chats.append(1)
    def middle(data): return data[len(data) // 4:len(data) * 3 // 5]
    text("paragraphs 150 30"); key(0x0D, 2.0); a = shot("v1-coming"); time.sleep(6); b = shot("v2-done")
    middle(a) == middle(b) and fails.append("it stopped following")
    wheel(hwnd, 860, 400, -30); middle(b) == middle(shot("v3-the-end")) or fails.append("it wasn't at the end")
    text("paragraphs 150 30"); key(0x0D, 1.5); wheel(hwnd, 860, 400, 12); time.sleep(0.6); a = shot("v4-reading"); time.sleep(1.0)
    middle(a) == middle(shot("v5-still-reading")) or fails.append("it followed while someone was reading further up")

def streaming(shot, text, key):
    """What an answer costs while it comes in, a few words at a time, with the chat gliding along."""
    if chats: return
    chats.append(1); text("paragraphs 400 60"); key(0x0D, 3.0); shot("s1-coming"); costs("while it answers", 6)
    other = u.CreateWindowExW(0, "STATIC", "other", 0x10CF0000, 1000, 600, 300, 200, None, None, None, None); mine, theirs = k.GetCurrentThreadId(), started[3]; u.AttachThreadInput(mine, theirs, True); u.SetFocus(other); u.AttachThreadInput(mine, theirs, False)
    costs("and behind another window", 6); u.DestroyWindow(other)

def costs(what, secs):
    def used(): t = [w.FILETIME() for _ in range(4)]; k.GetProcessTimes(started[0], *map(c.byref, t)); return sum((f.dwHighDateTime << 32 | f.dwLowDateTime) / 1e7 for f in t[2:])
    a, t0 = used(), time.time()
    ask = "(Get-Counter '\\GPU Engine(pid_%d_*)\\Utilization Percentage' -SampleInterval %d -MaxSamples 1 -ErrorAction SilentlyContinue).CounterSamples | Measure-Object CookedValue -Maximum | %% Maximum" % (started[1], secs)
    gpu = subprocess.run(["powershell", "-NoProfile", "-Command", ask], capture_output=True, text=True).stdout.strip() or "0"
    took = time.time() - t0; print("  %s: %.1f%% of one core, graphics card %.1f%%" % (what, (used() - a) / took * 100, float(gpu)), flush=True)

def telling(hwnd, shot, click, text, key):
    """A message is told to an agent that works, with the button on it."""
    if chats: return
    chats.append(1)
    said = lambda: "".join(re.findall(r'"more":"([^"]*)"', "".join(open(os.path.join(r, n), encoding="utf-8").read() for r, _, ns in os.walk(os.path.join(os.environ["GUSH_DATA"], "threads")) for n in ns if n == "history.jsonl")))
    text("count 400 30"); key(0x0D, 2.0); text("also this"); key(0x0D, 0.8); shot("w1-waits"); "heard" in said() and fails.append("it was told without asking")
    click(*TELL, 1.5); shot("w2-told"); "(heard also this)" in said() or fails.append("it didn't hear it: " + said()[-200:])
    time.sleep(11); shot("w3-done"); "w400" in said() or fails.append("it didn't go on: " + said()[-200:])

TELL = (1068, 812)

def wheel(hwnd, x, y, notches):
    """Turns the wheel over a place in the window. These messages count from the screen's corner."""
    p = w.POINT(x, y); u.ClientToScreen(hwnd, c.byref(p))
    for _ in range(abs(notches)): u.PostMessageW(hwnd, 0x20A, (120 if notches > 0 else 0xFF88) << 16, (p.y << 16) | (p.x & 0xFFFF)); time.sleep(0.05)
    time.sleep(0.5)

def let_go(hwnd, paths, x, y, shot=None):
    """A real drag from another program, let go at a place in the window. Windows asks where the pointer is, so the window
    is moved under it instead: this desktop is hidden, and nobody's pointer is touched. Runs in a program of its own."""
    r = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "drag_files.py"), DESK[0], str(hwnd), str(x), str(y)] + paths, stdout=subprocess.PIPE, text=True)
    time.sleep(1.2); shot and shot()
    said = r.communicate(timeout=20)[0].strip(); print("  the drag ended with", said); time.sleep(0.8); return said

def pasting(hwnd, shot, click, text, key):
    """Pastes a picture, a little text and a lot of it. What's pasted comes from a file, never from anyone's clipboard."""
    from PIL import Image
    if chats: return
    chats.append(1); pic = os.path.join(data_folder(), "shot.png"); Image.new("RGB", (700, 400), (60, 90, 200)).save(pic)
    def paste(what): open(os.environ["GUSH_PASTE_FROM"], "w", encoding="utf-8", newline="\n").write(what); held(hwnd, 0x56); time.sleep(0.8)
    paste(pic); paste("what's in it? "); paste("tide table\n" * 4000); shot("v1-pasted"); key(0x0D, 2.5); shot("v2-sent")
    sent = "".join(open(os.path.join(r, "history.jsonl"), encoding="utf-8").read() for r, _, n in os.walk(data_folder()) if "history.jsonl" in n)
    for x in ("shot.png", "what's in it?", "Pasted text.txt"): x in sent or fails.append("didn't go along: " + x)
    len(sent) < 30000 or fails.append("the long text went in the message itself")
    kept = [os.path.join(r, f) for r, _, n in os.walk(os.path.join(data_folder(), "pasted")) for f in n]; [os.path.getsize(f) for f in kept] == [44000] or fails.append("kept: %r" % kept)

def small_things(hwnd, shot, click, hover, text, key):
    """The button to the newest message, earlier messages with the Up arrow, and another name for a thread."""
    desk = lambda: (time.sleep(0.7), json.load(open(os.path.join(data_folder(), "desk.json"), encoding="utf-8"))["threads"][0])[1]
    def expects(what, got, want): got == want or fails.append("%s: %r, not %r" % (what, got, want))
    if chats: shot("g9-back-again"); return
    chats.append(1); text("first one"); key(0x0D, 2.0); text("count 10 200"); key(0x0D, 0.1)
    other = u.CreateWindowExW(0, "STATIC", "other", 0x10CF0000, 1000, 600, 300, 200, None, None, None, None); mine, theirs = k.GetCurrentThreadId(), started[3]
    def front(h): u.AttachThreadInput(mine, theirs, True); u.SetFocus(h); u.AttachThreadInput(mine, theirs, False)
    front(other); time.sleep(3.0); front(hwnd); u.DestroyWindow(other); text("count 900 0"); key(0x0D, 3.0)
    # Another window was in front, so the system would have been told.
    told = os.environ["GUSH_TELL_TO"]; told = open(told, encoding="utf-8").read() if os.path.exists(told) else ""; "first one: Done in" in told or fails.append("the system wasn't told: %r" % told)
    a = shot("g1-at-the-end"); wheel(hwnd, 860, 400, 9); b = shot("g2-away"); click(866, 806, 1.2); z = shot("g3-back")
    a == b and fails.append("it didn't scroll"); a[1440*4*60:1440*4*760] == z[1440*4*60:1440*4*760] or fails.append("the button didn't go back to the end")
    key(0x26, 0.3); expects("Up", desk()["draft"], "count 900 0"); key(0x26, 0.3); expects("Up twice", desk()["draft"], "count 10 200"); shot("g4-earlier")
    key(0x28, 0.2); key(0x28, 0.3); expects("Down", desk()["draft"], "")
    # What a real mouse would be on: 1 is Gush, 2 is the bar that drags the window.
    def under(x, y):
        p = w.POINT(int(x * SC[0]), int(y * SC[0])); u.ClientToScreen(hwnd, c.byref(p)); return u.SendMessageW(hwnd, 0x84, 0, (p.y << 16) | (p.x & 0xFFFF))
    expects("the name and what's beside it", (under(340, 22), under(700, 22)), (1, 2))
    hover(340, 22); shot("g5-title"); click(340, 22, 0.6); shot("g6-naming"); held(hwnd, 0x41); text("Tide tables"); key(0x0D, 0.8); shot("g7-named")
    text("typed after"); expects("the box has the keys again", desk()["draft"], "typed after")
    said = json.load(open(os.path.join(data_folder(), "list.json"), encoding="utf-8")); "Tide tables" in json.dumps(said) or fails.append("the engine doesn't have the new name")

def the_side(hwnd, pi, shot, click, drag, hover, text, key):
    """The sidebar gets wider and narrower, collapses and opens again, shows a card for a project, and a computer gets another name."""
    data = data_folder(); kept = lambda: json.load(open(os.path.join(data, "settings.json"), encoding="utf-8")).get("side", {})
    def expects(what, got, want): got == want or fails.append("%s: %r, not %r" % (what, got, want))
    def other(a, b, x0, y0, x1, y1): return sum(1 for y in range(y0, y1, 2) for x in range(x0, x1, 2) if any(abs(a[(y * 1440 + x) * 4 + i] - b[(y * 1440 + x) * 4 + i]) > 30 for i in range(3))) * 4
    if chats:
        expects("still collapsed after a new start", kept().get("narrow"), True); z = shot("s9-back-again"); return
    chats.append(1); text("count 200 60"); key(0x0D, 1.5); a = shot("s1-usual")
    drag(292, 400, 380, 400); expects("dragged wider", kept(), {"width": 380, "narrow": False}); shot("s2-wide")
    drag(380, 400, 1200, 400); expects("no wider than it goes", kept().get("width"), 440); drag(440, 400, 200, 400); expects("no narrower than it goes", kept().get("width"), 232); shot("s3-least")
    click(232, 500, 0.06); click(232, 500, 0.7); expects("two presses", kept(), {"width": 292, "narrow": False}); b = shot("s4-usual-again")
    # The same but for what moves by itself. The picture and the names are where they were.
    off = other(a, b, 60, 0, 290, 44); off < 700 or fails.append("the top isn't as it was: %d" % off)
    held(hwnd, 0x42); time.sleep(0.6); expects("the keys", kept().get("narrow"), True); n = shot("s5-narrow")
    # Without a real mouse Windows says at once that it left, but not while a button is held: so that's pressed where nothing is.
    put = lambda m, b, x, y: (u.PostMessageW(hwnd, m, b, (y << 16) | x), time.sleep(0.06)); put(0x200, 0, 32, 600); put(0x201, 1, 32, 600)
    def on(x, y, name): put(0x200, 1, x - 1, y); put(0x200, 1, x, y); time.sleep(0.3); return shot(name)
    m = on(32, 202, "s6-card"); other(n, m, 80, 190, 350, 260) > 400 or fails.append("no card came")
    m2 = on(200, 246, "s6b-on-the-card"); other(n, m2, 80, 190, 350, 230) > 200 or fails.append("the card didn't stay")
    on(900, 600, "s6c-leaving"); put(0x202, 0, 900, 600); m3 = shot("s6c-card-gone"); other(n, m3, 80, 190, 350, 260) < 200 or fails.append("the card stayed")
    click(32, 22, 0.7); expects("its button opens it", kept().get("narrow"), False); click(32, 22, 0.7); expects("and collapses it at the same spot", kept().get("narrow"), True)
    drag(64, 400, 330, 400); expects("dragged open", kept(), {"width": 330, "narrow": False}); drag(330, 400, 40, 400); expects("dragged shut", kept(), {"width": 330, "narrow": True}); time.sleep(0.4)
    # What dragging takes, and that the window keeps up with it.
    held(hwnd, 0x42); time.sleep(0.6); at = lambda x: (400 << 16) | x
    def spent(): t = [w.FILETIME() for _ in range(4)]; k.GetProcessTimes(pi.p, *map(c.byref, t)); return sum((q.dwHighDateTime << 32 | q.dwLowDateTime) / 1e7 for q in t[2:])
    q = spent(); time.sleep(2); rest = (spent() - q) / 2
    u.PostMessageW(hwnd, 0x200, 0, at(330)); time.sleep(0.1); u.PostMessageW(hwnd, 0x201, 1, at(330)); q, t0, n_ = spent(), time.time(), 0
    while time.time() - t0 < 3: n_ += 1; u.PostMessageW(hwnd, 0x200, 1, at(int(336 + 90 * math.sin(n_ / 12)))); time.sleep(0.016)
    wide = (spent() - q) / 3; u.PostMessageW(hwnd, 0x202, 0, at(330)); time.sleep(0.6); print("    of one core: at rest with an agent working %.1f %%, while dragging %.1f %%" % (rest * 100, wide * 100))
    held(hwnd, 0x42); time.sleep(0.6)
    # A computer's other name: from its page, kept by its engine.
    click(32, -58, 1.0); shot("s7-computers"); click(385, 85, 0.5); shot("s7b-naming"); held(hwnd, 0x41); text("Desk by the window"); key(0x0D, 0.8); shot("s8-named")
    expects("the engine has the name", json.load(open(os.path.join(data, "computer.json"), encoding="utf-8")).get("name"), "Desk by the window")
    click(385, 85, 0.5); text(" and more"); key(0x1B, 0.5); expects("Escape", json.load(open(os.path.join(data, "computer.json"), encoding="utf-8")).get("name"), "Desk by the window")

def looks(hwnd, shot, click, text, key):
    """Something moves while an agent works, whether or not the window is used, and a computer keeps the icon it's given."""
    data = data_folder()
    if chats:
        time.sleep(1.5); click(150, -26, 1.0); shot("i6-back-again"); return
    chats.append(1); text("count 300 40"); key(0x0D, 1.5); row = lambda b: b"".join(b[(y * 1440 + 8) * 4:(y * 1440 + 60) * 4] for y in range(100, 132))
    def leave():
        """Another window gets the keys, beside the one that's watched."""
        other = u.CreateWindowExW(0, "STATIC", "other", 0x10CF0000, 1000, 600, 300, 200, None, None, None, None); mine, theirs = k.GetCurrentThreadId(), started[3]
        u.AttachThreadInput(mine, theirs, True); u.SetForegroundWindow(other); u.SetActiveWindow(other); u.SetFocus(other); u.AttachThreadInput(mine, theirs, False); return other
    other = None
    for name in ("used", "only seen"):
        if name != "used": other = leave()
        time.sleep(0.4); seen = {row(shot("i1-%s-%d" % (name[:4], i))) for i in range(6)}; print("  working, %s: %d of 6 differ" % (name, len(seen))); len(seen) >= 4 or fails.append("nothing moves while it's " + name)
    u.DestroyWindow(other)
    # The icon is as large as it's shown: nothing has to be made to fit.
    class Info(c.Structure): _fields_ = [("icon", w.BOOL), ("x", w.DWORD), ("y", w.DWORD), ("mask", w.HANDLE), ("colour", w.HANDLE)]
    def size(which):
        u.SendMessageW.restype = c.c_void_p; h = u.SendMessageW(hwnd, 0x7F, which, 0); i = Info(); b = c.create_string_buffer(32); u.GetIconInfo(c.c_void_p(h), c.byref(i)); g.GetObjectW(w.HANDLE(i.colour), 32, b); return struct.unpack("<ii", b.raw[4:12])
    k_ = u.GetDpiForWindow(hwnd) / 96; got = (size(0), size(1)); print("  icons", got); got == ((round(16 * k_),) * 2, (round(24 * k_),) * 2) or fails.append("the icons are %r" % (got,))
    click(150, -26, 1.0); shot("i2-computers"); click(435, 95, 0.8); shot("i3-open"); click(481, 259, 1.0); shot("i4-tower")
    kept = json.load(open(os.path.join(data, "computer.json"), encoding="utf-8")); (kept["icon"], kept["system"]) == ("pc-tower", "windows") or fails.append("the engine keeps %r" % kept)
    time.sleep(0.5); own = json.load(open(os.path.join(data, "looks.json"), encoding="utf-8")); own[0]["look"] == kept or fails.append("the window keeps %r" % own)

def finding(hwnd, shot, click, text, key):
    """Finds words in a long chat: with keys, from the newest back, and what's found can be copied."""
    copy = os.environ["GUSH_COPY_TO"]
    if chats: return
    chats.append(1); text("the ferry is late"); key(0x0D, 2.0); text("count 900 0"); key(0x0D, 3.0); a = shot("h1-long")
    held(hwnd, 0x46); time.sleep(0.5); shot("h2-open"); text("w12"); shot("h3-many"); held(hwnd, 0x41); text("FERRY"); time.sleep(0.8); b = shot("h4-found")
    a[1440*4*300:1440*4*700] == b[1440*4*300:1440*4*700] and fails.append("it didn't scroll to what it found")
    key(0x0D, 0.8); shot("h5-older"); held(hwnd, 0x43); time.sleep(0.5); got = open(copy, encoding="utf-8").read() if os.path.exists(copy) else ""
    got.lower() in ("ferry", "") or fails.append("copied %r" % got)
    key(0x1B, 0.5); shot("h6-shut"); text("typed after"); time.sleep(0.8)
    draft = json.load(open(os.path.join(data_folder(), "desk.json"), encoding="utf-8"))["threads"][0]["draft"]; draft == "typed after" or fails.append("the box doesn't have the keys: %r" % draft)

seen = []
def same(hwnd, shot, click, drag, text, key):
    """A long chat where only what's near is drawn has to look and act exactly like one that's drawn as a whole."""
    copy = os.environ["GUSH_COPY_TO"]; mine = []; n = len(seen); seen.append(mine); time.sleep(1.5)
    def look(name, wait=0.9): time.sleep(wait); d = shot(name); mine.append((name, hashlib.sha256(b"".join(d[(y * 1440 + 300) * 4:(y * 1440 + 1400) * 4] for y in range(56, 700))).hexdigest()[:12]))
    def took(name):
        held(hwnd, 0x43); time.sleep(0.5); mine.append((name, open(copy, encoding="utf-8").read() if os.path.exists(copy) else "")); os.path.exists(copy) and os.remove(copy)
    look("end"); wheel(hwnd, 860, 400, 3); look("up"); wheel(hwnd, 860, 400, 60); look("far"); drag(420, 200, 1000, 560); look("selected"); took("copied"); key(0x1B, 0.3)
    wheel(hwnd, 860, 400, 200); look("further"); click(640, 300, 0.4); look("pressed"); wheel(hwnd, 860, 400, -90); look("down")
    held(hwnd, 0x46); time.sleep(0.4); text("Question 7:"); look("found", 1.5); took("found words"); text(" "); held(hwnd, 0x41); text("Question 93"); look("found-far", 1.5); key(0x0D, 0.5); key(0x1B, 0.5); look("shut")
    click(866, 806, 1.5); look("end-again")

def dropping(hwnd, shot, click, text, key):
    from PIL import Image
    place = os.path.join(data_folder(), "ferry"); chats.append(1)
    if len(chats) > 1: time.sleep(2.5); shot("p9-back-again"); return
    a, b = os.path.join(place, "a.png"), os.path.join(place, "a plan ü.txt"); Image.new("RGB", (900, 500), (200, 60, 60)).save(a); open(b, "w").write("x")
    time.sleep(2.5); shot("p1-new")
    said = let_go(hwnd, [a, b], 800, 600, lambda: shot("p2-over")); shot("p3-dropped"); said == "copied" or fails.append("the drop wasn't taken: " + said)
    text("look a.png"); key(0x0D, 2.5); shot("p4-looked")
    # What it saw stays, whatever becomes of the file.
    lines = [json.loads(l) for r, _, n in os.walk(data_folder()) if "history.jsonl" in n for l in open(os.path.join(r, "history.jsonl"), encoding="utf-8")]
    sent = json.dumps(lines); ("a plan \\u00fc.txt" in sent and "a.png" in sent) or fails.append("the files didn't go with the message")
    kept = re.findall(r'"picture": "(\d+-900x500)"', sent); kept or fails.append("no copy of the picture was kept")
    Image.new("RGB", (900, 500), (40, 160, 60)).save(a); Image.new("RGB", (64, 64), (250, 180, 40)).save(os.path.join(place, "logo.png")); text("look a.png a.png"); key(0x0D, 3.5); shot("p5-again")
    seen = shot("p5b-logo"); seen.count(bytes((40, 180, 250))) > 200 or fails.append("the project's new logo doesn't show by itself")
    click(420, 300, 0.8); shot("p6-pressed"); key(0x1B, 0.5)

def left_over(hwnd, text):
    """The old window is gone before the new one took its place, as when someone closes it. The new one leaves, and starts nothing."""
    if chats: return
    chats.append(1); data = os.environ["GUSH_DATA"]; os.makedirs(os.path.join(data, "updates"), exist_ok=True)
    open(os.path.join(data, "updates", "updates.json"), "w").write('{"now":"9.9.1"}'); root = os.path.join(data, "takeover"); t = time.time(); there = []
    def running():
        ask = "Get-CimInstance Win32_Process -Filter \"Name='%s'\" | %% { if ($_.CommandLine -like '*%s*') { $_.ProcessId } }" % (os.path.basename(exe), os.path.basename(data))
        return subprocess.run(["powershell", "-NoProfile", "-Command", ask], capture_output=True, text=True).stdout.split()
    # It says something is typed, so the old one waits with the new one ready.
    while time.time() - t < 25 and not there: u.PostMessageW(hwnd, 0x102, ord("a"), 1) if os.path.isdir(root) and os.listdir(root) else None; time.sleep(0.05); there = [f for f in (os.listdir(root) if os.path.isdir(root) else []) if os.path.exists(os.path.join(root, f, "ready")) and os.path.exists(os.path.join(root, f, "beat"))]
    if not there: fails.append("no new window got ready"); return
    waits = running(); k.TerminateProcess(started[0], 1); print("    waiting:", waits); len(waits) == 1 or fails.append("%d windows were waiting" % len(waits))
    time.sleep(28); now = running(); now and fails.append("still there: %s" % now); os.listdir(root) and fails.append("left behind: %s" % os.listdir(root))

def swapping(desk, hwnd, use, shot, click, text, key):
    """A newer Gush is in place. The new window comes exactly over the old one, with everything that was on screen."""
    if chats: return
    chats.append(1); dwm = c.WinDLL("dwmapi"); data = os.environ["GUSH_DATA"]; log = []
    def expects(what, got, want): got == want or fails.append("%s: %r, not %r" % (what, got, want))
    def pid_of(h): p = w.DWORD(); u.GetWindowThreadProcessId(c.c_void_p(h), c.byref(p)); return p.value
    def rect(h): r = w.RECT(); u.GetWindowRect(c.c_void_p(h), c.byref(r)); return r.left, r.top, r.right, r.bottom
    def ours():
        got = []
        def look(h, _):
            name = c.create_unicode_buffer(64); u.GetWindowTextW(c.c_void_p(h), name, 64); hid = w.DWORD()
            if name.value == "Gush" and u.IsWindowVisible(h): dwm.DwmGetWindowAttribute(c.c_void_p(h), 14, c.byref(hid), 4); got.append((h, bool(hid.value & 1)))
            return True
        u.EnumDesktopWindows(desk, c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)(look), 0); return got
    def swap(n, secs=30, busy=None):
        """Says that version `n` is in place, and watches what's on the desktop until the old window is gone."""
        nonlocal hwnd
        old, seen, t0 = hwnd, [], time.time(); os.makedirs(os.path.join(data, "updates"), exist_ok=True)
        open(os.path.join(data, "updates", "updates.json"), "w").write('{"now":"%s"}' % n)
        while time.time() - t0 < secs:
            now = ours(); state = tuple(sorted(("old" if h == old else "new", hid) for h, hid in now))
            if not seen or seen[-1][1] != state: seen.append((round(time.time() - t0, 3), state))
            if now and all(h != old for h, _ in now): break
            if busy: busy()
            time.sleep(0.002)
        in_sight = [[a for a, hid in st if not hid] for _, st in seen]
        print("   ", n, seen)
        if not all(in_sight): fails.append(n + ": for a moment there was no window")
        new = [h for h, _ in ours() if h != old]
        if not new: fails.append(n + ": no new window came"); return False
        hwnd = new[0]; use(hwnd); return True
    click(200, 60, 0.4) if False else None
    text("hello"); key(0x0D, 2.5); text("not sent yet, and more"); [key(0x25, 0.05) for _ in range(4)]
    u.SetWindowPos(c.c_void_p(hwnd), None, 90, 70, 1500, 1000, 0x14); time.sleep(0.8)
    was, before, first = rect(hwnd), shot("w1-before"), pid_of(hwnd)
    if not swap("9.9.1"): return
    expects("the place", rect(hwnd), was); after = shot("w2-after")
    off = sum(1 for i in range(0, len(before), 4 * 7) if abs(before[i] - after[i]) > 24) / (len(before) / 28); print("    different: %.3f %%" % (off * 100))
    if off > 0.004: fails.append("the window looks different after the swap: %.2f %%" % (off * 100))
    if pid_of(hwnd) == first: fails.append("it's still the old program")
    # The cursor was four letters from the end.
    text("X"); time.sleep(0.8); draft = [t.get("draft") for t in json.load(open(os.path.join(data, "desk.json"), encoding="utf-8"))["threads"]]; expects("typing goes on where it was", draft, ["not sent yet, and Xmore"])
    key(0x0D, 2.5); shot("w3-sent")
    # While someone types, it waits.
    n = [0]
    def typing(): n[0] += 1; n[0] % 60 or u.PostMessageW(hwnd, 0x102, ord("a"), 1)
    old = hwnd; os.path.exists(os.path.join(data, "updates")) and open(os.path.join(data, "updates", "updates.json"), "w").write('{"now":"9.9.2"}')
    t = time.time()
    while time.time() - t < 8: typing(); time.sleep(0.004)
    if any(h != old for h, _ in ours()): fails.append("it swapped while someone was typing")
    u.ShowWindow(c.c_void_p(hwnd), 3); time.sleep(0.8); full = rect(hwnd)
    if swap("9.9.3"): expects("still filling the screen", (rect(hwnd), bool(u.IsZoomed(c.c_void_p(hwnd)))), (full, True)); time.sleep(0.4)
    u.ShowWindow(c.c_void_p(hwnd), 9); time.sleep(0.5); expects("and its own size after that", rect(hwnd), was)
    u.ShowWindow(c.c_void_p(hwnd), 6); time.sleep(0.8)
    if swap("9.9.4"): expects("still put away", bool(u.IsIconic(c.c_void_p(hwnd))), True)
    u.ShowWindow(c.c_void_p(hwnd), 9); time.sleep(0.6); expects("and back where it was", rect(hwnd), was); shot("w4-last")
    # The page with computers, open and left again.
    u.GetClientRect(c.c_void_p(hwnd), c.byref(size := w.RECT())); click(70, size.bottom - 27, 1.0); shot("w5-computers")
    if swap("9.9.5", 15): time.sleep(0.5); shot("w6-still-computers"); click(130, 115, 1.0); shot("w7-thread"); swap("9.9.6", 15)
    left = os.listdir(os.path.join(data, "takeover")) if os.path.isdir(os.path.join(data, "takeover")) else []; expects("nothing left behind", left, [])

def held(hwnd, vk, by=(0x11, 0xA2)):
    """A key pressed with Ctrl held, for this window only: the state set here is its own thread's, not the keyboard's."""
    mine, theirs = k.GetCurrentThreadId(), u.GetWindowThreadProcessId(c.c_void_p(hwnd), None); u.AttachThreadInput(mine, theirs, True); keys = (c.c_ubyte * 256)()
    u.GetKeyboardState(keys); keys[by[0]] = keys[by[1]] = 0x80; u.SetKeyboardState(keys)
    u.PostMessageW(hwnd, 0x100, vk, 1); time.sleep(0.15); u.PostMessageW(hwnd, 0x101, vk, 0xC0000001 - (1 << 32)); time.sleep(0.05)
    keys[by[0]] = keys[by[1]] = 0; u.SetKeyboardState(keys); u.AttachThreadInput(mine, theirs, False)

def system_box(desk, secs):
    """The system's own window for choosing a folder or a file, as soon as it's open and settled."""
    box = []
    def look(h, _):
        name = c.create_unicode_buffer(64); u.GetClassNameW(h, name, 64)
        if name.value == "#32770" and u.IsWindowVisible(h): box.append(h)
        return True
    began = time.time()
    while not box and time.time() - began < secs: time.sleep(0.4); u.EnumDesktopWindows(desk, c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)(look), 0)
    time.sleep(1.2); return box, look
def fill_box(box, path, field):
    """Puts a path in it and presses its button. `field` is the number of the line to type in."""
    u.FindWindowExW.restype = w.HWND; u.FindWindowExW.argtypes = [w.HWND, w.HWND, w.LPCWSTR, w.LPCWSTR]
    kids = []
    def child(h, _):
        name = c.create_unicode_buffer(64); u.GetClassNameW(h, name, 64); kids.append((h, name.value, u.GetDlgCtrlID(h))); return True
    u.SetActiveWindow.argtypes = [w.HWND]; u.GetWindowThreadProcessId.argtypes = [w.HWND, c.c_void_p]; u.EnumChildWindows.argtypes = [w.HWND, c.c_void_p, w.LPARAM]; u.GetDlgCtrlID.argtypes = [w.HWND]
    u.EnumChildWindows(box[0], c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)(child), 0)
    name = [x[0] for x in kids if x[2] == field and x[1] == "Edit"][0]; press = [x[0] for x in kids if x[1] == "Button" and x[2] == 1][0]; open_still = lambda: u.IsWindowVisible(box[0])
    # A click counts only in the active window, and nothing on a hidden desktop is active by itself.
    mine, theirs = k.GetCurrentThreadId(), u.GetWindowThreadProcessId(box[0], None); u.AttachThreadInput(mine, theirs, True); u.SetActiveWindow(box[0]); u.SetFocus(name); u.AttachThreadInput(mine, theirs, False)
    for ch in path: u.PostMessageW(name, 0x102, ord(ch), 1)
    time.sleep(0.6)
    for way, go in (("Enter", lambda: (u.PostMessageW(name, 0x100, 0x0D, 1), u.PostMessageW(name, 0x101, 0x0D, 1))), ("a click", lambda: u.PostMessageW(press, 0xF5, 0, 0)), ("its command", lambda: u.PostMessageW(box[0], 0x111, 1, press))):
        if open_still(): go(); time.sleep(1.5); print("  after", way, "the system's window is", "open" if open_still() else "closed")
    if open_still(): u.PostMessageW(box[0], 0x10, 0, 0); fails.append("the system's window didn't take the path")
def project_menu(desk, hwnd, shot, click, text, key):
    if chats: return
    chats.append(1); time.sleep(1.2); data = os.environ["GUSH_DATA"]; project = lambda: json.load(open(os.path.join(data, "desk.json"), encoding="utf-8"))["projects"][0]
    def expects(what, got, want): got == want or fails.append("%s: %r, not %r" % (what, got, want))
    mine = os.path.join(data, "my own.png"); png(mine, 300, 300, bytes((40, 90, 230, 255)) * 90000); words = os.path.join(data, "words.png"); open(words, "w").write("only words, whatever it is called")
    shot("q0-start")
    click(*ROW, 0.8, True); shot("q1-menu"); click(ROW[0] + 60, ROW[1] + 54, 0.6); shot("q2-rename")
    held(hwnd, 0x41); time.sleep(.2); text("Night ferry"); key(0x0D, 1.2); expects("the name", project()["name"], "Night ferry")
    for path, good in ((words, False), (mine, True)):
        click(*ROW, 0.6, True); click(ROW[0] + 60, ROW[1] + 87, 1.0); box, _ = system_box(desk, 15)
        if not box: fails.append("the system's file window didn't open"); return
        fill_box(box, path, 1148); time.sleep(1.5); shot("q3-own-picture" if good else "q3-not-a-picture"); expects("a picture is kept", bool(project().get("picture")), good)
        if not good: key(0x1B, 0.5)
    os.remove(mine); expects("its copy", os.path.dirname(project()["picture"]).endswith("pictures") and os.path.isfile(project()["picture"]), True)
    click(*ROW, 0.6, True); shot("q4-menu-again"); click(ROW[0] + 60, ROW[1] + 153, 1.0); shot("q5-letters"); expects("letters", project()["picture"], "letters")
    text("count 2 10"); key(0x0D, 2.0); shot("q6-a-thread"); click(*ROW, 0.6, True); shot("q7-menu-with-a-thread"); last = ROW[1] + 153
    # Removing it takes two clicks. Its chat is kept, and adding it again brings it back.
    click(ROW[0] + 60, last, 0.6); shot("q8-sure"); expects("not on the first click", bool(project().get("out")), False); click(ROW[0] + 60, last, 1.5); shot("q9-removed"); expects("removed", project()["out"], True)
    expects("its thread is kept", [t["closed"] for t in json.load(open(os.path.join(data, "desk.json"), encoding="utf-8"))["threads"]], [True])
    text(project()["folder"]); time.sleep(1); key(0x0D, 1.5); shot("q10-back"); expects("back again", project()["out"], False)
ROW = (100, 72)
def folders(desk, hwnd, shot, click, hover, text, key):
    home = os.environ["USERPROFILE"]; read = lambda n: json.load(open(os.path.join(os.environ["GUSH_DATA"], n), encoding="utf-8"))
    names = lambda: sorted(p["name"] for p in read("desk.json")["projects"])
    def has(want, what): got = names(); got == want or fails.append("%s: the list is %s" % (what, got))
    said = lambda: "".join(open(os.path.join(r, n), encoding="utf-8").read() for r, _, ns in os.walk(os.path.join(os.environ["GUSH_DATA"], "threads")) for n in ns if n == "history.jsonl")
    if chats:
        chats.append(1); time.sleep(1.5); shot("p9-back-again"); has(["alpha", "beta", "delta", "elsewhere", "gamma", "one", "three", "two"], "after opening again"); return
    chats.append(1); time.sleep(1.2); shot("p1-offered"); text("a"); key(0x28); shot("p1b-arrow"); pointed(hwnd, 800, 246, lambda: shot("p1c-pointer")); click(800, 173); key(0x08, 0.6); click(1148, 293, 2.0); shot("p2-added"); has(["alpha", "beta"], "after Add all")
    os.makedirs(os.path.join(home, "projects", "gamma", ".git"))
    # The system's window: put a folder in it and press its button.
    click(1110, 173, 1.0); box, look = system_box(desk, 15)
    if not box: fails.append("the system's folder window didn't open")
    else:
        fill_box(box, os.path.join(home, "elsewhere"), 1152)
        time.sleep(1.0); shot("p3-chosen"); has(["alpha", "beta", "elsewhere", "gamma"], "after choosing a folder")
        # Closing it without choosing changes nothing, and it can be opened again.
        click(100, 141, 0.8); click(1110, 173, 1.0); box, look = system_box(desk, 15)
        if box: u.PostMessageW(box[0], 0x10, 0, 0); time.sleep(1.5)
        else: fails.append("the folder window didn't open a second time")
        shot("p3b-closed-it"); has(["alpha", "beta", "elsewhere", "gamma"], "after closing the folder window")
        # Projects that are in the list already have their logos on this page too.
        click(800, 173, 0.3); text("a"); time.sleep(0.4); shot("p3e-known"); key(0x08, 0.6)
        click(100, 99, 0.8)
    # A folder that holds many: it asks, and takes them all as one line.
    for n in ("one", "two", "three"): os.makedirs(os.path.join(home, "sites", n, ".git"))
    click(100, 141, 0.8); click(1110, 173, 1.0); box, look = system_box(desk, 15)
    if not box: fails.append("the folder window didn't open for a folder of many")
    else:
        fill_box(box, os.path.join(home, "sites"), 1152); time.sleep(1.0); shot("p3c-holds-many"); has(["alpha", "beta", "elsewhere", "gamma"], "before saying which")
        click(1145, 247, 1.5); shot("p3d-one-line"); has(["alpha", "beta", "elsewhere", "gamma", "one", "three", "two"], "after Add all")
        s = json.load(open(os.path.join(os.environ["GUSH_DATA"], "settings.json"), encoding="utf-8"))["sources"]; len(s) == 2 or fails.append("the sources are %s" % s)
        s = [x for x in s if "sites" in x["folder"]]; s or fails.append("the folder of many isn't a source"); click(100, 99, 0.8)
    text("count 3 10"); key(0x0D, 2.0); shot("p4-a-thread"); held(hwnd, 0x57); time.sleep(1.2); shot("p6-closed")
    [t["closed"] for t in read("desk.json")["threads"]] == [True] or fails.append("the thread wasn't closed")
    click(238, 22, 0.6); text("count"); shot("p7-search"); key(0x0D, 1.0); text("count 5 10"); key(0x0D, 2.5); shot("p8-goes-on")
    [t["closed"] for t in read("desk.json")["threads"]] == [False] or fails.append("the thread didn't come back"); "w5" in said() or fails.append("the closed thread's agent didn't start again")
    t = time.time()
    os.makedirs(os.path.join(home, "projects", "delta", ".git"))
    while "delta" not in names() and time.time() - t < 25: time.sleep(0.5)
    print("  a new project turned up after %.0f s" % (time.time() - t)); has(["alpha", "beta", "delta", "elsewhere", "gamma", "one", "three", "two"], "after making a project")

def motion(frames, click, text, key):
    """Everything that opens, closes or changes has to pass through in-between pictures on the way."""
    def moves(name, act, box):
        seen = frames(act, box); size = seen.pop(); first, last = seen[0], seen[-1]
        between = len(set(f for f in seen if f != first and f != last))
        print("%-34s %3d frames, %2d in between" % (name, len(seen), between))
        # Six moments side by side, so the movement can be looked at and not only counted.
        w1, h1 = size; moving = [f for i, f in enumerate(seen) if i == 0 or f != seen[i - 1]]
        pick = [moving[i * (len(moving) - 1) // 5] for i in range(6)]
        rows = b"".join(b"".join(f[y * w1 * 4:(y + 1) * w1 * 4] for f in pick) for y in range(h1))
        png(os.path.join(out, "move-" + name.replace(" ", "-").replace(":", "").replace(",", "") + ".png"), w1 * 6, h1, rows)
        if first == last: fails.append(name + ": nothing changed")
        elif between < 3: fails.append(name + " snaps")
        time.sleep(0.25)
    go = lambda *a: (lambda: click(*a, 0))
    talk, side, left, middle = (320, 60, 900, 480), (-440, 46, -20, 560), (34, 170, 240, 520), (430, 150, 1000, 640)
    click(100, 224); time.sleep(0.6)      # A quiet thread, so the only movement is what's being tested.
    moves("another thread", go(100, 359), talk)
    click(100, 204); time.sleep(0.6)
    moves("steps open", go(700, 160), (500, 150, 1200, 420)); moves("steps close", go(700, 160), (500, 150, 1200, 420))
    moves("project folds", go(60, 160), left); moves("project unfolds", go(60, 160), left)
    moves("right side opens", go(-162, 22), side)
    moves("tab: files", go(-341, 22), side); moves("folder opens", go(-400, 104), side)
    moves("tab: site", go(-293, 22), side); moves("environment", go(-352, 64), side)
    moves("deploy asked", go(-406, 222), side)
    moves("right side closes", go(-162, 22), side)
    moves("menu opens", go(1119, -41), (790, 560, 1240, 840)); moves("menu closes", lambda: key(0x1B, 0), (790, 560, 1240, 840))
    moves("search opens", go(238, 22), middle); moves("search closes", lambda: key(0x1B, 0), middle)
    moves("new thread page", go(268, 22), (430, 300, 1100, 620)); moves("back to a thread", go(100, 359), (320, 60, 900, 640))
    moves("thread beside another", lambda: click(100, 392, 0, right=True), (700, 60, 1300, 640)); moves("beside, closed", go(-198, 22), (700, 60, 1300, 640))
    click(100, 100); time.sleep(0.6); moves("agent answered: talk", go(1199, -162), (490, 680, 1240, 890)); click(100, 359); time.sleep(0.6)
    click(100, 100); time.sleep(0.6); click(-162, 22); click(-409, 22); time.sleep(0.5); moves("commit", go(-50, -30), (-440, 46, -20, -10))

def saved():
    p = os.path.join(os.environ["GUSH_DATA"], "settings.json"); return open(p, encoding="utf-8").read() if os.path.exists(p) else ""

def cost(shot):
    """Processor time of one core, and the busiest part of the graphics card, over ten seconds with the window
    in use, then with another window in front. A thread that's working moves its own line all the time, so
    --idle starts the window without one: what's left is the theme. Both Gush's own first thread
    and the whole program are given: the difference is nearly all the graphics driver's own threads."""
    def used():
        t = [w.FILETIME() for _ in range(4)]; k.GetThreadTimes(started[2], *map(c.byref, t)); own = sum((f.dwHighDateTime << 32 | f.dwLowDateTime) / 1e7 for f in t[2:])
        k.GetProcessTimes(started[0], *map(c.byref, t)); return own, sum((f.dwHighDateTime << 32 | f.dwLowDateTime) / 1e7 for f in t[2:])
    def measure(what):
        a, t0 = used(), time.time()
        ask = "(Get-Counter '\\GPU Engine(pid_%d_*)\\Utilization Percentage' -SampleInterval 5 -MaxSamples 2 -ErrorAction SilentlyContinue).CounterSamples | Group-Object InstanceName | %% { ($_.Group | Measure-Object CookedValue -Average).Average } | Sort-Object -Descending | Select-Object -First 1" % started[1]
        gpu = subprocess.run(["powershell", "-NoProfile", "-Command", ask], capture_output=True, text=True).stdout.strip() or "0"
        b, took = used(), (time.time() - t0) / 100
        print("  %-23s of one core: own thread %.2f%%, whole program %.2f%%; graphics card %.2f%%" % (what, (b[0] - a[0]) / took, (b[1] - a[1]) / took, float(gpu)), flush=True)
    time.sleep(1); a = shot("rest"); time.sleep(1.5); b = shot("rest-later"); print("  the scene moves:", a != b)
    measure("in use"); other = u.CreateWindowExW(0, "STATIC", "other", 0x10CF0000, 50, 50, 300, 200, None, None, None, None); mine, theirs = k.GetCurrentThreadId(), started[3]; u.AttachThreadInput(mine, theirs, True); u.SetFocus(other); u.AttachThreadInput(mine, theirs, False); time.sleep(1); a = shot("away"); time.sleep(1.5); b = shot("away-later"); print("  moves while away:", a != b); measure("another window in front"); u.DestroyWindow(other)

def all_themes(shot, click, key, W):
    """Three times through every theme, and dark and light in between. Every one with a scene has to show it each time."""
    names = re.findall(r'name: "([^"]+)"(, scene)?', open("app/themes.blood", encoding="utf-8").read()); grey = names.pop(); names.insert(0, grey)
    key(0x0D, 0.6); key(0x0D, 0.6); click(268, -26, 0.8); shot("t0-settings")
    for turn in range(3):
        for i, (name, scenic) in enumerate(names):
            # Two groups, each with its name above it, and Blood first in the second.
            j = i if i < 6 else 0 if name == "Blood" else i - 5
            click(588 + 126 * (j % 4), (234 if i < 6 else 454) + 92 * (j // 4), 0.12 if turn == 1 else 0.45)
            if turn == 1: continue
            d = shot("t%d-%s" % (turn, name.replace(" ", "-").lower())); px = lambda x, y: (int(y * W / 1440) * W + int(x * W / 1440)) * 4
            strip = [d[px(x, y):px(x, y) + 3] for y in range(48, 92, 4) for x in range(8, 284, 4)]
            if scenic and len(set(strip)) < 12: fails.append("%s, turn %d: its scene is gone" % (name, turn + 1))
        click(1063 if turn != 1 else 1130, 110, 0.6)

def light(data): return sum(data[i] for i in range(0, len(data), 4 * 1009)) / (len(data) // (4 * 1009) + 1)

u.CreateWindowExW.restype = w.HWND; u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [c.c_int] * 4 + [w.HWND, w.HMENU, w.HANDLE, c.c_void_p]
u.SetFocus.argtypes = [w.HWND]; u.DestroyWindow.argtypes = [w.HWND]
if "--chat" in sys.argv:
    # Gush looks for its engine beside itself, so a copy sits beside a copy of the pretend agent's engine.
    here = os.path.dirname(exe); beside = os.path.join(out, "programs"); os.makedirs(beside, exist_ok=True)
    c.cdll.msvcrt._wputenv("GUSH_ASSETS=" + os.path.abspath("assets")); os.environ["GUSH_ASSETS"] = os.path.abspath("assets")
    engine = shutil.copy(os.path.join(here, "gush.exe" if real else "gush-standin.exe"), os.path.join(beside, "gush.exe")); exe = shutil.copy(exe, beside)
    if real:
        # A real agent gets no more than it needs: nobody's keys are passed on, but for the one Pi reads for OpenRouter.
        need = "PATH PATHEXT SYSTEMROOT SYSTEMDRIVE WINDIR COMSPEC TEMP TMP USERPROFILE HOMEDRIVE HOMEPATH APPDATA LOCALAPPDATA PROGRAMDATA PROGRAMFILES PROGRAMFILES(X86) PROGRAMW6432 USERNAME USERDOMAIN COMPUTERNAME NUMBER_OF_PROCESSORS PROCESSOR_ARCHITECTURE OS PUBLIC HOME GUSH_ASSETS".split()
        for n in list(os.environ):
            if n.upper() not in need and not (real == "Pi" and n.upper() == "OPENROUTER_API_KEY" and "openrouter/" in " ".join(sys.argv)): c.cdll.msvcrt._wputenv(n + "="); del os.environ[n]
    c.cdll.msvcrt._wputenv("PATH=" + here + ";" + os.environ["PATH"]); os.environ["PATH"] = here + ";" + os.environ["PATH"]
if "--same" in sys.argv:
    # Both at the same time, each with its own window.
    whole = "--whole" in sys.argv; other = None if whole else subprocess.Popen([sys.executable] + sys.argv[:2] + [out + "-whole", "--same", "--whole"])
    more[:] = ["--idle", "--long"] + (["--whole"] if whole else []); t = threading.Thread(target=work); t.start(); t.join()
    if whole: json.dump([seen[0], fails], open(os.path.join(out, "seen.json"), "w")); sys.exit(bool(fails))
    other.wait(); theirs, bad = json.load(open(os.path.join(out + "-whole", "seen.json"))); fails += bad
    for (name, a), (_, b) in zip(seen[0], theirs): a == b or fails.append("%s isn't the same: %r, %r" % (name, a[:80], b[:80]))
    copied = dict(seen[0]); "Both people" in copied["copied"] or fails.append("nothing was copied")
    len(seen[0]) == len(theirs) > 12 or fails.append("it didn't get to the end"); len(set(a for _, a in seen[0])) > 10 or fails.append("too little moved")
    print("compared", len(seen[0]), seen[0]); print("FAILED: " + "; ".join(fails) if fails else "all good"); sys.exit(bool(fails))
themes = [a for a in sys.argv[4:] if a not in ("--busy", "--long")] if "--cost" in sys.argv else [None]
for theme in themes:
    if theme: print(theme); more[:] = ["--theme", theme] + ([] if "--busy" in sys.argv else ["--idle"]) + (["--long"] if "--long" in sys.argv else [])
    t = threading.Thread(target=work); t.start(); t.join()
if "--chat" in sys.argv:
    t = threading.Thread(target=work); t.start(); t.join()
    print("engine", subprocess.run([engine, "engine", "stop"], capture_output=True, text=True).stdout.strip())
print("FAILED: " + "; ".join(fails) if fails else "all good"); sys.exit(bool(fails))
