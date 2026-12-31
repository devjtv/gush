// What Gush asks of a Linux desktop: how things should look and move, its window for choosing a file or a folder, and opening
// web pages. Desktops answer through small programs of their own. None of them is waited for, except once at the start.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

typedef struct { pid_t pid; int out; size_t n; int code; char said[8192]; } Job;
enum { NONE = 0, RUNS = 1, OVER = 2 };

static int start(Job *j, char *const args[]) {
    int ends[2];
    memset(j, 0, sizeof(*j));
    j->out = -1;
    if (pipe2(ends, O_CLOEXEC) != 0) return 0;
    pid_t pid = fork();
    if (pid == 0) {
        int nothing = open("/dev/null", O_RDWR);
        dup2(nothing, 0); dup2(ends[1], 1); dup2(nothing, 2);
        // The window's libraries are its own. These programs need the system's.
        unsetenv("LD_LIBRARY_PATH");
        setsid();
        execvp(args[0], args);
        _exit(127);
    }
    close(ends[1]);
    if (pid < 0) { close(ends[0]); return 0; }
    fcntl(ends[0], F_SETFL, O_NONBLOCK);
    j->pid = pid; j->out = ends[0];
    return 1;
}

// Reads what there is, and says whether the program is done.
static int look(Job *j) {
    if (j->pid == 0) return NONE;
    if (j->out >= 0) {
        for (;;) {
            char more[1024];
            ssize_t n = read(j->out, more, sizeof(more));
            if (n > 0) { for (ssize_t i = 0; i < n && j->n + 1 < sizeof(j->said); i++) j->said[j->n++] = more[i]; continue; }
            if (n < 0 && errno == EINTR) continue;
            if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) return RUNS;
            close(j->out); j->out = -1; break;
        }
    }
    int status = 0;
    pid_t got = waitpid(j->pid, &status, WNOHANG);
    if (got == 0) return RUNS;
    j->code = got > 0 && WIFEXITED(status) ? WEXITSTATUS(status) : 127;
    j->pid = 0;
    return OVER;
}

static int64_t now_ms(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000; }

// GNOME draws no title bar for a program that speaks Wayland itself, so there'd be no way to move or close the window. Through
// X11 it does. Before the window opens.
void gush_linux_begin(void) {
    const char *desktop = getenv("XDG_CURRENT_DESKTOP"), *x = getenv("DISPLAY");
    if (desktop != NULL && strcasestr(desktop, "gnome") != NULL && x != NULL && x[0] != '\0' && getenv("GUSH_WAYLAND") == NULL) unsetenv("WAYLAND_DISPLAY");
}

// The same bits as on Windows: 0x01 for light, 0x10 for less movement. A desktop that doesn't say gets dark.
uint32_t gush_linux_asked(void) {
    static Job job;
    static uint32_t known = 0;
    static int64_t next = 0;
    static int first = 1;
    if (job.pid == 0 && now_ms() >= next) {
        next = now_ms() + 5000;
        char *args[] = { "sh", "-c", "gsettings get org.gnome.desktop.interface color-scheme; gsettings get org.gnome.desktop.interface enable-animations", NULL };
        start(&job, args);
    }
    int at = look(&job);
    if (first) {
        first = 0;
        for (int64_t until = now_ms() + 600; at == RUNS && now_ms() < until; at = look(&job)) { struct pollfd p = { job.out, POLLIN, 0 }; poll(&p, job.out >= 0 ? 1 : 0, 10); }
    }
    if (at == OVER && job.n > 0) known = (strstr(job.said, "light") != NULL || strstr(job.said, "'default'") != NULL ? 0x01u : 0u) | (strstr(job.said, "false") != NULL ? 0x10u : 0u);
    return known;
}

static Job box;
static int with_kde = 0, asked_file = 0;

static void open_box(void) {
    char *zenity[] = { "zenity", "--file-selection", asked_file ? "--title=Choose a file" : "--title=Choose a folder", asked_file ? NULL : "--directory", NULL };
    char *kde[] = { "kdialog", "--title", asked_file ? "Choose a file" : "Choose a folder", asked_file ? "--getopenfilename" : "--getexistingdirectory", NULL };
    start(&box, with_kde ? kde : zenity);
}

static int is_program(const char *name) {
    const char *path = getenv("PATH");
    char one[4096];
    while (path != NULL && *path != '\0') {
        size_t n = strcspn(path, ":");
        if (n > 0 && n + strlen(name) + 2 < sizeof(one)) { memcpy(one, path, n); one[n] = '/'; strcpy(one + n + 1, name); if (access(one, X_OK) == 0) return 1; }
        path += n; if (*path == ':') path++;
    }
    return 0;
}

