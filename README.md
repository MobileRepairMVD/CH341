# MR Flash — Programador de BIOS SPI con CH341A (Linux)

App propia de MobileRepair MVD para leer, borrar, escribir y verificar memorias SPI 25xx
(BIOS de notebooks, PCs, placas de video, routers, TV…) con el programador CH341A.
El driver USB está escrito desde cero (pyusb), sin flashrom ni dependencias de Windows.

## Instalar (Debian / Ubuntu)

```
git clone https://www.mobilerepair.com.uy/git/Robin/mr-flash.git
cd mr-flash
./install.sh
```

Después **desenchufá y volvé a enchufar** el CH341A. Se abre desde el menú («MR Flash») o con `mr-flash`.
Probar sin programador: `MRFLASH_DEMO=1 mr-flash` (usa una flash W25Q64 emulada).

## Dependencias: todo desde Gitea

| Dependencia | De dónde sale |
|---|---|
| Código de MR Flash | este repo |
| pyusb 1.3.1 | incluido en `mrflash/_vendor/` (licencia BSD en `LICENSE.pyusb`) |
| Logo | `assets/logo.png` de este repo |
| PySide6_Essentials + shiboken6 | registro PyPI de Gitea: `/git/api/packages/Robin/pypi/simple/` |
| python3, python3-venv, libusb, librerías X11/GL | sistema base (apt), solo si faltan |

Para cambiar el logo reemplazá `assets/logo.png`; los colores están en el diccionario `T` de `mrflash/gui.py`.

`install.sh` crea un entorno virtual en `/opt/mr-flash/venv` e instala PySide6 **solo** desde Gitea
(`--index-url`). Si hay una versión más nueva publicada la actualiza; si ya está al día no baja nada.
Si Gitea no responde, sigue usando la versión ya instalada.

### Publicar o actualizar PySide6 en Gitea

```
export GITEA_TOKEN=<token con permiso write:package>
./publish-deps.sh            # última versión de PySide6
./publish-deps.sh 6.10.3     # una versión concreta
```

Baja los paquetes para x86_64 y aarch64 y los sube a tu registro. Es el único momento en que se contacta PyPI.

### Actualizaciones de la app

- Al abrirse, la app consulta la versión publicada en la rama `main` y avisa en el registro si hay una nueva.
- `mr-flash --update` baja la última versión desde Gitea, la reinstala y actualiza PySide6 si hay uno más nuevo.
- `mr-flash --version` muestra la versión instalada y la disponible.
- Si el repo o los paquetes son privados: `echo TOKEN | sudo tee /etc/mr-flash/token` (permiso read).

## Uso por terminal

```
mr-flash detect
mr-flash read  backup.bin
mr-flash write bios.bin        # desprotege + borra + escribe + verifica
mr-flash verify bios.bin
mr-flash erase
mr-flash unprotect
mr-flash read dump.bin --size 0x800000   # chip no reconocido
```

## Funciones

- Detección por JEDEC ID con base de ~110 chips (Winbond, Macronix, GigaDevice, EON, XMC, Micron,
  Spansion, ISSI, PUYA, Zbit, Boya, XTX, SST…) y regla genérica para los que no están.
- Aviso de chips de **1.8 V** (MX25U, W25Q..FW, GD25LQ…).
- Lectura / borrado / escritura por páginas / verificación / blank check / desprotección (BP/SRP).
- Chips de 32 MB con direccionamiento de 4 bytes.
- Backup automático en `~/MR-Flash/backups/` al leer y antes de escribir.
- Visor hex con «ir a dirección», CRC32 y SHA-256 del buffer.

## Avisos de hardware

- Muchos CH341A negros sacan **5 V en las líneas de datos** aunque el chip se alimente con 3.3 V.
  Conviene hacerle el mod de 3.3 V o usar un CH341A verde/v1.7.
- Chips de 1.8 V: siempre con el adaptador de 1.8 V.
- Con la pinza en placa: equipo sin batería ni cargador. Si no detecta, probá desoldando el chip
  (otros componentes de la placa pueden cargar el bus).
- Pin 1 de la pinza (cable rojo) = punto del chip.

## Limitaciones actuales

- SST25VF016B/032B (programación AAI): sólo lectura.
- Memorias I2C 24xx y Microwire 93xx: todavía no (el CH341A las soporta; se pueden sumar).
- Archivos `.cap` del fabricante (ASUS, etc.) traen cabecera: hay que extraer la imagen antes de grabar.

## Estructura

```
mrflash/ch341a.py    driver USB del CH341A (protocolo UIO/SPI stream)
mrflash/spiflash.py  comandos SPI NOR (RDID, READ, PP, SE, CE, WRSR…)
mrflash/chips.py     base de datos de chips
mrflash/gui.py       interfaz PySide6
mrflash/emulator.py  CH341A + flash emulados (modo demo / tests)
mrflash/config.py    URLs de Gitea (repo, registro PyPI, actualizaciones)
mrflash/updater.py   chequeo y actualización desde Gitea
mrflash/_vendor/     pyusb incluido
publish-deps.sh      sube PySide6 al registro PyPI de Gitea
tests/test_flash.py  pruebas contra el emulador
```
