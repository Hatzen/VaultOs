"""English-first localization (EN default, DE optional) with persisted preference."""

from __future__ import annotations

import json
from pathlib import Path

SETTINGS_PATH = Path.home() / ".vau7os" / "gui_settings.json"
DEFAULT_LANG = "en"
SUPPORTED_LANGS = ("en", "de")


def load_lang() -> str:
    try:
        if SETTINGS_PATH.exists():
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            lang = str(data.get("lang", DEFAULT_LANG)).lower()
            if lang in SUPPORTED_LANGS:
                return lang
    except (OSError, ValueError):
        pass
    return DEFAULT_LANG


def save_lang(lang: str) -> None:
    if lang not in SUPPORTED_LANGS:
        return
    try:
        SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        data = {}
        if SETTINGS_PATH.exists():
            try:
                data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                data = {}
        data["lang"] = lang
        SETTINGS_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass


STEP_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "download": "Download VAU7OS",
        "step1_prep": "Step 1: Setup & Drivers",
        "step2_unlock": "Step 2: Unlock Bootloader",
        "step3_install": "Step 3: Install & Test VAU7OS",
        "step4_lock": "Step 4: Lock Bootloader",
        "step5_done": "Step 5: Done & Next Steps",
        "shiftos_restore": "Uninstall VAU7OS (Optional)",
        "sd_prep": "Prepare SD Card",
    },
    "de": {
        "download": "VAU7OS herunterladen",
        "step1_prep": "Schritt 1: Vorbereitung & Treiber",
        "step2_unlock": "Schritt 2: Bootloader entsperren",
        "step3_install": "Schritt 3: VAU7OS installieren & testen",
        "step4_lock": "Schritt 4: Bootloader sperren",
        "step5_done": "Schritt 5: Fertig & Nächste Schritte",
        "shiftos_restore": "VAU7OS deinstallieren (Optional)",
        "sd_prep": "SD-Karte vorbereiten",
    },
}

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "app_title": "VAU7OS Installer — SHIFTphone 8",
        "all_logs": "All Logs",
        "check_device": "Check Device",
        "ready": "Ready",
        "no_device_checked": "No device checked",
        "no_device_found": "No device detected",
        "dev_bar_waiting": "Waiting for ADB / Fastboot",
        "dev_bar_mtp": "USB connected (MTP / normal Android — follow Step 1)",
        "dev_bar_unauth": "ADB connected — tap 'Allow' on phone",
        "dev_bar_driver": "USB connected — driver missing",
        "unlocked_word": "unlocked",
        "locked_word": "locked",
        "lang_label": "Language:",
        "sec_download": "1  Download VAU7OS",
        "sec_install": "2  Install VAU7OS",
        "sec_sd": "3  Prepare SD Card",
        "sec_shiftos": "Uninstall VAU7OS (Optional)",
        "sec_wiki": "Wiki & Glossary",
        "wiz_1": "1  Setup",
        "wiz_2": "2  Unlock",
        "wiz_3": "3  Install",
        "wiz_4": "4  Lock",
        "wiz_5": "5  Done",
        "btn_logs_step": "Logs for this step",
        "btn_cancel": "Cancel",
        "btn_refresh": "Refresh",
        "btn_copy": "Copy to clipboard",
        "btn_export": "Save as .txt (bug report)",
        "btn_browse": "Browse...",
        "btn_next_2": "Next: Step 2",
        "btn_next_3": "Next: Step 3",
        "btn_next_4": "Next: Step 4",
        "btn_next_5": "Next: Step 5",
        "no_logs_yet": "(No log entries for this step yet.)",
        "logs_title": "Logs — {title}",
        "all_steps": "All steps",
        "you_do": "YOU DO (check off each item):",
        "tool_does": "THIS TOOL DOES:",
        "please_wait_title": "Please wait",
        "please_wait_msg": "Another task is already running.",
        "task_done": "{title}: done",
        "task_failed": "{title}: FAILED",
        "err_title": "Error",
        "err_show_logs": "{err}\n\nOpen the logs for this step?",
        "not_sp8_title": "WARNING: Not a SHIFTphone 8!",
        "not_sp8_body": (
            "The connected device reports '{product}', expected 'otter' (SHIFTphone 8).\n\n"
            "VAU7OS images are built ONLY for the SHIFTphone 8. Flashing them to another phone "
            "can permanently brick it.\n\nContinue anyway at your own risk?"
        ),
        # Download section
        "dl_title": "Download VAU7OS Release",
        "dl_intro": (
            "Downloads the latest VAU7OS release from GitHub (Hatzen/VAU7OS), including all images, "
            "the custom AVB key, release flags, and SHA-256 checksums. Every file is cryptographically verified."
        ),
        "dl_dest": "Target folder:",
        "dl_tag": "Release tag (empty = latest):",
        "dl_btn": "Download & Verify",
        "dl_done_title": "Download Complete",
        "dl_done_locked_ok": "Release {tag} downloaded and verified.\nThis release supports a LOCKED bootloader.",
        "dl_done_locked_no": "Release {tag} downloaded and verified.\nUNLOCKED BOOTLOADER ONLY: {reason}",
        # Step 1
        "s1_title": "Step 1 of 5: Setup & Drivers",
        "s1_intro": (
            "In this step we make sure your PC has the Android helper tools (adb & fastboot) and USB driver, "
            "then check whether your phone is ready to talk to the installer. "
            "Nothing on your phone is modified or erased in Step 1."
        ),
        "s1_how_title": "How phone detection works (don't worry if it isn't listed yet!):",
        "s1_how_desc": (
            "For security, a normal Android phone plugged in via USB does NOT let installers talk to it right away — "
            "even if Windows shows it as a media/photo drive (MTP). This tool can only control your phone once it is in "
            "one of two modes: (1) Android with 'USB debugging' turned ON (and authorized on the phone screen), OR "
            "(2) Fastboot mode (power off, then hold Power + Volume Up). "
            "Just check your PC tools first, follow 'Prepare Your Phone' below, and click 'Check Device & Tools' again."
        ),
        "s1_check_hint": (
            "Tip: You can click 'Check Device & Tools' here, in 'Prepare Your Phone' below, "
            "or 'Check Device' in the top-right bar at any time."
        ),
        "s1_tools_unknown": "Tools: not checked yet",
        "s1_phone_unknown": "Phone: not checked yet — click 'Check Device & Tools' below to check your PC tools and USB connection.",
        "s1_tools_status": "Tools: adb {adb}, fastboot {fb}",
        "s1_tools_ok": "OK",
        "s1_tools_missing": "MISSING",
        "s1_phone_none": (
            "Phone: Not in ADB or Fastboot mode yet (normal before setup!). "
            "Follow 'Prepare Your Phone' below to turn on USB debugging — or boot into Fastboot (Power + Volume Up) — "
            "then click 'Check Device & Tools'. Only check your cable, USB port, or driver if you are ALREADY in Fastboot mode."
        ),
        "s1_phone_mtp": (
            "Phone: Connected via USB as '{name}' (normal Android/MTP mode — expected!). "
            "Your cable works! Windows can see the phone, but Android blocks installer commands until you complete "
            "'Prepare Your Phone' below (turn on OEM unlocking + either USB debugging or Fastboot mode), "
            "then click 'Check Device & Tools'."
        ),
        "s1_phone_unauth": (
            "Phone: Connected via ADB ({serial}) — waiting for permission on your phone! "
            "Unlock your phone screen, tap 'Allow' on the 'Allow USB debugging?' popup, and click 'Check Device & Tools' again."
        ),
        "s1_phone_driver": (
            "Phone: Detected over USB in Fastboot/ADB mode, but Windows is missing the driver. "
            "Use 'Install Google USB Driver (Windows)' below, replug into the SAME USB port, and click 'Check Device & Tools'."
        ),
        "s1_phone_sp8": "Phone: SHIFTphone 8 detected — {summary}",
        "s1_phone_other": "Phone: OTHER DEVICE '{product}' — {summary}",
        "s1_tools_card": "Android Platform-Tools (adb & fastboot)",
        "s1_tools_desc": (
            "Click below to automatically download Google's official SDK Platform-Tools into "
            "~/.vau7os/platform-tools (no system PATH edits required), or download manually."
        ),
        "s1_btn_auto_tools": "Auto-Install Platform-Tools (1-Click)",
        "s1_btn_manual_tools": "Open Google Download Page",
        "s1_driver_title": "Windows USB Driver (Google USB Driver — no PC reboot needed):",
        "s1_driver_desc": (
            "On a clean Windows PC, installing adb/fastboot alone is NOT enough — Windows also needs the Google USB Driver.\n"
            "1. Click 'Install Google USB Driver (Windows)' below (approve the Windows UAC prompt).\n"
            "2. If Device Manager still shows a yellow '!' next to 'Android' (common for SHIFTphone 8 Fastboot, VID_18D1&PID_D00D): "
            "click 'Open Device Manager' -> right-click 'Android' -> Update driver -> Browse my computer -> "
            "Let me pick from a list -> Have Disk... -> Browse to ~/.vau7os/usb_driver/usb_driver/android_winusb.inf -> "
            "select 'Android Bootloader Interface' (alternatively install via Windows Update -> Optional updates -> Driver updates).\n"
            "3. No PC reboot or app restart is required: simply unplug/replug USB into the SAME USB port and click 'Check Device & Tools'. "
            "(Reboot Windows only if the yellow '!' still persists after replugging.)"
        ),
        "s1_btn_driver": "Install Google USB Driver (Windows)",
        "s1_btn_devmgmt": "Open Device Manager",
        "s1_driver_done": (
            "Google USB Driver registered:\n{path}\n\n"
            "No Windows reboot or app restart is required — unplug/replug your USB cable into the SAME port "
            "and click 'Check Device & Tools'.\n\n"
            "If Device Manager still shows a yellow '!' next to 'Android' (SHIFTphone 8 Fastboot VID_18D1&PID_D00D):\n"
            "Update driver -> Browse my computer -> Let me pick -> Have Disk... -> select the file above -> "
            "'Android Bootloader Interface'."
        ),
        "s1_prep_card": "Prepare Your Phone",
        "s1_tool_list_1": "Detects serial, model ('otter'), bootloader state, and active A/B slot.",
        "s1_tool_list_2": "Shows an explicit warning modal if the device is not a SHIFTphone 8.",
        "s1_btn_check": "Check Device & Tools",
        # Step 2
        "s2_title": "Step 2 of 5: Unlock Bootloader",
        "s2_intro": (
            "The bootloader normally only starts factory-signed software. To install VAU7OS, "
            "it must be unlocked first."
        ),
        "s2_risk_title": "WHY & RISKS",
        "s2_risk_desc": (
            "• Unlocking permanently erases ALL user data on the phone.\n"
            "• While unlocked, the phone shows an orange warning on boot.\n"
            "• 'OEM unlocking' must be ON in Developer Options (this tool verifies get_unlock_ability == 1)."
        ),
        "s2_chk_1": "I backed up all important data from the phone.",
        "s2_chk_2": "'OEM unlocking' is turned ON in Developer Options.",
        "s2_chk_3": "Phone is charged (>= 50%) and connected via a data USB cable.",
        "s2_chk_4": "After clicking Unlock: select 'Unlock the bootloader' on the phone (Volume + Power).",
        "s2_tool_1": "Reboots the phone into Fastboot automatically if currently in Android/Recovery.",
        "s2_tool_2": "Checks get_unlock_ability == 1 and runs 'fastboot flashing unlock'.",
        "s2_btn_unlock": "Unlock Bootloader",
        "s2_btn_recheck": "Check Unlock Status",
        "s2_warn_checks": "Please check the first three items first.",
        "s2_confirm_title": "Unlock Bootloader",
        "s2_confirm_body": "ALL data on the phone will be erased.\nUnlock the bootloader now?",
        "s2_done_title": "Confirm on Phone",
        "s2_done_body": (
            "Use Volume keys on your phone to select 'Unlock the bootloader' and press Power.\n\n"
            "If the phone boots into Android after wiping, reboot back to Bootloader (Power + Volume Up) "
            "and click 'Check Unlock Status'."
        ),
        # Step 3
        "s3_title": "Step 3 of 5: Install & Test VAU7OS",
        "s3_intro": (
            "VAU7OS is sent via ADB sideload to Recovery and written to the inactive A/B slot. "
            "While unlocked, your other slot remains available as a fallback."
        ),
        "s3_mode_card": "Installation Mode",
        "s3_mode_prod": "Production — Air-Gap, Lock-Ready (Recommended)",
        "s3_mode_debug": "Developer — USB-Debug Enabled (Unlocked Bootloader Only)",
        "s3_mode_note": (
            "Production disables USB data in the kernel (charging still works). During install, the tool "
            "temporarily flashes USB-debug boot images on the current slot so Recovery can accept ADB sideload; "
            "the OTA writes the matched air-gapped production images to the target slot."
        ),
        "s3_screen_title": "What You Will See on Your Phone Screen",
        "s3_screen_desc": (
            "• Orange boot screen while unlocked — expected.\n"
            "• Recovery warning 'This package will downgrade your system' — expected when switching from ShiftOS "
            "because build timestamps differ. Anti-rollback is checked safely; tap 'Yes / Install anyway'.\n"
            "• Sideload progress pausing near ~47% — normal while the phone verifies and writes partitions."
        ),
        "s3_a_title": "3a  Prepare Recovery (USB Sideload)",
        "s3_a_tool_1": "Confirms bootloader is unlocked and flashes USB-debug boot/vendor_boot + dtbo + AVB key to current slot.",
        "s3_a_tool_2": "Reboots the phone into Recovery.",
        "s3_a_btn": "Prepare Recovery",
        "s3_b_title": "3b  Sideload VAU7OS OTA",
        "s3_b_tool_1": "Waits for Recovery sideload mode and streams vau7os_otter-ota.zip (~5–8 min).",
        "s3_b_btn": "Start Sideload",
        "s3_c_title": "3c  First Boot & Verification Checklist",
        "s3_ram_title": "Optional: Non-Destructive RAM-Boot Test",
        "s3_ram_desc": (
            "Loads boot.img into RAM only (nothing written to flash; reboot restores previous state). "
            "Only tests the kernel, not the full Android OS."
        ),
        "s3_ram_btn": "Run RAM-Boot Test",
        "s3_d_title": "3d  Sync Both A/B Slots (Recommended Before Locking)",
        "s3_d_desc": (
            "After 3a–3c, the new VAU7OS is on one slot while the other still holds temporary USB-debug boot images. "
            "Before locking (Production mode only):\n"
            "1. Reboot to Bootloader, repeat 3a & 3b once more to install VAU7OS onto the second slot.\n"
            "2. Back in Bootloader, click 'Restore Production Boot' below so BOTH slots carry identical AVB-signed production images."
        ),
        "s3_restore_btn": "Restore Production Boot",
        "s3_debug_boot_btn": "Flash Developer USB-Debug Boot (Unlocked Only)",
        "s3_rec_msg": "Phone is rebooting into Recovery. Select 'Apply update' -> 'Apply from ADB', then click 'Start Sideload'.",
        "s3_sideload_msg": "Transfer complete. Select 'Reboot system now' (or 'Advanced' -> 'Reboot to bootloader' for 2-slot sync).",
        "s3_ram_msg": "Kernel booted from RAM. Confirm VAU7OS reaches the home screen.",
        "s3_restore_warn_title": "Slot Sync Incomplete?",
        "s3_restore_warn_body": (
            "VAU7OS was sideloaded fewer than 2 times in this session. Restoring production boot on a slot "
            "that doesn't match its vbmeta can cause dm-verity errors when locked. Continue anyway?"
        ),
        "s3_restore_done": "Production boot & vendor_boot restored on the target slot.",
        "s3_debug_done": "Developer USB-debug boot flashed (keep bootloader UNLOCKED).",
        # Step 4
        "s4_title": "Step 4 of 5: Lock Bootloader (Production Only, Optional)",
        "s4_intro": (
            "A locked bootloader only boots software signed with your VAU7OS AVB key — protecting against "
            "physical tampering. This step is optional; you may keep the bootloader unlocked."
        ),
        "s4_debug_blocked": (
            "LOCKING DISABLED: Developer (USB-Debug) mode is selected in Step 3. Locking a USB-debug kernel "
            "fails AVB verification ('Red State'). Switch to Production mode and sync both slots first."
        ),
        "s4_risk_title": "RISK & PROTECTION",
        "s4_risk_desc": (
            "Retail SHIFTphone 8 enforces Secure Boot with no public EDL Firehose loader. This tool ONLY unlocks "
            "the Lock button when ALL 7 safety gates pass (including get_unlock_ability == 1, OTA payload parity, "
            "and anti-rollback checks) and runs 'fastboot -w' first to avoid 'init_user0_failed'."
        ),
        "s4_chk_1": "VAU7OS booted cleanly while unlocked and CustomOtterControl reports 0 blockers.",
        "s4_chk_2": "Both A/B slots are synced with identical Production v2.0 images (Step 3d).",
        "s4_chk_3": "'OEM unlocking' is still turned ON in Developer Options.",
        "s4_chk_4": "After clicking Lock: choose 'Lock the bootloader' on the phone (Volume + Power).",
        "s4_btn_audit": "Run 7-Point Safety Audit",
        "s4_btn_lock": "Lock Bootloader Now",
        "s4_col_check": "Check",
        "s4_col_result": "Result",
        "s4_col_detail": "Details",
        "s4_after_title": "After Locking (Read Carefully)",
        "s4_after_desc": (
            "• A YELLOW warning screen showing the start of your key fingerprint (54085da3...) appears on every boot — "
            "this is normal and cannot be hidden on custom AVB keys.\n"
            "• If Recovery shows 'Can't load Android system ... init_user0_failed', select 'Factory data reset' and reboot.\n"
            "• Only AFTER the locked Yellow boot reaches the home screen cleanly may you optionally turn 'OEM unlocking' "
            "OFF in Developer Options (doing so disables fastboot re-unlock recovery)."
        ),
        "s4_audit_fail_title": "Do Not Lock!",
        "s4_audit_fail_body": "One or more safety gates failed. Bootloader locking stays blocked.",
        "s4_need_audit": "Run 'Run 7-Point Safety Audit' first — every gate must show OK.",
        "s4_lock_prompt_title": "Lock Bootloader",
        "s4_lock_prompt_body": "ALL data will be erased and the bootloader will be locked.\nType LOCK to confirm:",
        "s4_lock_done_title": "Confirm on Phone",
        "s4_lock_done_body": (
            "Select 'Lock the bootloader' on your phone (Volume + Power).\n\n"
            "Expected Yellow key fingerprint (SHA-256):\n{fp}\n\n"
            "If Recovery displays 'init_user0_failed', select 'Factory data reset' and reboot."
        ),
        # Step 5
        "s5_title": "Congratulations — VAU7OS Is Ready!",
        "s5_intro": "Once your SHIFTphone 8 reaches the home screen cleanly, installation is complete.",
        "s5_apps_title": "Pre-Installed Apps",
        "s5_next_title": "Recommended Next Steps",
        "s5_open_wiki": "Open Wiki & Glossary",
        "s5_open_sd": "Prepare SD Card",
        # Uninstall VAU7OS (Optional) 4-step wizard
        "un_1": "1  Choose ROM",
        "un_2": "2  Unlock & Key",
        "un_3": "3  Flash ROM",
        "un_4": "4  Reset & Lock",
        "un_next_2": "Next: Step 2",
        "un_next_3": "Next: Step 3",
        "un_next_4": "Next: Step 4",
        "un_color_legend": (
            "Button colors:  Teal = main action   •   Slate = utility / next   •   "
            "Amber = caution (erase AVB key)   •   Red = destructive (wipe / lock)"
        ),
        "sh_title": "Uninstall VAU7OS (Optional)",
        "sh_intro": (
            "Replace VAU7OS with official ShiftOS-L (easiest & recommended) or any other compatible "
            "SHIFTphone 8 ('otter') ROM ZIP. Always erase VAU7OS's custom AVB key before booting or re-locking Stock ShiftOS."
        ),
        "un_s1_title": "Step 1 of 4: Choose Target ROM",
        "un_s1_intro": (
            "Choose the official ShiftOS-L / ShiftOS-G build from downloads.shiftphones.com/otter (recommended), "
            "or select any compatible SHIFTphone 8 ROM ZIP file already on your computer."
        ),
        "un_src_shiftos": "Option A: Official ShiftOS-L / ShiftOS-G (downloads.shiftphones.com — Recommended)",
        "un_src_custom": "Option B: Local ROM ZIP file from my computer (any compatible SHIFTphone 8 ROM)",
        "un_s1_tool_1": "Fetches the official ShiftOS build list (full OTAs listed first; avoid '_FROM_' incremental ZIPs).",
        "un_s1_tool_2": "Downloads the selected ZIP to ~/.vau7os/downloads/shiftos and logs its SHA-256 checksum.",
        "un_s1_custom_lbl": "Local ROM ZIP:",
        "un_s1_custom_hint": (
            "Only flash ROM ZIPs explicitly built for SHIFTphone 8 ('otter'). "
            "Stock bootloader re-locking in Step 4 is only safe with official factory-signed ShiftOS ZIPs."
        ),
        "un_s1_no_rom": "No ROM selected yet. Load & download a ShiftOS build or pick a local ROM ZIP.",
        "un_s1_selected_shiftos": "Selected ROM: {label} — {status}",
        "un_s1_selected_custom": "Selected ROM: Local ZIP — {path}",
        "un_s1_dl_ok": "downloaded and ready",
        "un_s1_dl_no": "not downloaded yet",
        "un_s1_pick_title": "Select ROM ZIP for SHIFTphone 8 (otter)",
        "un_s2_title": "Step 2 of 4: Unlock Bootloader & Erase VAU7OS AVB Key",
        "un_s2_intro": (
            "To replace VAU7OS, the bootloader must be unlocked and the enrolled VAU7OS AVB key must be erased "
            "so the new OS (or Stock ShiftOS) can boot and optionally re-lock cleanly."
        ),
        "un_s2_chk_1": "If bootloader is locked: 'OEM unlocking' is turned ON in Android Developer Options.",
        "un_s2_chk_2": "I backed up all important data from the phone.",
        "un_s2_chk_3": "Phone is connected via a USB data cable in Fastboot mode (Power + Volume Up).",
        "un_s2_tool_1": "2a checks model ('otter') and current bootloader lock state.",
        "un_s2_tool_2": "2b triggers 'fastboot flashing unlock' if locked (confirm on phone with Volume + Power).",
        "un_s2_tool_3": "2c erases VAU7OS's enrolled avb_custom_key partition slot (safe while unlocked).",
        "un_s2_btn_check": "2a  Check Device State",
        "un_s2_btn_unlock": "2b  Unlock Bootloader",
        "un_s2_btn_erase_key": "2c  Erase VAU7OS AVB Key",
        "un_s2_already_unlocked": "Bootloader is already unlocked. Continue with '2c  Erase VAU7OS AVB Key'.",
        "un_s2_check_result": "Device: {summary}",
        "un_s3_title": "Step 3 of 4: Flash Selected ROM via Recovery",
        "un_s3_intro": (
            "Prepares Recovery with temporary USB-debug boot images (from your VAU7OS download folder) so your PC "
            "can send the selected ROM ZIP over ADB sideload."
        ),
        "un_s3_custom_warn": (
            "NOTE: A local ROM ZIP is selected. Double-check that it is specifically built for SHIFTphone 8 ('otter') "
            "and comes from a source you trust."
        ),
        "un_s3_a_title": "3a  Prepare Recovery (USB Sideload)",
        "un_s3_a_tool": "Flashes temporary USB-debug boot/vendor_boot + dtbo to the current slot and reboots into Recovery.",
        "un_s3_a_btn": "3a  Prep Recovery",
        "un_s3_b_title": "3b  Sideload Selected ROM",
        "un_s3_b_btn": "3b  Sideload ROM",
        "un_s3_b_tool": "Streams the selected ROM ZIP into Recovery via ADB sideload (~5–8 min).",
        "un_s3_b_chk_1": "In Recovery, tap 'Apply update' -> 'Apply from ADB'.",
        "un_s3_b_chk_2": "If Recovery shows 'Signature verification failed', tap 'Yes / Install anyway' (expected when leaving VAU7OS).",
        "un_s3_b_chk_3": "After transfer completes, tap 'Factory reset' -> 'Format data / factory reset'.",
        "un_s3_b_chk_4": "Tap 'Reboot system now' and confirm the new OS reaches the home screen cleanly.",
        "un_s3_rec_msg": "Phone is rebooting into Recovery. Select 'Apply update' -> 'Apply from ADB', then click '3b  Sideload ROM'.",
        "un_s3_sideload_done": "Transfer finished! In Recovery run 'Factory reset' -> 'Format data / factory reset', then 'Reboot system now'.",
        "un_s4_title": "Step 4 of 4: Factory Reset & Optional Stock Re-Lock",
        "un_s4_intro": (
            "Once the new OS boots cleanly, you are done — or you can run a fastboot wipe or re-lock the bootloader "
            "back to Stock ShiftOS (Green Verified Boot)."
        ),
        "un_s4_wipe_title": "4a  Optional: Factory Reset Only (Bootloader Unlocked)",
        "un_s4_wipe_desc": "Runs 'fastboot -w' to erase userdata and metadata while leaving the bootloader unlocked.",
        "un_s4_lock_title": "4b  Optional: Re-Lock Stock Bootloader (Official ShiftOS Only)",
        "un_s4_lock_desc": (
            "Verifies get_unlock_ability == 1 and anti-rollback parity against the selected ShiftOS ZIP, erases "
            "avb_custom_key, runs 'fastboot -w', and triggers 'fastboot flashing lock' (Green Verified Boot)."
        ),
        "un_s4_custom_lock_warn": (
            "CAUTION: A local ROM ZIP is selected. Only re-lock if this ZIP is an official factory-signed ShiftOS build. "
            "Locking a third-party custom ROM without its enrolled AVB key causes a Red Verified Boot error!"
        ),
        "un_s4_chk_1": "The new ShiftOS booted cleanly at least once and reaches the home screen.",
        "un_s4_chk_2": "'OEM unlocking' is turned ON in Android Developer Options.",
        "un_s4_chk_3": "I understand all user data will be erased again when locking.",
        "un_s4_need_checks": "Please check all three confirmation boxes before re-locking.",
        "sh_screen_title": "Expected Recovery Warning When Leaving VAU7OS",
        "sh_screen_desc": (
            "When sideloading ShiftOS-L or another ROM inside VAU7OS/Lineage Recovery, you will likely see "
            "'Signature verification failed'. This is expected because Recovery checks for the VAU7OS OTA key — "
            "tap 'Yes / Install anyway' (only for trusted SHIFTphone 8 ROMs such as downloads.shiftphones.com)."
        ),
        "sh_btn_fetch": "1a  Load ShiftOS Builds",
        "sh_btn_dl": "1b  Download Selected",
        "sh_btn_wipe": "4a  Factory Reset (fastboot -w)",
        "sh_btn_erase_key": "2c  Erase VAU7OS AVB Key",
        "sh_btn_prep": "3a  Prep Recovery",
        "sh_btn_sideload": "3b  Sideload ROM",
        "sh_btn_relock": "4b  Re-Lock Stock Bootloader",
        "sh_erase_confirm": "Erase the enrolled VAU7OS avb_custom_key (required before re-locking on Stock ShiftOS)?",
        "sh_erase_done": "VAU7OS avb_custom_key erased. You can now proceed to Step 3 (Flash ROM).",
        "sh_wipe_confirm": "ALL user data on the phone will be erased. Continue?",
        "sh_wipe_done": "User data and metadata erased.",
        "sh_relock_confirm": (
            "This checks anti-rollback parity against the selected ROM ZIP, erases avb_custom_key, "
            "wipes userdata/metadata (fastboot -w), and runs 'fastboot flashing lock'.\nType LOCK to confirm:"
        ),
        "sh_relock_done": (
            "Confirm 'Lock the bootloader' on your phone (Volume + Power). Keep 'OEM unlocking' ON "
            "until Stock ShiftOS reaches the home screen cleanly!"
        ),
        # SD Card section
        "sd_title": "Prepare SD Card for CustomOtterControl",
        "sd_intro": (
            "Creates 'vau7os_bundle.zip' (manifest.json v2 + SHA-256 digests) plus README instructions so "
            "CustomOtterControl can import apps, mandatory updates, and offline files without internet access."
        ),
        "sd_target": "Target (SD card / folder):",
        "sd_scan": "Scan Drives",
        "sd_bundle_name": "Bundle name:",
        "sd_copy_key": "Also copy avb_custom_key.bin and SHA256SUMS",
        "sd_apps_card": "Apps (APK)",
        "sd_add_apk": "Add APK...",
        "sd_remove": "Remove",
        "sd_files_card": "Files (Device Target Path)",
        "sd_add_file": "Add File...",
        "sd_add_dir": "Add Folder...",
        "sd_build": "Build Bundle",
        "sd_done": "Bundle created:\n{path}\n\nSafely eject the SD card and import it inside CustomOtterControl.",
        "sd_pkg_prompt": "Android package ID (e.g. de.hartz.software.customottercontrol):",
        "sd_mandatory_prompt": "Mark this APK as a mandatory update?",
        "sd_target_prompt": "Absolute path on phone (e.g. /storage/emulated/0/Documents/VAU7OS/file.pdf):",
        "sd_invalid_target": "Target path must start with '/'.",
        "sd_missing_target": "Please select an SD card or output folder.",
        "sd_empty": "Please add at least one APK or file.",
        "sd_packs_card": "Recommended Official App Packs (Direct Upstream Download)",
        "sd_packs_desc": (
            "Apps with trademark or model-redistribution terms are NOT bundled inside the ROM image. "
            "Click below to download the unmodified official APK straight from upstream and add it to this SD bundle."
        ),
        "sd_btn_collabora": "Download & Add Collabora Office (Official F-Droid Repo)",
        "sd_btn_rtranslator": "Download & Add RTranslator (GitHub)",
        "sd_btn_offline_translator": "Download & Add offline-translator (GitHub)",
        "sd_pack_added": (
            "{name} downloaded and added to your bundle list:\n{path}\n\n"
            "Click 'Build Bundle' to write vau7os_bundle.zip to your SD card."
        ),
        "sd_packs_model_note": "Note: Translation models (Meta NLLB-200 CC-BY-NC-4.0 / PaddleOCR / LLM weights) are downloaded separately by the user.",
        "sd_collabora_done": (
            "Collabora Office downloaded, SHA-256 verified, and added to your bundle list:\n{path}\n\n"
            "Click 'Build Bundle' to write vau7os_bundle.zip to your SD card."
        ),
        # Wiki
        "wiki_tab_overview": "Overview",
        "wiki_tab_glossary": "Glossary",
        "wiki_tab_post": "After Install",
        "wiki_what_title": "What is VAU7OS?",
        "wiki_what_desc": (
            "VAU7OS is a privacy-first, hardware-air-gapped Android OS for the SHIFTphone 8 (LineageOS base). "
            "USB data, Wi-Fi, and cellular modem are disabled at the kernel DTB level, root is managed by "
            "KernelSU-Next, and AVB 2.0 verifies the OS using your custom key. Bluetooth and NFC remain active."
        ),
        "wiki_steps_title": "The 5 Main Steps",
        "wiki_steps_list": (
            "1. Setup & Drivers: install/check adb & fastboot, USB driver, and phone settings.\n"
            "2. Unlock Bootloader: opens bootloader for installation (erases all data).\n"
            "3. Install & Test: sideload VAU7OS into Recovery, verify boot, sync both A/B slots.\n"
            "4. Lock Bootloader (optional): verify 7 safety gates, wipe /metadata, enable Yellow Verified Boot.\n"
            "5. Done: set up apps, KernelSU root permissions, offline backups, and SD-card updates."
        ),
        "wiki_faq_title": "Risks & FAQ",
        "wiki_search": "Search:",
        # Cleanup button & modal
        "btn_cleanup": "Clean Up Files",
        "cleanup_title": "Clean Up Local Installer Files",
        "cleanup_empty": "No downloaded ROMs, tools, or cached driver files were found on this PC (0 B).",
        "cleanup_warn": (
            "WARNING: This permanently deletes the local PC files listed below.\n"
            "Your phone and SD card are NOT touched.\n\n"
            "Total space to free: {total} ({files} files)\n\n"
            "Do you want to delete all listed items now?"
        ),
        "cleanup_done": "Deleted {files} file(s) and freed {total}.",
        "cleanup_lbl_vau7os_downloads": "VAU7OS ROM & image downloads",
        "cleanup_lbl_shiftos_downloads": "ShiftOS ROM downloads",
        "cleanup_lbl_sd_packs": "SD card app pack downloads",
        "cleanup_lbl_platform_tools": "Android Platform-Tools (adb/fastboot)",
        "cleanup_lbl_usb_driver": "Google USB Driver cache",
        "cleanup_lbl_gui_settings": "GUI language preference",
        "cleanup_lbl_legacy_vaultos": "Legacy ~/.vaultos cache",
        "cleanup_lbl_custom_work_dir": "VAU7OS artifacts in selected folder",
        # Sideload & Uninstall prerequisites
        "s3_sideload_count": "Sideloads completed this session: {count} / 2  (note: 'Fetching super ... FAILED' from fastboot v37 is harmless if 'OKAY' follows)",
        "sideload_verify_title": "Verify SHIFTphone 8 in Sideload Mode",
        "sideload_verify_body": (
            "Device {serial} is in ADB Sideload mode.\n\n"
            "In sideload mode Android disables 'adb shell', so the PC cannot read the model name directly.\n"
            "Is this device a SHIFTphone 8 ('otter')?"
        ),
        "un_prereq_title": "Prerequisites (Check Before Starting)",
        "un_prereq_intro": (
            "Uninstalling requires the same PC tools and USB drivers as installing. "
            "No PC reboot or app restart is needed after installing them — just replug USB into the same port and click 'Check Device'."
        ),
        "un_prereq_chk_1": "Phone battery is >= 50% and connected via a real USB-C data cable.",
        "un_prereq_chk_2": "If bootloader is locked: 'OEM unlocking' is ON in Android Developer Options.",
        "un_prereq_chk_3": "All important personal data on the phone is backed up.",
        "un_s3_a_tool_new": "Extracts boot, vendor_boot & dtbo directly from your selected ROM ZIP (no VAU7OS download needed; does NOT enroll VAU7OS AVB key) and reboots to Recovery.",
    },
    "de": {
        "app_title": "VAU7OS Installer — SHIFTphone 8",
        "all_logs": "Alle Logs",
        "check_device": "Gerät prüfen",
        "ready": "Bereit",
        "no_device_checked": "Kein Gerät geprüft",
        "no_device_found": "Kein Gerät erkannt",
        "dev_bar_waiting": "Wartet auf ADB / Fastboot",
        "dev_bar_mtp": "USB erkannt (MTP / normales Android — Schritt 1 folgen)",
        "dev_bar_unauth": "ADB verbunden — am Handy 'Zulassen' tippen",
        "dev_bar_driver": "USB verbunden — Treiber fehlt",
        "unlocked_word": "entsperrt",
        "locked_word": "gesperrt",
        "lang_label": "Sprache:",
        "sec_download": "1  VAU7OS herunterladen",
        "sec_install": "2  VAU7OS installieren",
        "sec_sd": "3  SD-Karte vorbereiten",
        "sec_shiftos": "VAU7OS deinstallieren (Optional)",
        "sec_wiki": "Wiki & Glossar",
        "wiz_1": "1  Vorbereitung",
        "wiz_2": "2  Entsperren",
        "wiz_3": "3  Installieren",
        "wiz_4": "4  Sperren",
        "wiz_5": "5  Fertig",
        "btn_logs_step": "Logs für diesen Schritt",
        "btn_cancel": "Abbrechen",
        "btn_refresh": "Aktualisieren",
        "btn_copy": "In Zwischenablage kopieren",
        "btn_export": "Als .txt speichern (Fehlerbericht)",
        "btn_browse": "Wählen...",
        "btn_next_2": "Weiter zu Schritt 2",
        "btn_next_3": "Weiter zu Schritt 3",
        "btn_next_4": "Weiter zu Schritt 4",
        "btn_next_5": "Weiter zu Schritt 5",
        "no_logs_yet": "(Für diesen Schritt gibt es noch keine Einträge.)",
        "logs_title": "Logs — {title}",
        "all_steps": "Alle Schritte",
        "you_do": "DU MACHST (bitte abhaken):",
        "tool_does": "DAS TOOL MACHT:",
        "please_wait_title": "Bitte warten",
        "please_wait_msg": "Es läuft bereits eine Aufgabe.",
        "task_done": "{title}: fertig",
        "task_failed": "{title}: FEHLER",
        "err_title": "Fehler",
        "err_show_logs": "{err}\n\nLogs für diesen Schritt jetzt anzeigen?",
        "not_sp8_title": "ACHTUNG: Kein SHIFTphone 8!",
        "not_sp8_body": (
            "Das angeschlossene Gerät meldet '{product}', erwartet wird 'otter' (SHIFTphone 8).\n\n"
            "VAU7OS-Images sind NUR für das SHIFTphone 8 gebaut. Auf anderen Geräten droht ein Hard-Brick.\n\n"
            "Trotzdem auf eigene Gefahr fortfahren?"
        ),
        "dl_title": "VAU7OS-Release herunterladen",
        "dl_intro": (
            "Lädt die neueste VAU7OS-Version von GitHub (Hatzen/VAU7OS) inklusive aller Images, "
            "eigenem AVB-Schlüssel, Release-Flags und SHA-256-Prüfsummen."
        ),
        "dl_dest": "Zielordner:",
        "dl_tag": "Release-Tag (leer = neueste):",
        "dl_btn": "Herunterladen & prüfen",
        "dl_done_title": "Download fertig",
        "dl_done_locked_ok": "Release {tag} heruntergeladen und geprüft.\nDieses Release unterstützt einen GESCHLOSSENEN Bootloader.",
        "dl_done_locked_no": "Release {tag} heruntergeladen und geprüft.\nNUR FÜR ENTSPERRTEN BOOTLOADER: {reason}",
        "s1_title": "Schritt 1 von 5: Vorbereitung & Treiber",
        "s1_intro": (
            "In diesem Schritt stellen wir sicher, dass dein PC die Android-Hilfswerkzeuge (adb & fastboot) und den USB-Treiber hat, "
            "und prüfen, ob dein Handy für den Installer erreichbar ist. "
            "In Schritt 1 wird nichts am Handy verändert oder gelöscht."
        ),
        "s1_how_title": "So funktioniert die Handy-Erkennung (keine Sorge, falls es noch nicht erscheint!):",
        "s1_how_desc": (
            "Aus Sicherheitsgründen erlaubt ein normales Android-Handy per USB noch keinen Zugriff für Installer — "
            "selbst wenn Windows es als Medien-/Fotogerät (MTP) anzeigt. Dieses Tool erkennt dein Handy erst in einem von zwei Modi: "
            "(1) Android mit eingeschaltetem 'USB-Debugging' (und auf dem Handy bestätigt), ODER "
            "(2) Fastboot-Modus (ausschalten, dann Power + Lauter gedrückt halten). "
            "Prüfe einfach zuerst die PC-Werkzeuge, folge dann 'Handy vorbereiten' unten und klicke erneut auf 'Gerät & Werkzeuge prüfen'."
        ),
        "s1_check_hint": (
            "Tipp: Du kannst 'Gerät & Werkzeuge prüfen' hier, unten bei 'Handy vorbereiten' "
            "oder jederzeit oben rechts über 'Gerät prüfen' starten."
        ),
        "s1_tools_unknown": "Werkzeuge: noch nicht geprüft",
        "s1_phone_unknown": "Handy: noch nicht geprüft — klicke unten auf 'Gerät & Werkzeuge prüfen', um PC-Werkzeuge und USB zu prüfen.",
        "s1_tools_status": "Werkzeuge: adb {adb}, fastboot {fb}",
        "s1_tools_ok": "OK",
        "s1_tools_missing": "FEHLT",
        "s1_phone_none": (
            "Handy: Noch nicht im ADB- oder Fastboot-Modus (vor der Vorbereitung völlig normal!). "
            "Folge 'Handy vorbereiten' unten und aktiviere USB-Debugging — oder starte Fastboot (Power + Lauter) — "
            "und klicke dann erneut auf 'Gerät & Werkzeuge prüfen'. Prüfe Kabel, Port oder Treiber erst, wenn du BEREITS im Fastboot-Modus bist."
        ),
        "s1_phone_mtp": (
            "Handy: Per USB als '{name}' verbunden (normales Android / MTP — erwartet!). "
            "Dein Kabel funktioniert! Windows sieht das Handy, aber Android blockiert Installer-Befehle, bis du "
            "'Handy vorbereiten' unten erledigt hast (OEM-Entsperrung + USB-Debugging ODER Fastboot-Modus), "
            "und dann auf 'Gerät & Werkzeuge prüfen' klickst."
        ),
        "s1_phone_unauth": (
            "Handy: Per ADB verbunden ({serial}) — wartet auf Bestätigung am Handy! "
            "Entsperre den Bildschirm, tippe beim Fenster 'USB-Debugging zulassen?' auf 'Zulassen' und klicke erneut auf 'Gerät & Werkzeuge prüfen'."
        ),
        "s1_phone_driver": (
            "Handy: Per USB im Fastboot-/ADB-Modus erkannt, aber Windows fehlt der Treiber. "
            "Klicke unten auf 'Google USB Driver installieren (Windows)', stecke das Kabel am SELBEN Port ab/an und prüfe erneut."
        ),
        "s1_phone_sp8": "Handy: SHIFTphone 8 erkannt — {summary}",
        "s1_phone_other": "Handy: ANDERES GERÄT '{product}' — {summary}",
        "s1_tools_card": "Android Platform-Tools (adb & fastboot)",
        "s1_tools_desc": (
            "Lädt per 1-Klick Googles offizielle SDK Platform-Tools nach ~/.vau7os/platform-tools "
            "(ohne PATH-Änderung), oder öffnet die Download-Seite für manuellen Download."
        ),
        "s1_btn_auto_tools": "Platform-Tools automatisch installieren (1-Klick)",
        "s1_btn_manual_tools": "Google Download-Seite öffnen",
        "s1_driver_title": "Windows-USB-Treiber (Google USB Driver — kein PC-Neustart nötig):",
        "s1_driver_desc": (
            "Auf einem frischen Windows-PC reichen adb/fastboot allein NICHT — Windows braucht zusätzlich den Google USB Driver.\n"
            "1. Unten 'Google USB Driver installieren (Windows)' klicken (Windows-UAC-Abfrage bestätigen).\n"
            "2. Falls im Geräte-Manager noch ein gelbes '!' bei 'Android' steht (häufig bei SHIFTphone 8 Fastboot, VID_18D1&PID_D00D): "
            "'Geräte-Manager öffnen' -> Rechtsklick auf 'Android' -> Treiber aktualisieren -> Auf dem Computer suchen -> "
            "Aus Liste wählen -> Datenträger... -> ~/.vau7os/usb_driver/usb_driver/android_winusb.inf auswählen -> "
            "'Android Bootloader Interface' (alternativ: Windows Update -> Optionale Updates -> Treiberupdates).\n"
            "3. Kein PC-Neustart und kein App-Neustart nötig: USB-Kabel einfach am SELBEN Port ab- und wieder anstecken und "
            "'Gerät & Werkzeuge prüfen' klicken. (PC nur neu starten, falls das gelbe '!' danach noch bleibt.)"
        ),
        "s1_btn_driver": "Google USB Driver installieren (Windows)",
        "s1_btn_devmgmt": "Geräte-Manager öffnen",
        "s1_driver_done": (
            "Google USB Driver registriert:\n{path}\n\n"
            "Kein Windows-Neustart und kein App-Neustart nötig — USB-Kabel am SELBEN Port ab- und wieder anstecken "
            "und 'Gerät & Werkzeuge prüfen' klicken.\n\n"
            "Falls im Geräte-Manager noch ein gelbes '!' bei 'Android' steht (SHIFTphone 8 Fastboot VID_18D1&PID_D00D):\n"
            "Treiber aktualisieren -> Auf dem Computer suchen -> Aus Liste wählen -> Datenträger... -> Datei oben wählen -> "
            "'Android Bootloader Interface'."
        ),
        "s1_prep_card": "Handy vorbereiten",
        "s1_tool_list_1": "Erkennt Seriennummer, Modell ('otter'), Bootloader-Status und aktiven A/B-Slot.",
        "s1_tool_list_2": "Warnt ausdrücklich, falls kein SHIFTphone 8 angeschlossen ist.",
        "s1_btn_check": "Gerät & Werkzeuge prüfen",
        "s2_title": "Schritt 2 von 5: Bootloader entsperren",
        "s2_intro": (
            "Der Bootloader startet normalerweise nur Hersteller-Software. Zum Installieren von VAU7OS "
            "muss er einmal entsperrt werden."
        ),
        "s2_risk_title": "WARUM & RISIKEN",
        "s2_risk_desc": (
            "• Alle Nutzerdaten auf dem Handy werden unwiderruflich gelöscht.\n"
            "• Solange der Bootloader offen ist, erscheint beim Start eine orange Warnung.\n"
            "• 'OEM-Entsperrung' muss in den Entwickleroptionen AN sein (das Tool prüft get_unlock_ability == 1)."
        ),
        "s2_chk_1": "Ich habe alle wichtigen Daten gesichert.",
        "s2_chk_2": "'OEM-Entsperrung' ist in den Entwickleroptionen AN.",
        "s2_chk_3": "Handy hat mindestens 50 % Akku und ist per Datenkabel verbunden.",
        "s2_chk_4": "Nach dem Klick: Am Handy 'Unlock the bootloader' mit Lautstärke + Power bestätigen.",
        "s2_tool_1": "Startet das Handy bei Bedarf automatisch per ADB in den Bootloader.",
        "s2_tool_2": "Prüft get_unlock_ability == 1 und führt 'fastboot flashing unlock' aus.",
        "s2_btn_unlock": "Entsperren starten",
        "s2_btn_recheck": "Status prüfen",
        "s2_warn_checks": "Bitte hake zuerst die ersten drei Punkte ab.",
        "s2_confirm_title": "Bootloader entsperren",
        "s2_confirm_body": "ALLE Daten auf dem Handy werden gelöscht.\nBootloader jetzt entsperren?",
        "s2_done_title": "Jetzt am Handy bestätigen",
        "s2_done_body": (
            "Wähle am Handy mit den Lautstärketasten 'Unlock the bootloader' und drücke Power.\n\n"
            "Falls das Handy danach Android startet, boote erneut in den Bootloader (Power + Lauter) "
            "und klicke 'Status prüfen'."
        ),
        "s3_title": "Schritt 3 von 5: VAU7OS installieren & testen",
        "s3_intro": (
            "VAU7OS wird per ADB-Sideload in die Recovery übertragen und im inaktiven A/B-Slot installiert. "
            "Dein bisheriges System bleibt im anderen Slot als Rückfall erhalten, solange der Bootloader offen ist."
        ),
        "s3_mode_card": "Installationsmodus",
        "s3_mode_prod": "Produktion — Air-Gap, Lock-Ready (Empfohlen)",
        "s3_mode_debug": "Entwickler — USB-Debug aktiv (nur mit offenem Bootloader)",
        "s3_mode_note": (
            "Produktion deaktiviert USB-Daten im Kernel (Laden funktioniert weiter). Während der Installation "
            "flasht das Tool kurz USB-Debug-Boot-Images auf den aktuellen Slot für ADB-Sideload; das OTA "
            "schreibt die abgestimmten Produktions-Images in den Zielslot."
        ),
        "s3_screen_title": "Was du auf dem Handy-Display siehst",
        "s3_screen_desc": (
            "• Oranger Startbildschirm bei offenem Bootloader — normal.\n"
            "• Recovery-Warnung 'This package will downgrade your system' — normal beim Wechsel von ShiftOS "
            "(Build-Zeitstempel). Anti-Rollback wird geprüft; 'Yes / Install anyway' tippen.\n"
            "• Sideload-Balken pausiert bei ~47 % — normal während die Partitionen geschrieben werden."
        ),
        "s3_a_title": "3a  Recovery vorbereiten (USB-Sideload)",
        "s3_a_tool_1": "Prüft entsperrten Bootloader und flasht USB-Debug boot/vendor_boot + dtbo + AVB-Key in den aktuellen Slot.",
        "s3_a_tool_2": "Startet das Handy in die Recovery neu.",
        "s3_a_btn": "Recovery vorbereiten",
        "s3_b_title": "3b  VAU7OS OTA per Sideload übertragen",
        "s3_b_tool_1": "Wartet auf den Sideload-Modus und überträgt vau7os_otter-ota.zip (~5–8 Min.).",
        "s3_b_btn": "Sideload starten",
        "s3_c_title": "3c  Erster Start & Checkliste",
        "s3_ram_title": "Optional: Nicht-destruktiver RAM-Boot-Test",
        "s3_ram_desc": (
            "Lädt boot.img nur in den RAM (nichts wird dauerhaft geschrieben; Neustart stellt den alten Stand her). "
            "Testet nur den Kernel, nicht das komplette Android-System."
        ),
        "s3_ram_btn": "RAM-Boot-Test starten",
        "s3_d_title": "3d  Beide A/B-Slots angleichen (empfohlen vor dem Sperren)",
        "s3_d_desc": (
            "Nach 3a–3c liegt VAU7OS nur in einem Slot, der andere trägt noch die temporären USB-Debug-Images. "
            "Vor dem Sperren (nur Produktionsmodus):\n"
            "1. In den Bootloader starten, 3a & 3b noch einmal für den zweiten Slot ausführen.\n"
            "2. Im Bootloader 'Produktions-Boot wiederherstellen' klicken, damit BEIDE Slots identisches Produktion-VAU7OS tragen."
        ),
        "s3_restore_btn": "Produktions-Boot wiederherstellen",
        "s3_debug_boot_btn": "Entwickler USB-Debug-Boot flashen (nur offen)",
        "s3_rec_msg": "Das Handy startet in die Recovery. Wähle 'Apply update' -> 'Apply from ADB' und klicke dann 'Sideload starten'.",
        "s3_sideload_msg": "Übertragung fertig. Wähle 'Reboot system now' (oder 'Advanced' -> 'Reboot to bootloader' für Slot-Sync).",
        "s3_ram_msg": "Kernel wurde aus dem RAM gestartet. Prüfe am Handy, ob VAU7OS bis zum Homescreen hochfährt.",
        "s3_restore_warn_title": "Slot-Sync unvollständig?",
        "s3_restore_warn_body": (
            "VAU7OS wurde in dieser Sitzung weniger als zweimal per Sideload installiert. "
            "Stimmt ein Boot-Image nicht mit seinem vbmeta überein, droht beim Sperren ein dm-verity-Fehler. Trotzdem fortfahren?"
        ),
        "s3_restore_done": "Produktions-Boot und vendor_boot im Zielslot wiederhergestellt.",
        "s3_debug_done": "Entwickler USB-Debug-Boot geflasht (Bootloader OFFEN lassen!).",
        "s4_title": "Schritt 4 von 5: Bootloader sperren (nur Produktion, optional)",
        "s4_intro": (
            "Ein gesperrter Bootloader startet nur Software mit deinem VAU7OS-AVB-Schlüssel. "
            "Dieser Schritt ist optional — du kannst den Bootloader auch entsperrt lassen."
        ),
        "s4_debug_blocked": (
            "SPERREN DEAKTIVIERT: In Schritt 3 ist der Entwickler-Modus (USB-Debug) gewählt. "
            "Wechsle auf Produktionsmodus und gleiche beide Slots an."
        ),
        "s4_risk_title": "RISIKO & SCHUTZ",
        "s4_risk_desc": (
            "Das SHIFTphone 8 nutzt Secure Boot ohne öffentlichen EDL-Loader. Das Tool sperrt NUR, wenn "
            "ALLE 7 Sicherheitsprüfungen bestehen (u.a. get_unlock_ability == 1, OTA-Parität, Anti-Rollback) "
            "und führt vorher 'fastboot -w' gegen 'init_user0_failed' aus."
        ),
        "s4_chk_1": "VAU7OS lief entsperrt sauber hoch und CustomOtterControl zeigt 0 Blocker.",
        "s4_chk_2": "Beide A/B-Slots sind auf Produktion v2.0 angeglichen (Schritt 3d).",
        "s4_chk_3": "'OEM-Entsperrung' ist in Android weiterhin AN.",
        "s4_chk_4": "Nach dem Klick: Am Handy 'Lock the bootloader' mit Lautstärke + Power bestätigen.",
        "s4_btn_audit": "7-Punkte-Sicherheitsprüfung",
        "s4_btn_lock": "Bootloader jetzt sperren",
        "s4_col_check": "Prüfung",
        "s4_col_result": "Ergebnis",
        "s4_col_detail": "Details",
        "s4_after_title": "Nach dem Sperren (bitte genau lesen)",
        "s4_after_desc": (
            "• Ein GELBER Bildschirm mit deinem Schlüssel-Fingerabdruck (54085da3...) erscheint bei jedem Start — "
            "normal und nicht abschaltbar.\n"
            "• Zeigt die Recovery 'init_user0_failed': 'Factory data reset' wählen und neu starten.\n"
            "• Erst NACHDEM der gelbe Start bis zum Homescreen lief, darfst du optional 'OEM-Entsperrung' "
            "ausschalten (danach gibt es keinen Fastboot-Notausgang mehr)."
        ),
        "s4_audit_fail_title": "Nicht sperren!",
        "s4_audit_fail_body": "Mindestens eine Sicherheitsprüfung ist fehlgeschlagen. Sperren bleibt blockiert.",
        "s4_need_audit": "Bitte zuerst '7-Punkte-Sicherheitsprüfung' ausführen — alle Punkte müssen OK sein.",
        "s4_lock_prompt_title": "Bootloader sperren",
        "s4_lock_prompt_body": "ALLE Daten werden gelöscht und der Bootloader wird gesperrt.\nTippe LOCK zur Bestätigung:",
        "s4_lock_done_title": "Am Handy bestätigen",
        "s4_lock_done_body": (
            "Bestätige am Handy 'Lock the bootloader' (Lautstärke + Power).\n\n"
            "Erwarteter gelber Fingerabdruck (SHA-256):\n{fp}\n\n"
            "Falls die Recovery 'init_user0_failed' meldet: 'Factory data reset' wählen."
        ),
        "s5_title": "Glückwunsch — VAU7OS ist bereit!",
        "s5_intro": "Sobald dein SHIFTphone 8 sauber im Homescreen startet, ist die Installation fertig.",
        "s5_apps_title": "Vorinstallierte Apps",
        "s5_next_title": "Empfohlene nächste Schritte",
        "s5_open_wiki": "Wiki & Glossar öffnen",
        "s5_open_sd": "SD-Karte vorbereiten",
        "un_1": "1  ROM wählen",
        "un_2": "2  Entsperren & Key",
        "un_3": "3  ROM flashen",
        "un_4": "4  Reset & Sperren",
        "un_next_2": "Weiter zu Schritt 2",
        "un_next_3": "Weiter zu Schritt 3",
        "un_next_4": "Weiter zu Schritt 4",
        "un_color_legend": (
            "Tastenfarben:  Türkis = Hauptschritt   •   Grau = Hilfsaktion / Weiter   •   "
            "Gelb = Vorsicht (AVB-Key löschen)   •   Rot = Löschend (Wipe / Sperren)"
        ),
        "sh_title": "VAU7OS deinstallieren (Optional)",
        "sh_intro": (
            "Ersetzt VAU7OS durch das offizielle ShiftOS-L (am einfachsten & empfohlen) oder eine beliebige andere "
            "kompatible SHIFTphone-8-ROM-ZIP ('otter'). Lösche vor dem Starten oder Re-Lock von Stock ShiftOS immer den VAU7OS-AVB-Key."
        ),
        "un_s1_title": "Schritt 1 von 4: Ziel-ROM wählen",
        "un_s1_intro": (
            "Wähle das offizielle ShiftOS-L / ShiftOS-G von downloads.shiftphones.com/otter (empfohlen) "
            "oder eine beliebige kompatible SHIFTphone-8-ROM-ZIP von deinem Computer."
        ),
        "un_src_shiftos": "Option A: Offizielles ShiftOS-L / ShiftOS-G (downloads.shiftphones.com — Empfohlen)",
        "un_src_custom": "Option B: Lokale ROM-ZIP von meinem Computer (beliebiges kompatibles SHIFTphone-8-ROM)",
        "un_s1_tool_1": "Lädt die offizielle ShiftOS-Build-Liste (vollständige OTAs zuerst; inkrementelle '_FROM_'-ZIPs meiden).",
        "un_s1_tool_2": "Lädt die gewählte ZIP nach ~/.vau7os/downloads/shiftos und protokolliert die SHA-256-Prüfsumme.",
        "un_s1_custom_lbl": "Lokale ROM-ZIP:",
        "un_s1_custom_hint": (
            "Nur ROM-ZIPs speziell für das SHIFTphone 8 ('otter') flashen. "
            "Das Stock-Bootloader-Sperren in Schritt 4 ist nur für offiziell signierte ShiftOS-ZIPs sicher."
        ),
        "un_s1_no_rom": "Noch kein ROM gewählt. ShiftOS laden & herunterladen oder lokale ROM-ZIP wählen.",
        "un_s1_selected_shiftos": "Gewähltes ROM: {label} — {status}",
        "un_s1_selected_custom": "Gewähltes ROM: Lokale ZIP — {path}",
        "un_s1_dl_ok": "heruntergeladen und bereit",
        "un_s1_dl_no": "noch nicht heruntergeladen",
        "un_s1_pick_title": "ROM-ZIP für SHIFTphone 8 (otter) wählen",
        "un_s2_title": "Schritt 2 von 4: Bootloader entsperren & VAU7OS-AVB-Key löschen",
        "un_s2_intro": (
            "Zum Ersetzen von VAU7OS muss der Bootloader entsperrt und der hinterlegte VAU7OS-AVB-Key gelöscht werden, "
            "damit das neue System (oder Stock ShiftOS) sauber starten und optional wieder gesperrt werden kann."
        ),
        "un_s2_chk_1": "Falls der Bootloader gesperrt ist: 'OEM-Entsperrung' ist in den Entwickleroptionen AN.",
        "un_s2_chk_2": "Ich habe alle wichtigen Daten gesichert.",
        "un_s2_chk_3": "Handy ist per USB-Datenkabel im Fastboot-Modus verbunden (Power + Lauter).",
        "un_s2_tool_1": "2a prüft Modell ('otter') und aktuellen Bootloader-Status.",
        "un_s2_tool_2": "2b startet bei Bedarf 'fastboot flashing unlock' (am Handy mit Lautstärke + Power bestätigen).",
        "un_s2_tool_3": "2c löscht den hinterlegten VAU7OS avb_custom_key (im entsperrten Zustand sicher).",
        "un_s2_btn_check": "2a  Gerätestatus prüfen",
        "un_s2_btn_unlock": "2b  Bootloader entsperren",
        "un_s2_btn_erase_key": "2c  VAU7OS AVB-Key löschen",
        "un_s2_already_unlocked": "Bootloader ist bereits entsperrt. Weiter mit '2c  VAU7OS AVB-Key löschen'.",
        "un_s2_check_result": "Gerät: {summary}",
        "un_s3_title": "Schritt 3 von 4: Gewähltes ROM per Recovery flashen",
        "un_s3_intro": (
            "Bereitet die Recovery mit temporären USB-Debug-Boot-Images (aus dem VAU7OS-Download-Ordner) vor, "
            "damit die gewählte ROM-ZIP per ADB-Sideload übertragen werden kann."
        ),
        "un_s3_custom_warn": (
            "HINWEIS: Es ist eine lokale ROM-ZIP gewählt. Prüfe, dass sie ausdrücklich für das SHIFTphone 8 ('otter') "
            "gebaut wurde und aus einer vertrauenswürdigen Quelle stammt."
        ),
        "un_s3_a_title": "3a  Recovery vorbereiten (USB-Sideload)",
        "un_s3_a_tool": "Flasht temporäre USB-Debug boot/vendor_boot + dtbo in den aktuellen Slot und startet in die Recovery.",
        "un_s3_a_btn": "3a  Recovery vorbereiten",
        "un_s3_b_title": "3b  Gewähltes ROM per Sideload",
        "un_s3_b_btn": "3b  ROM per Sideload",
        "un_s3_b_tool": "Überträgt die gewählte ROM-ZIP per ADB-Sideload in die Recovery (~5–8 Min.).",
        "un_s3_b_chk_1": "In der Recovery 'Apply update' -> 'Apply from ADB' wählen.",
        "un_s3_b_chk_2": "Bei 'Signature verification failed': 'Yes / Install anyway' tippen (normal beim Verlassen von VAU7OS).",
        "un_s3_b_chk_3": "Nach Abschluss 'Factory reset' -> 'Format data / factory reset' ausführen.",
        "un_s3_b_chk_4": "'Reboot system now' tippen und prüfen, ob das neue System sauber bis zum Homescreen startet.",
        "un_s3_rec_msg": "Handy startet in die Recovery. Wähle 'Apply update' -> 'Apply from ADB' und klicke dann '3b  ROM per Sideload'.",
        "un_s3_sideload_done": "Übertragung fertig! In der Recovery 'Factory reset' -> 'Format data / factory reset' ausführen, dann 'Reboot system now'.",
        "un_s4_title": "Schritt 4 von 4: Werksreset & optionales Stock-Sperren",
        "un_s4_intro": (
            "Sobald das neue System sauber startet, bist du fertig — optional kannst du per Fastboot zurücksetzen "
            "oder den Bootloader wieder auf Stock ShiftOS sperren (Green Verified Boot)."
        ),
        "un_s4_wipe_title": "4a  Optional: Nur Werksreset (Bootloader entsperrt)",
        "un_s4_wipe_desc": "Führt 'fastboot -w' aus, um userdata und metadata zu löschen (Bootloader bleibt offen).",
        "un_s4_lock_title": "4b  Optional: Stock-Bootloader sperren (nur offizielles ShiftOS)",
        "un_s4_lock_desc": (
            "Prüft get_unlock_ability == 1 und Anti-Rollback gegen die gewählte ShiftOS-ZIP, löscht avb_custom_key, "
            "führt 'fastboot -w' aus und sperrt mit 'fastboot flashing lock' (Green Verified Boot)."
        ),
        "un_s4_custom_lock_warn": (
            "VORSICHT: Es ist eine lokale ROM-ZIP gewählt. Sperre nur, wenn es sich um ein offizielles, werkseitig "
            "signiertes ShiftOS-Build handelt (Drittanbieter-ROMs ohne eigenen AVB-Key führen zum Red State!)."
        ),
        "un_s4_chk_1": "Das neue ShiftOS ist mindestens einmal sauber bis zum Homescreen gestartet.",
        "un_s4_chk_2": "'OEM-Entsperrung' ist in den Entwickleroptionen AN.",
        "un_s4_chk_3": "Mir ist bewusst, dass beim Sperren erneut alle Nutzerdaten gelöscht werden.",
        "un_s4_need_checks": "Bitte hake vor dem Sperren alle drei Bestätigungspunkte ab.",
        "sh_screen_title": "Erwartete Recovery-Warnung beim Verlassen von VAU7OS",
        "sh_screen_desc": (
            "Beim Sideload von ShiftOS-L oder einem anderen ROM in der VAU7OS-/Lineage-Recovery erscheint voraussichtlich "
            "'Signature verification failed'. Das ist normal, weil die Recovery den VAU7OS-Key erwartet — "
            "bei vertrauenswürdigen SHIFTphone-8-ROMs (z. B. downloads.shiftphones.com) mit 'Yes / Install anyway' bestätigen."
        ),
        "sh_btn_fetch": "1a  ShiftOS-Versionen laden",
        "sh_btn_dl": "1b  Ausgewählte laden",
        "sh_btn_wipe": "4a  Werksreset (fastboot -w)",
        "sh_btn_erase_key": "2c  VAU7OS AVB-Key löschen",
        "sh_btn_prep": "3a  Recovery vorbereiten",
        "sh_btn_sideload": "3b  ROM per Sideload",
        "sh_btn_relock": "4b  Stock-Bootloader sperren",
        "sh_erase_confirm": "Hinterlegten VAU7OS avb_custom_key löschen (nötig vor Re-Lock mit Stock ShiftOS)?",
        "sh_erase_done": "VAU7OS avb_custom_key gelöscht. Weiter mit Schritt 3 (ROM flashen).",
        "sh_wipe_confirm": "ALLE Daten auf dem Handy werden gelöscht. Fortfahren?",
        "sh_wipe_done": "Nutzerdaten und Metadaten gelöscht.",
        "sh_relock_confirm": (
            "Prüft Anti-Rollback gegen die gewählte ROM-ZIP, löscht avb_custom_key, "
            "führt 'fastboot -w' aus und sperrt mit 'fastboot flashing lock'.\nTippe LOCK zur Bestätigung:"
        ),
        "sh_relock_done": (
            "Am Handy 'Lock the bootloader' bestätigen (Lautstärke + Power). 'OEM-Entsperrung' AN lassen, "
            "bis Stock ShiftOS sauber gestartet ist!"
        ),
        "sd_title": "SD-Karte für CustomOtterControl vorbereiten",
        "sd_intro": (
            "Erstellt 'vau7os_bundle.zip' (manifest.json v2 + SHA-256) samt Anleitung, damit CustomOtterControl "
            "Apps, Pflicht-Updates und Offline-Dateien ohne Internet importieren kann."
        ),
        "sd_target": "Ziel (SD-Karte / Ordner):",
        "sd_scan": "Laufwerke suchen",
        "sd_bundle_name": "Bundle-Name:",
        "sd_copy_key": "avb_custom_key.bin und SHA256SUMS mitkopieren",
        "sd_apps_card": "Apps (APK)",
        "sd_add_apk": "APK hinzufügen...",
        "sd_remove": "Entfernen",
        "sd_files_card": "Dateien (Zielpfad auf dem Handy)",
        "sd_add_file": "Datei hinzufügen...",
        "sd_add_dir": "Ordner hinzufügen...",
        "sd_build": "Bundle erstellen",
        "sd_done": "Bundle erstellt:\n{path}\n\nSD-Karte sicher auswerfen und in CustomOtterControl importieren.",
        "sd_pkg_prompt": "Android-Paketname (z.B. de.hartz.software.customottercontrol):",
        "sd_mandatory_prompt": "Diese App als Pflicht-Update (mandatory) markieren?",
        "sd_target_prompt": "Absoluter Zielpfad auf dem Handy (z.B. /storage/emulated/0/Documents/VAU7OS/datei.pdf):",
        "sd_invalid_target": "Zielpfad muss mit '/' beginnen.",
        "sd_missing_target": "Bitte SD-Karte oder Zielordner wählen.",
        "sd_empty": "Bitte mindestens eine App oder Datei hinzufügen.",
        "sd_packs_card": "Empfohlene offizielle App-Pakete (Direkt-Download vom Hersteller)",
        "sd_packs_desc": (
            "Apps mit Marken- oder Modell-Lizenzauflagen sind NICHT direkt im ROM-Image enthalten. "
            "Hier kannst du die unveränderte offizielle APK direkt beim Hersteller laden und ins SD-Bundle aufnehmen."
        ),
        "sd_btn_collabora": "Collabora Office laden & hinzufügen (Offizielles F-Droid-Repo)",
        "sd_btn_rtranslator": "RTranslator laden & hinzufügen (GitHub)",
        "sd_btn_offline_translator": "offline-translator laden & hinzufügen (GitHub)",
        "sd_pack_added": (
            "{name} heruntergeladen und zur Bundle-Liste hinzugefügt:\n{path}\n\n"
            "Klicke 'Bundle erstellen', um vau7os_bundle.zip auf die SD-Karte zu schreiben."
        ),
        "sd_packs_model_note": "Hinweis: Übersetzungsmodelle (Meta NLLB-200 CC-BY-NC-4.0 / PaddleOCR / LLM-Weights) lädt der Nutzer separat herunter.",
        "sd_collabora_done": (
            "Collabora Office heruntergeladen, per SHA-256 geprüft und zur Bundle-Liste hinzugefügt:\n{path}\n\n"
            "Klicke 'Bundle erstellen', um vau7os_bundle.zip auf die SD-Karte zu schreiben."
        ),
        "wiki_tab_overview": "Überblick",
        "wiki_tab_glossary": "Glossar",
        "wiki_tab_post": "Nach der Installation",
        "wiki_what_title": "Was ist VAU7OS?",
        "wiki_what_desc": (
            "VAU7OS ist ein datensparsames, hardwareseitig isoliertes Android-System für das SHIFTphone 8 (LineageOS-Basis). "
            "USB-Daten, WLAN und Mobilfunkmodem sind im Kernel-DTB abgeschaltet, Root läuft über KernelSU-Next, "
            "und AVB 2.0 prüft das System mit deinem eigenen Schlüssel. Bluetooth und NFC bleiben aktiv."
        ),
        "wiki_steps_title": "Die 5 Hauptschritte",
        "wiki_steps_list": (
            "1. Vorbereitung & Treiber: adb/fastboot installieren oder prüfen, USB-Treiber, Handy-Einstellungen.\n"
            "2. Bootloader entsperren: öffnet das Gerät für VAU7OS (löscht alle Daten).\n"
            "3. Installieren & Testen: VAU7OS per Recovery-Sideload einspielen, Boot prüfen, beide Slots angleichen.\n"
            "4. Bootloader sperren (optional): 7 Sicherheitsprüfungen, /metadata leeren, Yellow Verified Boot.\n"
            "5. Fertig: Apps, KernelSU-Root, Offline-Backups und SD-Karten-Updates."
        ),
        "wiki_faq_title": "Risiken & Fragen",
        "wiki_search": "Suche:",
        "btn_cleanup": "Dateien löschen",
        "cleanup_title": "Lokale Installer-Dateien aufräumen",
        "cleanup_empty": "Auf diesem PC wurden keine heruntergeladenen ROMs, Tools oder Treiber-Dateien gefunden (0 B).",
        "cleanup_warn": (
            "WARNUNG: Die folgenden lokalen PC-Dateien werden unwiderruflich gelöscht.\n"
            "Dein Handy und deine SD-Karte werden NICHT verändert.\n\n"
            "Freizugebender Speicher: {total} ({files} Dateien)\n\n"
            "Möchtest du alle aufgelisteten Elemente jetzt löschen?"
        ),
        "cleanup_done": "{files} Datei(en) gelöscht und {total} freigegeben.",
        "cleanup_lbl_vau7os_downloads": "VAU7OS-ROM- & Image-Downloads",
        "cleanup_lbl_shiftos_downloads": "ShiftOS-ROM-Downloads",
        "cleanup_lbl_sd_packs": "SD-Karten-App-Pakete",
        "cleanup_lbl_platform_tools": "Android Platform-Tools (adb/fastboot)",
        "cleanup_lbl_usb_driver": "Google USB Driver Cache",
        "cleanup_lbl_gui_settings": "GUI-Spracheinstellung",
        "cleanup_lbl_legacy_vaultos": "Alter ~/.vaultos Cache",
        "cleanup_lbl_custom_work_dir": "VAU7OS-Dateien im gewählten Ordner",
        "s3_sideload_count": "Sideloads in dieser Sitzung: {count} / 2  (Hinweis: 'Fetching super ... FAILED' bei fastboot v37 ist harmlos, solange danach 'OKAY' steht)",
        "sideload_verify_title": "SHIFTphone 8 im Sideload-Modus bestätigen",
        "sideload_verify_body": (
            "Gerät {serial} ist im ADB-Sideload-Modus.\n\n"
            "Im Sideload-Modus sperrt Android 'adb shell', daher kann der PC den Modellnamen nicht direkt auslesen.\n"
            "Ist dieses Gerät ein SHIFTphone 8 ('otter')?"
        ),
        "un_prereq_title": "Voraussetzungen (vor dem Start prüfen)",
        "un_prereq_intro": (
            "Zum Deinstallieren werden dieselben PC-Tools und USB-Treiber wie beim Installieren benötigt. "
            "Nach der Installation ist kein PC-Neustart und kein App-Neustart nötig — einfach USB am selben Port neu stecken und 'Gerät prüfen' klicken."
        ),
        "un_prereq_chk_1": "Akku hat mindestens 50 % und das Handy ist per echtem USB-C-Datenkabel verbunden.",
        "un_prereq_chk_2": "Falls der Bootloader gesperrt ist: 'OEM-Entsperrung' ist in den Entwickleroptionen AN.",
        "un_prereq_chk_3": "Alle wichtigen persönlichen Daten sind gesichert.",
        "un_s3_a_tool_new": "Extrahiert boot, vendor_boot & dtbo direkt aus der gewählten ROM-ZIP (kein VAU7OS-Download nötig; hinterlegt KEINEN VAU7OS-AVB-Key) und startet in die Recovery.",
    },
}


def tr(key: str, lang: str = DEFAULT_LANG, **kwargs) -> str:
    table = STRINGS.get(lang) or STRINGS[DEFAULT_LANG]
    template = table.get(key) or STRINGS[DEFAULT_LANG].get(key, key)
    return template.format(**kwargs) if kwargs else template


def step_label(step_id: str, lang: str = DEFAULT_LANG) -> str:
    table = STEP_LABELS.get(lang) or STEP_LABELS[DEFAULT_LANG]
    return table.get(step_id, step_id)
