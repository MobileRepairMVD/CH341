"""Dónde vive todo: el código, las dependencias y las actualizaciones salen de tu Gitea."""
import os

GITEA = os.environ.get("MRFLASH_GITEA", "https://www.mobilerepair.com.uy/git")
OWNER = "Robin"
REPO = "mr-flash"
BRANCH = "main"

PYPI_SIMPLE = f"{GITEA}/api/packages/{OWNER}/pypi/simple/"
RAW = f"{GITEA}/{OWNER}/{REPO}/raw/branch/{BRANCH}"
ARCHIVE = f"{GITEA}/{OWNER}/{REPO}/archive/{BRANCH}.tar.gz"


def token():
    """Token opcional (repo o paquetes privados): variable MRFLASH_TOKEN o /etc/mr-flash/token."""
    t = os.environ.get("MRFLASH_TOKEN", "").strip()
    if not t and os.path.exists("/etc/mr-flash/token"):
        try:
            t = open("/etc/mr-flash/token").read().strip()
        except OSError:
            t = ""
    return t
