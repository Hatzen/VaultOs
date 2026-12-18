"""Factory reset and restore of the original SHIFTphone 8 ShiftOS (downloads.shiftphones.com)."""

from __future__ import annotations

import re
import urllib.request
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

from . import device_ops as ops

SHIFTOS_URL = "https://downloads.shiftphones.com/otter"


@dataclass
class ShiftOsBuild:
    filename: str
    url: str
    variant: str  # "L" | "G" | "?"
    is_full_ota: bool
    version: str

    @property
    def label(self) -> str:
        kind = "vollstaendig" if self.is_full_ota else "inkrementell (braucht Vorversion)"
        return f"ShiftOS-{self.variant} {self.version} - {kind}"


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for k, v in attrs:
                if k == "href" and v:
                    self.links.append(v)


def parse_builds(html: str) -> list[ShiftOsBuild]:
    parser = _LinkParser()
    parser.feed(html)
    builds: list[ShiftOsBuild] = []
    for link in parser.links:
        name = link.rsplit("/", 1)[-1]
        if not name.endswith(".zip") or "/builds/" not in link:
            continue
        m = re.search(r"SOS\.(\d+\.\d+)\.([LG])-", name)
        version = m.group(1) if m else "?"
        variant = m.group(2) if m else "?"
        builds.append(ShiftOsBuild(name, link, variant, "_FROM_" not in name, version))

    def sort_key(b: ShiftOsBuild):
        ver = tuple(int(x) for x in b.version.split(".")) if b.version != "?" else (0, 0)
        return (0 if b.variant == "L" else 1, 0 if b.is_full_ota else 1, tuple(-x for x in ver))

    return sorted(builds, key=sort_key)


def fetch_shiftos_builds(url: str = SHIFTOS_URL) -> list[ShiftOsBuild]:
    req = urllib.request.Request(url, headers={"User-Agent": "VaultOs-GUI-Installer"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        html = resp.read().decode("utf-8", errors="replace")
    return parse_builds(html)


def download_shiftos_build(build: ShiftOsBuild, dest_dir: Path, log, progress) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / build.filename
    log(f"Lade {build.filename} ...")
    ops.download_file(build.url, target, log, progress)
    import hashlib

    h = hashlib.sha256()
    with open(target, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    log(f"SHA-256 von {build.filename}: {h.hexdigest()}")
    return target


def factory_reset_fastboot(serial: str, log) -> None:
    unlocked = ops.vi.get_fastboot_var(serial, "unlocked") == "yes"
    if not unlocked:
        raise ops.OperationError(
            "Bootloader ist gesperrt: 'fastboot -w' ist dann nicht erlaubt. "
            "Nutze stattdessen in der Recovery 'Factory data reset'."
        )
    if ops.run_logged(ops.vi.fastboot_cmd(serial, "-w"), log) != 0:
        raise ops.OperationError("Werksreset (fastboot -w) fehlgeschlagen.")


def sideload_shiftos_ota(serial: str, zip_path: Path, log, progress) -> None:
    ops.sideload_zip(serial, zip_path, log, progress)
