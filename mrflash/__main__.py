"""MR Flash — sin argumentos abre la interfaz; con argumentos funciona por terminal.

  mr-flash                      interfaz gráfica
  mr-flash detect               detecta el chip
  mr-flash read  dump.bin       lee el chip completo
  mr-flash write bios.bin       desprotege + borra + escribe + verifica
  mr-flash verify bios.bin      compara chip vs archivo
  mr-flash erase                borrado completo
  mr-flash unprotect            limpia bits de protección
  mr-flash --update             actualiza app y dependencias desde Gitea
  mr-flash --version
"""
import argparse
import sys
import time
import zlib


def bar(stage):
    t0 = time.time()

    def cb(done, total):
        pct = done / total if total else 0
        el = time.time() - t0
        spd = done / el / 1024 if el > 0 and stage != "Borrando" else 0
        fill = int(pct * 30)
        extra = f" {spd:6.0f} KB/s" if spd else ""
        sys.stdout.write(f"\r{stage:12} [{'#' * fill}{'.' * (30 - fill)}] {pct * 100:5.1f}%{extra}")
        sys.stdout.flush()
        if done >= total:
            sys.stdout.write("\n")
    return cb


def cli(argv):
    from .ch341a import CH341A, CH341AError
    from .chips import fmt_size
    from .spiflash import FlashError, SPIFlash

    ap = argparse.ArgumentParser(prog="mr-flash", description="MR Flash · programador BIOS CH341A")
    ap.add_argument("cmd", choices=["detect", "read", "write", "verify", "erase", "unprotect"])
    ap.add_argument("file", nargs="?")
    ap.add_argument("--size", type=lambda s: int(s, 0), help="forzar tamaño en bytes (chips no reconocidos)")
    ap.add_argument("--no-verify", action="store_true")
    ap.add_argument("-y", "--yes", action="store_true", help="no pedir confirmación")
    a = ap.parse_args(argv)
    if a.cmd in ("read", "write", "verify") and not a.file:
        ap.error("falta el archivo")
    try:
        with CH341A() as p:
            fl = SPIFlash(p)
            jid, chip = fl.detect()
            if chip is None:
                print(f"No responde ningún chip (ID {jid.hex()}). Revisá la pinza.")
                return 2
            if a.size:
                chip.size = a.size
            print(f"Chip: {chip.vendor} {chip.name} · {fmt_size(chip.size)} · ID {chip.jedec_str}"
                  + ("  ⚠ 1.8V" if chip.voltage < 3 else ""))
            if a.cmd == "detect":
                s1, s2 = fl.status()
                print(f"Status: SR1=0x{s1:02X}" + (f" SR2=0x{s2:02X}" if s2 is not None else ""))
                return 0
            if not chip.size:
                print("Tamaño desconocido: usá --size 0x800000")
                return 2
            if a.cmd == "read":
                data = fl.read(progress=bar("Leyendo"))
                open(a.file, "wb").write(data)
                print(f"OK → {a.file}  CRC32 {zlib.crc32(data) & 0xFFFFFFFF:08X}")
            elif a.cmd == "verify":
                data = open(a.file, "rb").read()
                cnt, diffs, _ = fl.verify(data, progress=bar("Verificando"))
                print("Verificación OK" if not cnt else f"FALLÓ: {cnt} bytes distintos (primero 0x{diffs[0][0]:08X})")
                return 0 if not cnt else 1
            elif a.cmd == "unprotect":
                print(f"SR1 = 0x{fl.unprotect():02X}")
            elif a.cmd in ("erase", "write"):
                data = open(a.file, "rb").read() if a.cmd == "write" else None
                if not a.yes and input(f"¿{a.cmd} {chip.name}? [s/N] ").lower() not in ("s", "si", "y"):
                    return 1
                if fl.status()[0] & 0x9C:
                    fl.unprotect()
                fl.erase_chip(progress=bar("Borrando"))
                if data is not None:
                    fl.write(data, progress=bar("Escribiendo"))
                    if not a.no_verify:
                        cnt, _, _ = fl.verify(data, progress=bar("Verificando"))
                        print("Verificación OK" if not cnt else f"FALLÓ: {cnt} bytes distintos")
                        return 0 if not cnt else 1
                print("OK")
    except (CH341AError, FlashError) as e:
        print("Error:", e)
        return 1
    except KeyboardInterrupt:
        print("\nCancelado")
        return 130
    return 0


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("--update", "update"):
        from .updater import update
        sys.exit(update("--force" in sys.argv))
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-V"):
        from . import __version__
        from .updater import is_newer, latest_version
        r = latest_version()
        print(f"MR Flash {__version__}" + (f"  (nueva en Gitea: {r})" if is_newer(r) else ""))
        sys.exit(0)
    if len(sys.argv) > 1:
        sys.exit(cli(sys.argv[1:]))
    from .gui import main as gui_main
    sys.exit(gui_main())


if __name__ == "__main__":
    main()
