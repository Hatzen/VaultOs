<p align="center">
  <h1 align="center">VaultOs</h1>
  <p align="center"><strong>The Sovereign, Air-Gapped, Privacy-First Mobile Operating System</strong></p>
  <p align="center">Built for the <strong>SHIFTphone 8</strong> (QCM6490 / <code>otter</code>) on <strong>Android 16 / LineageOS 23.2</strong></p>
</p>

---

## 🛡️ Mission & Philosophy

Modern smartphones are built on continuous data extraction, opaque telemetry, remote killswitches, and mandatory cloud dependencies. **VaultOs** re-architects the mobile computing paradigm around absolute digital sovereignty:

* **Zero Mandatory Connectivity**: The OS boots and functions 100% offline. No cloud accounts, no SIM activation traps, no telemetry pings.
* **Hardware Repairability & Trust**: Developed natively for the modular, ethically manufactured, repairable **SHIFTphone 8** (`otter`).
* **Kernel-Level Hardening**: Built with an air-gapped Linux kernel (`5.4-qgki`) with integrated **KernelSU-Next**, strict USB data gating against forensic interception, and root-level control given back to the device owner.
* **Cryptographic Attestation**: Separation of open community reproducible builds from official hardware-verified release signatures.

---

## 📱 Supported Devices

| Device | Codename | Platform | Android Version | Status |
| :--- | :--- | :--- | :--- | :--- |
| **SHIFTphone 8** | `otter` | Qualcomm Yupik / QCM6490 | **16 (BP4A / LineageOS 23.2)** | **Active (`v1.0.3` — Unlocked Bootloader Only; Closed Bootloader in `v2.0`)** |

> [!CAUTION]
> **DISCLAIMER — Bootloader Lock Status (`v1.0.x` = `LOCKED_BOOTLOADER_SUPPORTED=false`)**
>
> * **`v1.0.3` (and all `v1.0.x` releases) MUST stay on an UNLOCKED bootloader**: Although `v1.0.3` builds with `WITH_AVB=true` (`vbmeta flags=0`) and extracts `vbmeta`/`boot`/`vendor_boot`/`dtbo` directly from `vaultos_otter-ota.zip` (`payload.bin`) via `tools/pipeline/extract_ota_images.py`, closed-bootloader booting + OEM-locked recovery has **not** passed end-to-end hardware verification yet.
> * **DO NOT run `fastboot flashing lock` on `v1.0.x`**: Locking while `fastboot flashing get_unlock_ability` is `0` or with unverified `dm-verity` / closed-boot state can permanently block re-unlocking. Full verified closed-bootloader support is planned for **VaultOs `v2.0`**.

---

## 🏛️ Repository Architecture

VaultOs is built on a clean, modular repository layout:

```
VaultOs Platform
├── Hatzen/VaultOs                     # Flagship portal, documentation, releases & installer
├── Hatzen/android_vendor_vaultos      # ROM vendor layer: overlays, apps, runtime configs, manifests
├── Hatzen/android_device_shift_otter  # Upstream-aligned SHIFTphone 8 device tree
├── Hatzen/android_kernel_shift_qcm6490# Hardened kernel with KernelSU-Next & air-gap features
└── Hatzen/android_packages_apps_SetupWizard # Offline provisioning setup wizard
```

> [!IMPORTANT]
> **Release Gate Policy — Mandatory SHIFTphone 8 Hardware Test**
>
> **Every VaultOs release MUST be flashed and hardware-verified on a physical SHIFTphone 8 (`otter`) before publishing on GitHub Releases** (boot sanity, `KernelSU-Next` root verification, `copy_assets`/Kiwix provisioning, `CustomOtterControl` checks, and final `WITH_USB_DEBUG=false` USB air-gap verification). See the full checklist in `vaultos-concept/guides/release-checklist.md`.

---

## ⚡ Flashing VaultOs

### Option A0: Graphical Installer (Recommended for most users)

A standalone GUI (Python + tkinter only, nothing to install) walks you through download, unlock, install, optional lock and post-install steps, shows exactly what *you* have to do on the phone, and keeps a per-step log you can copy or save as a bug report. It also offers a factory reset / ShiftOS-L restore and builds SD-card provisioning bundles for `CustomOtterControl`, plus a built-in wiki and glossary.

