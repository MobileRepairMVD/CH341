"""
Driver USB propio para el programador CH341A (modo SPI, VID:PID 1a86:5512).

Protocolo:
  - Endpoint OUT 0x02 / IN 0x82, paquetes de 32 bytes.
  - 0xAB = UIO stream  -> maneja los pines D0..D5 (D0 = CS#)
  - 0xA8 = SPI stream  -> 1 byte de comando + hasta 31 bytes de datos por paquete
  - 0xAA = I2C stream  -> se usa sólo para configurar la velocidad
  - El CH341 manda los bits LSB primero, así que cada byte se invierte.
"""
import threading

try:
    import usb.core
    import usb.util
except ImportError:  # se avisa en open()
    usb = None

VID, PID = 0x1A86, 0x5512
EP_OUT, EP_IN = 0x02, 0x82
PKT = 32
PAYLOAD = PKT - 1

CMD_SPI_STREAM = 0xA8
CMD_I2C_STREAM = 0xAA
CMD_UIO_STREAM = 0xAB
I2C_STM_SET = 0x60
I2C_STM_END = 0x00
UIO_STM_OUT = 0x80
UIO_STM_DIR = 0x40
UIO_STM_END = 0x20

CS_HIGH = UIO_STM_OUT | 0x37   # CS# desactivado
CS_LOW = UIO_STM_OUT | 0x36    # CS# activo

# tabla de inversión de bits (LSB <-> MSB)
REV = bytes(int(f"{i:08b}"[::-1], 2) for i in range(256))


class CH341AError(Exception):
    pass


class CH341A:
    def __init__(self, dev=None, timeout_ms=5000):
        self.dev = dev
        self.timeout = timeout_ms
        self._owned = dev is None
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ util
    @staticmethod
    def present():
        if usb is None:
            return False
        try:
            return usb.core.find(idVendor=VID, idProduct=PID) is not None
        except Exception:
            return False

    # ------------------------------------------------------------ open/close
    def open(self):
        if self.dev is None:
            if usb is None:
                raise CH341AError("No se pudo cargar pyusb (mrflash/_vendor/usb)")
            try:
                dev = usb.core.find(idVendor=VID, idProduct=PID)
            except usb.core.NoBackendError:
                raise CH341AError("Falta libusb en el sistema (sudo apt install libusb-1.0-0)")
            if dev is None:
                raise CH341AError("No se encontró el CH341A (1a86:5512). ¿Está conectado y en modo SPI?")
            try:
                if dev.is_kernel_driver_active(0):
                    dev.detach_kernel_driver(0)   # p.ej. spi-ch341 del kernel
            except (NotImplementedError, usb.core.USBError):
                pass
            try:
                dev.set_configuration()
            except usb.core.USBError as e:
                if e.errno == 13:
                    raise CH341AError("Sin permisos USB. Instalá la regla udev (install.sh) y reconectá el programador.")
            try:
                usb.util.claim_interface(dev, 0)
            except usb.core.USBError as e:
                raise CH341AError(f"No se pudo tomar la interfaz USB: {e}")
            self.dev = dev
        self._write(bytes([CMD_I2C_STREAM, I2C_STM_SET | 0x01, I2C_STM_END]))  # 100 kHz / modo normal
        self._write(bytes([CMD_UIO_STREAM, CS_HIGH, UIO_STM_DIR | 0x3F, UIO_STM_END]))  # pines como salida
        return self

    def close(self):
        if self.dev is None:
            return
        try:
            self._write(bytes([CMD_UIO_STREAM, CS_HIGH, UIO_STM_DIR | 0x00, UIO_STM_END]))  # pines en alta Z
        except Exception:
            pass
        if self._owned and usb is not None:
            try:
                usb.util.release_interface(self.dev, 0)
                usb.util.dispose_resources(self.dev)
            except Exception:
                pass
        self.dev = None

    def __enter__(self):
        return self.open()

    def __exit__(self, *a):
        self.close()

    # ------------------------------------------------------------------ USB
    def _write(self, data):
        self.dev.write(EP_OUT, data, self.timeout)

    def _xfer(self, out, rlen):
        """Escribe 'out' mientras lee 'rlen' bytes en paralelo (evita que el
        FIFO IN del CH341 se llene y bloquee la transferencia)."""
        err = []

        def writer():
            try:
                self.dev.write(EP_OUT, out, self.timeout)
            except Exception as e:  # noqa
                err.append(e)

        t = threading.Thread(target=writer, daemon=True)
        t.start()
        buf = bytearray()
        try:
            while len(buf) < rlen:
                if err:
                    break
                chunk = self.dev.read(EP_IN, PKT, self.timeout)
                buf += bytes(chunk)
        finally:
            t.join(self.timeout / 1000 + 1)
        if err:
            raise CH341AError(f"Error USB (escritura): {err[0]}")
        if len(buf) < rlen:
            raise CH341AError("Respuesta incompleta del CH341A")
        return bytes(buf[:rlen])

    # ------------------------------------------------------------------ SPI
    def spi(self, wdata, rlen=0):
        """Una transacción SPI completa con CS# bajo. Devuelve rlen bytes leídos.
        CS# sube al principio de la siguiente transacción o con release()."""
        wdata = bytes(wdata)
        n = len(wdata) + rlen
        out = bytearray([CMD_UIO_STREAM, CS_HIGH, CS_HIGH, CS_HIGH, CS_LOW, UIO_STM_END])
        out += bytes(PKT - len(out))
        stream = wdata.translate(REV) + b"\xff" * rlen
        for i in range(0, n, PAYLOAD):
            out.append(CMD_SPI_STREAM)
            out += stream[i:i + PAYLOAD]
        with self._lock:
            resp = self._xfer(bytes(out), n)
        return resp[len(wdata):].translate(REV)

    def release(self):
        """Sube CS# (termina la última transacción)."""
        with self._lock:
            self._write(bytes([CMD_UIO_STREAM, CS_HIGH, UIO_STM_END]))
