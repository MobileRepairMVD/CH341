"""MR Flash — interfaz gráfica (PySide6)."""
import hashlib
import html
import os
import time
import traceback
import zlib
from datetime import datetime

from PySide6.QtCore import (QAbstractTableModel, QModelIndex, QSettings, Qt, QThread,
                            QTimer, Signal, QRectF)
from PySide6.QtGui import (QAction, QColor, QFont, QFontDatabase, QIcon, QLinearGradient,
                           QPainter, QPainterPath, QPixmap)
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFileDialog, QFrame,
                               QGridLayout, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
                               QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit,
                               QProgressBar, QPushButton, QScrollArea, QSplitter,
                               QTableView, QVBoxLayout, QWidget)

from . import __version__
from .ch341a import CH341A, CH341AError
from .chips import SIZES, Chip, all_chips, fmt_size
from .spiflash import Cancelled, FlashError, SPIFlash

DEMO = os.environ.get("MRFLASH_DEMO") == "1"
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")
BACKUP_DIR = os.path.expanduser("~/MR-Flash/backups")

# ---------------------------------------------------------------- tema
# Cambiá estos colores para ajustar la identidad visual de la app.
T = {
    "bg": "#0d1117", "panel": "#151b26", "card": "#1b2332", "border": "#263043",
    "text": "#e6edf3", "muted": "#8b98ab", "accent": "#1e90ff", "accent2": "#00c2ff",
    "ok": "#22c55e", "warn": "#f59e0b", "err": "#ef4444", "hex_ff": "#4a5568",
}

QSS = f"""
* {{ color: {T['text']}; font-size: 13px; }}
QMainWindow, #root {{ background: {T['bg']}; }}
#header {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {T['panel']}, stop:1 #10243d);
          border-bottom: 1px solid {T['border']}; }}
#title {{ font-size: 20px; font-weight: 700; }}
#subtitle {{ color: {T['muted']}; font-size: 12px; }}
#side {{ background: {T['panel']}; border-right: 1px solid {T['border']}; }}
#card {{ background: {T['card']}; border: 1px solid {T['border']}; border-radius: 10px; }}
#cardTitle {{ color: {T['muted']}; font-size: 11px; font-weight: 700; letter-spacing: 1px; }}
#chipName {{ font-size: 19px; font-weight: 700; }}
#k {{ color: {T['muted']}; }}
QPushButton {{ background: #222c3d; border: 1px solid {T['border']}; border-radius: 7px;
              padding: 8px 10px; font-weight: 600; }}
QPushButton:hover {{ background: #2a3650; border-color: {T['accent']}; }}
QPushButton:pressed {{ background: #1a2333; }}
QPushButton:disabled {{ color: #556070; background: #1a202b; border-color: #1f2735; }}
QPushButton#primary {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {T['accent']}, stop:1 {T['accent2']});
                      border: none; color: white; }}
QPushButton#primary:disabled {{ background: #1f3550; color: #7d93ad; }}
QPushButton#danger {{ border-color: #5a2630; color: #ffb4b4; }}
QPushButton#danger:hover {{ background: #3a1f26; border-color: {T['err']}; }}
QComboBox, QLineEdit {{ background: #10161f; border: 1px solid {T['border']}; border-radius: 6px; padding: 6px 8px; }}
QComboBox QAbstractItemView {{ background: {T['card']}; selection-background-color: {T['accent']}; }}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px; border: 1px solid {T['border']}; background: #10161f; }}
QCheckBox::indicator:checked {{ background: {T['accent']}; border-color: {T['accent']}; }}
QTableView {{ background: #0f141c; gridline-color: transparent; border: 1px solid {T['border']};
             border-radius: 8px; selection-background-color: #1e3a5f; }}
QHeaderView::section {{ background: {T['panel']}; color: {T['muted']}; border: none; padding: 3px 6px; }}
QPlainTextEdit {{ background: #0b0f15; border: 1px solid {T['border']}; border-radius: 8px; }}
QProgressBar {{ background: #10161f; border: 1px solid {T['border']}; border-radius: 7px; height: 16px;
               text-align: center; font-weight: 600; }}
QProgressBar::chunk {{ border-radius: 6px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {T['accent']}, stop:1 {T['accent2']}); }}
#footer {{ background: {T['panel']}; border-top: 1px solid {T['border']}; }}
QSplitter::handle {{ background: {T['bg']}; }}
QScrollArea {{ border: none; background: transparent; }}
#sideInner {{ background: transparent; }}
QTableCornerButton::section {{ background: {T['panel']}; border: none; }}
QToolTip {{ background: {T['card']}; color: {T['text']}; border: 1px solid {T['border']}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: #2a3445; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
"""