```bash
# Windows: double-click tools/installer/launch_vaultos_gui.bat
# Linux:   sh tools/installer/launch_vaultos_gui.sh   (needs: sudo apt install python3 python3-tk)
python tools/installer/vaultos_gui.py
```

> [!NOTE]
> The ShiftOS-L restore flow in the GUI has not yet been tested on real hardware. The VaultOs install, unlock and lock flows reuse the same steps that were verified on a SHIFTphone 8.

### Option A: Automated Standalone Installer (CLI)

VaultOs includes a zero-dependency, cross-platform CLI installer for Linux, macOS, and Windows that handles downloads, cryptographic SHA-256 validation, OTA-vs-image AVB consistency verification, multi-device `-s` targeting, optional pre-install unlock gating (`get_unlock_ability == 1`), and guided Recovery USB sideloading automatically:

```bash
# 1. Clone repository
git clone https://github.com/Hatzen/VaultOs.git
cd VaultOs

# 2. Run the installer (requires python 3.8+ and platform-tools in PATH)
python tools/installer/vaultos_installer.py

# Optional flags:
#   --offline --dir <path>   Flash from locally staged release artifacts
#   --serial <id>            Target a specific device when emulators/other phones are attached
#   --tag v1.0.3             Select a specific GitHub release tag
#   --lock                   Gated bootloader-lock flow (blocked on v1.0.x; v2.0+ only)
```

---

### Option B: Manual Flashing Steps

