"""Base de datos de memorias SPI 25xx más comunes en BIOS de notebooks/PC/placas."""

MFR = {
    0xEF: "Winbond", 0xC2: "Macronix", 0xC8: "GigaDevice", 0x1C: "EON / cFeon",
    0x20: "Micron / XMC", 0x01: "Spansion / Cypress", 0x9D: "ISSI", 0x1F: "Atmel / Adesto",
    0xBF: "SST / Microchip", 0x85: "PUYA", 0x5E: "Zbit", 0x68: "Boya", 0x0B: "XTX",
    0xA1: "Fudan", 0x62: "ON Semi", 0x37: "AMIC", 0x8C: "ESMT", 0x4A: "ESMT",
}

KB, MB = 1024, 1024 * 1024

# (mfr, id16): (nombre, tamaño, voltaje, flags)
# flags: "nopp" = no soporta page program estándar (sólo lectura por ahora)
#        "sst26" = desbloqueo global con ULBPR (0x98)
_DB = {
    # Winbond
    (0xEF, 0x4013): ("W25Q40", 512 * KB, 3.3), (0xEF, 0x4014): ("W25Q80", 1 * MB, 3.3),
    (0xEF, 0x4015): ("W25Q16", 2 * MB, 3.3), (0xEF, 0x4016): ("W25Q32", 4 * MB, 3.3),
    (0xEF, 0x4017): ("W25Q64", 8 * MB, 3.3), (0xEF, 0x4018): ("W25Q128", 16 * MB, 3.3),
    (0xEF, 0x4019): ("W25Q256", 32 * MB, 3.3), (0xEF, 0x7017): ("W25Q64JV-M", 8 * MB, 3.3),
    (0xEF, 0x7018): ("W25Q128JV-M", 16 * MB, 3.3), (0xEF, 0x6016): ("W25Q32FW", 4 * MB, 1.8),
    (0xEF, 0x6017): ("W25Q64FW", 8 * MB, 1.8), (0xEF, 0x6018): ("W25Q128FW", 16 * MB, 1.8),
    (0xEF, 0x6019): ("W25Q256JW", 32 * MB, 1.8), (0xEF, 0x8018): ("W25Q128JW-M", 16 * MB, 1.8),
    (0xEF, 0x3014): ("W25X80", 1 * MB, 3.3), (0xEF, 0x3015): ("W25X16", 2 * MB, 3.3),
    (0xEF, 0x3016): ("W25X32", 4 * MB, 3.3), (0xEF, 0x3017): ("W25X64", 8 * MB, 3.3),
    # Macronix
    (0xC2, 0x2013): ("MX25L4005", 512 * KB, 3.3), (0xC2, 0x2014): ("MX25L8005", 1 * MB, 3.3),
    (0xC2, 0x2015): ("MX25L1606E", 2 * MB, 3.3), (0xC2, 0x2016): ("MX25L3206E", 4 * MB, 3.3),
    (0xC2, 0x2017): ("MX25L6406E / 6473F", 8 * MB, 3.3), (0xC2, 0x2018): ("MX25L12835F", 16 * MB, 3.3),
    (0xC2, 0x2019): ("MX25L25635F", 32 * MB, 3.3), (0xC2, 0x2536): ("MX25U3235F", 4 * MB, 1.8),
    (0xC2, 0x2537): ("MX25U6435F", 8 * MB, 1.8), (0xC2, 0x2538): ("MX25U12835F", 16 * MB, 1.8),
    (0xC2, 0x2539): ("MX25U25635F", 32 * MB, 1.8),
    # GigaDevice
    (0xC8, 0x4014): ("GD25Q80", 1 * MB, 3.3), (0xC8, 0x4015): ("GD25Q16", 2 * MB, 3.3),
    (0xC8, 0x4016): ("GD25Q32", 4 * MB, 3.3), (0xC8, 0x4017): ("GD25Q64", 8 * MB, 3.3),
    (0xC8, 0x4018): ("GD25Q128", 16 * MB, 3.3), (0xC8, 0x4019): ("GD25Q256", 32 * MB, 3.3),
    (0xC8, 0x6016): ("GD25LQ32", 4 * MB, 1.8), (0xC8, 0x6017): ("GD25LQ64", 8 * MB, 1.8),
    (0xC8, 0x6018): ("GD25LQ128", 16 * MB, 1.8),
    # EON / cFeon
    (0x1C, 0x3014): ("EN25Q80", 1 * MB, 3.3), (0x1C, 0x3015): ("EN25Q16", 2 * MB, 3.3),
    (0x1C, 0x3016): ("EN25Q32", 4 * MB, 3.3), (0x1C, 0x3017): ("EN25Q64", 8 * MB, 3.3),
    (0x1C, 0x3018): ("EN25Q128", 16 * MB, 3.3), (0x1C, 0x7015): ("EN25QH16", 2 * MB, 3.3),
    (0x1C, 0x7016): ("EN25QH32", 4 * MB, 3.3), (0x1C, 0x7017): ("EN25QH64", 8 * MB, 3.3),
    (0x1C, 0x7018): ("EN25QH128", 16 * MB, 3.3), (0x1C, 0x3115): ("EN25F16", 2 * MB, 3.3),
    (0x1C, 0x3116): ("EN25F32", 4 * MB, 3.3),
    # Micron / XMC
    (0x20, 0x2014): ("M25P80", 1 * MB, 3.3), (0x20, 0x2015): ("M25P16", 2 * MB, 3.3),
    (0x20, 0x2016): ("M25P32", 4 * MB, 3.3), (0x20, 0x2017): ("M25P64", 8 * MB, 3.3),
    (0x20, 0xBA17): ("N25Q064", 8 * MB, 3.3), (0x20, 0xBA18): ("N25Q128", 16 * MB, 3.3),
    (0x20, 0x7017): ("XM25QH64", 8 * MB, 3.3), (0x20, 0x7018): ("XM25QH128", 16 * MB, 3.3),
    (0x20, 0x4017): ("XM25QH64C", 8 * MB, 3.3), (0x20, 0x4018): ("XM25QH128C", 16 * MB, 3.3),
    # Spansion
    (0x01, 0x0215): ("S25FL032P", 4 * MB, 3.3), (0x01, 0x0216): ("S25FL064P", 8 * MB, 3.3),
    (0x01, 0x2018): ("S25FL128S", 16 * MB, 3.3), (0x01, 0x4015): ("S25FL116K", 2 * MB, 3.3),
    (0x01, 0x4016): ("S25FL132K", 4 * MB, 3.3), (0x01, 0x4017): ("S25FL164K", 8 * MB, 3.3),
    # ISSI
    (0x9D, 0x4016): ("IS25LQ032", 4 * MB, 3.3), (0x9D, 0x6017): ("IS25LP064", 8 * MB, 3.3),
    (0x9D, 0x6018): ("IS25LP128", 16 * MB, 3.3), (0x9D, 0x7017): ("IS25WP064", 8 * MB, 1.8),
    (0x9D, 0x7018): ("IS25WP128", 16 * MB, 1.8),
    # Atmel / Adesto
    (0x1F, 0x4600): ("AT26DF161", 2 * MB, 3.3), (0x1F, 0x4700): ("AT25DF321", 4 * MB, 3.3),
    (0x1F, 0x4800): ("AT25DF641", 8 * MB, 3.3), (0x1F, 0x8701): ("AT25SF321", 4 * MB, 3.3),
    # SST
    (0xBF, 0x2541): ("SST25VF016B", 2 * MB, 3.3, "nopp"), (0xBF, 0x254A): ("SST25VF032B", 4 * MB, 3.3, "nopp"),
    (0xBF, 0x254B): ("SST25VF064C", 8 * MB, 3.3), (0xBF, 0x2643): ("SST26VF064B", 8 * MB, 3.3, "sst26"),
    # PUYA
    (0x85, 0x6014): ("P25Q80H", 1 * MB, 3.3), (0x85, 0x6015): ("P25Q16H", 2 * MB, 3.3),
    (0x85, 0x6016): ("P25Q32H", 4 * MB, 3.3), (0x85, 0x6017): ("P25Q64H", 8 * MB, 3.3),
    (0x85, 0x6018): ("P25Q128H", 16 * MB, 3.3),
    # Zbit / Boya / XTX / Fudan
    (0x5E, 0x4015): ("ZB25VQ16", 2 * MB, 3.3), (0x5E, 0x4016): ("ZB25VQ32", 4 * MB, 3.3),
    (0x5E, 0x4017): ("ZB25VQ64", 8 * MB, 3.3), (0x5E, 0x4018): ("ZB25VQ128", 16 * MB, 3.3),
    (0x68, 0x4015): ("BY25Q16", 2 * MB, 3.3), (0x68, 0x4016): ("BY25Q32", 4 * MB, 3.3),
    (0x68, 0x4017): ("BY25Q64", 8 * MB, 3.3), (0x68, 0x4018): ("BY25Q128", 16 * MB, 3.3),
    (0x0B, 0x4016): ("XT25F32", 4 * MB, 3.3), (0x0B, 0x4017): ("XT25F64", 8 * MB, 3.3),
    (0x0B, 0x4018): ("XT25F128", 16 * MB, 3.3), (0xA1, 0x4017): ("FM25Q64", 8 * MB, 3.3),
    (0xA1, 0x4018): ("FM25Q128", 16 * MB, 3.3),
}

