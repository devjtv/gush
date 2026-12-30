"""Drags files onto a window on a hidden desktop, the way another program does, and lets go. For live_check.py."""
import ctypes as c, ctypes.wintypes as w, sys, time

desk, hwnd, x, y, paths = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5:]
u, ole, sh = c.windll.user32, c.windll.ole32, c.windll.shell32
u.OpenDesktopW.restype = w.HANDLE; u.SetThreadDesktop.argtypes = [w.HANDLE]; u.SetWindowPos.argtypes = [w.HWND, w.HWND] + [c.c_int] * 4 + [w.UINT]
u.ClientToScreen.argtypes = [w.HWND, c.c_void_p]; u.WindowFromPoint.argtypes = [w.POINT]; u.WindowFromPoint.restype = w.HWND
u.SetProcessDpiAwarenessContext(c.c_void_p(-4))
if not u.SetThreadDesktop(u.OpenDesktopW(desk, 0, False, 0x10000000)): sys.exit(print("no desktop"))
ole.OleInitialize(None)

def under():
    """Puts the window so that the place in it is where the pointer is."""
    p, o, r = w.POINT(), w.POINT(x, y), w.RECT()
    u.GetCursorPos(c.byref(p)); u.ClientToScreen(w.HWND(hwnd), c.byref(o)); u.GetWindowRect(w.HWND(hwnd), c.byref(r))
    if (o.x, o.y) != (p.x, p.y): u.SetWindowPos(hwnd, None, r.left + p.x - o.x, r.top + p.y - o.y, 0, 0, 0x15)

ids = []
sh.ILFindLastID.restype = c.c_void_p; sh.ILFindLastID.argtypes = [c.c_void_p]; sh.ILClone.restype = c.c_void_p; sh.ILClone.argtypes = [c.c_void_p]; sh.ILRemoveLastID.argtypes = [c.c_void_p]
for p in paths:
    one = c.c_void_p(); sh.SHParseDisplayName(c.c_wchar_p(p), None, c.byref(one), 0, None); ids.append(one.value)
folder = sh.ILClone(ids[0]); sh.ILRemoveLastID(folder)
kids = (c.c_void_p * len(ids))(*[sh.ILFindLastID(i) for i in ids])
IID = (c.c_ubyte * 16)(0x0E, 1, 0, 0, 0, 0, 0, 0, 0xC0, 0, 0, 0, 0, 0, 0, 0x46)
what = c.c_void_p(); sh.SHCreateDataObject.argtypes = [c.c_void_p, w.UINT, c.c_void_p, c.c_void_p, c.c_void_p, c.c_void_p]
sh.SHCreateDataObject(folder, len(ids), kids, None, IID, c.byref(what))

began = time.time()
F = c.WINFUNCTYPE
def go_on(me, escaped, keys):
    under(); return 0x40100 if time.time() - began > 2.5 else 0
calls = [F(c.c_long, c.c_void_p, c.c_void_p, c.POINTER(c.c_void_p))(lambda me, k, out: (out.__setitem__(0, me), 0)[1]), F(c.c_ulong, c.c_void_p)(lambda me: 2), F(c.c_ulong, c.c_void_p)(lambda me: 1),
         F(c.c_long, c.c_void_p, w.BOOL, w.DWORD)(go_on), F(c.c_long, c.c_void_p, w.DWORD)(lambda me, e: 0x40102)]
table = (c.c_void_p * 5)(*[c.cast(f, c.c_void_p).value for f in calls]); source = c.pointer(c.c_void_p(c.addressof(table)))
under(); did = w.DWORD()
# The loop only looks round when something happens, as it does when a mouse moves.
me = c.windll.kernel32.GetCurrentThreadId()
import threading
def nudge():
    u.SetThreadDesktop(u.OpenDesktopW(desk, 0, False, 0x10000000))
    while time.time() - began < 4: u.PostThreadMessageW(me, 0x200, 0, 0); time.sleep(0.03)
threading.Thread(target=nudge, daemon=True).start()
ole.DoDragDrop.argtypes = [c.c_void_p, c.c_void_p, w.DWORD, c.c_void_p]
said = ole.DoDragDrop(what, source, 5, c.byref(did)) & 0xFFFFFFFF
print("copied" if said == 0x40100 and did.value == 1 else "%#x, effect %d" % (said, did.value))
