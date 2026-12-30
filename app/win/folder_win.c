// Windows' own window for choosing a folder or a file, and opening web pages in your browser. Both run on a thread of
// their own, so Gush keeps drawing.
#include <windows.h>
#include <objbase.h>
#include <shellapi.h>
#include <shobjidl_core.h>
#include <stdlib.h>
#include <stddef.h>
#include <stdint.h>

enum { NOTHING, OPEN, CHOSEN, CLOSED };
static volatile LONG state = NOTHING;
static wchar_t *chosen = NULL;
static BOOL wants_file = FALSE;

static const GUID DIALOG = { 0xdc1c5a9c, 0xe88a, 0x4dde, { 0xa5, 0xa1, 0x60, 0xf8, 0x2a, 0x20, 0xae, 0xf7 } };
static const GUID DIALOG_KIND = { 0xd57c7288, 0xd4ad, 0x4768, { 0xbe, 0x02, 0x9d, 0x96, 0x95, 0x32, 0xd9, 0x60 } };

static DWORD WINAPI show(void *owner) {
    LONG end = CLOSED;
    IFileOpenDialog *box = NULL;
    IShellItem *item = NULL;
    DWORD how = 0;
    if (SUCCEEDED(CoInitializeEx(NULL, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE))) {
        if (SUCCEEDED(CoCreateInstance(&DIALOG, NULL, CLSCTX_INPROC_SERVER, &DIALOG_KIND, (void **)&box))
            && SUCCEEDED(box->lpVtbl->GetOptions(box, &how))
            && SUCCEEDED(box->lpVtbl->SetOptions(box, how | (wants_file ? FOS_FILEMUSTEXIST : FOS_PICKFOLDERS) | FOS_FORCEFILESYSTEM | FOS_NOCHANGEDIR | FOS_PATHMUSTEXIST))) {
            box->lpVtbl->SetTitle(box, wants_file ? L"Choose a file" : L"Choose a folder");
            if (SUCCEEDED(box->lpVtbl->Show(box, (HWND)owner)) && SUCCEEDED(box->lpVtbl->GetResult(box, &item))
                && SUCCEEDED(item->lpVtbl->GetDisplayName(item, SIGDN_FILESYSPATH, &chosen)) && chosen != NULL) end = CHOSEN;
        }
        if (item != NULL) item->lpVtbl->Release(item);
        if (box != NULL) box->lpVtbl->Release(box);
        CoUninitialize();
    }
    InterlockedExchange(&state, end);
    return 0;
}

static void open_box(void *owner, BOOL file) {
    if (InterlockedCompareExchange(&state, OPEN, NOTHING) != NOTHING) return;
    wants_file = file;
    HANDLE thread = CreateThread(NULL, 0, show, owner, 0, NULL);
    if (thread == NULL) { InterlockedExchange(&state, CLOSED); return; }
    CloseHandle(thread);
}

// Opens it over `owner`. Only one can be open at a time.
void gush_choose_folder(void *owner) { open_box(owner, FALSE); }
void gush_choose_file(void *owner) { open_box(owner, TRUE); }

// 0 while it's open, 1 when nothing was chosen, otherwise the length of the path in `out` plus 1.
uint64_t gush_chosen_folder(uint8_t *out, size_t room) {
    LONG now = InterlockedCompareExchange(&state, OPEN, OPEN);
    if (now == OPEN) return 0;
    int n = 0;
    if (now == CHOSEN) {
        n = WideCharToMultiByte(CP_UTF8, 0, chosen, -1, (char *)out, (int)room, NULL, NULL);
        CoTaskMemFree(chosen);
        chosen = NULL;
    }
    InterlockedExchange(&state, NOTHING);
    return n > 1 ? (uint64_t)n : 1;
}

static DWORD WINAPI go(void *page) {
    if (SUCCEEDED(CoInitializeEx(NULL, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE))) {
        ShellExecuteW(NULL, L"open", (wchar_t *)page, NULL, NULL, SW_SHOWNORMAL);
        CoUninitialize();
    }
    free(page);
    return 0;
}

