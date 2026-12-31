// Tells someone through Windows itself, for when Gush isn't in front: a notification, a sound, and the window's button in the
// taskbar. A click on the notification brings the window back, and says which thread it was about.
#define COBJMACROS
#include <windows.h>
#include <mmsystem.h>
#include <roapi.h>
#include <winstring.h>
#include <windows.data.xml.dom.h>
#include <windows.ui.notifications.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define NAME L"Gush"
#define ROOM 4096
enum { SHOW = 1, SOUND = 2, UNSEEN = 4 };

typedef __x_ABI_CWindows_CData_CXml_CDom_CIXmlDocument Xml;
typedef __x_ABI_CWindows_CData_CXml_CDom_CIXmlDocumentIO XmlIn;
typedef __x_ABI_CWindows_CUI_CNotifications_CIToastNotification Toast;
typedef __x_ABI_CWindows_CUI_CNotifications_CIToastNotification2 ToastMore;
typedef __x_ABI_CWindows_CUI_CNotifications_CIToastNotificationFactory Maker;
typedef __x_ABI_CWindows_CUI_CNotifications_CIToastNotificationManagerStatics Manager;
typedef __x_ABI_CWindows_CUI_CNotifications_CIToastNotifier Teller;
typedef __FITypedEventHandler_2_Windows__CUI__CNotifications__CToastNotification_IInspectable Handler;
typedef __FITypedEventHandler_2_Windows__CUI__CNotifications__CToastNotification_IInspectableVtbl HandlerTable;

// From Windows' own headers: no library has them for C.
static const GUID XML_IN = { 0x6cd0e74e, 0xee65, 0x4489, { 0x9e, 0xbf, 0xca, 0x43, 0xe8, 0x7b, 0xa6, 0x37 } };
static const GUID XML = { 0xf7f3a506, 0x1e87, 0x42d6, { 0xbc, 0xfb, 0xb8, 0xc8, 0x09, 0xfa, 0x54, 0x94 } };
static const GUID MAKER = { 0x04124b20, 0x82c6, 0x4229, { 0xb1, 0x09, 0xfd, 0x9e, 0xd4, 0x66, 0x2b, 0x53 } };
static const GUID MANAGER = { 0x50ac103f, 0xd235, 0x4598, { 0xbb, 0xef, 0x98, 0xfe, 0x4d, 0x1a, 0x3a, 0xd4 } };
static const GUID MORE = { 0x9dfb9fd1, 0x143a, 0x490e, { 0x90, 0xbf, 0xb9, 0xfb, 0xa7, 0x13, 0x2d, 0xe7 } };
static const GUID PRESSED = { 0xab54de2d, 0x97d9, 0x5528, { 0xb6, 0xad, 0x10, 0x5a, 0xfe, 0x15, 0x65, 0x30 } };

static SRWLOCK lock = SRWLOCK_INIT;
static char clicked[256];

typedef struct { Handler face; LONG held; HWND window; char thread[256]; } Click;
typedef struct { HWND window; uint32_t how; wchar_t title[512], about[1024], icon[1024]; char thread[256]; } Job;

static HRESULT STDMETHODCALLTYPE ask(Handler *me, REFIID what, void **out) {
    if (IsEqualIID(what, &IID_IUnknown) || IsEqualIID(what, &IID_IAgileObject) || IsEqualIID(what, &PRESSED)) {
        InterlockedIncrement(&((Click *)me)->held); *out = me; return S_OK;
    }
    *out = NULL; return E_NOINTERFACE;
}
static ULONG STDMETHODCALLTYPE hold(Handler *me) { return (ULONG)InterlockedIncrement(&((Click *)me)->held); }
static ULONG STDMETHODCALLTYPE drop(Handler *me) { LONG n = InterlockedDecrement(&((Click *)me)->held); if (n == 0) HeapFree(GetProcessHeap(), 0, me); return (ULONG)n; }
static HRESULT STDMETHODCALLTYPE pressed(Handler *me, __x_ABI_CWindows_CUI_CNotifications_CIToastNotification *from, IInspectable *with) {
    (void)from; (void)with; Click *c = (Click *)me;
    AcquireSRWLockExclusive(&lock); memcpy(clicked, c->thread, sizeof clicked); ReleaseSRWLockExclusive(&lock);
    if (IsIconic(c->window)) ShowWindowAsync(c->window, SW_RESTORE);
    SetForegroundWindow(c->window); PostMessageW(c->window, WM_NULL, 0, 0);
    return S_OK;
}
static HandlerTable table = { ask, hold, drop, pressed };

