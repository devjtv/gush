#!/bin/sh
# Checks, tests, builds and packs Gush on Linux and Mac. On Windows it's build.ps1.
#
#   ./build.sh            check, lint, test and build
#   ./build.sh check      also: lint, test, build
#   ./build.sh pack       a folder that can be installed anywhere, in out/pack
#
# The window on Linux needs these to build: libwayland-dev libxkbcommon-dev libxcb1-dev libxcb-randr0-dev libxcb-render0-dev
# libfreetype-dev libharfbuzz-dev libfontconfig-dev libdbus-1-dev, and wgpu-native v29 in /usr/local.
set -eu
# Without this, a Mac's tar can put a hidden ._ file beside a program.
export COPYFILE_DISABLE=1
cd "$(dirname "$0")"; mkdir -p out
export BLOOD_CPU="${BLOOD_CPU:-generic}"
what=${1:-all}; [ $# -gt 0 ] && shift
system=$(uname -s); case "$(uname -m)" in x86_64|amd64) chip=x64 ;; *) chip=arm64 ;; esac

build() {
    blood build gush.main -o out/gush-window
    blood build gush.cli.main -o out/gush
    [ "$system" = Linux ] || return 0
    # The window looks for what draws it in `lib` beside itself, so nothing has to be installed for everyone.
    LC_ALL=C sed -i 's#\x00/usr/local/lib\x00#\x00$ORIGIN/lib\x00\x00\x00\x00#' out/gush-window
    mkdir -p out/lib; cp -L "${WGPU_LIB:-/usr/local/lib/libwgpu_native.so}" out/lib/
}

pack() {
    if [ "$system" = Darwin ]; then name=gush-mac-$chip; else name=gush-linux-$chip; fi
    to=out/pack/$name; rm -rf "$to"; mkdir -p "$to"
    if [ "$system" = Darwin ]; then sh tools/mac_app.sh "$to"; cp out/gush "$to/"
    else cp out/gush out/gush-window "$to/"; mkdir -p "$to/lib" "$to/assets"; cp out/lib/libwgpu_native.so "$to/lib/"; for d in fonts icons scenes app; do cp -R "assets/$d" "$to/assets/"; done; fi
    cp tools/install.sh "$to/"
    (cd "$to"; if command -v sha256sum >/dev/null; then sum=sha256sum; else sum="shasum -a 256"; fi; find . -type f ! -name SHA256SUMS | LC_ALL=C sort | while read -r f; do $sum "$f"; done > SHA256SUMS)
    tar -C out/pack -czf "out/pack/$name.tar.gz" "$name"; du -sh "out/pack/$name.tar.gz"
}

case "$what" in
    all) blood check; blood lint; blood test; build ;;
    check|lint|test) blood "$what" "$@" ;;
    build) build ;;
    pack) build; pack ;;
    pack-only) pack ;;
    *) echo "Use: ./build.sh [check|lint|test|build|pack]" >&2; exit 1 ;;
esac
