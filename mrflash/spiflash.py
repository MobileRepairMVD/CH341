"""Operaciones sobre memorias SPI NOR 25xx usando el driver CH341A."""
import time

from .chips import identify

READ_BLOCK = 4096
PAGE = 256
SECTOR = 4096


class Cancelled(Exception):
    pass


class FlashError(Exception):
    pass


class SPIFlash:
    def __init__(self, prog, chip=None):
        self.p = prog
        self.chip = chip

    # ------------------------------------------------------------- básicos
    def rdid(self):
        jid = self.p.spi(b"\x9f", 3)
        self.p.release()
        return jid

    def detect(self):
        jid = self.rdid()
        self.chip = identify(jid)
        return jid, self.chip

    def rdsr(self):
        return self.p.spi(b"\x05", 1)[0]

    def rdsr2(self):
        return self.p.spi(b"\x35", 1)[0]

    # Sólo estos fabricantes usan 0x35 como "leer SR2". En Macronix e ISSI 0x35
    # es EQIO/QPIEN (entra en modo QPI y el chip deja de responder en SPI).
    SR2_OK = (0xEF, 0xC8, 0x85, 0x5E, 0x68, 0x0B, 0xA1)

    def status(self):
        s1 = self.rdsr()
        s2 = None
        if self.chip and self.chip.jedec[0] in self.SR2_OK:
            s2 = self.rdsr2()
        self.p.release()
        return s1, s2

    def wren(self):
        self.p.spi(b"\x06")
        sr = self.rdsr()
        if not sr & 0x02:
            raise FlashError(f"El chip no aceptó Write Enable (SR=0x{sr:02X}). ¿WP# en bajo o chip protegido?")

    def wait_ready(self, timeout=10.0, tick=None):
        t0 = time.time()
        while True:
            sr = self.rdsr()
            if not sr & 0x01:
                return sr
            if time.time() - t0 > timeout:
                raise FlashError("Timeout esperando que el chip termine (bit WIP)")
            if tick:
                tick(time.time() - t0)
            time.sleep(0.002)

    def _a(self, addr):
        if self.chip and self.chip.addr4:
            return addr.to_bytes(4, "big")
        return addr.to_bytes(3, "big")

    def _op(self, op3, op4):
        return op4 if (self.chip and self.chip.addr4) else op3

    def _need_chip(self):
        if not self.chip or not self.chip.size:
            raise FlashError("No hay chip seleccionado / tamaño desconocido")

    # --------------------------------------------------------------- lectura
    def read(self, start=0, length=None, progress=None, cancel=None):
        self._need_chip()
        length = self.chip.size - start if length is None else length
        out = bytearray()
        op = self._op(0x03, 0x13)
        try:
            while len(out) < length:
                if cancel and cancel():
                    raise Cancelled()
                n = min(READ_BLOCK, length - len(out))
                addr = start + len(out)
                out += self.p.spi(bytes([op]) + self._a(addr), n)
                if progress:
                    progress(len(out), length)
        finally:
            self.p.release()
        return bytes(out)

    # --------------------------------------------------------------- borrado
    def erase_chip(self, progress=None, cancel=None):
        self._need_chip()
        # estimado: ~ 2.5 s por MB en chips típicos (W25Q64 ~ 20 s)
        est = max(5.0, self.chip.size / (1024 * 1024) * 2.5)
        try:
            self.wren()
            self.p.spi(b"\xc7")

            def tick(el):
                if progress:
                    progress(min(int(el / est * 1000), 990), 1000)
            self.wait_ready(timeout=600, tick=tick)
            if progress:
                progress(1000, 1000)
        finally:
            self.p.release()

    def erase_sector(self, addr):
        self.wren()
        self.p.spi(bytes([self._op(0x20, 0x21)]) + self._a(addr))
        self.wait_ready(timeout=2)

    # ------------------------------------------------------------- escritura
    def write(self, data, progress=None, cancel=None, skip_ff=True, start=0):
        self._need_chip()
        if "nopp" in self.chip.flags:
            raise FlashError(f"{self.chip.name} usa programación AAI/byte; todavía no soportada para escritura")
        if start + len(data) > self.chip.size:
            raise FlashError("El archivo es más grande que el chip")
        op = self._op(0x02, 0x12)
        total = len(data)
        try:
            for off in range(0, total, PAGE):
                if cancel and cancel():
                    raise Cancelled()
                page = data[off:off + PAGE]
                if skip_ff and page.count(0xFF) == len(page):
                    if progress:
                        progress(off + len(page), total)
                    continue
                self.wren()
                self.p.spi(bytes([op]) + self._a(start + off) + page)
                self.wait_ready(timeout=2)
                if progress:
                    progress(off + len(page), total)
        finally:
            self.p.release()

    # ------------------------------------------------------- verificación
    def verify(self, data, progress=None, cancel=None, start=0, max_diffs=32):
        chip_data = self.read(start, len(data), progress, cancel)
        diffs = []
        count = 0
        if chip_data != data:
            for i, (a, b) in enumerate(zip(chip_data, data)):
                if a != b:
                    count += 1
                    if len(diffs) < max_diffs:
                        diffs.append((start + i, a, b))
        return count, diffs, chip_data

    def blank_check(self, progress=None, cancel=None):
        data = self.read(progress=progress, cancel=cancel)
        n = len(data) - data.count(0xFF)
        first = None
        if n:
            first = next(i for i, b in enumerate(data) if b != 0xFF)
        return n, first

    # ----------------------------------------------------------- protección
    def unprotect(self):
        try:
            if self.chip and "sst26" in self.chip.flags:
                self.wren()
                self.p.spi(b"\x98")   # ULBPR: libera protección global SST26
                self.wait_ready(2)
            # en Macronix/ISSI el bit 6 es QE (Quad Enable): se conserva
            keep = self.rdsr() & 0x40 if (self.chip and self.chip.jedec[0] in (0xC2, 0x9D)) else 0
            if self.chip and self.chip.jedec[0] == 0xBF:
                self.p.spi(b"\x50")   # EWSR (sólo SST)
            self.p.spi(b"\x06")
            self.p.spi(bytes([0x01, keep]))   # WRSR -> BP0..BP3/SRP en 0
            self.wait_ready(2)
            sr = self.rdsr() & ~0x40 if keep else self.rdsr()
        finally:
            self.p.release()
        return sr
