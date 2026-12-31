// What Gush asks of a Mac itself: how things should look and move, its window for choosing a file or a folder, opening web
// pages, and the picture in the Dock. All of it runs on the window's own thread.
#import <AppKit/AppKit.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#import <objc/runtime.h>

void *blood_mac_nswindow(uint64_t host);

// The same bits as on Windows: 0x01 for light, 0x10 for less movement.
uint32_t gush_mac_asked(void) {
    @autoreleasepool {
        NSString *style = [NSUserDefaults.standardUserDefaults stringForKey:@"AppleInterfaceStyle"];
        BOOL dark = style != nil && [style caseInsensitiveCompare:@"Dark"] == NSOrderedSame;
        return (dark ? 0u : 0x01u) | (NSWorkspace.sharedWorkspace.accessibilityDisplayShouldReduceMotion ? 0x10u : 0u);
    }
}

// 1 when some of the window is in sight, also while another one is used.
uint32_t gush_mac_seen(uint64_t host) {
    @autoreleasepool {
        NSWindow *window = (__bridge NSWindow *)blood_mac_nswindow(host);
        return window != nil && !window.miniaturized && (window.occlusionState & NSWindowOcclusionStateVisible) != 0 ? 1u : 0u;
    }
}

// 1 while someone is working in this window.
uint32_t gush_mac_used(uint64_t host) {
    @autoreleasepool {
        NSWindow *window = (__bridge NSWindow *)blood_mac_nswindow(host);
        return window != nil && NSApp.active && window.keyWindow && !window.miniaturized ? 1u : 0u;
    }
}

// The top strip. The system moves a window by everything up there, also by a tab that's being dragged. So the window can
// only be moved while the pointer is over an empty part of the strip.
enum { SPOTS = 256 };
static struct { float at[SPOTS * 4]; uint32_t n; double wide, high; } strip;
static __weak NSWindow *stripped = nil;

static void hold_still(NSPoint at) {
    NSWindow *window = stripped;
    if (window == nil || strip.wide <= 0.0) return;
    NSSize all = window.contentView.frame.size;
    double k = all.width / strip.wide;
    if (k <= 0.0) return;
    double x = at.x / k, y = (all.height - at.y) / k;
    BOOL moves = y < strip.high;
    for (uint32_t i = 0; moves && i < strip.n; i++) {
        const float *b = &strip.at[i * 4];
        if (x >= b[0] && x < b[0] + b[2] && y >= b[1] && y < b[1] + b[3]) moves = NO;
    }
    if (window.movable != moves) window.movable = moves;
}

void gush_mac_strip(uint64_t host, float wide, float high, const float *buttons, uint32_t count) {
    @autoreleasepool {
        NSWindow *window = (__bridge NSWindow *)blood_mac_nswindow(host);
        if (window == nil) return;
        strip.n = count < SPOTS ? count : SPOTS;
        if (strip.n > 0) memcpy(strip.at, buttons, strip.n * 4 * sizeof(float));
        strip.wide = wide;
        strip.high = high;
        stripped = window;
        static id ears = nil;
        // It has to be settled before a press, and nothing may be drawn between a move and that.
        if (ears == nil) ears = [NSEvent addLocalMonitorForEventsMatchingMask:NSEventMaskMouseMoved | NSEventMaskLeftMouseUp handler:^NSEvent *(NSEvent *e) {
            if (e.window == stripped && e.window != nil) hold_still(e.locationInWindow);
            return e;
        }];
        // A tab can also turn up under a pointer that's at rest. What was begun with a button down goes on as it is.
        if ((NSEvent.pressedMouseButtons & 1u) == 0) hold_still(window.mouseLocationOutsideOfEventStream);
    }
}

enum { NOTHING, OPEN, CHOSEN, CLOSED };
static int state = NOTHING;
static NSString *chosen = nil;

