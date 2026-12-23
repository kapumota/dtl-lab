#!/usr/bin/env bash
# Descarga TLC 1.7.4 y Alloy 6.2.0 con huellas fijadas. Conserva el JAR de Alloy de Maven Central si ya esta,
# que es el de la campaña congelada. Si no, usa el de GitHub, que es el de las comprobaciones posteriores.
set -euo pipefail
root="$(cd "$(dirname "$0")/../../../.." && pwd)"
fetch_verified() {
  local url="$1" digest="$2" dest="$3" tmp
  mkdir -p "$(dirname "$dest")"
  if [[ -f "$dest" ]] && echo "$digest  $dest" | sha256sum -c --status; then return; fi
  tmp="$(mktemp "${dest}.XXXXXX")"
  if ! curl --fail --location --retry 3 --output "$tmp" "$url"; then
    rm -f "$tmp"; return 1
  fi
  if ! echo "$digest  $tmp" | sha256sum -c --status; then
    rm -f "$tmp"; echo "SHA-256 incorrecto: $url" >&2; return 1
  fi
  chmod 644 "$tmp"; mv "$tmp" "$dest"
}
fetch_verified "https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar" \
  "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88" "$root/.formal-tools/tla/1.7.4/tla2tools.jar"
alloy="$root/.formal-tools/alloy/6.2.0/org.alloytools.alloy.dist-6.2.0.jar"
if [[ -f "$alloy" ]] && echo "6037cbeee0e8423c1c468447ed10f5fcf2f2743a2ffc39cb1c81f2905c0fdb9d  $alloy" | sha256sum -c --status; then exit 0; fi
fetch_verified "https://github.com/AlloyTools/org.alloytools.alloy/releases/download/v6.2.0/org.alloytools.alloy.dist.jar" \
  "6b8c1cb5bc93bedfc7c61435c4e1ab6e688a242dc702a394628d9a9801edb78d" "$alloy"
