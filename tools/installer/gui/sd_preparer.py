"""Prepare an SD card / folder with a CustomOtterControl-importable provisioning bundle."""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import subprocess
import zipfile
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def detect_removable_drives() -> list[str]:
    drives: list[str] = []
    if os.name == "nt":
        ps = "Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=2' | ForEach-Object { $_.DeviceID + '\\' }"
        try:
            out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                                 capture_output=True, text=True, timeout=15).stdout
            drives = [ln.strip() for ln in out.splitlines() if ln.strip()]
        except (OSError, subprocess.SubprocessError):
            pass
    else:
        user = os.environ.get("USER", "")
        for base in (f"/media/{user}", f"/run/media/{user}", "/mnt"):
            if os.path.isdir(base):
                for name in sorted(os.listdir(base)):
                    full = os.path.join(base, name)
                    if os.path.ismount(full):
                        drives.append(full)
    return drives


def build_sd_provisioning_bundle(
    target_dir: Path,
    bundle_name: str,
    apk_entries: list[dict],
    file_entries: list[dict],
    log,
    progress,
    extra_files: list[Path] | None = None,
) -> Path:
    """Write vaultos_bundle.zip (manifest v2, same schema as create_vaultos_bundle.py).

    apk_entries:  {"path": Path, "package": str, "mandatory": bool}
    file_entries: {"path": Path, "target_path": "/absolute/device/path", "overwrite": bool}
    """
    target_dir.mkdir(parents=True, exist_ok=True)
    apps_manifest, files_manifest, zip_items = [], [], []

    used: set[str] = set()
    for entry in apk_entries:
        p = Path(entry["path"])
        arc = p.name if p.name not in used else f"{len(used)}_{p.name}"
        used.add(arc)
        zip_items.append((p, f"apps/{arc}"))
        apps_manifest.append({
            "name": p.stem, "package": entry.get("package", ""), "file": f"apps/{arc}",
            "sha256": sha256_file(p), "mandatory": bool(entry.get("mandatory", True)),
        })

    for idx, entry in enumerate(file_entries):
        p = Path(entry["path"])
        target = entry["target_path"]
        if not target.startswith("/"):
            raise ValueError(f"Zielpfad muss absolut sein: {target}")
        children = sorted(c for c in p.rglob("*") if c.is_file()) if p.is_dir() else [p]
        for child in children:
            rel = child.relative_to(p).as_posix() if p.is_dir() else child.name
            src = f"files/{idx}/{rel}"
            zip_items.append((child, src))
            files_manifest.append({
                "description": f"{p.name}/{rel}" if p.is_dir() else p.name,
                "source": src,
                "target_path": f"{target.rstrip('/')}/{rel}" if p.is_dir() else target,
                "sha256": sha256_file(child),
                "overwrite": bool(entry.get("overwrite", True)),
            })

    manifest = {
        "version": 2,
        "bundle_name": bundle_name,
        "created_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "apps": apps_manifest,
        "files": files_manifest,
    }

    bundle = target_dir / "vaultos_bundle.zip"
    total = max(len(zip_items), 1)
    with zipfile.ZipFile(bundle, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", json.dumps(manifest, indent=2) + "\n")
        for i, (src, arc) in enumerate(zip_items, 1):
            log(f"Packe {arc}")
            ctype = zipfile.ZIP_STORED if arc.endswith(".apk") else zipfile.ZIP_DEFLATED
            zf.write(src, arc, compress_type=ctype)
            progress(i / total, f"{i}/{total}")

    copied = []
    for extra in extra_files or []:
        dest = target_dir / Path(extra).name
        dest.write_bytes(Path(extra).read_bytes())
        copied.append(dest)
        log(f"Kopiert: {dest.name}")

    sums = [f"{sha256_file(bundle)}  {bundle.name}"] + [f"{sha256_file(c)}  {c.name}" for c in copied]
    (target_dir / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")

    (target_dir / "README_CUSTOMOTTER_IMPORT.txt").write_text(
        "VaultOs Provisioning-Bundle\n"
        "===========================\n"
        "1. SD-Karte (oder Ordner) in das SHIFTphone 8 mit VaultOs einlegen.\n"
        "2. CustomOtterControl oeffnen -> SD-Karten-Import / Provisioning waehlen.\n"
        "3. vaultos_bundle.zip auswaehlen. Die App prueft jede Datei gegen die SHA-256-Summen\n"
        "   in manifest.json, bevor Apps installiert oder Dateien kopiert werden.\n"
        "4. Als 'mandatory' markierte Apps werden als Pflicht-Update behandelt.\n"
        f"\nBundle: {bundle_name}\nApps: {len(apps_manifest)}  Dateien: {len(files_manifest)}\n",
        encoding="utf-8",
    )
    log(f"Bundle fertig: {bundle} ({bundle.stat().st_size} Bytes)")
    return bundle
