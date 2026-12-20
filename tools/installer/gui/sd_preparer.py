"""Prepare an SD card / folder with a CustomOtterControl-importable provisioning bundle."""

from __future__ import annotations

import datetime
import hashlib
import io
import json
import os
import subprocess
import urllib.request
import zipfile
from pathlib import Path

COLLABORA_FDROID_BASE = "https://www.collaboraoffice.com/downloads/fdroid/repo/"
COLLABORA_FDROID_INDEX_URL = COLLABORA_FDROID_BASE + "index-v1.jar"
COLLABORA_FDROID_FINGERPRINT = "573258C84E149B5F4D9299E7434B2B69A8410372921D4AE586BA91EC767892CC"
COLLABORA_PACKAGE = "com.collabora.libreoffice"


def resolve_collabora_fdroid_apk(arch: str = "arm64-v8a") -> dict:
    """Resolve the latest stable Collabora Office APK metadata from Collabora's official F-Droid repo."""
    req = urllib.request.Request(COLLABORA_FDROID_INDEX_URL, headers={"User-Agent": "VaultOs-GUI-Installer"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = resp.read()
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        index = json.loads(zf.read("index-v1.json").decode("utf-8"))

    versions = index.get("packages", {}).get(COLLABORA_PACKAGE, [])
    if not versions:
        raise RuntimeError(f"Package '{COLLABORA_PACKAGE}' not found in Collabora F-Droid index.")

    # Prefer dedicated single-arch build (e.g. arm64-v8a ~260 MB) over universal (~840 MB)
    exact = [v for v in versions if v.get("nativecode") == [arch]]
    compatible = [v for v in versions if arch in (v.get("nativecode") or [])]
    candidates = exact or compatible or versions
    chosen = max(candidates, key=lambda v: int(v.get("versionCode", 0)))
    apk_name = chosen["apkName"]
    return {
        "package": COLLABORA_PACKAGE,
        "version_name": str(chosen.get("versionName", "?")),
        "version_code": int(chosen.get("versionCode", 0)),
        "apk_name": apk_name,
        "url": COLLABORA_FDROID_BASE + apk_name,
        "size": int(chosen.get("size", 0)),
        "hash_type": str(chosen.get("hashType", "sha256")).lower(),
        "hash": str(chosen.get("hash", "")).lower(),
        "nativecode": list(chosen.get("nativecode") or []),
    }


def download_collabora_fdroid_apk(dest_dir: Path, log, progress) -> tuple[Path, str]:
    """Download the official Collabora Office arm64-v8a APK directly from Collabora and verify SHA-256."""
    from . import device_ops as ops

    meta = resolve_collabora_fdroid_apk("arm64-v8a")
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / meta["apk_name"]
    log(
        f"Collabora Office {meta['version_name']} ({meta['size'] / (1024 * 1024):.1f} MB) "
        f"from official F-Droid repo: {meta['url']}"
    )
    if target.exists() and meta["hash_type"] == "sha256" and meta["hash"]:
        if sha256_file(target).lower() == meta["hash"]:
            log(f"Cached APK verified (SHA-256 match): {target.name}")
            progress(1.0, target.name)
            return target, meta["package"]
    ops.download_file(meta["url"], target, log, progress)
    if meta["hash_type"] == "sha256" and meta["hash"]:
        actual = sha256_file(target).lower()
        if actual != meta["hash"]:
            target.unlink(missing_ok=True)
            raise RuntimeError(f"SHA-256 mismatch for {target.name}: expected {meta['hash']}, got {actual}")
        log(f"SHA-256 verified against Collabora F-Droid index: {actual}")
    else:
        log("Warning: F-Droid index did not provide a SHA-256 digest; skipping hash compare.", "WARN")
    return target, meta["package"]


def resolve_github_release_apk(
    repo: str,
    package: str,
    prefer_substrings: tuple[str, ...] = ("arm64", "universal"),
) -> dict:
    """Resolve the latest APK asset from a GitHub repository's releases (including prereleases fallback)."""
    for endpoint in (f"https://api.github.com/repos/{repo}/releases/latest", f"https://api.github.com/repos/{repo}/releases"):
        req = urllib.request.Request(
            endpoint,
            headers={"User-Agent": "VaultOs-GUI-Installer", "Accept": "application/vnd.github+json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 404 and endpoint.endswith("/latest"):
                continue
            raise
        releases = [payload] if isinstance(payload, dict) else list(payload)
        for rel in releases:
            apks = [a for a in rel.get("assets", []) if str(a.get("name", "")).lower().endswith(".apk")]
            if not apks:
                continue
            chosen = None
            for sub in prefer_substrings:
                matches = [a for a in apks if sub.lower() in str(a.get("name", "")).lower()]
                if matches:
                    chosen = matches[0]
                    break
            if chosen is None:
                chosen = apks[0]
            return {
                "repo": repo,
                "package": package,
                "tag": str(rel.get("tag_name", "?")),
                "apk_name": str(chosen["name"]),
                "url": str(chosen["browser_download_url"]),
                "size": int(chosen.get("size", 0)),
            }
    raise RuntimeError(f"No APK asset found in GitHub releases for '{repo}'.")


def download_github_release_apk(
    repo: str,
    package: str,
    prefer_substrings: tuple[str, ...],
    dest_dir: Path,
    log,
    progress,
) -> tuple[Path, str]:
    """Download an official upstream APK from GitHub Releases into dest_dir."""
    from . import device_ops as ops

    meta = resolve_github_release_apk(repo, package, prefer_substrings)
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / meta["apk_name"]
    log(
        f"{repo} {meta['tag']} ({meta['size'] / (1024 * 1024):.1f} MB) -> {meta['url']}"
    )
    if target.exists() and meta["size"] > 0 and target.stat().st_size == meta["size"]:
        log(f"Cached APK ready: {target.name} (SHA-256 {sha256_file(target)[:16]}...)")
        progress(1.0, target.name)
        return target, meta["package"]
    ops.download_file(meta["url"], target, log, progress)
    log(f"SHA-256 of {target.name}: {sha256_file(target)}")
    return target, meta["package"]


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
