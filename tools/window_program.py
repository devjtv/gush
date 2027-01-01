"""Marks a Windows program as one with windows, so that starting it opens no terminal. Blood can't say that itself yet.

    python tools/window_program.py out/gush-window.exe            marks it
    python tools/window_program.py out/gush-window.exe --check    only says whether it is, for a release
"""
import struct, sys
WINDOW, CONSOLE = 2, 3
def main(path, check):
    with open(path, "rb" if check else "r+b") as f:
        head = f.read(4096)
        if head[:2] != b"MZ": sys.exit(path + " isn't a Windows program")
        pe = struct.unpack_from("<I", head, 0x3C)[0]
        if head[pe:pe + 4] != b"PE\0\0" or struct.unpack_from("<H", head, pe + 24)[0] != 0x20B: sys.exit(path + " isn't a 64-bit Windows program")
        at = pe + 24 + 68; now = struct.unpack_from("<H", head, at)[0]
        if check: sys.exit(0 if now == WINDOW else path + " would open a terminal when it starts")
        if now not in (WINDOW, CONSOLE): sys.exit("%s is marked as %d, which is neither" % (path, now))
        f.seek(at); f.write(struct.pack("<H", WINDOW))
main(sys.argv[1], "--check" in sys.argv)