static HSTRING named(const wchar_t *text) { HSTRING s = NULL; WindowsCreateString(text, (UINT32)wcslen(text), &s); return s; }

// What stands for itself in XML, and nothing that isn't allowed in it.
static size_t put(wchar_t *out, size_t at, size_t room, const wchar_t *text) {
    for (; *text != 0 && at + 8 < room; text++) {
        const wchar_t *as = *text == L'&' ? L"&amp;" : *text == L'<' ? L"&lt;" : *text == L'>' ? L"&gt;" : *text == L'"' ? L"&quot;" : NULL;
        if (as != NULL) { while (*as != 0) out[at++] = *as++; } else out[at++] = *text < 32 ? L' ' : *text;
    }
    out[at] = 0; return at;
}
static size_t add(wchar_t *out, size_t at, size_t room, const wchar_t *text) { while (*text != 0 && at + 1 < room) out[at++] = *text++; out[at] = 0; return at; }

// Windows shows a program's own name and picture only when it knows them.
static void register_name(const wchar_t *icon) {
    HKEY key;
    if (RegCreateKeyExW(HKEY_CURRENT_USER, L"Software\\Classes\\AppUserModelId\\" NAME, 0, NULL, 0, KEY_SET_VALUE, NULL, &key, NULL) != ERROR_SUCCESS) return;
    RegSetValueExW(key, L"DisplayName", 0, REG_SZ, (const BYTE *)NAME, sizeof NAME);
    if (icon[0] != 0) RegSetValueExW(key, L"IconUri", 0, REG_SZ, (const BYTE *)icon, (DWORD)((wcslen(icon) + 1) * sizeof(wchar_t)));
    RegCloseKey(key);
}

static BOOL show(Job *j) {
    static wchar_t text[ROOM * 2];
    size_t n = add(text, 0, ROOM * 2, L"<toast><visual><binding template=\"ToastGeneric\"><text>");
    n = put(text, n, ROOM * 2 - 200, j->title); n = add(text, n, ROOM * 2, L"</text><text>");
    n = put(text, n, ROOM * 2 - 200, j->about); n = add(text, n, ROOM * 2, L"</text></binding></visual><audio ");
    add(text, n, ROOM * 2, (j->how & SOUND) != 0 ? L"src=\"ms-winsoundevent:Notification.Default\"/></toast>" : L"silent=\"true\"/></toast>");
    register_name(j->icon);
    HSTRING words = named(text), id = named(NAME), kind = named(RuntimeClass_Windows_Data_Xml_Dom_XmlDocument), maker = named(RuntimeClass_Windows_UI_Notifications_ToastNotification), manager = named(RuntimeClass_Windows_UI_Notifications_ToastNotificationManager);
    IInspectable *made = NULL; Xml *xml = NULL; XmlIn *in = NULL; Maker *m = NULL; Manager *all = NULL; Teller *teller = NULL; Toast *toast = NULL; ToastMore *more = NULL;
    BOOL good = SUCCEEDED(RoActivateInstance(kind, &made))
        && SUCCEEDED(IInspectable_QueryInterface(made, &XML_IN, (void **)&in)) && SUCCEEDED(in->lpVtbl->LoadXml(in, words))
        && SUCCEEDED(IInspectable_QueryInterface(made, &XML, (void **)&xml))
        && SUCCEEDED(RoGetActivationFactory(maker, &MAKER, (void **)&m)) && SUCCEEDED(m->lpVtbl->CreateToastNotification(m, xml, &toast))
        && SUCCEEDED(RoGetActivationFactory(manager, &MANAGER, (void **)&all)) && SUCCEEDED(all->lpVtbl->CreateToastNotifierWithId(all, id, &teller));
    if (good) {
        if ((j->how & UNSEEN) != 0 && SUCCEEDED(toast->lpVtbl->QueryInterface(toast, &MORE, (void **)&more))) more->lpVtbl->put_SuppressPopup(more, TRUE);
        Click *c = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof *c); EventRegistrationToken token;
        if (c != NULL) { c->face.lpVtbl = &table; c->held = 1; c->window = j->window; memcpy(c->thread, j->thread, sizeof c->thread); toast->lpVtbl->add_Activated(toast, &c->face, &token); drop(&c->face); }
        good = SUCCEEDED(teller->lpVtbl->Show(teller, toast));
        // It has to be there for as long as someone can click it. A few small ones stay for as long as Gush does.
        if (good) toast->lpVtbl->AddRef(toast);
    }
    if (more) more->lpVtbl->Release(more);
    if (toast) toast->lpVtbl->Release(toast);
    if (teller) teller->lpVtbl->Release(teller);
    if (all) all->lpVtbl->Release(all);
    if (m) m->lpVtbl->Release(m);
    if (xml) xml->lpVtbl->Release(xml);
    if (in) in->lpVtbl->Release(in);
    if (made) IInspectable_Release(made);
    WindowsDeleteString(words); WindowsDeleteString(id); WindowsDeleteString(kind); WindowsDeleteString(maker); WindowsDeleteString(manager);
    return good;
}

