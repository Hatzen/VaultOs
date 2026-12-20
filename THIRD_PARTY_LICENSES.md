# Third-Party Licenses & Source Code Attribution (`VaultOs`)

This file lists the third-party software bundled in the **VaultOs** ROM image for **SHIFTphone 8 (`otter`)** together with licenses, signing mode, and upstream source locations.

> **Corresponding Source Offer (GPL / LGPL / MPL)**: For every GPL-licensed component listed below, the complete corresponding source code is available from the respective upstream repository/release tag linked in the table (and any VaultOs-specific modifications are published under `https://github.com/Hatzen`).

## 1. First-Party VaultOs Components

| Component | Package ID | License | Source |
| :--- | :--- | :--- | :--- |
| **VaultOs Platform / Installer / Pipeline** | — | Apache-2.0 | https://github.com/Hatzen/VaultOs |
| **CustomOtterControl** | `de.hartz.software.customottercontrol` | First-Party (Hatzen) | Bundled notices apply for ML Kit OCR SDK/model |
| **Parannoying** | `de.hartz.software.parannoying` | First-Party (Hatzen) | Bundled notices apply for ML Kit, Realm, and `ggwave` |
| **LineageSetupWizard** | `org.lineageos.setupwizard` | Apache-2.0 | https://github.com/LineageOS/android_packages_apps_SetupWizard |

## 2. Bundled Open-Source Applications (`android_vendor_vaultos/apps/apps.mk`)

| Module | Application | Version / APK | Package ID | License | Signing | Upstream Source |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `Files` | **Material Files** | `v1.7.5` (`fdroid`) | `me.zhanghai.android.files` | GPL-3.0 | `platform` *(16 compressed `.so`)* | https://github.com/zhanghai/MaterialFiles |
| `Backup` | **Neo Backup** | `8.4.0-1` | `com.machiav3lli.backup` | GPL-3.0 | `presigned` *(uncompressed `.so`)* | https://github.com/NeoApplications/Neo-Backup |
| `KernelSU` | **KernelSU-Next** | `v3.3.0` (`33214`) | `com.rifsxd.ksunext` | GPL-3.0 | `presigned` | https://github.com/KernelSU-Next/KernelSU-Next |
| `Kernel` | **SmartPack-Kernel Manager** | `app-fdroid-release` | `com.smartpack.kernelmanager` | GPL-3.0 | `presigned` | https://github.com/SmartPack/SmartPack-Kernel-Manager |
| `Wiki` | **Kiwix** | `v3.14.1` | `org.kiwix.kiwixmobile.standalone` | GPL-3.0 | `presigned` | https://github.com/kiwix/kiwix-android |
| `VLC` | **VLC for Android** | `13070108` | `org.videolan.vlc` | GPL-2.0+ | `platform` | https://code.videolan.org/videolan/vlc-android |
| `Maps` | **Organic Maps** | `26072306` | `app.organicmaps.web` | Apache-2.0 | `platform` | https://github.com/organicmaps/organicmaps |
| `Terminal` | **Termux** | `1022` | `com.termux` | GPL-3.0 | `platform` | https://github.com/termux/termux-app |
| `Briar` | **Briar** | `briar.apk` | `org.briarproject.briar.android` | GPL-3.0 | `platform` | https://code.briarproject.org/briar/briar |
| `eSpeak` | **eSpeak NG (VaultOs build)** | `22-vaultos` | `com.reecedunn.espeak` | GPL-3.0 | `platform` | https://github.com/espeak-ng/espeak-ng |
| `Alibi` | **Alibi** | `app-arm64-v8a-release` | `app.myzel394.alibi` | GPL-3.0 | `presigned` | https://github.com/Myzel394/Alibi |
| `Stepsy` | **Stepsy** | `app-full-release` | `com.nvllz.stepsy` | GPL-3.0-only | `presigned` | https://github.com/nvllz/stepsy |
| `LLM` | **Pocket LLM** | `v1.5.0` | `com.example.local_llm` | MIT | `presigned` | https://github.com/topics/pocket-llm |
| `LinuxWiki` | **Linux Command Bibliotheca** | `170` | `com.inspiredandroid.linuxcommandbibliotheca` | Apache-2.0 | `presigned` | https://github.com/SimonSchubert/LinuxCommandLibrary |
| `SkyMap` | **Sky Map** | `1704` | `com.google.android.stardroid` | Apache-2.0 | `presigned` | https://github.com/sky-map-team/stardroid |

### Trademark & Notice Notes
- **VideoLAN / VLC** and **Organic Maps** names/logos are trademarks of their respective owners.
- **Linux Command Bibliotheca** man pages remain under the copyrights of their individual authors.
- Pre-bundled Kiwix ZIM archives (`anonymousplanet.org_en_all_2026-05.zim`, if included) carry their own content license and attribution.

## 3. Excluded / User-Downloaded Applications & AI Model Weights

The following software and model weights are **intentionally NOT redistributed** inside the VaultOs ROM image or GitHub releases due to trademark or non-commercial licensing clauses. Users fetch them directly from upstream:

- **Collabora Office** (`com.collabora.libreoffice`): MPL-2.0 source, Collabora Productivity trademark policy on official binaries. Available via 1-click download in the **VaultOs GUI Installer → `3 Prepare SD Card`**, fetching directly from `https://www.collaboraoffice.com/downloads/fdroid/repo/`.
- **MiXplorer** (`com.mixplorer`): Proprietary closed-source software; removed from VaultOs and replaced by GPL-3.0 **Material Files**.
- **RTranslator v3** / **Meta NLLB-200** weights: App code is Apache-2.0, **but NLLB-200 weights are `CC-BY-NC-4.0` (Non-Commercial Only)**.
- **LLM / ML Weights** (`.litertlm`, `.onnx`, Gemma, Llama, Qwen): Governed by separate model licenses; user-downloaded to MicroSD only.
