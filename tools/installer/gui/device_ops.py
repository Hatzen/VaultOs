"""Callback-driven device operations for the GUI. Never calls sys.exit()."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

INSTALLER_DIR = Path(__file__).resolve().parent.parent
PIPELINE_DIR = INSTALLER_DIR.parent / "pipeline"
for _p in (str(INSTALLER_DIR), str(PIPELINE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import vau7os_installer as vi  # noqa: E402

try:
    import extract_ota_images as eoi  # noqa: E402
except ImportError:  # pragma: no cover - only when pipeline dir is missing
    eoi = None

LogFn = Callable[[str, str], None]
ProgressFn = Callable[[Optional[float], str], None]

PLATFORM_TOOLS_URL = "https://developer.android.com/tools/releases/platform-tools"
PLATFORM_TOOLS_ZIP_URLS = {
    "windows": "https://dl.google.com/android/repository/platform-tools-latest-windows.zip",
    "linux": "https://dl.google.com/android/repository/platform-tools-latest-linux.zip",
}
GOOGLE_USB_DRIVER_URL = "https://dl.google.com/android/repository/latest_usb_driver_windows.zip"
LOCAL_TOOLS_DIR = Path.home() / ".vau7os" / "platform-tools"
LOCAL_DRIVER_DIR = Path.home() / ".vau7os" / "usb_driver"
EXPECTED_PRODUCT = vi.EXPECTED_PRODUCT


def _prepend_local_tools_to_path() -> None:
    if LOCAL_TOOLS_DIR.is_dir():
        tools_str = str(LOCAL_TOOLS_DIR)
        parts = os.environ.get("PATH", "").split(os.pathsep)
        if tools_str not in parts:
            os.environ["PATH"] = tools_str + os.pathsep + os.environ.get("PATH", "")


_prepend_local_tools_to_path()

# Partitions this tool may ever write via fastboot. Everything else is refused.
SAFE_FLASH_PARTITIONS = {
    "boot", "boot_a", "boot_b",
    "vendor_boot", "vendor_boot_a", "vendor_boot_b",
    "dtbo", "dtbo_a", "dtbo_b",
    "vbmeta", "vbmeta_a", "vbmeta_b",
    "vbmeta_system", "vbmeta_system_a", "vbmeta_system_b",
    "avb_custom_key",
}
CRITICAL_PARTITIONS = {
    "xbl", "xbl_config", "abl", "tz", "hyp", "devcfg", "aop", "keymaster", "uefisecapp",
    "frp", "persist", "modemst1", "modemst2", "fsg", "devinfo", "cdt", "ddr",
}


class OperationError(Exception):
    """A step failed in a way the user should see (message is user-facing)."""


@dataclass
class DeviceInfo:
    mode: str = "none"  # none | fastboot | adb | recovery | sideload
    serial: str = ""
    product: str = ""
    unlocked: bool | None = None
    current_slot: str = ""
    slot_ok_a: str = ""
    slot_ok_b: str = ""
    unlock_ability: str = ""
    rollback: dict = field(default_factory=dict)
    driver_hint: str | None = None
    verified_via_session: bool = False
    usb_hint_state: str = ""  # "" | driver_missing | adb_unauthorized | mtp_normal
    usb_device_label: str = ""

    @property
    def is_shiftphone8(self) -> bool:
        return self.product.lower() == EXPECTED_PRODUCT

    def summary(self) -> str:
        if self.mode == "none":
            return "Kein Geraet erkannt"
        state = {True: "entsperrt", False: "gesperrt", None: "?"}[self.unlocked]
        return f"{self.serial} | {self.product or '?'} | {self.mode} | Bootloader {state} | Slot {self.current_slot or '?'}"


def _noop_log(msg: str, level: str = "INFO") -> None:
    pass


def _noop_progress(frac: float | None, text: str) -> None:
    pass


def run_logged(cmd: list[str], log: LogFn, progress: ProgressFn | None = None, timeout: float | None = None) -> int:
    """Run a command, streaming each output line (and \\r progress updates) into the log."""
    log("$ " + " ".join(cmd), "CMD")
    progress = progress or _noop_progress
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except FileNotFoundError:
        log(f"Programm nicht gefunden: {cmd[0]}", "ERROR")
        return 127
    assert proc.stdout is not None
    start = time.time()
    buf = b""
    last_pct = -1
    while True:
        chunk = proc.stdout.read(1)
        if not chunk:
            break
        if chunk in (b"\r", b"\n"):
            if buf.strip():
                line = buf.decode("utf-8", errors="replace").strip()
                m = re.search(r"\(~(\d+)%\)", line)
                if m:
                    pct = int(m.group(1))
                    if pct != last_pct:
                        last_pct = pct
                        progress(pct / 100.0, f"{pct}%")
                        if pct % 10 == 0:
                            log(f"Fortschritt {pct}%")
                else:
                    log(line)
            buf = b""
        else:
            buf += chunk
        if timeout and time.time() - start > timeout:
            proc.kill()
            log("Zeitlimit ueberschritten, Prozess beendet.", "ERROR")
            return 124
    if buf.strip():
        log(buf.decode("utf-8", errors="replace").strip())
    rc = proc.wait()
    log(f"(Exit-Code {rc})", "INFO" if rc == 0 else "ERROR")
    return rc


def _capture_installer_call(fn, log: LogFn, *args, **kwargs) -> bool:
    """Run a vau7os_installer helper that prints and may sys.exit; return True on success."""
    import contextlib
    import io

    buf = io.StringIO()
    ok = True
    with contextlib.redirect_stdout(buf):
        try:
            fn(*args, **kwargs)
        except SystemExit as exc:
            ok = exc.code in (0, None)
    for line in buf.getvalue().splitlines():
        if line.strip():
            log(line.rstrip(), "INFO" if ok else "ERROR")
    return ok


# --------------------------------------------------------------------------- tools / device


def check_platform_tools() -> dict:
    _prepend_local_tools_to_path()
    result = {"adb": None, "fastboot": None, "url": PLATFORM_TOOLS_URL}
    for tool in ("adb", "fastboot"):
        if shutil.which(tool) is None:
            continue
        rc, out = vi.run_cmd([tool, "--version"])
        if rc == 0 and out:
            result[tool] = out.splitlines()[0]
    return result


def download_platform_tools(log: LogFn, progress: ProgressFn) -> dict:
    """Download Google's official Android Platform-Tools into ~/.vau7os/platform-tools."""
    sys_name = platform.system().lower()
    if sys_name.startswith("win"):
        zip_url = PLATFORM_TOOLS_ZIP_URLS["windows"]
    elif sys_name.startswith("linux"):
        zip_url = PLATFORM_TOOLS_ZIP_URLS["linux"]
    else:
        raise OperationError(
            f"Automatic Platform-Tools download is supported on Windows and Linux (detected: {sys_name}). "
            f"Download manually from {PLATFORM_TOOLS_URL}"
        )

    parent = LOCAL_TOOLS_DIR.parent
    parent.mkdir(parents=True, exist_ok=True)
    zip_path = parent / "platform-tools-latest.zip"
    log(f"Downloading {zip_url} ...")
    download_file(zip_url, zip_path, log, progress)

    if LOCAL_TOOLS_DIR.exists():
        shutil.rmtree(LOCAL_TOOLS_DIR, ignore_errors=True)
    log(f"Extracting Platform-Tools into {parent} ...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(parent)
    try:
        zip_path.unlink()
    except OSError:
        pass

    if not sys_name.startswith("win") and LOCAL_TOOLS_DIR.is_dir():
        for exe in ("adb", "fastboot", "mke2fs", "etc1tool", "hprof-conv"):
            p = LOCAL_TOOLS_DIR / exe
            if p.exists():
                p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    _prepend_local_tools_to_path()
    tools = check_platform_tools()
    if not tools["adb"] or not tools["fastboot"]:
        raise OperationError("Platform-Tools extracted, but adb/fastboot failed to run.")
    log(f"Ready: {tools['adb']} | {tools['fastboot']}")
    return tools


def open_windows_device_manager() -> None:
    """Open Windows Device Manager (devmgmt.msc)."""
    if not platform.system().lower().startswith("win"):
        raise OperationError("Device Manager is only available on Windows.")
    try:
        os.startfile("devmgmt.msc")  # type: ignore[attr-defined]
    except OSError as exc:
        raise OperationError(f"Could not open Device Manager: {exc}") from exc


def get_google_usb_driver_inf() -> Path | None:
    """Return the extracted android_winusb.inf path if already downloaded."""
    candidates = [
        LOCAL_DRIVER_DIR / "usb_driver" / "android_winusb.inf",
        LOCAL_DRIVER_DIR / "android_winusb.inf",
    ]
    for p in candidates:
        if p.is_file():
            return p
    return None


def install_google_usb_driver(log: LogFn, progress: ProgressFn) -> Path:
    """Download Google's official USB Driver ZIP and register android_winusb.inf via pnputil (UAC elevated)."""
    if not platform.system().lower().startswith("win"):
        raise OperationError(
            "Google USB Driver installation is only needed on Windows. "
            "On Linux, install android-sdk-platform-tools-common (udev rules) instead."
        )

    LOCAL_DRIVER_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = LOCAL_DRIVER_DIR.parent / "usb_driver_windows.zip"
    log(f"Downloading {GOOGLE_USB_DRIVER_URL} ...")
    download_file(GOOGLE_USB_DRIVER_URL, zip_path, log, progress)

    if LOCAL_DRIVER_DIR.exists():
        shutil.rmtree(LOCAL_DRIVER_DIR, ignore_errors=True)
    LOCAL_DRIVER_DIR.mkdir(parents=True, exist_ok=True)
    log(f"Extracting Google USB Driver into {LOCAL_DRIVER_DIR} ...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(LOCAL_DRIVER_DIR)
    try:
        zip_path.unlink()
    except OSError:
        pass

    inf_path = get_google_usb_driver_inf()
    if inf_path is None:
        raise OperationError("Downloaded Google USB Driver ZIP, but android_winusb.inf was not found inside.")

    log(f"Registering {inf_path} with Windows Driver Store (UAC prompt may appear) ...")
    inf_escaped = str(inf_path).replace("'", "''")
    ps_cmd = (
        f"$p = Start-Process -FilePath pnputil.exe "
        f"-ArgumentList '/add-driver', '\"{inf_escaped}\"', '/install' "
        f"-Verb RunAs -Wait -PassThru; exit $p.ExitCode"
    )
    rc, out = vi.run_cmd(["powershell", "-NoProfile", "-Command", ps_cmd])
    if out:
        log(out.strip())
    # pnputil exit codes: 0 = installed, 259 = already up-to-date/no matching device yet, 3010 = reboot optional
    if rc not in (0, 259, 3010):
        raise OperationError(
            f"pnputil exited with code {rc}. You can still install manually via Device Manager -> "
            f"Update driver -> Browse my computer -> Let me pick -> Have Disk... -> {inf_path}"
        )

    if rc == 3010:
        log("Driver installed (Windows reported optional reboot code 3010). Usually unplugging/replugging USB is enough.", "WARN")
    else:
        log(f"Google USB Driver registered in Windows Driver Store (exit code {rc}).")
    log(
        f"Note: Google's INF covers ADB/Sideload natively. For SHIFTphone 8 Fastboot (VID_18D1&PID_D00D), "
        f"if Device Manager still shows a yellow triangle under 'Other devices -> Android', right-click it -> "
        f"Update driver -> Browse my computer -> Let me pick -> Have Disk... -> Browse to '{inf_path}' -> "
        f"select 'Android Bootloader Interface' (or check Windows Update -> Optional updates -> Driver updates)."
    )
    log("No Windows reboot or app restart is required: unplug/replug USB into the SAME port and click 'Check Device'.")
    return inf_path


def _parse_adb_product_from_devices_l(serial: str) -> str:
    rc, out = vi.run_cmd(["adb", "devices", "-l"])
    if rc != 0 or not out:
        return ""
    for line in out.splitlines():
        parts = line.strip().split()
        if len(parts) >= 2 and parts[0] == serial:
            for tok in parts[2:]:
                if tok.startswith("device:") or tok.startswith("product:"):
                    val = tok.split(":", 1)[1].strip()
                    if val and val.lower() not in ("unknown", "sideload"):
                        return val
    return ""


def detect_usb_phone_hint() -> tuple[str, str]:
    """Detect non-ready USB phone states so Step 1 can give calm, beginner-friendly guidance.

    Returns (state, label) where state is one of:
      - "adb_unauthorized": phone connected via ADB, waiting for user to tap "Allow"
      - "mtp_normal": phone connected over USB in normal Android/MTP mode (not ADB/Fastboot yet)
      - "": nothing matching detected
    """
    try:
        rc, out = vi.run_cmd(["adb", "devices"])
        if rc == 0 and out:
            for line in out.splitlines():
                parts = line.strip().split()
                if len(parts) >= 2 and parts[1] == "unauthorized":
                    return "adb_unauthorized", parts[0]
    except Exception:
        pass

    try:
        if os.name == "nt":
            ps = (
                "Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | "
                "Where-Object { $_.Status -eq 'OK' -and $_.InstanceId -like 'USB\\*' -and ("
                "$_.Class -eq 'WPD' -or "
                "(($_.InstanceId -match 'USB\\\\VID_18D1|USB\\\\VID_05C6&PID_90') -and "
                "($_.FriendlyName -match 'SHIFT|Android|MTP|Otter|Qualcomm'))"
                ") } | ForEach-Object { \"$($_.Class)|$($_.InstanceId)|$($_.FriendlyName)\" }"
            )
            kwargs = {"creationflags": subprocess.CREATE_NO_WINDOW} if hasattr(subprocess, "CREATE_NO_WINDOW") else {}
            res = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=6,
                **kwargs,
            )
            if res.returncode == 0 and res.stdout:
                preferred = ""
                fallback = ""
                for line in res.stdout.splitlines():
                    parts = line.strip().split("|", 2)
                    if len(parts) != 3:
                        continue
                    cls, inst, name = parts[0].strip(), parts[1].strip(), parts[2].strip()
                    if not name or not inst.upper().startswith("USB\\"):
                        continue
                    if re.search(r"SHIFT|Otter|Android|MTP", name, re.IGNORECASE):
                        preferred = name
                        break
                    if cls.upper() == "WPD" and not fallback:
                        fallback = name
                best = preferred or fallback
                if best:
                    return "mtp_normal", best
        elif shutil.which("lsusb"):
            res = subprocess.run(
                ["lsusb"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=6,
            )
            if res.returncode == 0 and res.stdout:
                for line in res.stdout.splitlines():
                    if re.search(r"\b(18d1|05c6):|SHIFT|Android|MTP", line, re.IGNORECASE):
                        parts = line.split("ID ", 1)
                        label = parts[1].strip() if len(parts) == 2 else line.strip()
                        return "mtp_normal", label
    except Exception:
        pass

    return "", ""


def inspect_device(
    preferred_serial: str | None = None,
    verified_otter_serials: set[str] | None = None,
) -> DeviceInfo:
    info = DeviceInfo()
    mode, serial = vi.detect_device(preferred_serial)
    if not mode or not serial:
        info.driver_hint = vi.check_windows_usb_driver_issue()
        if info.driver_hint:
            info.usb_hint_state = "driver_missing"
        else:
            info.usb_hint_state, info.usb_device_label = detect_usb_phone_hint()
        return info
    info.mode, info.serial = mode, serial
    if mode == "fastboot":
        info.product = vi.get_fastboot_var(serial, "product")
        info.unlocked = vi.get_fastboot_var(serial, "unlocked") == "yes"
        info.current_slot = vi.get_fastboot_var(serial, "current-slot")
        info.slot_ok_a = vi.get_fastboot_var(serial, "slot-successful:a")
        info.slot_ok_b = vi.get_fastboot_var(serial, "slot-successful:b")
        rc, out = vi.run_cmd(vi.fastboot_cmd(serial, "flashing", "get_unlock_ability"))
        m = re.search(r"get_unlock_ability:\s*(\d)", out or "")
        info.unlock_ability = m.group(1) if m else ""
        rc, out = vi.run_cmd(vi.fastboot_cmd(serial, "oem", "device-info"))
        info.rollback = vi.parse_device_rollback_indices(out or "")
    elif mode == "sideload":
        # `adb shell getprop` is unavailable in sideload mode; check `adb devices -l` or prior verified session.
        info.product = _parse_adb_product_from_devices_l(serial)
        if not info.product and verified_otter_serials and serial in verified_otter_serials:
            info.product = EXPECTED_PRODUCT
            info.verified_via_session = True
    else:
        rc, out = vi.run_cmd(vi.adb_cmd(serial, "shell", "getprop", "ro.product.device"))
        if rc == 0 and out:
            info.product = out.strip().splitlines()[-1].strip()
    return info


# --------------------------------------------------------------------------- download


def _http_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "VAU7OS-GUI-Installer"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_release(tag: str | None = None) -> dict:
    base = f"https://api.github.com/repos/{vi.GITHUB_REPO}/releases"
    return _http_json(f"{base}/tags/{tag}" if tag else f"{base}/latest")


def download_file(url: str, target: Path, log: LogFn, progress: ProgressFn) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "VAU7OS-GUI-Installer"})
    with urllib.request.urlopen(req, timeout=60) as resp, open(target, "wb") as out:
        total = int(resp.headers.get("content-length", 0))
        done = 0
        t0 = time.time()
        last = 0.0
        while True:
            chunk = resp.read(256 * 1024)
            if not chunk:
                break
            out.write(chunk)
            done += len(chunk)
            now = time.time()
            if now - last > 0.3:
                last = now
                speed = done / max(now - t0, 0.001) / 1048576
                frac = done / total if total else None
                progress(frac, f"{target.name}: {done / 1048576:.0f}/{total / 1048576:.0f} MB ({speed:.1f} MB/s)")
    progress(1.0, f"{target.name}: fertig")