static SRWLOCK turn = SRWLOCK_INIT;
static DWORD WINAPI go(void *job) {
    Job *j = job;
    AcquireSRWLockExclusive(&turn);
    BOOL ready = SUCCEEDED(RoInitialize(RO_INIT_MULTITHREADED)), shown = FALSE;
    if ((j->how & SHOW) != 0 && ready) shown = show(j);
    if (!shown && (j->how & SOUND) != 0) PlaySoundW(L"Notification.Default", NULL, SND_ALIAS | SND_SYNC | SND_NODEFAULT);
    if (ready) RoUninitialize();
    ReleaseSRWLockExclusive(&turn);
    HeapFree(GetProcessHeap(), 0, j);
    return shown ? 1 : 0;
}

static const char *take(const char *from, const char *end, wchar_t *out, int room) {
    size_t n = strnlen(from, (size_t)(end - from));
    int w = MultiByteToWideChar(CP_UTF8, 0, from, (int)n, out, room - 1); out[w > 0 ? w : 0] = 0;
    return from + n < end ? from + n + 1 : end;
}

// `text` is the title, what about it, the picture's path and the thread, each ending with a zero. With UNSEEN it only goes in
// the list of notifications, waits until it's there, and returns 1 when it is.
uint32_t gush_tell(void *window, const uint8_t *text, size_t len, uint32_t how) {
    Job *j = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof *j);
    if (j == NULL) return 0;
    const char *at = (const char *)text, *end = at + len;
    j->window = window; j->how = how;
    at = take(at, end, j->title, 512); at = take(at, end, j->about, 1024); at = take(at, end, j->icon, 1024);
    size_t n = strnlen(at, (size_t)(end - at)); if (n < sizeof j->thread) memcpy(j->thread, at, n);
    if ((how & UNSEEN) == 0 && window != NULL) { FLASHWINFO f = { sizeof f, window, FLASHW_TRAY | FLASHW_TIMERNOFG, 3, 0 }; FlashWindowEx(&f); }
    HANDLE t = CreateThread(NULL, 0, go, j, 0, NULL);
    if (t == NULL) { HeapFree(GetProcessHeap(), 0, j); return 0; }
    DWORD said = 1;
    if ((how & UNSEEN) != 0) { WaitForSingleObject(t, 10000); GetExitCodeThread(t, &said); }
    CloseHandle(t);
    return said == 1 ? 1 : 0;
}

// The thread whose notification was clicked, once.
uint64_t gush_told(uint8_t *out, size_t room) {
    AcquireSRWLockExclusive(&lock);
    size_t n = strnlen(clicked, sizeof clicked); if (n > room) n = 0;
    memcpy(out, clicked, n); clicked[0] = 0;
    ReleaseSRWLockExclusive(&lock);
    return n;
}