SIZES = [("64 KB", 64 * KB), ("128 KB", 128 * KB), ("256 KB", 256 * KB), ("512 KB", 512 * KB),
         ("1 MB", 1 * MB), ("2 MB", 2 * MB), ("4 MB", 4 * MB), ("8 MB", 8 * MB),
         ("16 MB", 16 * MB), ("32 MB", 32 * MB)]


class Chip:
    def __init__(self, jedec, name, size, voltage=3.3, flags=(), known=True):
        self.jedec = bytes(jedec)
        self.name = name
        self.size = size
        self.voltage = voltage
        self.flags = set(flags)
        self.known = known

    @property
    def vendor(self):
        return MFR.get(self.jedec[0], f"Desconocido (0x{self.jedec[0]:02X})")

    @property
    def jedec_str(self):
        return " ".join(f"{b:02X}" for b in self.jedec)

    @property
    def addr4(self):
        return self.size > 16 * MB

    def __repr__(self):
        return f"<Chip {self.vendor} {self.name} {fmt_size(self.size)} [{self.jedec_str}]>"


def fmt_size(n):
    if n >= MB and n % MB == 0:
        return f"{n // MB} MB"
    if n >= KB:
        return f"{n / KB:g} KB"
    return f"{n} B"


def identify(jedec):
    jedec = bytes(jedec[:3])
    if jedec in (b"\xff\xff\xff", b"\x00\x00\x00"):
        return None
    key = (jedec[0], (jedec[1] << 8) | jedec[2])
    if key in _DB:
        e = _DB[key]
        return Chip(jedec, e[0], e[1], e[2], e[3:] and (e[3],) or ())
    # regla genérica: el 3er byte suele ser log2(tamaño)
    cap = jedec[2]
    if 0x10 <= cap <= 0x19:
        return Chip(jedec, "Genérico 25xx", 1 << cap, 3.3, known=False)
    return Chip(jedec, "Desconocido", 0, 3.3, known=False)


def all_chips():
    out = []
    for (m, d), e in _DB.items():
        jed = bytes([m, d >> 8, d & 0xFF])
        out.append(Chip(jed, e[0], e[1], e[2], e[3:] and (e[3],) or ()))
    return sorted(out, key=lambda c: (c.vendor, c.name))
