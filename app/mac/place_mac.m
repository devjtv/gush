// One window taking another's place on a Mac. The new program stays out of the Dock and takes no keyboard until it's shown.
#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#import <objc/runtime.h>
#include <stdint.h>

void *blood_mac_nswindow(uint64_t host);
enum { MOST = 1, AWAY = 2, FRONT = 4, FULL = 8 };
static NSWindow *window_of(uint64_t host) { return (__bridge NSWindow *)blood_mac_nswindow(host); }

static BOOL (*set_policy)(id, SEL, NSApplicationActivationPolicy) = NULL;
static BOOL unseen = NO;
static BOOL policy(id me, SEL call, NSApplicationActivationPolicy to) { return set_policy(me, call, unseen ? NSApplicationActivationPolicyProhibited : to); }

// Before the window opens. Opening one puts the program in the Dock, so that's held back.
void gush_start_unseen(void) {
    @autoreleasepool {
        Method m = class_getInstanceMethod(NSApplication.class, @selector(setActivationPolicy:));
        if (m == NULL || set_policy != NULL) return;
        unseen = YES;
        set_policy = (BOOL (*)(id, SEL, NSApplicationActivationPolicy))method_getImplementation(m);
        method_setImplementation(m, (IMP)policy);
    }
}

uint64_t gush_window_id(uint64_t host) { @autoreleasepool { NSWindow *w = window_of(host); return w != nil && w.windowNumber > 0 ? (uint64_t)w.windowNumber : 0u; } }

uint32_t gush_place(uint64_t host, int32_t *at) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        if (w == nil) return 0;
        NSRect r = w.frame;
        at[0] = (int32_t)lround(r.origin.x); at[1] = (int32_t)lround(r.origin.y); at[2] = (int32_t)lround(r.size.width); at[3] = (int32_t)lround(r.size.height);
        at[4] = (w.miniaturized ? AWAY : 0) | (NSApp.active ? FRONT : 0) | ((w.styleMask & NSWindowStyleMaskFullScreen) != 0 ? FULL : 0);
        return 1;
    }
}

void gush_put(uint64_t host, const int32_t *at) {
    @autoreleasepool { [window_of(host) setFrame:NSMakeRect(at[0], at[1], at[2], at[3]) display:NO]; }
}

// Blood shows it itself after this. It's see-through until it's drawn.
void gush_show_unseen(uint64_t host, uint64_t old, const int32_t *at) {
    @autoreleasepool { NSWindow *w = window_of(host); w.animationBehavior = NSWindowAnimationBehaviorNone; w.alphaValue = 0; (void)old; (void)at; }
}

void gush_uncover(uint64_t host, uint64_t old, const int32_t *at) {
    @autoreleasepool {
        NSWindow *w = window_of(host);
        if (old != 0u) [w orderWindow:NSWindowAbove relativeTo:(NSInteger)old];
        w.alphaValue = 1;
        [CATransaction flush];
        unseen = NO;
        [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
        if ((at[4] & FRONT) != 0) { if (@available(macOS 14.0, *)) [NSApp activate]; else [NSApp activateIgnoringOtherApps:YES]; [w makeKeyAndOrderFront:nil]; }
        if ((at[4] & AWAY) != 0) [w miniaturize:nil];
    }
}

void gush_let_go(uint64_t host, uint32_t to) {
    @autoreleasepool {
        window_of(host).animationBehavior = NSWindowAnimationBehaviorNone;
        NSRunningApplication *next = [NSRunningApplication runningApplicationWithProcessIdentifier:(pid_t)to];
        if (next != nil) if (@available(macOS 14.0, *)) [NSApp yieldActivationToApplication:next];
    }
}