// The caller has made sure that it's a web address: this would just as well start a program.
void gush_open_page(const uint8_t *text, size_t len) {
    if (len == 0 || len > 4000) return;
    wchar_t *page = calloc(len + 1, sizeof(wchar_t));
    if (page == NULL) return;
    if (MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, (const char *)text, (int)len, page, (int)len) == 0) { free(page); return; }
    HANDLE thread = CreateThread(NULL, 0, go, page, 0, NULL);
    if (thread == NULL) { free(page); return; }
    CloseHandle(thread);
}

uint64_t blood_ui_set_ui_scale(uint64_t host, uint64_t scale_milli);

// Draws everything larger or smaller. That makes the window grow too, so it's put back to the size it had.
void gush_scale(uint64_t host, void *window, uint32_t milli) {
    RECT at;
    BOOL known = window != NULL && GetWindowRect((HWND)window, &at);
    (void)blood_ui_set_ui_scale(host, milli);
    if (known) SetWindowPos((HWND)window, NULL, at.left, at.top, at.right - at.left, at.bottom - at.top, SWP_NOZORDER | SWP_NOACTIVATE);
}

// 1 when some of the window is in sight: not put away, and not all behind others. A few places in it say enough.
uint32_t gush_seen(void *window) {
    HWND own = (HWND)window;
    RECT at;
    if (own == NULL || !IsWindowVisible(own) || IsIconic(own) || !GetWindowRect(own, &at)) return 0;
    LONG w = at.right - at.left, h = at.bottom - at.top;
    for (int y = 1; y <= 5; y += 2) for (int x = 1; x <= 5; x += 2) {
        POINT p = { at.left + w * x / 6, at.top + h * y / 6 };
        HWND there = WindowFromPoint(p);
        if (there != NULL && GetAncestor(there, GA_ROOT) == own) return 1;
    }
    return 0;
}

uint32_t gush_dpi(void *window) { UINT dpi = window != NULL ? GetDpiForWindow((HWND)window) : 0; return dpi < 48 ? 96 : dpi; }

static HICON icon_of(const uint8_t *rgba, size_t len, uint32_t n) {
    if (n == 0 || n > 256 || len != (size_t)n * n * 4) return NULL;
    BITMAPINFO how = { .bmiHeader = { .biSize = sizeof(BITMAPINFOHEADER), .biWidth = (LONG)n, .biHeight = -(LONG)n, .biPlanes = 1, .biBitCount = 32, .biCompression = BI_RGB } };
    uint8_t *to = NULL;
    HBITMAP colour = CreateDIBSection(NULL, &how, DIB_RGB_COLORS, (void **)&to, NULL, 0), mask = CreateBitmap((int)n, (int)n, 1, 1, NULL);
    HICON made = NULL;
    if (colour != NULL && mask != NULL) {
        for (size_t i = 0; i < len; i += 4) { to[i] = rgba[i + 2]; to[i + 1] = rgba[i + 1]; to[i + 2] = rgba[i]; to[i + 3] = rgba[i + 3]; }
        ICONINFO what = { .fIcon = TRUE, .hbmMask = mask, .hbmColor = colour };
        made = CreateIconIndirect(&what);
    }
    if (colour != NULL) DeleteObject(colour);
    if (mask != NULL) DeleteObject(mask);
    return made;
}

// The window's icon in the two sizes that are shown. Windows makes one that isn't the right size fit, and that looks rough.
uint32_t gush_icon(void *window, const uint8_t *few, size_t few_n, uint32_t few_px, const uint8_t *big, size_t big_n, uint32_t big_px) {
    static HICON had[2];
    if (window == NULL) return 0;
    HICON now[2] = { icon_of(few, few_n, few_px), icon_of(big, big_n, big_px) };
    if (now[0] == NULL || now[1] == NULL) { for (int i = 0; i < 2; i++) if (now[i] != NULL) DestroyIcon(now[i]); return 0; }
    SendMessageW((HWND)window, WM_SETICON, ICON_SMALL, (LPARAM)now[0]);
    SendMessageW((HWND)window, WM_SETICON, ICON_BIG, (LPARAM)now[1]);
    for (int i = 0; i < 2; i++) { if (had[i] != NULL) DestroyIcon(had[i]); had[i] = now[i]; }
    return 1;
}