#### Prerequisites
* Unlocked bootloader on your SHIFTphone 8 (`fastboot getvar unlocked` -> `yes`).
* Android platform-tools (`adb` and `fastboot`).
* Release files from the [Releases](https://github.com/Hatzen/VaultOs/releases) page:
  * `boot.img`
  * `vendor_boot.img`
  * `dtbo.img`
  * `vbmeta.img` & `vbmeta_system.img` (`v1.0.2`+)
  * `avb_custom_key.bin` (`v1.0.2`+ custom AVB 2.0 public key)
  * `vaultos_otter-ota.zip`
  * `SHA256SUMS`

> [!CAUTION]
> **Unlocked Bootloader Only (`v1.0.x`)**: All `v1.0.x` releases (`v1.0.0` - `v1.0.3`, including `release_flags.json` with `locked_bootloader_supported: false`) **cannot/must not be booted with a closed bootloader**. Keep the bootloader **unlocked** until verified closed-bootloader support lands in **`v2.0`**.

#### Manual Steps
1. **Reboot to Fastboot**:
   ```bash
   adb reboot bootloader
   ```
2. **Flash Temporary USB-Debug Boot & Core Partitions for Sideload** (production `boot.img`/`vendor_boot.img` disable USB even in Recovery; `vaultos_otter-ota.zip` installs the matched air-gapped production images onto the target slot):
   ```bash
   fastboot flash boot boot-usb-debug.img
   fastboot flash vendor_boot vendor_boot-usb-debug.img
   fastboot flash dtbo dtbo.img
   fastboot flash vbmeta vbmeta.img
   fastboot flash vbmeta_system vbmeta_system.img
   ```
3. **Optional — Enroll Custom AVB Key** (keep bootloader **unlocked** afterwards on `v1.0.x`):
   ```bash
   fastboot flash avb_custom_key avb_custom_key.bin
   ```
4. **Reboot to Recovery**:
   ```bash
   fastboot reboot recovery
   ```
5. **Sideload Full OS**:
   * On device screen: Select **Apply update** -> **Apply from ADB**.
   * Run on host:
     ```bash
     adb sideload vaultos_otter-ota.zip
     ```
6. *(First install only)*: In recovery, select **Factory reset / Format data** $\rightarrow$ **Reboot system now**. Keep bootloader **unlocked** on `v1.0.3` (closed-bootloader support is targeted for `v2.0`).

---

## 🔨 Building from Source

To build VaultOs from source on Linux (Ubuntu 22.04+ ARM64/x86_64):

```bash
# 1. Initialize repo with LineageOS 23.2 base
repo init -u https://github.com/LineageOS/android.git -b lineage-23.2 --git-lfs

# 2. Add VaultOs local manifest
mkdir -p .repo/local_manifests
curl -fsSL https://raw.githubusercontent.com/Hatzen/android_vendor_vaultos/main/manifest/vaultos.xml \
  -o .repo/local_manifests/vaultos.xml

# 3. Synchronize repositories
repo sync -c -j$(nproc) --force-sync --no-clone-bundle --no-tags

# 4. Compile VaultOs
source build/envsetup.sh
lunch vaultos_otter-bp4a-userdebug
m bacon -j$(nproc)
```

### ⚡ Built-in Root & KernelSU Toggle Flag

VaultOs includes native, out-of-the-box root powered by **KernelSU-Next** with zero post-flash steps, Magisk patching, or custom recovery workflows. Root is fully toggleable at compile time via the `WITH_KSU` flag:

* **Build with Root (Default)**:
  Compiles the `KernelSU-Next` driver into the kernel via non-GKI manual hooks (`CONFIG_KSU_MANUAL_HOOK=y`) and pre-installs the presigned KernelSU Manager app in `/product/app/KernelSU`:
  ```bash
  m bacon -j$(nproc)
  ```

* **Build without Root (Stock Non-Rooted Kernel)**:
  Pass `WITH_KSU=false` in the build environment to generate a 100% stock kernel without root hooks and omit the KernelSU management app:
  ```bash
  WITH_KSU=false m bacon -j$(nproc)
  ```

### 🔒 Hardware Air-Gap & USB Debug Toggle (`WITH_USB_DEBUG`)

Production VaultOs builds enforce a hardware-level air-gap in the kernel and DeviceTree by disabling the primary USB controller (`dwc3@a600000`), Wi-Fi (`icnss2`), and cellular baseband (`pil_modem`). For device bring-up, logcat capture, and debugging, you can compile developer `boot.img` / `vendor_boot.img` images with USB data enabled:

* **Air-Gapped Production Build (Default)**:
  ```bash
  m bacon -j$(nproc)
  ```

* **Developer USB-Debug Boot Image (`boot-usb-debug.img`)**:
  ```bash
  WITH_USB_DEBUG=true m bootimage vendorbootimage -j$(nproc)
  ```

### 🛡️ Verified Boot / Locked Bootloader Toggle (`WITH_AVB`)

Production builds enable Android Verified Boot 2.0 by default (`WITH_AVB=true`, `vbmeta flags=0`) and automatically pick up `vendor/vaultos/security/avb_custom_key.pem` when present:

* **Locked-Bootloader-Ready Production Build (Default — `WITH_AVB=true`)**:
  ```bash
  m bacon -j$(nproc)
  ```
* **Development Build Without AVB Enforcement (`vbmeta --flags 3`, CANNOT lock bootloader)**:
  ```bash
  WITH_AVB=false m bacon -j$(nproc)
  ```

---

## ⚙️ Developer Setup & `.env` Configuration

Local workstation paths, SSH hosts, and optional publishing tokens are kept strictly outside Git in a local `.env` file (ignored via `.gitignore`).

1. **Create your local `.env` from the template**:
   ```bash
   cp .env.example .env
   ```
2. **Adjust paths for your machine** in `.env`:
   * `CUSTOM_OTTER_DIR` — Path to local `CustomOtterControl` Android Studio project
   * `PARANNOYING_DIR` — Path to local `ParAnnoying` Android Studio project
   * `VENDOR_VAULTOS_DIR` — Path to `android_vendor_vaultos`
   * `BUILD_SSH_HOST`, `BUILD_SSH_USER`, `BUILD_LIMA_INSTANCE`, `BUILD_REMOTE_ROOT` — Optional remote AOSP builder settings
3. **Build and stage signed release APKs** into `android_vendor_vaultos/apps/`:
   * **Windows (PowerShell)**:
     ```powershell
     powershell -ExecutionPolicy Bypass -File .\tools\pipeline\update_prebuilt_apps.ps1
     ```
   * **Linux / macOS**:
     ```bash
     ./tools/pipeline/update_prebuilt_apps.sh
     ```
4. **Open full multi-repository IDE view**: Open `VaultOs.code-workspace` via **File -> Open Workspace from File...** to view all 9 VaultOs repositories in Git Source Control.

---

## 📜 License & Compliance

VaultOs open-source components are licensed under the [Apache License, Version 2.0](LICENSE).  
The Linux kernel is licensed under [GNU GPL v2](https://www.gnu.org/licenses/gpl-2.0.html).  
LineageOS components remain under their respective upstream licenses.

