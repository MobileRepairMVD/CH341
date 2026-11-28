#!/usr/bin/env bash
set -e
sudo rm -rf /opt/mr-flash /usr/local/bin/mr-flash /usr/share/applications/mr-flash.desktop \
    /usr/share/icons/hicolor/256x256/apps/mr-flash.png \
    /etc/udev/rules.d/99-mr-flash-ch341a.rules /etc/modprobe.d/mr-flash.conf /etc/mr-flash
sudo udevadm control --reload-rules
echo "MR Flash desinstalado (los backups en ~/MR-Flash quedan)."