// Opens it over the window and returns at once. Only one can be open at a time.
void gush_mac_choose(uint64_t host, uint32_t file) {
    @autoreleasepool {
        if (state != NOTHING) return;
        NSWindow *window = (__bridge NSWindow *)blood_mac_nswindow(host);
        NSOpenPanel *panel = [NSOpenPanel openPanel];
        panel.canChooseFiles = file != 0u;
        panel.canChooseDirectories = file == 0u;
        panel.canCreateDirectories = file == 0u;
        panel.allowsMultipleSelection = NO;
        panel.message = file != 0u ? @"Choose a file" : @"Choose a folder";
        panel.prompt = @"Choose";
        state = OPEN;
        void (^done)(NSModalResponse) = ^(NSModalResponse said) {
            chosen = said == NSModalResponseOK ? [panel.URL.path copy] : nil;
            state = chosen != nil ? CHOSEN : CLOSED;
        };
        if (window != nil) [panel beginSheetModalForWindow:window completionHandler:done];
        else [panel beginWithCompletionHandler:done];
    }
}

// 0 while it's open, 1 when nothing was chosen, otherwise the length of the path in `out` plus 1.
uint64_t gush_mac_chosen(uint8_t *out, size_t room) {
    @autoreleasepool {
        if (state == OPEN) return 0;
        const char *path = state == CHOSEN ? chosen.UTF8String : NULL;
        size_t n = path != NULL ? strlen(path) : 0;
        if (n > room) n = 0;
        if (n > 0) memcpy(out, path, n);
        chosen = nil;
        state = NOTHING;
        return (uint64_t)n + 1;
    }
}

// The caller has made sure that it's a web address.
void gush_mac_open_page(const uint8_t *text, size_t len) {
    @autoreleasepool {
        NSString *page = [[NSString alloc] initWithBytes:text length:len encoding:NSUTF8StringEncoding];
        NSURL *url = page != nil ? [NSURL URLWithString:page] : nil;
        if (url != nil && [url.scheme isEqualToString:@"https"]) [NSWorkspace.sharedWorkspace openURL:url];
    }
}

// The picture in the Dock while Gush is open. 1 when it was put there.
uint32_t gush_mac_dock(const uint8_t *rgba, size_t len, uint32_t side) {
    @autoreleasepool {
        if (side == 0u || side > 1024u || len != (size_t)side * side * 4u) return 0u;
        NSBitmapImageRep *rep = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:side pixelsHigh:side
            bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace
            bitmapFormat:NSBitmapFormatAlphaNonpremultiplied bytesPerRow:(NSInteger)side * 4 bitsPerPixel:32];
        if (rep == nil || rep.bitmapData == NULL) return 0u;
        memcpy(rep.bitmapData, rgba, len);
        NSImage *picture = [[NSImage alloc] initWithSize:NSMakeSize(512, 512)];
        [picture addRepresentation:rep];
        NSApp.applicationIconImage = picture;
        return 1u;
    }
}

// Files dragged onto the window. macOS asks the window about them, and a window passes that on to its delegate. That's
// Blood's own, which doesn't know about dragging, so it's taught here.
static struct { BOOL over, landed, takes; NSPoint at; NSUInteger n; } drag;
static NSString *dropped = nil;

static NSArray<NSURL *> *files_in(id<NSDraggingInfo> what) {
    return [what.draggingPasteboard readObjectsForClasses:@[ NSURL.class ] options:@{ NSPasteboardURLReadingFileURLsOnlyKey : @YES }];
}

static NSDragOperation drag_over(id me, SEL call, id<NSDraggingInfo> what) {
    drag.at = what.draggingLocation;
    drag.over = drag.n > 0;
    return drag.n > 0 && drag.takes ? NSDragOperationCopy : NSDragOperationNone;
}

static NSDragOperation drag_enter(id me, SEL call, id<NSDraggingInfo> what) {
    drag.n = files_in(what).count;
    // Where it is gets known on the next turn, so it's welcome until then.
    drag.takes = YES;
    return drag_over(me, call, what);
}

static void drag_leave(id me, SEL call, id<NSDraggingInfo> what) { drag.over = NO; drag.n = 0; }

static BOOL drag_ready(id me, SEL call, id<NSDraggingInfo> what) { return drag.takes; }

static BOOL drag_drop(id me, SEL call, id<NSDraggingInfo> what) {
    NSMutableString *all = [NSMutableString string];
    for (NSURL *file in files_in(what)) {
        // The Finder can hand over a number instead of a path.
        NSString *path = file.filePathURL.path;
        if (path != nil) [all appendFormat:@"%@\n", path];
    }
    drag.at = what.draggingLocation;
    drag.over = NO;
    dropped = [all copy];
    drag.landed = dropped.length > 0;
    return drag.landed;
}

