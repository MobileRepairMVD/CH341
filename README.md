# MR Flash — Programador de BIOS SPI con CH341A (Linux)

App propia de MobileRepair MVD para leer, borrar, escribir y verificar memorias SPI 25xx
(BIOS de notebooks, PCs, placas de video, routers, TV…) con el programador CH341A.
El driver USB está escrito desde cero (pyusb), sin flashrom ni dependencias de Windows.

## Instalar (Debian 13)

```
tar xzf mr-flash-1.0.0.tar.gz
cd mr-flash
./install.sh
```

Después **desenchufá y volvé a enchufar** el CH341A. Se abre desde el menú («MR Flash») o con `mr-flash`.
Probar sin programador: `MRFLASH_DEMO=1 mr-flash` (usa una flash W25Q64 emulada).

## Logo propio

El instalador descarga el logo oficial desde mobilerepair.com.uy. Para usar otro, copiá un PNG
o directamente en `/opt/mr-flash/assets/logo.png`. Si no hay, se dibuja el logo «MR» por defecto.
Los colores están en el diccionario `T` al principio de `mrflash/gui.py`.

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
tests/test_flash.py  pruebas contra el emulador
```
