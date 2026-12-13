#!/bin/bash

# makedist-wasm.sh builds the Web (Wasm) version of the plug-in with CMake and copies the
# distribution (index.html, scripts/, styles/ ...) to build-web-wasm/
#
# Arguments:
# 1st argument : either "on" or "off" - whether to launch emrun after compilation
# 2nd argument : browser - "chrome", "safari", or "firefox"
#
# requires: the Emscripten SDK environment (source emsdk_env.sh), cmake (3.25+) and ninja

set -euo pipefail

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
PROJECT_ROOT="$SCRIPT_DIR/.."

PROJECT_NAME=PluginTemplateIGraphics
EMRUN_BROWSER=chrome
LAUNCH_EMRUN=1

if [ "${1:-}" = "off" ]; then
  LAUNCH_EMRUN=0
fi

if [ "$#" -ge 2 ]; then
  EMRUN_BROWSER="$2"
fi

cd "$PROJECT_ROOT"

TOOLCHAIN="${EMSDK:?EMSDK must be set (source emsdk_env.sh)}/upstream/emscripten/cmake/Modules/Platform/Emscripten.cmake"
BUILD_DIR=build-web
DIST_DIR=build-web-wasm

echo "============================================================"
echo "BUILDING $PROJECT_NAME-wasm-dist"
echo "============================================================"

cmake -S . -B $BUILD_DIR -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$TOOLCHAIN" \
  -DCMAKE_BUILD_TYPE=Release

cmake --build $BUILD_DIR --target "$PROJECT_NAME-wasm-dist"

# Copy the distribution to build-web-wasm. If that is a git checkout (e.g. of gh-pages),
# keep its .git and replace everything else.
if [ -d $DIST_DIR/.git ]; then
  find $DIST_DIR -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
else
  rm -rf $DIST_DIR
  mkdir $DIST_DIR
fi

cp -R "$BUILD_DIR/out/$PROJECT_NAME/." $DIST_DIR/

echo ""
echo "============================================================"
echo "BUILD COMPLETE"
echo "============================================================"
echo ""
echo "Output: $DIST_DIR/"
echo ""
echo "Your server MUST send these headers for SharedArrayBuffer:"
echo "  Cross-Origin-Opener-Policy: same-origin"
echo "  Cross-Origin-Embedder-Policy: require-corp"
echo "See modules/iPlug2/Documentation/wasm.md for a local server that does."

if [ "$LAUNCH_EMRUN" -eq 1 ]; then
  echo ""
  echo "Launching browser with emrun..."
  cd $DIST_DIR
  emrun --browser "$EMRUN_BROWSER" --no_emrun_detect index.html
else
  echo ""
  echo "Not launching browser (use 'on' argument to launch)"
fi
