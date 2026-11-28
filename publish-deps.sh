#!/usr/bin/env bash
# Baja PySide6 (solo los módulos que usa MR Flash) y lo sube al registro PyPI de tu Gitea.
# Se corre una vez, y de nuevo cuando quieras pasar a una versión más nueva de PySide6.
#
#   export GITEA_TOKEN=xxxxxxxx      # token con permiso write:package
#   ./publish-deps.sh                # última versión
#   ./publish-deps.sh 6.10.3         # una versión concreta
set -e
GITEA="${MRFLASH_GITEA:-https://www.mobilerepair.com.uy/git}"
OWNER=Robin
UPLOAD="$GITEA/api/packages/$OWNER/pypi"
: "${GITEA_TOKEN:?Primero: export GITEA_TOKEN=<token de Gitea con permiso write:package>}"
command -v curl >/dev/null || { echo "Falta curl (sudo apt install curl)"; exit 1; }

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
python3 -m venv "$WORK/venv"
PIP="$WORK/venv/bin/pip"
export PIP_DISABLE_PIP_VERSION_CHECK=1
export PIP_TIMEOUT="${PIP_TIMEOUT:-120}" PIP_RETRIES="${PIP_RETRIES:-10}" PIP_RESUME_RETRIES="${PIP_RESUME_RETRIES:-20}"

dl() {  # dl <arch> <paquete==versión>
    local arch="$1" spec="$2" plats=""
    for g in 17 28 31 34 35 39; do plats="$plats --platform manylinux_2_${g}_${arch}"; done
    "$PIP" download -q --only-binary=:all: --no-deps --implementation cp \
        --python-version 3.9 --abi abi3 $plats -d "$WORK/w" "$spec"
}

SPEC="PySide6_Essentials${1:+==$1}"
echo "==> Bajando $SPEC (x86_64) desde PyPI"
dl x86_64 "$SPEC"
VER="$(ls "$WORK/w" | sed -n 's/^pyside6_essentials-\([0-9.]*\)-.*/\1/p' | head -1)"
[ -n "$VER" ] || { echo "No se pudo determinar la versión"; exit 1; }
echo "    versión: $VER"
dl x86_64 "shiboken6==$VER"
echo "==> Bajando aarch64 (Raspberry Pi / ARM; si no existe se saltea)"
dl aarch64 "PySide6_Essentials==$VER" 2>/dev/null || echo "    sin paquete aarch64"
dl aarch64 "shiboken6==$VER" 2>/dev/null || true

echo "==> Subiendo a $UPLOAD"
for f in "$WORK"/w/*.whl; do
    base="$(basename "$f")"
    name="$(echo "$base" | cut -d- -f1)"
    sha="$(sha256sum "$f" | cut -d' ' -f1)"
    code="$(curl -s -o "$WORK/resp" -w '%{http_code}' -u "$OWNER:$GITEA_TOKEN" \
        --form-string ":action=file_upload" --form-string "name=$name" \
        --form-string "version=$VER" --form-string "sha256_digest=$sha" \
        --form-string "requires_python=>=3.9" -F "content=@$f" "$UPLOAD")"
    case "$code" in
        201) echo "    subido     $base" ;;
        409) echo "    ya estaba  $base" ;;
        *)   echo "    ERROR $code $base: $(cat "$WORK/resp")"; exit 1 ;;
    esac
done
echo
echo "Listo. Índice para instalar: $UPLOAD/simple/"
