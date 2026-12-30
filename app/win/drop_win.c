// Files dragged onto the window from another program. Windows calls all of this on the window's own thread, while it
// waits for messages, and Gush asks what's going on each time round.
#include <windows.h>
#include <ole2.h>
#include <shellapi.h>
#include <shlobj_core.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static struct { HWND window; int over, landed, takes; POINT at; UINT n; char *paths; size_t len; } drag;
// Draws the picture of what's being dragged under the pointer, as other windows do.
static IDropTargetHelper *helper = NULL;

static const GUID HELPER = { 0x4657278a, 0x411b, 0x11d2, { 0x83, 0x9a, 0x00, 0xc0, 0x4f, 0xd9, 0x18, 0xd0 } };
static const GUID HELPER_KIND = { 0x4657278b, 0x411b, 0x11d2, { 0x83, 0x9a, 0x00, 0xc0, 0x4f, 0xd9, 0x18, 0xd0 } };
static const GUID UNKNOWN_KIND = { 0x00000000, 0, 0, { 0xc0, 0, 0, 0, 0, 0, 0, 0x46 } };
static const GUID TARGET_KIND = { 0x00000122, 0, 0, { 0xc0, 0, 0, 0, 0, 0, 0, 0x46 } };

static FORMATETC files_format(void) { FORMATETC f = { CF_HDROP, NULL, DVASPECT_CONTENT, -1, TYMED_HGLOBAL }; return f; }

static UINT files_in(IDataObject *what) {
    FORMATETC f = files_format();
    STGMEDIUM m;
    if (FAILED(what->lpVtbl->GetData(what, &f, &m))) return 0;
    UINT n = DragQueryFileW((HDROP)m.hGlobal, 0xFFFFFFFF, NULL, 0);
    ReleaseStgMedium(&m);
    return n;
}

// Keeps the paths, one to a line.
static void take(IDataObject *what) {
    FORMATETC f = files_format();
    STGMEDIUM m;
    free(drag.paths);
    drag.paths = NULL;
    drag.len = 0;
    if (FAILED(what->lpVtbl->GetData(what, &f, &m))) return;
    HDROP all = (HDROP)m.hGlobal;
    UINT n = DragQueryFileW(all, 0xFFFFFFFF, NULL, 0);
    for (UINT i = 0; i < n; i++) {
        UINT wide = DragQueryFileW(all, i, NULL, 0) + 1;
        wchar_t *path = calloc(wide, sizeof(wchar_t));
        if (path == NULL) break;
        DragQueryFileW(all, i, path, wide);
        int bytes = WideCharToMultiByte(CP_UTF8, 0, path, -1, NULL, 0, NULL, NULL);
        char *more = bytes > 1 ? realloc(drag.paths, drag.len + (size_t)bytes) : NULL;
        if (more != NULL) {
            drag.paths = more;
            WideCharToMultiByte(CP_UTF8, 0, path, -1, more + drag.len, bytes, NULL, NULL);
            drag.len += (size_t)bytes;
            more[drag.len - 1] = '\n';
        }
        free(path);
    }
    ReleaseStgMedium(&m);
}

static DWORD answer(DWORD offered) { return drag.n > 0 && drag.takes && (offered & (DROPEFFECT_COPY | DROPEFFECT_LINK)) ? ((offered & DROPEFFECT_COPY) ? DROPEFFECT_COPY : DROPEFFECT_LINK) : DROPEFFECT_NONE; }

static void note(POINTL at) { drag.at.x = at.x; drag.at.y = at.y; ScreenToClient(drag.window, &drag.at); }

static HRESULT STDMETHODCALLTYPE ask(IDropTarget *me, REFIID kind, void **out) {
    if (IsEqualGUID(kind, &UNKNOWN_KIND) || IsEqualGUID(kind, &TARGET_KIND)) { *out = me; return S_OK; }
    *out = NULL;
    return E_NOINTERFACE;
}
// There's one, for as long as the window is open.
static ULONG STDMETHODCALLTYPE hold(IDropTarget *me) { (void)me; return 2; }
static ULONG STDMETHODCALLTYPE let_go(IDropTarget *me) { (void)me; return 1; }

static HRESULT STDMETHODCALLTYPE enter(IDropTarget *me, IDataObject *what, DWORD keys, POINTL at, DWORD *effect) {
    (void)me; (void)keys;
    note(at);
    drag.n = files_in(what);
    drag.over = drag.n > 0;
    // Where it is gets known on the next turn, so it's welcome until then.
    drag.takes = 1;
    *effect = answer(*effect);
    if (helper != NULL) { POINT p = { at.x, at.y }; helper->lpVtbl->DragEnter(helper, drag.window, what, &p, *effect); }
    return S_OK;
}
static HRESULT STDMETHODCALLTYPE over(IDropTarget *me, DWORD keys, POINTL at, DWORD *effect) {
    (void)me; (void)keys;
    note(at);
    *effect = answer(*effect);
    if (helper != NULL) { POINT p = { at.x, at.y }; helper->lpVtbl->DragOver(helper, &p, *effect); }
    return S_OK;
}
static HRESULT STDMETHODCALLTYPE leave(IDropTarget *me) {
    (void)me;
    drag.over = 0;
    drag.n = 0;
    if (helper != NULL) helper->lpVtbl->DragLeave(helper);
    return S_OK;
}
static HRESULT STDMETHODCALLTYPE drop(IDropTarget *me, IDataObject *what, DWORD keys, POINTL at, DWORD *effect) {
    (void)me; (void)keys;
    note(at);
    *effect = answer(*effect);
    if (helper != NULL) { POINT p = { at.x, at.y }; helper->lpVtbl->Drop(helper, what, &p, *effect); }
    if (*effect != DROPEFFECT_NONE) { take(what); drag.landed = drag.len > 0; }
    drag.over = 0;
    return S_OK;
}

static IDropTargetVtbl calls = { ask, hold, let_go, enter, over, leave, drop };
static IDropTarget target = { &calls };

// 0 for nothing, 1 while files are held over the window, 2 once they were let go. The first call starts listening.
uint32_t gush_drag(void *window, uint32_t *at) {
    if (window != NULL && drag.window != (HWND)window) {
        drag.window = (HWND)window;
        if (SUCCEEDED(OleInitialize(NULL))) {
            if (FAILED(CoCreateInstance(&HELPER, NULL, CLSCTX_INPROC_SERVER, &HELPER_KIND, (void **)&helper))) helper = NULL;
            RegisterDragDrop(drag.window, &target);
        }
    }
    if (!drag.over && !drag.landed) return 0;
    RECT all;
    if (!GetClientRect(drag.window, &all) || all.right <= 0 || all.bottom <= 0) return 0;
    LONG x = drag.at.x < 0 ? 0 : drag.at.x, y = drag.at.y < 0 ? 0 : drag.at.y;
    at[0] = (uint32_t)((int64_t)x * 10000 / all.right);
    at[1] = (uint32_t)((int64_t)y * 10000 / all.bottom);
    at[2] = drag.n;
    return drag.landed ? 2 : 1;
}

// Whether files can be let go where they are now.
void gush_drag_takes(uint32_t yes) { drag.takes = yes != 0; }

// The paths that were let go, one to a line. What doesn't fit is left out whole.
uint64_t gush_dropped(uint8_t *out, size_t room) {
    size_t n = drag.len;
    while (n > room) { n--; while (n > 0 && drag.paths[n - 1] != '\n') n--; }
    if (n > 0) memcpy(out, drag.paths, n);
    free(drag.paths);
    drag.paths = NULL;
    drag.len = 0;
    drag.landed = 0;
    return n;
}
