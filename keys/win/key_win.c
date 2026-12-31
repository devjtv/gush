// Windows locks a few bytes so that only this account can open them again. It never shows a box for it.
#include <stdint.h>
#include <string.h>
#include <windows.h>
#include <dpapi.h>

static uint32_t give(DATA_BLOB *made, uint8_t *out, size_t room) {
    uint32_t n = made->cbData <= room ? made->cbData : 0;
    memcpy(out, made->pbData, n);
    SecureZeroMemory(made->pbData, made->cbData);
    LocalFree(made->pbData);
    return n;
}

uint32_t gush_key_wrap(const uint8_t *in, size_t n, uint8_t *out, size_t room) {
    DATA_BLOB from = {(DWORD)n, (BYTE *)in}, to = {0, NULL};
    return CryptProtectData(&from, L"Gush", NULL, NULL, NULL, CRYPTPROTECT_UI_FORBIDDEN, &to) ? give(&to, out, room) : 0;
}

uint32_t gush_key_unwrap(const uint8_t *in, size_t n, uint8_t *out, size_t room) {
    DATA_BLOB from = {(DWORD)n, (BYTE *)in}, to = {0, NULL};
    return CryptUnprotectData(&from, NULL, NULL, NULL, NULL, CRYPTPROTECT_UI_FORBIDDEN, &to) ? give(&to, out, room) : 0;
}