def logo_pixmap(size=48):
    """Usa assets/logo.png si existe; si no, dibuja el logo MR por defecto."""
    for name in ("logo.png", "logo.svg"):
        p = os.path.join(ASSETS, name)
        if os.path.exists(p):
            pm = QPixmap(p)
            if not pm.isNull():
                return pm.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, size, size)
    g.setColorAt(0, QColor(T["accent"]))
    g.setColorAt(1, QColor(T["accent2"]))
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, size, size), size * 0.24, size * 0.24)
    p.fillPath(path, g)
    f = QFont()
    f.setBold(True)
    f.setPixelSize(int(size * 0.42))
    p.setFont(f)
    p.setPen(QColor("white"))
    p.drawText(QRectF(0, 0, size, size), Qt.AlignCenter, "MR")
    p.end()
    return pm


# ----------------------------------------------------------- hex viewer
class HexModel(QAbstractTableModel):
    def __init__(self):
        super().__init__()
        self.data_ = b""
        self.font = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        self.dim = QColor(T["hex_ff"])
        self.asc = QColor("#7fd1ff")

    def set_bytes(self, b):
        self.beginResetModel()
        self.data_ = bytes(b)
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return (len(self.data_) + 15) // 16

    def columnCount(self, parent=QModelIndex()):
        return 17

    def data(self, idx, role=Qt.DisplayRole):
        r, c = idx.row(), idx.column()
        off = r * 16
        if role == Qt.DisplayRole:
            if c < 16:
                i = off + c
                return f"{self.data_[i]:02X}" if i < len(self.data_) else ""
            chunk = self.data_[off:off + 16]
            return "".join(chr(b) if 32 <= b < 127 else "·" for b in chunk)
        if role == Qt.FontRole:
            return self.font
        if role == Qt.ForegroundRole:
            if c == 16:
                return self.asc
            i = off + c
            if i < len(self.data_) and self.data_[i] == 0xFF:
                return self.dim
        if role == Qt.TextAlignmentRole:
            return int(Qt.AlignLeft | Qt.AlignVCenter) if c == 16 else int(Qt.AlignCenter)
        return None

    def headerData(self, s, orient, role=Qt.DisplayRole):
        if role == Qt.FontRole:
            return self.font
        if role != Qt.DisplayRole:
            return None
        if orient == Qt.Horizontal:
            return "ASCII" if s == 16 else f"{s:02X}"
        return f"{s * 16:08X}"


# ---------------------------------------------------------------- job
class Job(QThread):
    sig_progress = Signal(str, int, int)
    sig_log = Signal(str, str)
    sig_done = Signal(object)
    sig_fail = Signal(str)

    def __init__(self, fn, chip):
        super().__init__()
        self.fn = fn
        self.chip = chip
        self._cancel = False
        self._last = 0.0

    def cancel(self):
        self._cancel = True

    def cancelled(self):
        return self._cancel

    def progress(self, stage):
        def cb(done, total):
            now = time.time()
            if done >= total or now - self._last > 0.06:
                self._last = now
                self.sig_progress.emit(stage, int(done), int(total))
        return cb

    def log(self, msg, lvl="info"):
        self.sig_log.emit(msg, lvl)

    def run(self):
        try:
            if DEMO:
                from .emulator import demo_device
                prog = CH341A(dev=demo_device()).open()
            else:
                prog = CH341A().open()
            try:
                res = self.fn(self, SPIFlash(prog, self.chip))
            finally:
                prog.close()
            self.sig_done.emit(res)
        except Cancelled:
            self.sig_fail.emit("Operación cancelada por el usuario")
        except (CH341AError, FlashError) as e:
            self.sig_fail.emit(str(e))
        except Exception as e:  # noqa
            traceback.print_exc()
            self.sig_fail.emit(f"Error inesperado: {e}")


class UpdateCheck(QThread):
    found = Signal(str)

    def run(self):
        from .updater import is_newer, latest_version
        v = latest_version()
        if is_newer(v):
            self.found.emit(v)


def card(title):
    f = QFrame()
    f.setObjectName("card")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(14, 12, 14, 14)
    lay.setSpacing(8)
    t = QLabel(title.upper())
    t.setObjectName("cardTitle")
    lay.addWidget(t)
    return f, lay


