// What's copied when it isn't text: files, or a picture, which is written to a file.
#define COBJMACROS
#include <windows.h>
#include <objbase.h>
#include <shellapi.h>
#include <wincodec.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

static const GUID MAKER = { 0xcacaf262, 0x9370, 0x4615, { 0xa1, 0x3b, 0x9f, 0x55, 0x39, 0xda, 0x4c, 0x0a } };
static const GUID MAKER_KIND = { 0xec5ec8a9, 0xc395, 0x4314, { 0x9c, 0x77, 0x54, 0xd7, 0xa9, 0x35, 0xff, 0x70 } };
static const GUID AS_PNG = { 0x1b7cfaf4, 0x713f, 0x473c, { 0xbb, 0xcd, 0x61, 0x37, 0x42, 0x5f, 0xae, 0xaf } };
static const GUID PLAIN = { 0x6fddc324, 0x4e03, 0x4bfe, { 0xb1, 0x85, 0x3d, 0x77, 0x76, 0x8d, 0xc9, 0x0e } };

static BOOL write_all(const wchar_t *path, const void *bytes, size_t n) {
    HANDLE f = CreateFileW(path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (f == INVALID_HANDLE_VALUE) return FALSE;
    DWORD done = 0;
    BOOL good = n <= MAXDWORD && WriteFile(f, bytes, (DWORD)n, &done, NULL) && done == n;
    CloseHandle(f);
    if (!good) DeleteFileW(path);
    return good;
}

static BOOL write_picture(const wchar_t *path, HBITMAP from) {
    BOOL good = FALSE;
    HRESULT began = CoInitializeEx(NULL, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE);
    IWICImagingFactory *maker = NULL; IWICBitmap *pic = NULL; IWICStream *to = NULL; IWICBitmapEncoder *enc = NULL; IWICBitmapFrameEncode *frame = NULL; IWICFormatConverter *flat = NULL;
    // What's left over in the fourth byte of a copied picture isn't how see-through it is.
    if (SUCCEEDED(CoCreateInstance(&MAKER, NULL, CLSCTX_INPROC_SERVER, &MAKER_KIND, (void **)&maker))
        && SUCCEEDED(IWICImagingFactory_CreateBitmapFromHBITMAP(maker, from, NULL, WICBitmapIgnoreAlpha, &pic))
        && SUCCEEDED(IWICImagingFactory_CreateFormatConverter(maker, &flat))
        && SUCCEEDED(IWICFormatConverter_Initialize(flat, (IWICBitmapSource *)pic, &PLAIN, WICBitmapDitherTypeNone, NULL, 0.0, WICBitmapPaletteTypeCustom))
        && SUCCEEDED(IWICImagingFactory_CreateStream(maker, &to))
        && SUCCEEDED(IWICStream_InitializeFromFilename(to, path, GENERIC_WRITE))
        && SUCCEEDED(IWICImagingFactory_CreateEncoder(maker, &AS_PNG, NULL, &enc))
        && SUCCEEDED(IWICBitmapEncoder_Initialize(enc, (IStream *)to, WICBitmapEncoderNoCache))
        && SUCCEEDED(IWICBitmapEncoder_CreateNewFrame(enc, &frame, NULL))
        && SUCCEEDED(IWICBitmapFrameEncode_Initialize(frame, NULL))
        && SUCCEEDED(IWICBitmapFrameEncode_WriteSource(frame, (IWICBitmapSource *)flat, NULL))
        && SUCCEEDED(IWICBitmapFrameEncode_Commit(frame))
        && SUCCEEDED(IWICBitmapEncoder_Commit(enc))) good = TRUE;
    BOOL made = to != NULL;
    if (frame != NULL) IWICBitmapFrameEncode_Release(frame);
    if (enc != NULL) IWICBitmapEncoder_Release(enc);
    if (to != NULL) IWICStream_Release(to);
    if (flat != NULL) IWICFormatConverter_Release(flat);
    if (pic != NULL) IWICBitmap_Release(pic);
    if (maker != NULL) IWICImagingFactory_Release(maker);
    if (SUCCEEDED(began)) CoUninitialize();
    if (!good && made) DeleteFileW(path);
    return good;
}

// Files that were copied come back in `out`, one path to a line. A picture is written to `path`, and then that's in `out`.
// 0 when it's text, or nothing. Text goes first, because a copied table or paragraph often comes with a picture of itself.
uint64_t gush_pasted(void *window, const uint8_t *path, size_t path_n, uint8_t *out, size_t room) {
    wchar_t to[1024];
    int wide = path_n < 1000 ? MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, (const char *)path, (int)path_n, to, 1000) : 0;
    if (wide <= 0) return 0;
    to[wide] = 0;
    UINT png = RegisterClipboardFormatW(L"PNG");
    BOOL files = IsClipboardFormatAvailable(CF_HDROP), text = IsClipboardFormatAvailable(CF_UNICODETEXT);
    if (!files && (text || !(IsClipboardFormatAvailable(png) || IsClipboardFormatAvailable(CF_BITMAP)))) return 0;
    if (!OpenClipboard((HWND)window)) return 0;
    uint64_t n = 0;
    if (files) {
        HDROP all = (HDROP)GetClipboardData(CF_HDROP);
        UINT count = all != NULL ? DragQueryFileW(all, 0xFFFFFFFF, NULL, 0) : 0;
        for (UINT i = 0; i < count; i++) {
            wchar_t one[4096];
            char said[12288];
            if (DragQueryFileW(all, i, one, 4096) == 0) continue;
            int len = WideCharToMultiByte(CP_UTF8, 0, one, -1, said, sizeof(said), NULL, NULL) - 1;
            if (len <= 0 || n + (size_t)len + 1 > room) continue;
            if (n > 0) out[n++] = '\n';
            memcpy(out + n, said, (size_t)len);
            n += (uint64_t)len;
        }
    } else {
        BOOL good = FALSE;
        HGLOBAL had = IsClipboardFormatAvailable(png) ? GetClipboardData(png) : NULL;
        const uint8_t *bytes = had != NULL ? GlobalLock(had) : NULL;
        if (bytes != NULL) {
            size_t size = GlobalSize(had);
            if (size > 8 && memcmp(bytes, "\x89PNG\r\n\x1a\n", 8) == 0) good = write_all(to, bytes, size);
            GlobalUnlock(had);
        }
        HBITMAP pic = good ? NULL : (HBITMAP)GetClipboardData(CF_BITMAP);
        if (pic != NULL) good = write_picture(to, pic);
        if (good && path_n <= room) { memcpy(out, path, path_n); n = path_n; }
    }
    CloseClipboard();
    return n;
}
