// Asking a program without a window to stop, the way Ctrl+C does. Only who shares its console can, so this one joins it for a moment.
#include <stdint.h>
#include <windows.h>

static BOOL WINAPI not_me(DWORD what) { (void)what; return TRUE; }

// What starts a new group can't hear Ctrl+C, and neither can anything it starts, until someone says it can.
uint32_t gush_step_begin(void) { return SetConsoleCtrlHandler(NULL, FALSE) ? 1 : 0; }

uint32_t gush_step_ask(uint32_t process) {
    FreeConsole();
    if (!AttachConsole(process)) return 0;
    SetConsoleCtrlHandler(not_me, TRUE);
    return GenerateConsoleCtrlEvent(CTRL_C_EVENT, 0) ? 1 : 0;
}
