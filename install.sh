#!/usr/bin/env bash
# Instalador / actualizador de MR Flash.
# La app y sus dependencias (PySide6) salen de tu Gitea. De Debian solo se usa
# el sistema base (python3, libusb y librerías gráficas), y solo si falta algo.
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"
APP=/opt/mr-flash
GITEA="${MRFLASH_GITEA:-https://www.mobilerepair.com.uy/git}"
OWNER=Robin
REPO=mr-flash
PYPI="$GITEA/api/packages/$OWNER/pypi/simple/"
RAW="$GITEA/$OWNER/$REPO/raw/branch/main"

# token opcional, para repo o paquetes privados
TOKEN="${MRFLASH_TOKEN:-}"
if [ -z "$TOKEN" ] && [ -r /etc/mr-flash/token ]; then TOKEN="$(cat /etc/mr-flash/token)"; fi
INDEX="$PYPI"
if [ -n "$TOKEN" ]; then INDEX="${PYPI/https:\/\//https://$OWNER:$TOKEN@}"; fi

echo "==> Paquetes base del sistema"
BASE="python3 python3-venv libusb-1.0-0 libegl1 libgl1 libfontconfig1 libdbus-1-3 \
libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 \
libxcb-randr0 libxcb-render-util0 libxcb-shape0 libxcb-xkb1"
MISSING=""
for p in $BASE; do
    dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q "install ok installed" || MISSING="$MISSING $p"
done
if [ -n "$MISSING" ]; then
    echo "    faltan:$MISSING"
    sudo apt-get update -qq
    sudo apt-get install -y $MISSING || echo "    (aviso: algún paquete no se pudo instalar; se sigue igual)"
else
    echo "    todo instalado"
fi

echo "==> Copiando la app a $APP"
sudo mkdir -p "$APP/assets"
if [ "$SRC" != "$APP" ]; then
    sudo rm -rf "$APP/mrflash"
    sudo cp -r "$SRC/mrflash" "$APP/"
    sudo cp -r "$SRC/assets/." "$APP/assets/"
    sudo cp "$SRC/install.sh" "$SRC/uninstall.sh" "$SRC/README.md" "$APP/"
fi
sudo find "$APP" -name __pycache__ -prune -exec rm -rf {} +

if [ ! -f "$APP/assets/logo.png" ]; then
    echo "==> Descargando el logo desde Gitea"
    sudo python3 - "$RAW/assets/logo.png" "$APP/assets/logo.png" "$TOKEN" <<'PY' || echo "    no se pudo; se usa el logo MR por defecto"
import sys, urllib.request
url, out, tok = sys.argv[1], sys.argv[2], sys.argv[3]
req = urllib.request.Request(url, headers={"User-Agent": "MR-Flash-installer"})
if tok:
    req.add_header("Authorization", "token " + tok)
try:
    data = urllib.request.urlopen(req, timeout=10).read()
except Exception as e:
    raise SystemExit(f"    {e}")
if not data.startswith(b"\x89PNG"):
    raise SystemExit("    lo descargado no es un PNG")
open(out, "wb").write(data)
print("    logo OK")
PY
fi

echo "==> PySide6 desde tu Gitea"
echo "    $PYPI"
[ -x "$APP/venv/bin/python" ] || sudo python3 -m venv "$APP/venv"
PIPENV="PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1"
SRCDEP="tu Gitea"
if sudo env $PIPENV "$APP/venv/bin/pip" install -q --upgrade --index-url "$INDEX" PySide6_Essentials; then
    PY="$APP/venv/bin/python"
    SRCDEP="tu Gitea (última versión publicada)"
elif "$APP/venv/bin/python" -c "import PySide6.QtWidgets" 2>/dev/null; then
    echo "    Gitea no respondió: se mantiene la versión que ya estaba instalada"
    PY="$APP/venv/bin/python"
    SRCDEP="la instalación anterior"
elif python3 -c "import PySide6.QtWidgets" 2>/dev/null; then
    echo "    Gitea no respondió: se usa el PySide6 del sistema"
    PY=python3
    SRCDEP="el sistema"
else
    echo "ERROR: no se pudo instalar PySide6 desde $PYPI"
    echo "       ¿Corriste publish-deps.sh? ¿Hay conexión con Gitea?"
    exit 1
fi
"$PY" -c "import PySide6; print('    PySide6', PySide6.__version__, '· origen: $SRCDEP')"

echo "==> Acceso USB al CH341A sin root (udev)"
sudo mkdir -p /etc/udev/rules.d /etc/modprobe.d
echo 'SUBSYSTEM=="usb", ATTR{idVendor}=="1a86", ATTR{idProduct}=="5512", MODE="0666", TAG+="uaccess"' | \
    sudo tee /etc/udev/rules.d/99-mr-flash-ch341a.rules >/dev/null
# el kernel 6.x trae un driver spi-ch341 que puede quedarse con el dispositivo
echo "blacklist spi_ch341" | sudo tee /etc/modprobe.d/mr-flash.conf >/dev/null
sudo modprobe -r spi_ch341 2>/dev/null || true
sudo udevadm control --reload-rules
sudo udevadm trigger --subsystem-match=usb

echo "==> Lanzador y acceso en el menú"
printf '#!/bin/sh\ncd %s && exec %s -m mrflash "$@"\n' "$APP" "$PY" | sudo tee /usr/local/bin/mr-flash >/dev/null
sudo chmod +x /usr/local/bin/mr-flash
ICON="$APP/assets/icon.png"
[ -f "$APP/assets/logo.png" ] && ICON="$APP/assets/logo.png"
sudo install -Dm644 "$ICON" /usr/share/icons/hicolor/256x256/apps/mr-flash.png
printf '[Desktop Entry]\nName=MR Flash\nComment=Programador de BIOS SPI con CH341A\nExec=mr-flash\nIcon=mr-flash\nTerminal=false\nType=Application\nCategories=Development;Electronics;\n' | \
    sudo tee /usr/share/applications/mr-flash.desktop >/dev/null
sudo gtk-update-icon-cache -q /usr/share/icons/hicolor 2>/dev/null || true

VER="$("$PY" -c "import sys; sys.path.insert(0, '$APP'); import mrflash; print(mrflash.__version__)")"
echo
echo "Listo: MR Flash $VER instalado."
echo "  Abrir:       mr-flash   (o desde el menú)"
echo "  Actualizar:  mr-flash --update"
echo "  Demo:        MRFLASH_DEMO=1 mr-flash"