// Whether there's something here that can show the desktop's own window for choosing.
uint32_t gush_linux_can_choose(void) {
    static int known = -1;
    if (known < 0) { const char *d = getenv("XDG_CURRENT_DESKTOP"); int k = is_program("kdialog"), z = is_program("zenity"); with_kde = k && (!z || (d != NULL && strcasestr(d, "kde") != NULL)); known = k || z; }
    return known > 0 ? 1u : 0u;
}

void gush_linux_choose(uint32_t file) { if (box.pid != 0 || !gush_linux_can_choose()) return; asked_file = file != 0u; open_box(); }

// 0 while it's open, 1 when nothing was chosen, otherwise the length of the path in `out` plus 1.
uint64_t gush_linux_chosen(uint8_t *out, size_t room) {
    int at = look(&box);
    if (at == RUNS) return 0;
    if (at == NONE || box.code != 0) return 1;
    size_t n = box.n;
    while (n > 0 && (box.said[n - 1] == '\n' || box.said[n - 1] == '\r')) n--;
    if (n == 0 || n > room || box.said[0] != '/') return 1;
    memcpy(out, box.said, n);
    return n + 1;
}

void gush_linux_open_page(const uint8_t *text, size_t len) {
    static Job page;
    if (len == 0 || len > 2000) return;
    char url[2001];
    memcpy(url, text, len); url[len] = '\0';
    // One from before that's still busy isn't waited for: the system tidies it up when Gush ends.
    look(&page);
    char *args[] = { "xdg-open", url, NULL };
    start(&page, args);
}

// A copied picture is written to `path`, through the program that comes with the desktop's clipboard. 1 when there's one.
// Only asked when there's no text, so Gush isn't the one that would have to answer. It gives up after a second and a half.
uint32_t gush_linux_pasted(const uint8_t *path, size_t len) {
    static Job job;
    if (len == 0 || len > 4000 || look(&job) == RUNS) return 0;
    char to[4001];
    memcpy(to, path, len); to[len] = '\0';
    char *args[] = { "sh", "-c", "if [ -n \"$WAYLAND_DISPLAY\" ] && command -v wl-paste; then wl-paste -t image/png > \"$1\"; else xclip -selection clipboard -t image/png -o > \"$1\"; fi; [ -s \"$1\" ] || { rm -f \"$1\"; exit 1; }", "sh", to, NULL };
    if (!start(&job, args)) return 0;
    int at = look(&job);
    for (int64_t until = now_ms() + 1500; at == RUNS && now_ms() < until; at = look(&job)) { struct pollfd p = { job.out, POLLIN, 0 }; poll(&p, job.out >= 0 ? 1 : 0, 10); }
    if (at == RUNS) { kill(-job.pid, SIGTERM); return 0; }
    return at == OVER && job.code == 0 ? 1u : 0u;
}

// `text` is the title, what about it, the picture's path and the thread, each ending with a zero. `how` is 1 to show it and 2 for
// a sound. The desktop's own program does both, and nothing happens where it's missing.
void gush_linux_tell(const uint8_t *text, size_t len, uint32_t how) {
    static Job note, ring;
    static char all[8192];
    if (len == 0 || len >= sizeof(all)) return;
    look(&note); look(&ring);
    memcpy(all, text, len); all[len] = '\0';
    char *part[4]; char *at = all;
    for (int i = 0; i < 4; i++) { part[i] = at; at += strlen(at); if (at < all + len) at++; }
    if ((how & 1u) != 0) { char *args[] = { "notify-send", "-a", "Gush", "-i", part[2], "--", part[0], part[1], NULL }; start(&note, args); }
    if ((how & 2u) != 0) { char *args[] = { "canberra-gtk-play", "-i", "message-new-instant", NULL }; start(&ring, args); }
}

// Linux gives a program no say in where its window goes, so there a new window just opens and the old one closes.
uint64_t gush_window_id(uint64_t host) { (void)host; return 0; }
uint32_t gush_place(uint64_t host, int32_t *at) { (void)host; (void)at; return 0; }
void gush_put(uint64_t host, const int32_t *at) { (void)host; (void)at; }
void gush_show_unseen(uint64_t host, uint64_t old, const int32_t *at) { (void)host; (void)old; (void)at; }
void gush_uncover(uint64_t host, uint64_t old, const int32_t *at) { (void)host; (void)old; (void)at; }
void gush_let_go(uint64_t host, uint32_t to) { (void)host; (void)to; }
void gush_start_unseen(void) {}
