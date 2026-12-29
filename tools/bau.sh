#!/usr/bin/env bash
# Baut spiel/ (und mit "alles" auch klang/) nach app/*.wasm. Braucht blood 0.0.26 und LLVM 23, Pfade siehe README.
set -e
cd "$(dirname "$0")/.."
bau() { (cd "$1" && blood check . && blood build . --target wasm32-unknown-unknown --emit cdylib --opt 3 -o "../app/$2.wasm"); ls -l "app/$2.wasm"; }
bau spiel cruiser
[ "$1" = alles ] && bau klang klang || true
