// The one entry Gush has in the login keychain: 32 bytes that open its locked file. `whose` is the data folder it belongs to.
#include <Security/Security.h>
#include <stdint.h>
#include <string.h>

enum { FINE = 0, NONE = 1, REFUSED = 2 };

static CFMutableDictionaryRef entry(const uint8_t *whose, size_t n) {
    CFMutableDictionaryRef q = CFDictionaryCreateMutable(NULL, 0, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    CFStringRef who = CFStringCreateWithBytes(NULL, whose, (CFIndex)n, kCFStringEncodingUTF8, false);
    CFDictionarySetValue(q, kSecClass, kSecClassGenericPassword);
    CFDictionarySetValue(q, kSecAttrService, CFSTR("Gush"));
    if (who) { CFDictionarySetValue(q, kSecAttrAccount, who); CFRelease(who); }
    return q;
}

static uint32_t said(OSStatus s) { return s == errSecSuccess ? FINE : s == errSecItemNotFound ? NONE : REFUSED; }

uint32_t gush_key_load(const uint8_t *whose, size_t n, uint8_t *out, size_t room) {
    CFMutableDictionaryRef q = entry(whose, n);
    CFTypeRef got = NULL;
    CFDictionarySetValue(q, kSecReturnData, kCFBooleanTrue);
    uint32_t s = said(SecItemCopyMatching(q, &got));
    if (s == FINE) {
        if (got && (size_t)CFDataGetLength(got) == room) memcpy(out, CFDataGetBytePtr(got), room); else s = REFUSED;
    }
    if (got) CFRelease(got);
    CFRelease(q);
    return s;
}

uint32_t gush_key_save(const uint8_t *whose, size_t n, const uint8_t *key, size_t size) {
    CFMutableDictionaryRef q = entry(whose, n);
    CFDataRef d = CFDataCreate(NULL, key, (CFIndex)size);
    CFDictionarySetValue(q, kSecAttrLabel, CFSTR("Gush"));
    CFDictionarySetValue(q, kSecValueData, d);
    uint32_t s = said(SecItemAdd(q, NULL));
    CFRelease(d);
    CFRelease(q);
    return s;
}

uint32_t gush_key_forget(const uint8_t *whose, size_t n) {
    CFMutableDictionaryRef q = entry(whose, n);
    uint32_t s = said(SecItemDelete(q));
    CFRelease(q);
    return s;
}
