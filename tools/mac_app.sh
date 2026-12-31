#!/bin/sh
# Makes Gush.app on a Mac: the window, `gush` beside it, and its pictures. Signed for this computer only.
#
#   sh tools/mac_app.sh [FOLDER]        FOLDER gets Gush.app. Without one it's out/
set -eu
cd "$(dirname "$0")/.."
to=${1:-out}; app="$to/Gush.app"; made=$(mktemp -d "$to/.gush-app.XXXXXX"); trap 'rm -rf "$made"' EXIT
export BLOOD_CPU=${BLOOD_CPU:-generic}
blood build gush.main -o out/gush-window
blood build gush.cli.main -o out/gush
c="$made/Gush.app/Contents"; mkdir -p "$c/MacOS" "$c/Resources/assets"
cp out/gush-window "$c/MacOS/gush-window"; cp out/gush "$c/MacOS/gush"
for d in fonts icons scenes app; do cp -R "assets/$d" "$c/Resources/assets/"; done
# This one is never built anew, or macOS would ask for a password after every update.
(cd mackeys && shasum -a 256 -c gush-keys.sha256 >/dev/null) || { echo "mackeys/gush-keys has changed. It has to stay exactly as it is" >&2; exit 1; }
cp mackeys/gush-keys "$c/MacOS/gush-keys"; chmod 755 "$c/MacOS/gush-keys"
iconutil -c icns app/mac/gush.iconset -o "$c/Resources/gush.icns"
cat > "$c/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Gush</string>
  <key>CFBundleDisplayName</key><string>Gush</string>
  <key>CFBundleIdentifier</key><string>app.gush.window</string>
  <key>CFBundleExecutable</key><string>gush-window</string>
  <key>CFBundleIconFile</key><string>gush</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>VERSION</string>
  <key>CFBundleVersion</key><string>1</string>
  <key>LSMinimumSystemVersion</key><string>15.0</string>
  <key>LSApplicationCategoryType</key><string>public.app-category.developer-tools</string>
  <key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
version=$(sed -n 's/^pub const VERSION: str = "\(.*\)"$/\1/p' core/version.blood); [ -n "$version" ] || { echo "core/version.blood has no version" >&2; exit 1; }
sed -i '' "s/<string>VERSION</<string>$version</" "$c/Info.plist"
plutil -lint "$c/Info.plist" >/dev/null
# Not --deep: that would sign gush-keys again.
codesign --force --sign - "$c/MacOS/gush"
codesign --force --sign - "$made/Gush.app"
cmp -s mackeys/gush-keys "$c/MacOS/gush-keys" || { echo "gush-keys changed while signing" >&2; exit 1; }
codesign --verify --deep --strict "$made/Gush.app"
# The old one makes room only once the new one is whole.
rm -rf "$app"; mv "$made/Gush.app" "$app"
du -sh "$app"
