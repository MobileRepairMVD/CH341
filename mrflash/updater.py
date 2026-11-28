"""Busca versiones nuevas de MR Flash en Gitea y se actualiza desde ahí."""
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

from . import __version__
from .config import ARCHIVE, RAW, token


def _get(url, timeout=6):
    req = urllib.request.Request(url, headers={"User-Agent": f"MR-Flash/{__version__}"})
    t = token()
    if t:
        req.add_header("Authorization", f"token {t}")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _vt(v):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def latest_version(timeout=6):
    """Versión publicada en la rama main de Gitea, o None si no se pudo consultar."""
    try:
        txt = _get(f"{RAW}/mrflash/__init__.py", timeout).decode()
        m = re.search(r'__version__\s*=\s*"([^"]+)"', txt)
        return m.group(1) if m else None
    except Exception:
        return None


def is_newer(remote, local=__version__):
    return bool(remote) and _vt(remote) > _vt(local)


def update(force=False):
    remote = latest_version()
    print(f"Versión instalada: {__version__}")
    if remote is None:
        print("No se pudo consultar Gitea. ¿Hay conexión? Si el repo es privado, configurá /etc/mr-flash/token")
        return 1
    print(f"Versión en Gitea:  {remote}")
    if not is_newer(remote) and not force:
        print("La app ya está en la última versión. Revisando dependencias…")
    with tempfile.TemporaryDirectory() as tmp:
        if is_newer(remote) or force:
            print("Descargando la última versión desde Gitea…")
            arc = os.path.join(tmp, "src.tar.gz")
            try:
                data = _get(ARCHIVE, 120)
            except Exception as e:
                print(f"No se pudo descargar {ARCHIVE}: {e}")
                return 1
            with open(arc, "wb") as f:
                f.write(data)
            with tarfile.open(arc) as tf:
                try:
                    tf.extractall(tmp, filter="data")
                except TypeError:  # Python < 3.11.4
                    tf.extractall(tmp)
            src = os.path.join(tmp, "mr-flash")
        else:
            src = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return subprocess.call(["bash", os.path.join(src, "install.sh")], cwd=src)


if __name__ == "__main__":
    sys.exit(update("--force" in sys.argv))
