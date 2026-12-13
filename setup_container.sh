#!/bin/bash
set -euo pipefail

# This script initializes the cloned iPlug2Templates repo, downloading dependencies, and tools

cd "$(dirname "$0")"

# Use sudo for system-wide installs when not already root (e.g. a non-root devcontainer user)
SUDO=""
if [ "$(id -u)" -ne 0 ]; then
  SUDO="sudo"
fi

echo "Initializing submodule..."
git submodule update --init

echo "Downloading iPlug2 SDKs..."
(cd modules/iPlug2/Dependencies/IPlug && ./download-iplug-sdks.sh)

# Not necessary until we have WASM libs
# echo "Downloading iPlug2 prebuilt libs..."
# (cd modules/iPlug2/Dependencies && ./download-prebuilt-libs.sh)

echo "Downloading mkcert..."
wget https://github.com/FiloSottile/mkcert/releases/download/v1.4.3/mkcert-v1.4.3-linux-amd64 -O mkcert
chmod +x mkcert
$SUDO mv mkcert /usr/local/bin
mkcert -install
