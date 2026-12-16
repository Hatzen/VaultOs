---
description: VaultOs SHIFTphone 8 (otter) flashing, AVB, and bootloader-lock safety-net harness
---

# VaultOs Flashing & Bootloader Lock Safety Harness (SHIFTphone 8 / `otter`)

> **Why this rule exists**: Retail SHIFTphone 8 (`otter`, QCM6490) enforces Qualcomm Secure Boot with **no publicly available signed EDL Firehose loader** (see [Hatzen/vaultos-concept#1](https://github.com/Hatzen/vaultos-concept/issues/1)). Locking the bootloader with mismatched AVB/dm-verity metadata or `get_unlock_ability == 0` traps the phone with no community recovery path.

## Mandatory Flashing & Testing Rules

1. **Test via RAM boot first (`fastboot -s <serial> boot <image.img>`)**
   - When testing experimental `boot.img`, kernel, or recovery images, prefer `fastboot -s <serial> boot <image.img>` over overwriting flash partitions while unlocked.

2. **Preserve a known-good A/B backup slot (`_a` or `_b`)**
   - Verify slot states (`fastboot -s <serial> getvar all`) before experimenting.
   - Modify or test only one slot at a time so `fastboot -s <serial> set_active <backup>` remains a clean fallback.
   - Before any bootloader lock (`v2.0+`), ensure both slots carry consistent AVB-signed production images so a slot fallback cannot trigger a Red Verified Boot state.

3. **Strictly forbidden: touching critical bootloader, firmware, or identity partitions via `fastboot`**
   - Never `flash`, `erase`, or `format` `xbl`, `xbl_config`, `abl`, `tz`, `hyp`, `devcfg`, `aop`, `keymaster`, `uefisecapp`, `frp`, `persist`, `modemst1`, `modemst2`, `fsg`, `devinfo`, `cdt`, or `ddr` (including `_a`/`_b` variants).

4. **Always isolate target devices with `-s <serial>`**
   - Every `fastboot` and `adb` command must include `-s <serial>` (never run bare `fastboot` / `adb` when emulators or multiple devices may be connected).

5. **Never mix loose `$OUT/*.img` with `vaultos_otter-ota.zip` (`super`)**
   - `m bacon` / OTA packaging rebuilds `target_files` images with distinct dm-verity salts and hashes.
   - Standalone `boot.img`, `vendor_boot.img`, `dtbo.img`, `vbmeta.img`, and `vbmeta_system.img` MUST always be extracted directly from `vaultos_otter-ota.zip` (`payload.bin`) using `tools/pipeline/extract_ota_images.py` and match byte-for-byte.

## Mandatory 7-Point Pre-Lock Gate (`otter`)

Never run raw `fastboot flashing lock` directly. Only lock via `python tools/installer/vaultos_installer.py --lock` on releases flagged `locked_bootloader_supported: true` (`v2.0+`), with explicit user confirmation, and only after all 7 checks pass:

1. **Hardware & lock state**: `fastboot -s <serial> getvar product` is `otter` and `unlocked` is `yes`.
2. **Release flag**: `release_flags.json` explicitly sets `"locked_bootloader_supported": true`.
3. **Emergency re-unlock guard**: `fastboot -s <serial> flashing get_unlock_ability` returns **`1`** (HARD BLOCKER if `0`).
4. **Anti-rollback parity**: `fastboot -s <serial> oem device-info` `Rollback index (0/1/2)` values are `<=` the flashed `vbmeta.img` and `vbmeta_system.img` rollback indices.
5. **OTA/AVB chain match**: `boot.img`, `vendor_boot.img`, `dtbo.img`, `vbmeta.img`, and `vbmeta_system.img` match `vaultos_otter-ota.zip` (`flags=0`, private `avb_custom_key.bin`, not AOSP `testkey`).
6. **Clean unlocked boot & audit**: Complete a full unlocked boot (`ro.boot.verifiedbootstate=orange`) and pass `CustomOtterControl` Lock Readiness Check with `0 blockers` (`SELinux=Enforcing`, `USB-debug=false`, `vbmeta` & `vbmeta_system` `flags=0`, `/frp` unlock byte `0x01`).
7. **OEM Unlock timing**: Never disable **OEM unlocking** in Developer Options until **after** the first locked **Yellow Verified Boot** reaches the booted Android OS cleanly.
