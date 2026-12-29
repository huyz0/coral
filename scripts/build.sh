#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ -x .toolchain/clang/usr/lib/llvm-19/bin/clang ]; then
    clang_root="$PWD/.toolchain/clang/usr"
    export BLOOD_CC="$clang_root/lib/llvm-19/bin/clang"
    export PATH="$clang_root/lib/llvm-19/bin:$PATH"
    export LD_LIBRARY_PATH="$clang_root/lib/x86_64-linux-gnu:$clang_root/lib/llvm-19/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
mkdir -p build
.toolchain/blood build --release -o build/coral