// 0 for nothing, 1 while files are held over the window, 2 once they were let go. `at` gets where, in ten-thousandths of
// the window from its upper left, and how many. The first call starts listening.
uint32_t gush_mac_drag(uint64_t host, uint32_t *at) {
    static __weak NSWindow *known = nil;
    @autoreleasepool {
        NSWindow *window = (__bridge NSWindow *)blood_mac_nswindow(host);
        if (window == nil) return 0;
        if (known != window && window.delegate != nil) {
            known = window;
            Class who = object_getClass(window.delegate);
            class_addMethod(who, @selector(draggingEntered:), (IMP)drag_enter, "Q@:@");
            class_addMethod(who, @selector(draggingUpdated:), (IMP)drag_over, "Q@:@");
            class_addMethod(who, @selector(draggingExited:), (IMP)drag_leave, "v@:@");
            class_addMethod(who, @selector(prepareForDragOperation:), (IMP)drag_ready, "c@:@");
            class_addMethod(who, @selector(performDragOperation:), (IMP)drag_drop, "c@:@");
            // It's asked what it can do only when it's set.
            id<NSWindowDelegate> same = window.delegate;
            window.delegate = nil;
            window.delegate = same;
            [window registerForDraggedTypes:@[ NSPasteboardTypeFileURL ]];
        }
        if (!drag.over && !drag.landed) return 0;
        NSRect all = window.contentView.frame;
        if (all.size.width <= 0 || all.size.height <= 0) return 0;
        double x = drag.at.x / all.size.width, y = 1.0 - drag.at.y / all.size.height;
        at[0] = (uint32_t)(fmin(fmax(x, 0.0), 1.0) * 10000.0);
        at[1] = (uint32_t)(fmin(fmax(y, 0.0), 1.0) * 10000.0);
        at[2] = (uint32_t)drag.n;
        return drag.landed ? 2u : 1u;
    }
}

// Whether files can be let go where they are now.
void gush_mac_drag_takes(uint32_t yes) { drag.takes = yes != 0u; }

// The paths that were let go, one to a line.
uint64_t gush_mac_dropped(uint8_t *out, size_t room) {
    @autoreleasepool {
        const char *all = dropped.UTF8String;
        size_t n = all != NULL ? strlen(all) : 0;
        while (n > room) { n--; while (n > 0 && all[n - 1] != '\n') n--; }
        if (n > 0) memcpy(out, all, n);
        dropped = nil;
        drag.landed = NO;
        return (uint64_t)n;
    }
}

// Files that were copied come back in `out`, one path to a line. A picture is written to `path`, and then that's in `out`.
// 0 when it's text, or nothing. Text goes first, because a copied table or paragraph often comes with a picture of itself.
uint64_t gush_mac_pasted(const uint8_t *path, size_t path_n, uint8_t *out, size_t room) {
    @autoreleasepool {
        NSPasteboard *board = NSPasteboard.generalPasteboard;
        NSMutableArray<NSString *> *all = [NSMutableArray array];
        for (NSURL *one in [board readObjectsForClasses:@[ NSURL.class ] options:@{ NSPasteboardURLReadingFileURLsOnlyKey : @YES }]) if (one.path != nil) [all addObject:one.path];
        if (all.count == 0) {
            if ([board availableTypeFromArray:@[ NSPasteboardTypeString ]] != nil) return 0;
            NSData *png = [board dataForType:NSPasteboardTypePNG];
            NSData *tiff = png == nil ? [board dataForType:NSPasteboardTypeTIFF] : nil;
            if (tiff != nil) png = [[NSBitmapImageRep imageRepWithData:tiff] representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
            NSString *to = [[NSString alloc] initWithBytes:path length:path_n encoding:NSUTF8StringEncoding];
            if (png == nil || to == nil || ![png writeToFile:to atomically:YES]) return 0;
            [all addObject:to];
        }
        const char *said = [all componentsJoinedByString:@"\n"].UTF8String;
        size_t n = said != NULL ? strlen(said) : 0;
        while (n > room) { n--; while (n > 0 && said[n - 1] != '\n') n--; }
        if (n > 0) memcpy(out, said, n);
        return (uint64_t)n;
    }
}
