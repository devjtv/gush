// Tells someone through the Mac itself, for when Gush isn't in front: a notification, a sound, and the picture in the Dock.
// A click on the notification brings the window back, and says which thread it was about.
#import <AppKit/AppKit.h>
#import <UserNotifications/UserNotifications.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

enum { SHOW = 1, SOUND = 2 };
static NSString *clicked = nil;

@interface GushTells : NSObject <UNUserNotificationCenterDelegate>
@end
@implementation GushTells
- (void)userNotificationCenter:(UNUserNotificationCenter *)center didReceiveNotificationResponse:(UNNotificationResponse *)response withCompletionHandler:(void (^)(void))done {
    NSString *thread = response.notification.request.content.userInfo[@"thread"];
    dispatch_async(dispatch_get_main_queue(), ^{ clicked = thread; [NSApp activateIgnoringOtherApps:YES]; for (NSWindow *w in NSApp.windows) if (w.miniaturized) [w deminiaturize:nil]; });
    done();
}
@end
static GushTells *listens = nil;

static void ring(uint32_t how) { if ((how & SOUND) != 0) [[NSSound soundNamed:@"Glass"] play]; }

// `text` is the title, what about it, the picture's path and the thread, each ending with a zero.
uint32_t gush_mac_tell(const uint8_t *text, size_t len, uint32_t how) {
    @autoreleasepool {
        NSArray<NSString *> *parts = [[[NSString alloc] initWithBytes:text length:len encoding:NSUTF8StringEncoding] componentsSeparatedByString:@"\0"];
        if (parts.count < 4) return 0;
        // Only an app in its own folder can have notifications. Anything else would be stopped by the system for asking.
        if ((how & SHOW) == 0 || NSBundle.mainBundle.bundleIdentifier == nil) { ring(how); return 0; }
        [NSApp requestUserAttention:NSInformationalRequest];
        UNUserNotificationCenter *center = UNUserNotificationCenter.currentNotificationCenter;
        if (listens == nil) { listens = [GushTells new]; center.delegate = listens; }
        [center requestAuthorizationWithOptions:UNAuthorizationOptionAlert | UNAuthorizationOptionSound completionHandler:^(BOOL may, NSError *wrong) {
            if (!may) { dispatch_async(dispatch_get_main_queue(), ^{ ring(how); }); return; }
            UNMutableNotificationContent *c = [UNMutableNotificationContent new];
            c.title = parts[0]; c.body = parts[1]; c.userInfo = @{ @"thread": parts[3] };
            if ((how & SOUND) != 0) c.sound = UNNotificationSound.defaultSound;
            // One about the same thread takes the place of the one before.
            [center addNotificationRequest:[UNNotificationRequest requestWithIdentifier:parts[3] content:c trigger:nil] withCompletionHandler:nil];
        }];
        return 1;
    }
}

// The thread whose notification was clicked, once.
uint64_t gush_mac_told(uint8_t *out, size_t room) {
    @autoreleasepool {
        NSData *d = [clicked dataUsingEncoding:NSUTF8StringEncoding]; clicked = nil;
        if (d == nil || d.length > room) return 0;
        memcpy(out, d.bytes, d.length); return d.length;
    }
}
