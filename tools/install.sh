#!/bin/sh
# Installs Gush for you alone, from the folder this file is in. Nothing needs an administrator, and nothing starts by itself.
#
#   sh install.sh             install, or put a newer one in place of the old
#   sh install.sh --only-command    only gush for the terminal, without the window, as on a server
#   sh install.sh --remove    take it away again. Your threads and settings stay
set -eu
here=$(cd "$(dirname "$0")" && pwd); bin="$HOME/.local/bin"; lib="$HOME/.local/lib/gush"
menu="${XDG_DATA_HOME:-$HOME/.local/share}/applications/gush.desktop"; picture="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/512x512/apps/gush.png"
system=$(uname -s)
# Only ever one Gush.app: where it is already, or in Applications if you may put things there.
apps=/Applications; if [ -d "$HOME/Applications/Gush.app" ] || [ ! -w /Applications ]; then apps="$HOME/Applications"; fi

if [ "${1:-}" = "--remove" ]; then
    [ -x "$bin/gush" ] && { "$bin/gush" service off >/dev/null 2>&1 || true; "$bin/gush" engine stop >/dev/null 2>&1 || true; }
    rm -f "$bin/gush" "$menu" "$picture"; rm -rf "$lib"
    if [ "$system" = Darwin ] && [ -d "$apps/Gush.app" ]; then rm -rf "$apps/Gush.app"; fi
    echo "Gush is gone. Your threads and settings are still there."; exit 0
fi
only=; if [ "${1:-}" = "--only-command" ]; then only=1; shift; fi
[ $# -eq 0 ] || { echo "Use: sh install.sh [--only-command | --remove]" >&2; exit 1; }

# Nothing is touched before every file is known to be whole.
cd "$here"
[ -f SHA256SUMS ] || { echo "This folder isn't complete: SHA256SUMS is missing." >&2; exit 1; }
if command -v sha256sum >/dev/null; then sum="sha256sum"; else sum="shasum -a 256"; fi
$sum -c SHA256SUMS >/dev/null 2>&1 || { echo "Some files are damaged or missing. Download Gush again. Nothing was installed." >&2; exit 1; }
[ "$(./gush --version 2>/dev/null | cut -c1-5)" = "gush " ] || { echo "This Gush doesn't run on this computer ($system, $(uname -m)). Nothing was installed." >&2; exit 1; }

mkdir -p "$bin"
if [ -n "$only" ]; then
    cp gush "$bin/.gush.new"; mv -f "$bin/.gush.new" "$bin/gush"; echo "Installed gush in $bin."
elif [ "$system" = Darwin ]; then
    mkdir -p "$apps"; rm -rf "$apps/.Gush.new"; cp -R Gush.app "$apps/.Gush.new"
    rm -rf "$apps/Gush.app"; mv "$apps/.Gush.new" "$apps/Gush.app"
    cp gush "$bin/.gush.new"; mv -f "$bin/.gush.new" "$bin/gush"
    echo "Installed Gush.app in $apps, and gush in $bin."
else
    rm -rf "$lib.new"; mkdir -p "$lib.new"; cp -R gush gush-window lib assets "$lib.new/"
    rm -rf "$lib.old"; if [ -d "$lib" ]; then mv "$lib" "$lib.old"; fi; mv "$lib.new" "$lib"; rm -rf "$lib.old"
    ln -s "$lib/gush" "$bin/.gush.new"; mv -f "$bin/.gush.new" "$bin/gush"
    mkdir -p "$(dirname "$menu")" "$(dirname "$picture")"; cp assets/app/blood.png "$picture"
    printf '[Desktop Entry]\nType=Application\nName=Gush\nComment=One window for every coding agent\nExec="%s"\nIcon=gush\nTerminal=false\nCategories=Development;\nStartupWMClass=gush\n' "$lib/gush-window" > "$menu"
    echo "Installed gush in $bin, and Gush in your applications menu."
    missing=$(ldd "$lib/gush-window" 2>/dev/null | awk '/not found/ { print $1 }' | tr '\n' ' ')
    if [ -n "$missing" ]; then echo "The window still needs: $missing"; echo "On Ubuntu and Debian: sudo apt install libwayland-client0 libxkbcommon0 libxcb1 libxcb-randr0 libharfbuzz0b libfontconfig1 libfreetype6 libdbus-1-3 libvulkan1 mesa-vulkan-drivers"; echo "Everything on the command line works without it."; fi
fi
case ":$PATH:" in *":$bin:"*) ;; *) echo "Your terminal doesn't look in $bin yet. Add this to your shell's start file, then open a new terminal:"; echo "  export PATH=\"\$HOME/.local/bin:\$PATH\"" ;; esac
if [ "$("$bin/gush" engine status 2>/dev/null | cut -c1-7)" = "running" ]; then echo "An older Gush is still running. When its agents are done: gush engine restart"; fi
echo "Start with: gush --help"