def kv(grid, row, key):
    k = QLabel(key)
    k.setObjectName("k")
    v = QLabel("—")
    v.setTextInteractionFlags(Qt.TextSelectableByMouse)
    grid.addWidget(k, row, 0)
    grid.addWidget(v, row, 1)
    return v


STAGE_TXT = {"read": "Leyendo", "write": "Escribiendo", "verify": "Verificando",
             "erase": "Borrando", "blank": "Comprobando vacío", "backup": "Backup"}


# ---------------------------------------------------------- ventana
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("MobileRepairMVD", "MRFlash")
        self.chip = None
        self.buffer = b""
        self.buffer_name = ""
        self.backed_up = set()
        self.job = None
        self.stage = None
        self.t0 = 0
        self._build()
        self.setWindowTitle("MR Flash — Programador BIOS CH341A" + (" [DEMO]" if DEMO else ""))
        self.setWindowIcon(QIcon(logo_pixmap(128)))
        self.resize(1240, 780)
        self.timer = QTimer(self, interval=1500, timeout=self._poll_device)
        self.timer.start()
        self._poll_device()
        self.log(f"MR Flash v{__version__} listo." + (" Modo DEMO (flash emulada)." if DEMO else ""), "ok")
        self._update_buttons()
        self.upd = UpdateCheck(self)
        self.upd.found.connect(lambda v: self.log(
            f"Hay una versión nueva de MR Flash en Gitea: {v}. Actualizá con: mr-flash --update", "warn"))
        if not DEMO:
            QTimer.singleShot(1500, self.upd.start)

    # ------------------------------------------------------------ UI
    def _build(self):
        root = QWidget(objectName="root")
        self.setCentralWidget(root)
        v = QVBoxLayout(root)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        # header
        hdr = QFrame(objectName="header")
        h = QHBoxLayout(hdr)
        h.setContentsMargins(18, 12, 18, 12)
        lg = QLabel()
        lg.setPixmap(logo_pixmap(46))
        h.addWidget(lg)
        tv = QVBoxLayout()
        tv.setSpacing(0)
        tv.addWidget(QLabel("MR Flash", objectName="title"))
        tv.addWidget(QLabel("Programador de BIOS SPI · CH341A · MobileRepair MVD", objectName="subtitle"))
        h.addLayout(tv)
        h.addStretch()
        self.pill = QLabel()
        h.addWidget(self.pill)
        v.addWidget(hdr)

        # body
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        v.addLayout(body, 1)

        side = QFrame(objectName="side")
        side.setFixedWidth(340)
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sa.viewport().setObjectName("sideInner")
        inner = QWidget(objectName="sideInner")
        sv = QVBoxLayout(inner)
        sv.setContentsMargins(14, 14, 14, 14)
        sv.setSpacing(12)
        sa.setWidget(inner)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.addWidget(sa)
        body.addWidget(side)

        # card chip
        c, l = card("Chip")
        self.lbl_chip = QLabel("Sin detectar", objectName="chipName")
        l.addWidget(self.lbl_chip)
        g = QGridLayout()
        g.setHorizontalSpacing(12)
        g.setVerticalSpacing(4)
        self.v_vendor = kv(g, 0, "Fabricante")
        self.v_jedec = kv(g, 1, "JEDEC ID")
        self.v_size = kv(g, 2, "Tamaño")
        self.v_volt = kv(g, 3, "Voltaje")
        self.v_sr = kv(g, 4, "Status")
        l.addLayout(g)
        self.cmb_chip = QComboBox()
        self.cmb_chip.addItem("Auto-detectar", None)
        for ch in all_chips():
            self.cmb_chip.addItem(f"{ch.vendor} {ch.name} · {fmt_size(ch.size)}"
                                  + (" · 1.8V" if ch.voltage < 3 else ""), ch)
        self.cmb_chip.currentIndexChanged.connect(self._manual_chip)
        l.addWidget(self.cmb_chip)
        sv.addWidget(c)

        # card operaciones
        c, l = card("Operaciones")
        g = QGridLayout()
        g.setSpacing(8)
        self.b_detect = QPushButton("⚡  Detectar", objectName="primary")
        self.b_read = QPushButton("⬇  Leer")
        self.b_write = QPushButton("⬆  Escribir")
        self.b_verify = QPushButton("✓  Verificar")
        self.b_erase = QPushButton("✕  Borrar", objectName="danger")
        self.b_blank = QPushButton("▢  Blank check")
        self.b_unprot = QPushButton("🔓  Desproteger")
        self.b_status = QPushButton("ⓘ  Estado")
        btns = [self.b_detect, self.b_read, self.b_write, self.b_verify,
                self.b_erase, self.b_blank, self.b_unprot, self.b_status]
        for b in btns:
            b.setCursor(Qt.PointingHandCursor)
            b.setMinimumHeight(38)
        g.addWidget(self.b_detect, 0, 0, 1, 2)
        for i, b in enumerate(btns[1:]):
            g.addWidget(b, 1 + i // 2, i % 2)
        l.addLayout(g)
        self.b_detect.clicked.connect(self.do_detect)
        self.b_read.clicked.connect(self.do_read)
        self.b_write.clicked.connect(self.do_write)
        self.b_verify.clicked.connect(self.do_verify)
        self.b_erase.clicked.connect(self.do_erase)
        self.b_blank.clicked.connect(self.do_blank)
        self.b_unprot.clicked.connect(self.do_unprotect)
        self.b_status.clicked.connect(self.do_status)
        sv.addWidget(c)

        # card opciones
        c, l = card("Opciones de escritura")
        self.o_erase = QCheckBox("Borrar chip antes de escribir")
        self.o_verify = QCheckBox("Verificar después de escribir")
        self.o_skip = QCheckBox("Saltar páginas vacías (0xFF)")
        self.o_backup = QCheckBox("Backup automático al leer")
        for cb, key in ((self.o_erase, "erase"), (self.o_verify, "verify"),
                        (self.o_skip, "skip"), (self.o_backup, "backup")):
            cb.setChecked(self.settings.value("opt_" + key, True, type=bool))
            cb.toggled.connect(lambda val, k=key: self.settings.setValue("opt_" + k, val))
            l.addWidget(cb)
        sv.addWidget(c)

        # card buffer
        c, l = card("Buffer / archivo")
        hb = QHBoxLayout()
        self.b_open = QPushButton("📂  Abrir .bin")
        self.b_save = QPushButton("💾  Guardar")
        self.b_open.clicked.connect(self.open_file)
        self.b_save.clicked.connect(self.save_file)
        hb.addWidget(self.b_open)
        hb.addWidget(self.b_save)
        l.addLayout(hb)
        g = QGridLayout()
        g.setHorizontalSpacing(12)
        g.setVerticalSpacing(4)
        self.v_file = kv(g, 0, "Origen")
        self.v_fsize = kv(g, 1, "Tamaño")
        self.v_crc = kv(g, 2, "CRC32")
        self.v_sha = kv(g, 3, "SHA-256")
        self.v_file.setWordWrap(True)
        l.addLayout(g)
        sv.addWidget(c)
        sv.addStretch()

        # derecha: hex + log
        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(14, 14, 14, 10)
        rv.setSpacing(8)
        tb = QHBoxLayout()
        lab = QLabel("VISOR HEX", objectName="cardTitle")
        tb.addWidget(lab)
        tb.addStretch()
        self.goto = QLineEdit(placeholderText="Ir a dirección (hex)…")
        self.goto.setFixedWidth(200)
        self.goto.returnPressed.connect(self._goto)
        tb.addWidget(self.goto)
        rv.addLayout(tb)

        split = QSplitter(Qt.Vertical)
        self.hex_model = HexModel()
        self.hex = QTableView()
        self.hex.setModel(self.hex_model)
        self.hex.setShowGrid(False)
        vh = self.hex.verticalHeader()
        vh.setSectionResizeMode(QHeaderView.Fixed)
        vh.setDefaultSectionSize(20)
        hh = self.hex.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.Fixed)
        for col in range(16):
            hh.resizeSection(col, 30)
        hh.setStretchLastSection(True)
        self.hex.setSelectionMode(QTableView.ContiguousSelection)
        split.addWidget(self.hex)

        logw = QWidget()
        lv = QVBoxLayout(logw)
        lv.setContentsMargins(0, 6, 0, 0)
        lh = QHBoxLayout()
        lh.addWidget(QLabel("REGISTRO", objectName="cardTitle"))
        lh.addStretch()
        clr = QPushButton("Limpiar")
        clr.setFixedHeight(26)
        clr.setStyleSheet("padding: 2px 10px; font-size: 11px;")
        lh.addWidget(clr)
        lv.addLayout(lh)
        self.logbox = QPlainTextEdit(readOnly=True)
        self.logbox.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        clr.clicked.connect(self.logbox.clear)
        lv.addWidget(self.logbox)
        split.addWidget(logw)
        split.setSizes([520, 180])
        rv.addWidget(split, 1)
        body.addWidget(right, 1)

        # footer
        ft = QFrame(objectName="footer")
        fh = QHBoxLayout(ft)
        fh.setContentsMargins(18, 10, 18, 10)
        self.lbl_state = QLabel("Listo")
        self.lbl_state.setMinimumWidth(320)
        fh.addWidget(self.lbl_state)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setValue(0)
        self.bar.setFormat("%p%")
        fh.addWidget(self.bar, 1)
        self.b_cancel = QPushButton("Cancelar", objectName="danger")
        self.b_cancel.setEnabled(False)
        self.b_cancel.clicked.connect(self._cancel)
        fh.addWidget(self.b_cancel)
        v.addWidget(ft)

        act = QAction(self, shortcut="Ctrl+O", triggered=self.open_file)
        self.addAction(act)
        act = QAction(self, shortcut="Ctrl+S", triggered=self.save_file)
        self.addAction(act)

    # --------------------------------------------------------- helpers
    def log(self, msg, lvl="info"):
        col = {"info": T["text"], "ok": T["ok"], "warn": T["warn"], "err": T["err"],
               "muted": T["muted"]}.get(lvl, T["text"])
        ts = datetime.now().strftime("%H:%M:%S")
        self.logbox.appendHtml(f'<span style="color:{T["muted"]}">[{ts}]</span> '
                               f'<span style="color:{col}">{html.escape(msg)}</span>')

    def _poll_device(self):
        if self.job:
            return
        ok = True if DEMO else CH341A.present()
        if ok:
            txt, col, bg = ("● CH341A emulado" if DEMO else "● CH341A conectado"), T["ok"], "#0f2a1a"
        else:
            txt, col, bg = "● Programador desconectado", T["err"], "#2a1215"
        self.pill.setText(txt)
        self.pill.setStyleSheet(f"color:{col}; background:{bg}; border:1px solid {col}; "
                                f"border-radius: 12px; padding: 5px 12px; font-weight:600;")

    def _update_buttons(self):
        busy = self.job is not None
        has_chip = bool(self.chip and self.chip.size)
        self.b_detect.setEnabled(not busy)
        for b in (self.b_read, self.b_erase, self.b_blank, self.b_unprot, self.b_status):
            b.setEnabled(not busy and has_chip)
        for b in (self.b_write, self.b_verify):
            b.setEnabled(not busy and has_chip and bool(self.buffer))
        self.b_open.setEnabled(not busy)
        self.b_save.setEnabled(not busy and bool(self.buffer))
        self.cmb_chip.setEnabled(not busy)
        self.b_cancel.setEnabled(busy)

    def _set_chip(self, chip):
        self.chip = chip
        if not chip:
            self.lbl_chip.setText("Sin detectar")
            for w in (self.v_vendor, self.v_jedec, self.v_size, self.v_volt, self.v_sr):
                w.setText("—")
        else:
            self.lbl_chip.setText(chip.name)
            self.v_vendor.setText(chip.vendor)
            self.v_jedec.setText(chip.jedec_str)
            self.v_size.setText(f"{fmt_size(chip.size)} ({chip.size:,} bytes)".replace(",", ".")
                                if chip.size else "Desconocido")
            if chip.voltage < 3:
                self.v_volt.setText("1.8 V  ⚠ usar adaptador 1.8V")
                self.v_volt.setStyleSheet(f"color:{T['warn']}; font-weight:700;")
            else:
                self.v_volt.setText("3.3 V")
                self.v_volt.setStyleSheet(f"color:{T['ok']};")
        self._update_buttons()

    def _set_buffer(self, data, name):
        self.buffer = bytes(data)
        self.buffer_name = name
        self.hex_model.set_bytes(self.buffer)
        self.v_file.setText(name)
        self.v_fsize.setText(f"{fmt_size(len(data))} ({len(data):,} bytes)".replace(",", "."))
        self.v_crc.setText(f"{zlib.crc32(self.buffer) & 0xFFFFFFFF:08X}")
        sha = hashlib.sha256(self.buffer).hexdigest()
        self.v_sha.setText(sha[:16] + "…")
        self.v_sha.setToolTip(sha)
        self._update_buttons()

    def _sr_txt(self, s1, s2):
        t = f"SR1=0x{s1:02X}" + (f"  SR2=0x{s2:02X}" if s2 is not None else "")
        if self.chip and self.chip.jedec[0] in (0xC2, 0x9D) and s1 & 0x40:
            t += "  (QE)"
        return t + ("  🔒" if s1 & 0x9C else "")

    def _goto(self):
        try:
            a = int(self.goto.text().strip().replace("0x", ""), 16)
        except ValueError:
            return
        idx = self.hex_model.index(a // 16, a % 16)
        if idx.isValid():
            self.hex.scrollTo(idx, QTableView.PositionAtTop)
            self.hex.setCurrentIndex(idx)

    def _manual_chip(self, i):
        ch = self.cmb_chip.itemData(i)
        if ch is not None:
            self._set_chip(Chip(ch.jedec, ch.name, ch.size, ch.voltage, ch.flags))
            self.log(f"Chip seleccionado manualmente: {ch.vendor} {ch.name} ({fmt_size(ch.size)})")

    # ------------------------------------------------------------ jobs
    def _run(self, title, fn, on_done=None):
        if self.job:
            return
        self.job = Job(fn, self.chip)
        self.stage = None
        self.bar.setValue(0)
        self.lbl_state.setText(title + "…")
        self.log(title + "…", "muted")
        self.job.sig_log.connect(self.log)
        self.job.sig_progress.connect(self._on_progress)
        t_start = time.time()

        def done(res):
            self.job = None
            self.bar.setValue(1000)
            self.lbl_state.setText(f"{title}: completado en {time.time() - t_start:.1f} s")
            self._update_buttons()
            if on_done:
                on_done(res)

        def fail(msg):
            self.job = None
            self.lbl_state.setText(f"{title}: error")
            self.log(msg, "err")
            self._update_buttons()
            QMessageBox.warning(self, "MR Flash", msg)

        self.job.sig_done.connect(done)
        self.job.sig_fail.connect(fail)
        self._update_buttons()
        self.job.start()

    def _on_progress(self, stage, done, total):
        if stage != self.stage:
            self.stage = stage
            self.t0 = time.time()
        frac = done / total if total else 0
        self.bar.setValue(int(frac * 1000))
        txt = STAGE_TXT.get(stage, stage)
        el = time.time() - self.t0
        if stage != "erase" and el > 0.3 and done:
            spd = done / el
            eta = (total - done) / spd if spd else 0
            txt += f"  ·  {spd / 1024:.0f} KB/s  ·  faltan {int(eta // 60)}:{int(eta % 60):02d}"
        self.lbl_state.setText(txt)

    def _cancel(self):
        if self.job:
            self.job.cancel()
            self.log("Cancelando…", "warn")

    def _ask_size(self):
        items = [s[0] for s in SIZES]
        it, ok = QInputDialog.getItem(self, "Tamaño del chip",
                                      "No se reconoce el chip. Elegí el tamaño:", items, 7, False)
        if ok:
            return dict(SIZES)[it]
        return 0

    def _save_backup(self, data):
        os.makedirs(BACKUP_DIR, exist_ok=True)
        name = f"{self.chip.name.replace(' ', '_').replace('/', '-')}_{datetime.now():%Y%m%d-%H%M%S}.bin"
        path = os.path.join(BACKUP_DIR, name)
        with open(path, "wb") as f:
            f.write(data)
        self.log(f"Backup guardado: {path}", "ok")
        return path

    # ------------------------------------------------------ acciones
    def do_detect(self):
        self.cmb_chip.blockSignals(True)
        self.cmb_chip.setCurrentIndex(0)
        self.cmb_chip.blockSignals(False)

        def fn(job, fl):
            jid, chip = fl.detect()
            s1, s2 = fl.status()
            return jid, chip, s1, s2

        def done(res):
            jid, chip, s1, s2 = res
            if chip is None:
                self._set_chip(None)
                self.log(f"No responde ningún chip (ID {jid.hex(' ').upper()}). Revisá la pinza / orientación del pin 1.", "err")
                return
            if not chip.size:
                chip.size = self._ask_size()
            self._set_chip(chip)
            self.v_sr.setText(self._sr_txt(s1, s2))
            self.log(f"Detectado: {chip.vendor} {chip.name} · {fmt_size(chip.size)} · ID {chip.jedec_str}", "ok")
            if not chip.known:
                self.log("Chip fuera de la base de datos: se usa el tamaño por JEDEC. Verificá con el datasheet.", "warn")
            if chip.voltage < 3:
                self.log("⚠ Chip de 1.8V: usá el adaptador de 1.8V del CH341A o podés dañarlo.", "warn")
            if s1 & 0x9C:
                self.log("El chip tiene bits de protección activos (BP/SRP). Usá «Desproteger» antes de borrar/escribir.", "warn")

        self._run("Detectando chip", fn, done)

    def do_read(self):
        def fn(job, fl):
            return fl.read(progress=job.progress("read"), cancel=job.cancelled)

        def done(data):
            self.backed_up.add(self.chip.jedec)
            name = f"Leído de {self.chip.name}"
            if self.o_backup.isChecked():
                name = self._save_backup(data)
            self._set_buffer(data, name)
            crc = zlib.crc32(data) & 0xFFFFFFFF
            self.log(f"Lectura OK: {len(data):,} bytes · CRC32 {crc:08X}".replace(",", "."), "ok")
            blank = data.count(0xFF) == len(data)
            if blank:
                self.log("El chip está vacío (todo 0xFF).", "warn")

        self._run("Leyendo chip", fn, done)

    def do_verify(self):
        data = self.buffer

        def fn(job, fl):
            return fl.verify(data, progress=job.progress("verify"), cancel=job.cancelled)

        def done(res):
            cnt, diffs, _ = res
            self._report_verify(cnt, diffs)

        self._run("Verificando", fn, done)

    def _report_verify(self, cnt, diffs):
        if cnt == 0:
            self.log("Verificación OK: el chip coincide con el buffer. ✔", "ok")
            QMessageBox.information(self, "MR Flash", "Verificación correcta ✔")
        else:
            self.log(f"Verificación FALLÓ: {cnt:,} bytes distintos".replace(",", "."), "err")
            for a, got, exp in diffs[:16]:
                self.log(f"  0x{a:08X}: chip={got:02X} esperado={exp:02X}", "err")
            QMessageBox.critical(self, "MR Flash", f"La verificación falló: {cnt} bytes distintos.\nRevisá el registro.")

    def do_erase(self):
        if QMessageBox.question(self, "Borrar chip",
                                f"¿Borrar COMPLETAMENTE el {self.chip.name}?\nEsto no se puede deshacer.") != QMessageBox.Yes:
            return

        def fn(job, fl):
            fl.erase_chip(progress=job.progress("erase"))
            return fl.status()

        def done(res):
            self.log("Borrado completo OK.", "ok")
            self.v_sr.setText(self._sr_txt(*res))

        self._run("Borrando chip", fn, done)

    def do_blank(self):
        def fn(job, fl):
            return fl.blank_check(progress=job.progress("blank"), cancel=job.cancelled)

        def done(res):
            n, first = res
            if n == 0:
                self.log("Blank check OK: el chip está vacío.", "ok")
            else:
                self.log(f"El chip NO está vacío: {n:,} bytes ≠ 0xFF (primero en 0x{first:08X})".replace(",", "."), "warn")

        self._run("Blank check", fn, done)

    def do_unprotect(self):
        def fn(job, fl):
            return fl.unprotect()

        def done(sr):
            if sr & 0x9C:
                self.log(f"No se pudo quitar la protección (SR1=0x{sr:02X}). ¿WP# (pin 3) está a GND?", "err")
            else:
                self.log(f"Protección quitada. SR1=0x{sr:02X}", "ok")
            self.v_sr.setText(f"SR1=0x{sr:02X}")

        self._run("Quitando protección", fn, done)

    def do_status(self):
        def fn(job, fl):
            return fl.status()

        def done(res):
            s1, s2 = res
            self.v_sr.setText(self._sr_txt(s1, s2))
            bits = [n for b, n in ((0x80, "SRP"), (0x10, "BP2"), (0x08, "BP1"), (0x04, "BP0"),
                                   (0x02, "WEL"), (0x01, "BUSY")) if s1 & b]
            if self.chip and self.chip.jedec[0] in (0xC2, 0x9D) and s1 & 0x40:
                bits.insert(0, "QE")
            self.log(f"Status: {self._sr_txt(s1, s2)}  [{' '.join(bits) or 'sin bits activos'}]")

        self._run("Leyendo status", fn, done)

    def do_write(self):
        chip = self.chip
        data = self.buffer
        if len(data) > chip.size:
            QMessageBox.critical(self, "MR Flash", f"El archivo ({fmt_size(len(data))}) es más grande "
                                 f"que el chip ({fmt_size(chip.size)}).")
            return
        if len(data) < chip.size:
            r = QMessageBox.question(self, "Tamaño distinto",
                                     f"El archivo ({fmt_size(len(data))}) es más chico que el chip "
                                     f"({fmt_size(chip.size)}).\n¿Escribirlo desde 0x000000 y dejar el resto en 0xFF?")
            if r != QMessageBox.Yes:
                return
        if chip.voltage < 3 and QMessageBox.warning(
                self, "Chip 1.8V", "Este chip es de 1.8V. ¿Tenés puesto el adaptador de 1.8V?",
                QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return
        do_backup = False
        if chip.jedec not in self.backed_up:
            r = QMessageBox.question(self, "Backup",
                                     "Todavía no leíste este chip en esta sesión.\n"
                                     "¿Hacer un backup antes de escribir? (recomendado)",
                                     QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
            if r == QMessageBox.Cancel:
                return
            do_backup = r == QMessageBox.Yes
        if QMessageBox.question(self, "Escribir chip",
                                f"Se va a {'borrar y ' if self.o_erase.isChecked() else ''}escribir el "
                                f"{chip.name} con:\n{self.buffer_name}\n\n¿Continuar?") != QMessageBox.Yes:
            return
        erase, verify, skip = self.o_erase.isChecked(), self.o_verify.isChecked(), self.o_skip.isChecked()

        def fn(job, fl):
            res = {"backup": None, "verify": None}
            if do_backup:
                job.log("Haciendo backup del contenido actual…", "muted")
                res["backup"] = fl.read(progress=job.progress("backup"), cancel=job.cancelled)
            sr = fl.status()[0]
            if sr & 0x9C:
                job.log(f"Chip protegido (SR1=0x{sr:02X}); quitando protección…", "warn")
                fl.unprotect()
            if erase:
                job.log("Borrando chip…", "muted")
                fl.erase_chip(progress=job.progress("erase"))
            job.log("Escribiendo…", "muted")
            fl.write(data, progress=job.progress("write"), cancel=job.cancelled, skip_ff=skip and erase)
            if verify:
                job.log("Verificando…", "muted")
                res["verify"] = fl.verify(data, progress=job.progress("verify"), cancel=job.cancelled)[:2]
            return res

        def done(res):
            if res["backup"] is not None:
                self.backed_up.add(chip.jedec)
                self._save_backup(res["backup"])
            self.log("Escritura terminada.", "ok")
            if res["verify"] is not None:
                self._report_verify(*res["verify"])

        self._run("Escribiendo chip", fn, done)

    # ------------------------------------------------------- archivos
    def open_file(self):
        d = self.settings.value("last_dir", os.path.expanduser("~"))
        path, _ = QFileDialog.getOpenFileName(self, "Abrir imagen BIOS", d,
                                              "Imágenes (*.bin *.rom *.cap *.fd *.img);;Todos (*)")
        if not path:
            return
        self.settings.setValue("last_dir", os.path.dirname(path))
        with open(path, "rb") as f:
            data = f.read()
        self._set_buffer(data, path)
        self.log(f"Archivo cargado: {os.path.basename(path)} ({fmt_size(len(data))})", "ok")
        if self.chip and self.chip.size and len(data) != self.chip.size:
            self.log(f"Atención: el archivo mide {fmt_size(len(data))} y el chip {fmt_size(self.chip.size)}. "
                     "Si es un .cap de fabricante puede tener cabecera (hay que extraer la imagen).", "warn")

    def save_file(self):
        if not self.buffer:
            return
        d = self.settings.value("last_dir", os.path.expanduser("~"))
        base = (self.chip.name if self.chip else "dump").replace(" ", "_").replace("/", "-")
        path, _ = QFileDialog.getSaveFileName(self, "Guardar imagen", os.path.join(d, f"{base}.bin"),
                                              "Binario (*.bin);;Todos (*)")
        if not path:
            return
        self.settings.setValue("last_dir", os.path.dirname(path))
        with open(path, "wb") as f:
            f.write(self.buffer)
        self.log(f"Guardado: {path}", "ok")

    def closeEvent(self, e):
        if self.job:
            if QMessageBox.question(self, "MR Flash", "Hay una operación en curso. ¿Salir igual?") != QMessageBox.Yes:
                e.ignore()
                return
            self.job.cancel()
            self.job.wait(3000)
        e.accept()


def main():
    import sys
    app = QApplication(sys.argv)
    app.setApplicationName("MR Flash")
    app.setDesktopFileName("mr-flash")
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)
    w = MainWindow()
    w.show()
    return app.exec()
