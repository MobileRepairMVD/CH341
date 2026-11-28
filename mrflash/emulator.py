"""Emulador del CH341A + flash SPI a nivel de paquetes USB (modo demo: MRFLASH_DEMO=1)."""
import queue

REV = bytes(int(f"{i:08b}"[::-1], 2) for i in range(256))


class FakeFlash:
    def __init__(self, jedec=b"\xef\x40\x17", size=8 * 1024 * 1024):
        self.jedec = jedec
        self.mem = bytearray(b"\xff" * size)
        self.sr = 0
        self.cmd = bytearray()
        self.addr4 = size > 16 * 1024 * 1024

    def cs_low(self):
        self.cmd = bytearray()

    def cs_high(self):
        c = self.cmd
        if not c:
            return
        op = c[0]
        al = 4 if op in (0x12, 0x21, 0x13) else 3
        wel = self.sr & 0x02
        if op == 0x06:
            self.sr |= 0x02
        elif op == 0x01 and wel:
            self.sr = (c[1] & 0xFC) if len(c) > 1 else 0
        elif op in (0x02, 0x12) and wel:
            a = int.from_bytes(c[1:1 + al], "big")
            base = a & ~0xFF
            for i, b in enumerate(c[1 + al:]):
                p = base | ((a + i) & 0xFF)
                self.mem[p] &= b
            self.sr &= ~0x02
        elif op in (0x20, 0x21) and wel:
            a = int.from_bytes(c[1:1 + al], "big") & ~0xFFF
            self.mem[a:a + 4096] = b"\xff" * 4096
            self.sr &= ~0x02
        elif op in (0xC7, 0x60) and wel:
            self.mem[:] = b"\xff" * len(self.mem)
            self.sr &= ~0x02

    def shift(self, b):
        idx = len(self.cmd)
        self.cmd.append(b)
        op = self.cmd[0]
        if op == 0x9F:
            return self.jedec[idx - 1] if 1 <= idx <= 3 else 0xFF
        if op in (0x05, 0x35):
            return self.sr if op == 0x05 else 0
        if op in (0x03, 0x13):
            al = 4 if op == 0x13 else 3
            if idx > al:
                a = int.from_bytes(self.cmd[1:1 + al], "big") + (idx - al - 1)
                return self.mem[a % len(self.mem)]
        return 0xFF


class FakeDev:
    """Implementa write()/read() con la misma firma que usb.core.Device."""

    def __init__(self, flash):
        self.f = flash
        self.q = queue.Queue()
        self.cs = True  # alto

    def write(self, ep, data, timeout=None):
        data = bytes(data)
        for i in range(0, len(data), 32):
            self._packet(data[i:i + 32])
        return len(data)

    def _packet(self, p):
        if p[0] == 0xAB:
            for b in p[1:]:
                if b == 0x20:
                    break
                if b & 0xC0 == 0x80:
                    low = not (b & 0x01)
                    if low and self.cs:
                        self.f.cs_low()
                    if not low and not self.cs:
                        self.f.cs_high()
                    self.cs = not low
        elif p[0] == 0xA8:
            resp = bytes(REV[self.f.shift(REV[b])] for b in p[1:])
            self.q.put(resp)

    def read(self, ep, size, timeout=None):
        return self.q.get(timeout=5)


_DEMO = None


def demo_device():
    """Flash W25Q64 virtual persistente durante la sesión (para probar la interfaz sin hardware)."""
    global _DEMO
    if _DEMO is None:
        import random
        rnd = random.Random(1786)
        _DEMO = FakeFlash(b"\xef\x40\x17", 8 * 1024 * 1024)
        _DEMO.mem[0:16] = b"\x5a\xa5\xf0\x0f" + b"\x03\x00\x04\x00" + b"MR-DEMO-BIOS"[:8]
        _DEMO.mem[0x10:0x30] = b"MobileRepair MVD - demo image".ljust(32, b"\x00")
        _DEMO.mem[0x1000:0x100000] = bytes(rnd.getrandbits(8) for _ in range(0x100000 - 0x1000))
    return FakeDev(_DEMO)