def download_vau7os_release(tag: str | None, dest_dir: Path, log: LogFn, progress: ProgressFn) -> dict:
    """Download all release assets and verify them. Returns the release JSON."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    log(f"Frage GitHub-Release ab ({tag or 'latest'}) ...")
    release = fetch_release(tag)
    log(f"Gefunden: {release.get('name')} ({release.get('tag_name')})")
    assets = {a["name"]: a for a in release.get("assets", [])}
    wanted = [n for n in vi.REQUIRED_ASSETS if n in assets]
    missing = [n for n in vi.REQUIRED_ASSETS if n not in assets and n not in vi.OPTIONAL_ASSETS]
    if missing:
        raise OperationError("Im Release fehlen Dateien: " + ", ".join(missing))
    for name in wanted:
        target = dest_dir / name
        size = assets[name]["size"]
        if target.exists() and target.stat().st_size == size and name not in ("SHA256SUMS", "release_flags.json"):
            log(f"{name}: bereits vorhanden, uebersprungen")
            continue
        log(f"Lade {name} ({size / 1048576:.1f} MB) ...")
        download_file(assets[name]["browser_download_url"], target, log, progress)
    log("Pruefe SHA-256-Summen ...")
    if not _capture_installer_call(vi.verify_checksums, log, str(dest_dir)):
        raise OperationError("SHA-256-Pruefung fehlgeschlagen. Dateien wurden nicht vertraut.")
    return release


# --------------------------------------------------------------------------- flashing helpers


def _assert_safe_flash(partition: str) -> None:
    base = re.sub(r"_(a|b)$", "", partition)
    if base in CRITICAL_PARTITIONS or partition not in SAFE_FLASH_PARTITIONS:
        raise OperationError(f"Sicherheitssperre: Partition '{partition}' darf nicht geschrieben werden.")


def fastboot_flash(serial: str, partition: str, image: Path, log: LogFn) -> None:
    _assert_safe_flash(partition)
    if not image.exists():
        raise OperationError(f"Datei fehlt: {image}")
    rc = run_logged(vi.fastboot_cmd(serial, "flash", partition, str(image)), log)
    if rc != 0:
        raise OperationError(f"fastboot flash {partition} fehlgeschlagen.")


def trigger_bootloader_unlock(serial: str, log: LogFn) -> None:
    rc, out = vi.run_cmd(vi.fastboot_cmd(serial, "flashing", "get_unlock_ability"))
    log(out or "")
    if "get_unlock_ability: 1" not in (out or ""):
        raise OperationError(
            "OEM-Entsperrung ist am Handy nicht aktiv (get_unlock_ability = 0). "
            "Starte Android, aktiviere Entwickleroptionen -> OEM-Entsperrung und versuche es erneut."
        )
    rc = run_logged(vi.fastboot_cmd(serial, "flashing", "unlock"), log)
    if rc != 0:
        raise OperationError("'fastboot flashing unlock' wurde abgelehnt.")


def flash_recovery_prep(serial: str, work_dir: Path, log: LogFn, enroll_avb_key: bool = True) -> None:
    """Flash USB-enabled boot images so Recovery can talk ADB, then reboot to Recovery."""
    info = inspect_device(serial)
    if info.unlocked is not True:
        raise OperationError("Bootloader muss entsperrt sein.")
    slot = info.current_slot or "a"
    for part, name in (
        (f"boot_{slot}", "boot-usb-debug.img"),
        (f"vendor_boot_{slot}", "vendor_boot-usb-debug.img"),
        (f"dtbo_{slot}", "dtbo.img"),
    ):
        fastboot_flash(serial, part, work_dir / name, log)
    if enroll_avb_key:
        key = work_dir / "avb_custom_key.bin"
        if key.exists():
            fastboot_flash(serial, "avb_custom_key", key, log)
    if run_logged(vi.fastboot_cmd(serial, "reboot", "recovery"), log) != 0:
        raise OperationError("Neustart in die Recovery fehlgeschlagen.")


def flash_uninstall_recovery_prep(serial: str, rom_zip: Path, work_dir: Path, log: LogFn) -> None:
    """Flash boot/vendor_boot/dtbo from the target ROM ZIP (preferred) without enrolling avb_custom_key."""
    info = inspect_device(serial)
    if info.unlocked is not True:
        raise OperationError("Bootloader must be unlocked before flashing recovery images.")
    slot = info.current_slot or "a"
    extracted_ok = False
    if eoi is not None and rom_zip.exists():
        log(f"Extracting boot, vendor_boot, and dtbo directly from {rom_zip.name} ...")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                extracted = eoi.extract_partitions(rom_zip, Path(tmp), ("boot", "vendor_boot", "dtbo"))
                for part in ("boot", "vendor_boot", "dtbo"):
                    if part not in extracted:
                        raise OperationError(f"Partition '{part}' missing in {rom_zip.name} payload.bin")
                    img_path = extracted[part][0]
                    fastboot_flash(serial, f"{part}_{slot}", Path(img_path), log)
            extracted_ok = True
        except Exception as exc:  # noqa: BLE001 - try local fallback cleanly
            log(f"Direct extraction from {rom_zip.name} failed ({exc}); checking local recovery fallback ...", "WARN")
    if not extracted_ok:
        fallback_imgs = [work_dir / n for n in ("boot-usb-debug.img", "vendor_boot-usb-debug.img", "dtbo.img")]
        if all(p.exists() for p in fallback_imgs):
            log("Using local boot-usb-debug/vendor_boot-usb-debug/dtbo fallback (without enrolling avb_custom_key).")
            flash_recovery_prep(serial, work_dir, log, enroll_avb_key=False)
            return
        raise OperationError(
            f"Could not extract recovery images from {rom_zip.name} and no local fallback images exist in {work_dir}."
        )
    if run_logged(vi.fastboot_cmd(serial, "reboot", "recovery"), log) != 0:
        raise OperationError("Reboot into recovery failed.")


def wait_for_adb_mode(serial: str, wanted: str, timeout_s: int, log: LogFn) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        rc, out = vi.run_cmd(["adb", "devices"])
        for ser, mode in vi._parse_adb_devices(out or ""):
            if ser == serial and mode == wanted:
                return True
        time.sleep(2)
    return False


def sideload_zip(serial: str, zip_path: Path, log: LogFn, progress: ProgressFn) -> None:
    if not zip_path.exists():
        raise OperationError(f"Datei fehlt: {zip_path}")
    if not wait_for_adb_mode(serial, "sideload", 5, log):
        raise OperationError(
            "Das Handy wartet nicht im Sideload-Modus. In der Recovery: 'Apply update' -> 'Apply from ADB'."
        )
    rc = run_logged(vi.adb_cmd(serial, "sideload", str(zip_path)), log, progress)
    if rc != 0:
        raise OperationError("adb sideload fehlgeschlagen.")


def restore_slot_production_boot(serial: str, slot: str, work_dir: Path, log: LogFn) -> None:
    info = inspect_device(serial)
    if info.unlocked is not True:
        raise OperationError(
            "Bootloader is already locked — production boot is already active and verified. "
            "Flashing is disabled in Lock State."
        )
    for part, name in ((f"boot_{slot}", "boot.img"), (f"vendor_boot_{slot}", "vendor_boot.img")):
        fastboot_flash(serial, part, work_dir / name, log)


def flash_debug_boot(serial: str, slot: str, work_dir: Path, log: LogFn) -> None:
    """Flash USB-debug boot/vendor_boot (for developer testing with an UNLOCKED bootloader only)."""
    info = inspect_device(serial)
    if info.unlocked is not True:
        raise OperationError("Bootloader must be unlocked to flash Developer USB-Debug boot images.")
    for part, name in ((f"boot_{slot}", "boot-usb-debug.img"), (f"vendor_boot_{slot}", "vendor_boot-usb-debug.img")):
        fastboot_flash(serial, part, work_dir / name, log)


def erase_avb_custom_key(serial: str, log: LogFn) -> None:
    """Erase the enrolled VAU7OS avb_custom_key while unlocked (required before Stock ShiftOS re-lock)."""
    info = inspect_device(serial)
    if info.unlocked is not True:
        raise OperationError("Bootloader must be unlocked before erasing avb_custom_key.")
    rc = run_logged(vi.fastboot_cmd(serial, "erase", "avb_custom_key"), log)
    if rc != 0:
        raise OperationError("'fastboot erase avb_custom_key' failed.")


def ram_boot_test(serial: str, boot_img: Path, log: LogFn) -> None:
    if not boot_img.exists():
        raise OperationError(f"Datei fehlt: {boot_img}")
    if run_logged(vi.fastboot_cmd(serial, "boot", str(boot_img)), log, timeout=120) != 0:
        raise OperationError("RAM-Boot fehlgeschlagen (Bootloader entsperrt?).")


# --------------------------------------------------------------------------- lock audit


def run_prelock_audit(serial: str, work_dir: Path, log: LogFn) -> list[tuple[str, bool, str]]:
    """Evaluate the pre-lock gates from AGENTS.md. Returns (name, ok, detail) rows."""
    rows: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        rows.append((name, ok, detail))
        log(f"[{'OK' if ok else 'FAIL'}] {name}: {detail}", "INFO" if ok else "ERROR")

    product = vi.get_fastboot_var(serial, "product")
    unlocked = vi.get_fastboot_var(serial, "unlocked")
    add("Geraet & Bootloader-Status", product == EXPECTED_PRODUCT and unlocked == "yes",
        f"product={product}, unlocked={unlocked}")

    supported, reason = vi.read_release_flags(str(work_dir))
    add("Release erlaubt geschlossenen Bootloader", supported,
        "locked_bootloader_supported=true" if supported else (reason or "locked_bootloader_supported=false"))

    rc, out = vi.run_cmd(vi.fastboot_cmd(serial, "flashing", "get_unlock_ability"))
    add("Notfall-Entsperrung moeglich (get_unlock_ability)", "get_unlock_ability: 1" in (out or ""),
        "1" if "get_unlock_ability: 1" in (out or "") else "0 - NICHT sperren!")

    rc, oem = vi.run_cmd(vi.fastboot_cmd(serial, "oem", "device-info"))
    dev = vi.parse_device_rollback_indices(oem or "")
    try:
        img0 = vi.read_avb_rollback_index(work_dir / "vbmeta.img")
        img2 = vi.read_avb_rollback_index(work_dir / "vbmeta_system.img")
        ok = dev.get(0, 0) <= img0 and dev.get(2, 0) <= img2
        add("Anti-Rollback-Index", ok, f"Geraet {dev.get(0, 0)}/{dev.get(2, 0)} <= Image {img0}/{img2}")
    except (OSError, ValueError) as exc:
        add("Anti-Rollback-Index", False, str(exc))

    ok_payload = True
    detail = "boot/vendor_boot/dtbo/vbmeta/vbmeta_system stimmen mit dem OTA ueberein"
    try:
        if eoi is None:
            raise OperationError("extract_ota_images.py nicht gefunden")
        with tempfile.TemporaryDirectory() as tmp:
            extracted = eoi.extract_partitions(
                work_dir / "vau7os_otter-ota.zip", Path(tmp),
                ("vbmeta", "vbmeta_system", "boot", "vendor_boot", "dtbo"),
            )
            for part, (_, _, sha) in extracted.items():
                local = work_dir / f"{part}.img"
                h = hashlib.sha256(local.read_bytes()).hexdigest() if local.exists() else ""
                if h != sha:
                    ok_payload, detail = False, f"{part}.img weicht vom OTA ab"
                    break
    except Exception as exc:  # noqa: BLE001 - shown to user
        ok_payload, detail = False, str(exc)
    add("Images passen zum OTA (payload.bin)", ok_payload, detail)

    key = work_dir / "avb_custom_key.bin"
    add("Eigener AVB-Schluessel vorhanden", key.exists(),
        vi.avb_key_fingerprint(str(key)) if key.exists() else "avb_custom_key.bin fehlt")

    slot_a = vi.get_fastboot_var(serial, "slot-successful:a")
    slot_b = vi.get_fastboot_var(serial, "slot-successful:b")
    # Informational only: slot-successful flags reset after sideloads and are not a safe hard gate.
    add("Aktiver Slot erfolgreich gebootet (Info)", True,
        f"slot a={slot_a}, slot b={slot_b}. Beide Slots sollten das gleiche VAU7OS tragen.")
    return rows


def execute_gated_lock(serial: str, work_dir: Path, log: LogFn) -> str:
    rows = run_prelock_audit(serial, work_dir, log)
    failed = [r for r in rows if not r[1]]
    if failed:
        raise OperationError("Sicherheitspruefung nicht bestanden: " + ", ".join(r[0] for r in failed))
    key = work_dir / "avb_custom_key.bin"
    fastboot_flash(serial, "avb_custom_key", key, log)
    log("Loesche Nutzerdaten und Metadaten (fastboot -w) vor dem Sperren ...")
    if run_logged(vi.fastboot_cmd(serial, "-w"), log) != 0:
        raise OperationError("'fastboot -w' fehlgeschlagen. Es wurde NICHT gesperrt.")
    log("Loese 'fastboot flashing lock' aus - am Handy mit Lautstaerke + Power bestaetigen.")
    if run_logged(vi.fastboot_cmd(serial, "flashing", "lock"), log) != 0:
        raise OperationError("'fastboot flashing lock' wurde abgelehnt.")
    return vi.avb_key_fingerprint(str(key))

def _measure_path(path: Path) -> tuple[int, int]:
    if path.is_file() or path.is_symlink():
        try:
            return 1, path.stat().st_size
        except OSError:
            return 1, 0
    files = 0
    total = 0
    for root, _, names in os.walk(path):
        for n in names:
            p = Path(root) / n
            files += 1
            try:
                total += p.stat().st_size
            except OSError:
                pass
    return files, total


def scan_cleanup_targets(work_dir: Path | None = None) -> list[dict]:
    """Scan all local PC downloads, cached tools, drivers, and settings created by the installer."""
    home_vau7os = Path.home() / ".vau7os"
    home_legacy = Path.home() / ".vaultos"
    candidates: list[tuple[str, Path]] = [
        ("vau7os_downloads", home_vau7os / "downloads" / "latest"),
        ("shiftos_downloads", home_vau7os / "downloads" / "shiftos"),
        ("sd_packs", home_vau7os / "downloads" / "sd_packs"),
        ("platform_tools", home_vau7os / "platform-tools"),
        ("usb_driver", home_vau7os / "usb_driver"),
        ("gui_settings", home_vau7os / "gui_settings.json"),
        ("legacy_vaultos", home_legacy),
    ]
    seen: set[Path] = set()
    results: list[dict] = []

    for key, path in candidates:
        resolved = path.resolve(strict=False)
        if not path.exists() or resolved in seen:
            continue
        files, size = _measure_path(path)
        if files > 0:
            seen.add(resolved)
            results.append({"key": key, "path": path, "files": files, "bytes": size})

    if work_dir is not None:
        wd_res = work_dir.resolve(strict=False)
        inside_known = any(
            wd_res == p.resolve(strict=False) or p.resolve(strict=False) in wd_res.parents
            for _, p in candidates
        )
        if not inside_known and work_dir.is_dir():
            artifact_names = {
                "vau7os_otter-ota.zip", "vaultos_otter-ota.zip",
                "boot.img", "vendor_boot.img", "dtbo.img",
                "vbmeta.img", "vbmeta_system.img",
                "boot-usb-debug.img", "vendor_boot-usb-debug.img",
                "avb_custom_key.bin", "SHA256SUMS", "release_flags.json",
            }
            matched = [work_dir / n for n in artifact_names if (work_dir / n).exists()]
            if matched:
                total_sz = sum(_measure_path(p)[1] for p in matched)
                results.append({"key": "custom_work_dir", "path": work_dir, "files": len(matched), "bytes": total_sz, "paths": matched})
    return results


def delete_cleanup_targets(targets: list[dict], log: LogFn) -> tuple[int, int]:
    """Delete selected cleanup targets from disk. Returns (deleted_files, freed_bytes)."""
    deleted_files = 0
    freed_bytes = 0
    for item in targets:
        paths_to_remove = item.get("paths") or [item["path"]]
        for target in paths_to_remove:
            p = Path(target)
            if not p.exists():
                continue
            files, sz = _measure_path(p)
            try:
                if p.is_dir() and not p.is_symlink():
                    shutil.rmtree(p)
                else:
                    p.unlink()
                deleted_files += files
                freed_bytes += sz
                log(f"Deleted: {p} ({files} file(s), {sz / 1048576:.1f} MB)")
            except OSError as exc:
                log(f"Could not delete {p}: {exc}", "WARN")
    # Clean up empty parent directories under ~/.vau7os
    for d in (Path.home() / ".vau7os" / "downloads", Path.home() / ".vau7os"):
        try:
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
        except OSError:
            pass
    return deleted_files, freed_bytes


def ensure_fastboot(preferred_serial: str | None, log: LogFn, timeout_s: int = 90) -> DeviceInfo:
    """Return DeviceInfo of a device in fastboot mode, rebooting from ADB/Recovery if needed."""
    deadline = time.time() + timeout_s
    asked = False
    while time.time() < deadline:
        info = inspect_device(preferred_serial)
        if info.mode == "fastboot":
            return info
        if info.mode in ("adb", "recovery") and not asked:
            log(f"Geraet {info.serial} ist im Modus '{info.mode}', starte in den Bootloader neu ...")
            run_logged(vi.adb_cmd(info.serial, "reboot", "bootloader"), log)
            asked = True
        elif info.mode == "sideload":
            raise OperationError("Das Handy wartet im Sideload-Modus. In der Recovery 'Advanced' -> 'Reboot to bootloader' waehlen.")
        elif info.mode == "none" and info.driver_hint:
            raise OperationError(info.driver_hint)
        time.sleep(3)
    raise OperationError(
        "Kein Geraet im Fastboot-Modus gefunden. Handy ausschalten, Power + Lauter halten, USB-Kabel pruefen "
        "(unter Windows ggf. Treiber installieren, siehe Schritt 1)."
    )
