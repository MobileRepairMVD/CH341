import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mrflash.ch341a import CH341A  # noqa
from mrflash.spiflash import SPIFlash  # noqa
from mrflash.emulator import FakeDev, FakeFlash  # noqa


def run(jedec, size):
    ff = FakeFlash(jedec, size)
    prog = CH341A(dev=FakeDev(ff)).open()
    fl = SPIFlash(prog)
    jid, chip = fl.detect()
    print("detect:", jid.hex(), chip)
    assert chip.size == size
    img = bytearray(os.urandom(size))
    img[100000:300000] = b"\xff" * 200000
    t = time.time()
    fl.erase_chip()
    n, _ = fl.blank_check()
    assert n == 0, n
    fl.write(bytes(img))
    cnt, diffs, _ = fl.verify(bytes(img))
    assert cnt == 0, diffs[:5]
    assert fl.read() == bytes(img)
    ff.sr = 0x1C
    sr = fl.unprotect()
    assert sr == 0, sr
    print(f"OK {chip.name} {size} bytes en {time.time() - t:.1f}s (emulado)")


run(b"\xef\x40\x14", 1024 * 1024)        # W25Q80
run(b"\xc2\x25\x36", 4 * 1024 * 1024)    # MX25U3235F 1.8V
# 32 MB con direccionamiento de 4 bytes (tamaño real, lento en emulación -> sólo cabecera)
ff = FakeFlash(b"\xef\x40\x19", 32 * 1024 * 1024)
fl = SPIFlash(CH341A(dev=FakeDev(ff)).open())
_, chip = fl.detect()
ff.mem[20 * 1024 * 1024:20 * 1024 * 1024 + 4] = b"MRFL"
assert fl.read(20 * 1024 * 1024, 4) == b"MRFL"
fl.write(b"HOLA", start=31 * 1024 * 1024)
assert ff.mem[31 * 1024 * 1024:31 * 1024 * 1024 + 4] == b"HOLA"
print("OK 4-byte addressing", chip)
