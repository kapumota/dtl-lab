#!/usr/bin/env bash
# Valida una copia aislada de los archivos de trabajo, incluso dentro del contenedor.
set -euo pipefail
root="$(cd "${1:?indique el repositorio}" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
tar -C "$root" --exclude=__pycache__ --exclude=verification-output -cf - \
  src scripts docs experiments specs results .github manuscript Makefile README.md LICENCE CHANGELOG.md pom.xml CITATION.cff | tar -C "$work" -xf -
git -C "$work" init -q
git -C "$work" add -A
make -C "$work" validate
