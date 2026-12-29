#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
[ "$(uname -s)" = Linux ] && [ "$(uname -m)" = x86_64 ] || { echo "This bootstrap is for Linux x86_64" >&2; exit 1; }
if [ -x .toolchain/blood ]; then
    .toolchain/blood --version | grep '^blood 0\.0\.25 '
    exit
fi
archive=$(mktemp)
trap 'rm -f "$archive"' EXIT
curl -fL --retry 2 'https://github.com/anomalyco/blood/releases/download/v0.0.25/blood-0.0.25-linux-x86_64.tar.gz' -o "$archive"
printf '0c5e90877eda2a174500dbe02f37b35b0c5e771a7e60919b3eb42cb517fd7e84  %s\n' "$archive" | sha256sum -c -
mkdir -p .toolchain
tar -xzf "$archive" -C .toolchain
.toolchain/blood --version
