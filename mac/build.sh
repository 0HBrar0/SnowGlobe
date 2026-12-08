#!/bin/bash
# Builds SnowGlobe.app (Apple silicon + Intel) and zips it to mac/dist/SnowGlobe-mac.zip.
# Run on a Mac with Xcode or the Xcode command line tools: ./build.sh
set -euo pipefail

cd "$(dirname "$0")"
HERE="$(pwd)"
ASSETS="$HERE/../assets"
DIST="$HERE/dist"
APP="$DIST/SnowGlobe.app"

swift build -c release --arch arm64 --arch x86_64

BIN_DIR="$(swift build -c release --arch arm64 --arch x86_64 --show-bin-path)"
BIN="$BIN_DIR/SnowGlobe"
if [ ! -f "$BIN" ]; then
    BIN="$HERE/.build/apple/Products/Release/SnowGlobe"
fi
if [ ! -f "$BIN" ]; then
    echo "Could not find the built SnowGlobe binary" >&2
    exit 1
fi

rm -rf "$APP" "$DIST/SnowGlobe-mac.zip"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"

cp "$BIN" "$APP/Contents/MacOS/SnowGlobe"
chmod +x "$APP/Contents/MacOS/SnowGlobe"
cp "$HERE/Info.plist" "$APP/Contents/Info.plist"
printf 'APPL????' > "$APP/Contents/PkgInfo"

if [ -f "$ASSETS/icon/SnowGlobe.icns" ]; then
    cp "$ASSETS/icon/SnowGlobe.icns" "$APP/Contents/Resources/SnowGlobe.icns"
fi
ditto "$ASSETS" "$APP/Contents/Resources/assets"

codesign --force --deep -s - "$APP"
codesign --verify --deep "$APP"

ditto -c -k --keepParent "$APP" "$DIST/SnowGlobe-mac.zip"
echo "Built $DIST/SnowGlobe-mac.zip"
