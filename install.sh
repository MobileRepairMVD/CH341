#!/usr/bin/env bash
# Instalador de MR Flash para Debian 12/13 (y derivados)
set -e
cd "$(dirname "$0")"
APP=/opt/mr-flash
LOGO_URL="https://www.mobilerepair.com.uy/wp-content/uploads/2025/01/281450878_102419709146100_6851285308930296655_n-removebg-preview.png"

echo "==> Dependencias"
sudo apt-get update -qq
sudo apt-get install -y python3 python3-usb libusb-1.0-0 wget
sudo apt-get install -y python3-pyside6.qtcore python3-pyside6.qtgui python3-pyside6.qtwidgets 2>/dev/null || true

echo "==> Copiando a $APP"
sudo rm -rf "$APP/mrflash"
sudo mkdir -p "$APP/assets"
sudo cp -r mrflash "$APP/"
sudo cp -r assets/. "$APP/assets/"

if [ ! -f assets/logo.png ]; then
    echo "==> Descargando logo de MobileRepair MVD"
    if sudo wget -q -T 10 -O "$APP/assets/logo.png" "$LOGO_URL"; then
        echo "    logo OK"
    else
        sudo rm -f "$APP/assets/logo.png"
        echo "    no se pudo bajar el logo; se usa el logo MR por defecto"
    fi
fi

PY=python3
if ! python3 -c "import PySide6.QtWidgets, usb" 2>/dev/null; then
    echo "==> PySide6 no está en apt; creando entorno virtual en $APP/venv"
    sudo apt-get install -y python3-venv python3-pip
    sudo python3 -m venv "$APP/venv"
    sudo "$APP/venv/bin/pip" install -q PySide6 pyusb
    PY="$APP/venv/bin/python"
fi

echo "==> Regla udev (acceso al CH341A sin root)"
echo 'SUBSYSTEM=="usb", ATTR{idVendor}=="1a86", ATTR{idProduct}=="5512", MODE="0666", TAG+="uaccess"' | \
    sudo tee /etc/udev/rules.d/99-mr-flash-ch341a.rules >/dev/null
# el kernel 6.x trae un driver spi-ch341 que puede tomar el dispositivo
echo "blacklist spi_ch341" | sudo tee /etc/modprobe.d/mr-flash.conf >/dev/null
sudo modprobe -r spi_ch341 2>/dev/null || true
sudo udevadm control --reload-rules
sudo udevadm trigger --subsystem-match=usb

echo "==> Lanzador"
printf '#!/bin/sh\ncd %s && exec %s -m mrflash "$@"\n' "$APP" "$PY" | sudo tee /usr/local/bin/mr-flash >/dev/null
sudo chmod +x /usr/local/bin/mr-flash

ICON="$APP/assets/icon.png"
[ -f "$APP/assets/logo.png" ] && ICON="$APP/assets/logo.png"
sudo install -Dm644 "$ICON" /usr/share/icons/hicolor/256x256/apps/mr-flash.png
sudo tee /usr/share/applications/mr-flash.desktop >/dev/null <<EOF
[Desktop Entry]
Name=MR Flash
Comment=Programador de BIOS SPI con CH341A
Exec=mr-flash
Icon=mr-flash
Terminal=false
Type=Application
Categories=Development;Electronics;
EOF
sudo gtk-update-icon-cache -q /usr/share/icons/hicolor 2>/dev/null || true

echo
echo "Listo. Desenchufá y volvé a enchufar el CH341A, y abrí «MR Flash» desde el menú o con: mr-flash"
echo "Modo prueba sin programador: MRFLASH_DEMO=1 mr-flash"
