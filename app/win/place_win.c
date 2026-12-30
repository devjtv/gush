// One window taking another's place: where a window is, putting a new one exactly there, and showing it when it's already drawn.
#include <windows.h>
#include <dwmapi.h>
#include <stdint.h>

void *blood_win_hwnd_for_host(uint64_t host);
enum { MOST = 1, AWAY = 2, FRONT = 4 };

uint64_t gush_window_id(uint64_t host) { return (uint64_t)(uintptr_t)blood_win_hwnd_for_host(host); }

// x, y, width, height, and how it is. The size is the one it has when it doesn't fill the screen.
uint32_t gush_place(uint64_t host, int32_t *at) {
    HWND own = blood_win_hwnd_for_host(host);
    WINDOWPLACEMENT p = { .length = sizeof p };
    RECT r;
    if (own == NULL || !GetWindowPlacement(own, &p) || !GetWindowRect(own, &r)) return 0;
    BOOL away = IsIconic(own), most = IsZoomed(own) || (away && (p.flags & WPF_RESTORETOMAXIMIZED) != 0);
    if (away || most) {
        // This one is counted from the free part of the screen, not from its corner.
        MONITORINFO m = { .cbSize = sizeof m };
        r = p.rcNormalPosition;
        if (GetMonitorInfoW(MonitorFromRect(&r, MONITOR_DEFAULTTONEAREST), &m)) OffsetRect(&r, m.rcWork.left - m.rcMonitor.left, m.rcWork.top - m.rcMonitor.top);
    }
    at[0] = r.left; at[1] = r.top; at[2] = r.right - r.left; at[3] = r.bottom - r.top;
    at[4] = (most ? MOST : 0) | (away ? AWAY : 0) | (GetForegroundWindow() == own ? FRONT : 0);
    return 1;
}

// Moves it there while nobody sees it.
void gush_put(uint64_t host, const int32_t *at) {
    HWND own = blood_win_hwnd_for_host(host);
    if (own == NULL) return;
    // Twice: on a screen with another scale, Windows changes the size on the way there.
    for (int i = 0; i < 2; i++) SetWindowPos(own, NULL, at[0], at[1], at[2], at[3], SWP_NOZORDER | SWP_NOACTIVATE);
}

static void cover(HWND own, BOOL on) { (void)DwmSetWindowAttribute(own, DWMWA_CLOAK, &on, sizeof on); }

// Opens it right above the old one, but still unseen, so it can be drawn as it will be.
void gush_show_unseen(uint64_t host, uint64_t old, const int32_t *at) {
    HWND own = blood_win_hwnd_for_host(host), was = (HWND)(uintptr_t)old;
    if (own == NULL) return;
    BOOL still = TRUE;
    (void)DwmSetWindowAttribute(own, DWMWA_TRANSITIONS_FORCEDISABLED, &still, sizeof still);
    cover(own, TRUE);
    int how = (at[4] & AWAY) != 0 ? SW_SHOWMINNOACTIVE : (at[4] & MOST) != 0 ? SW_SHOWMAXIMIZED : SW_SHOWNOACTIVATE;
    if ((at[4] & AWAY) != 0 && (at[4] & MOST) != 0) {
        WINDOWPLACEMENT p = { .length = sizeof p };
        if (GetWindowPlacement(own, &p)) { p.showCmd = SW_SHOWMINNOACTIVE; p.flags |= WPF_RESTORETOMAXIMIZED; SetWindowPlacement(own, &p); }
    } else ShowWindow(own, how);
    HWND above = IsWindow(was) ? GetWindow(was, GW_HWNDPREV) : NULL;
    if (above != own && IsWindow(was)) SetWindowPos(own, above != NULL ? above : HWND_TOP, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
}

void gush_uncover(uint64_t host, uint64_t old, const int32_t *at) {
    (void)old;
    HWND own = blood_win_hwnd_for_host(host);
    if (own == NULL) return;
    (void)DwmFlush();
    cover(own, FALSE);
    if ((at[4] & FRONT) != 0) SetForegroundWindow(own);
    BOOL still = FALSE;
    (void)DwmSetWindowAttribute(own, DWMWA_TRANSITIONS_FORCEDISABLED, &still, sizeof still);
}

// The one in use lets the other have the keyboard, and goes without the usual fading.
void gush_let_go(uint64_t host, uint32_t to) {
    HWND own = blood_win_hwnd_for_host(host);
    (void)AllowSetForegroundWindow(to);
    BOOL still = TRUE;
    if (own != NULL) (void)DwmSetWindowAttribute(own, DWMWA_TRANSITIONS_FORCEDISABLED, &still, sizeof still);
}
void gush_start_unseen(void) {}
