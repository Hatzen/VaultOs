"""Bilingual beginner-friendly wiki, glossary, and checklists (EN default, DE optional)."""

from __future__ import annotations

GLOSSARY_BY_LANG: dict[str, list[tuple[str, str]]] = {
    "en": [
        ("Bootloader",
         "The very first program that runs when the phone powers on. It starts Android and decides whether "
         "custom operating systems may load. Enter it with Power + Volume or 'adb reboot bootloader'."),
        ("Unlocked Bootloader",
         "Allows loading software not signed by the manufacturer. Required to install VAU7OS. "
         "Unlocking wipes all user data and displays an orange warning on boot."),
        ("Locked Bootloader",
         "Only boots software verified against the enrolled signing key. Protects against tampering if "
         "someone gains physical access. On VAU7OS, that key is your custom AVB key."),
        ("OEM Unlocking",
         "Toggle inside Android Developer Options. While ON, fastboot is allowed to unlock the bootloader "
         "('get_unlock_ability = 1'). Never turn it OFF until AFTER your locked boot reaches the home screen."),
        ("Fastboot",
         "The bootloader's maintenance mode. Displays a text menu on the phone while your PC sends commands "
         "using 'fastboot' (unlock, verify slots, flash signed partitions)."),
        ("Fastbootd",
         "A secondary fastboot mode running inside Recovery to modify dynamic partitions (system, vendor). "
         "VAU7OS installer uses ADB sideload instead so firmware partitions update atomically too."),
        ("Recovery",
         "Minimal maintenance OS (updates, factory reset). VAU7OS uses LineageOS Recovery where you tap "
         "'Apply update' -> 'Apply from ADB'."),
        ("ADB & Sideload",
         "ADB lets your computer communicate with Android/Recovery. 'Sideload' streams a full OTA ZIP from PC to Recovery."),
        ("A/B Slots",
         "Two complete OS slots ('a' and 'b'). Updates write to the inactive slot so the previous slot remains "
         "as a fallback. Before locking, both slots should run identical AVB-signed production images."),
        ("Verified Boot / AVB 2.0",
         "Cryptographic boot chain check. States: Green = factory key, Yellow = custom key (VAU7OS locked), "
         "Orange = unlocked bootloader, Red = verification failed / untrusted OS."),
        ("Yellow Boot Screen",
         "Normal and permanent when locked with a custom AVB key. Displays the start of the key's SHA-256 "
         "fingerprint (54085da3...). Compare it with the value shown by this installer."),
        ("dm-verity",
         "Kernel integrity check that verifies system partitions on read. Mismatched vbmeta vs. super causes "
         "restarts when locked — this installer prevents that by extracting images directly from payload.bin."),
        ("Anti-Rollback Index",
         "Monotonic counter inside the bootloader that blocks downgrading to older vulnerable OS versions. "
         "This installer verifies device indices <= target image indices before locking."),
        ("SELinux (Enforcing)",
         "Mandatory access control restricting every app and service to least privilege. VAU7OS runs Enforcing."),
        ("Root / KernelSU-Next",
         "Administrator access inside Android, managed by KernelSU-Next. Only grant root to apps that truly "
         "need it (e.g. CustomOtterControl, backup tools)."),
        ("Hardware Air-Gap",
         "USB data (dwc3), Wi-Fi (wcn6750), and cellular modem (pil_modem) are disabled in the production DTB. "
         "USB-C charging still works (via PMIC) and Bluetooth/NFC stay active, while PCs see no USB data device."),
        ("Downgrade Warning (Recovery)",
         "When switching from ShiftOS to VAU7OS, Recovery may warn 'This package will downgrade your system' "
         "based on build timestamps. Safe to tap 'Yes' once this tool confirms anti-rollback parity."),
        ("Signature Verification Failed (ShiftOS Revert)",
         "When sideloading official ShiftOS-L inside VAU7OS Recovery, Recovery checks for the VAU7OS key and "
         "shows 'Signature verification failed'. Expected when reverting — tap 'Yes' only for official ShiftOS ZIPs."),
        ("init_user0_failed",
         "Recovery message seen if /metadata carries stale encryption keys after locking ('orange' -> 'yellow'). "
         "This tool runs 'fastboot -w' before locking; if it still appears, choose 'Factory data reset' in Recovery."),
        ("EDL / 9008 & Secure Boot",
         "Qualcomm emergency download mode. Retail SHIFTphone 8 enforces Secure Boot with no public signed Firehose "
         "loader — if locked with a bad image and get_unlock_ability == 0, only SHIFT repair service can recover it."),
    ],
    "de": [
        ("Bootloader",
         "Das erste Programm beim Einschalten. Es startet Android und entscheidet, ob fremde Software geladen "
         "werden darf. Erreichbar mit Power + Lautstärke oder 'adb reboot bootloader'."),
        ("Entsperrter Bootloader (unlocked)",
         "Erlaubt Software, die nicht vom Hersteller stammt. Nötig für VAU7OS. Löscht alle Nutzerdaten "
         "und zeigt beim Start eine orange Warnung."),
        ("Gesperrter Bootloader (locked)",
         "Startet nur Software mit passender Signatur. Schützt gegen Manipulation bei physischem Zugriff. "
         "Bei VAU7OS ist das dein eigener AVB-Schlüssel."),
        ("OEM-Entsperrung (OEM unlocking)",
         "Schalter in den Entwickleroptionen. Nur wenn er AN ist, darf Fastboot entsperren ('get_unlock_ability = 1'). "
         "Erst AUS schalten, wenn VAU7OS gesperrt sauber bis zum Homescreen lief."),
        ("Fastboot",
         "Wartungsmodus des Bootloaders. Der PC kann über 'fastboot' Befehle senden (prüfen, entsperren, flashen)."),
        ("Fastbootd",
         "Zweiter Fastboot-Modus in der Recovery für dynamische Partitionen. VAU7OS nutzt stattdessen ADB-Sideload, "
         "damit auch Firmware-Partitionen atomar mitaktualisiert werden."),
        ("Recovery",
         "Mini-Wartungssystem (Updates, Werksreset). In der LineageOS-Recovery wählst du 'Apply update' -> 'Apply from ADB'."),
        ("ADB & Sideload",
         "ADB verbindet PC und Android/Recovery. 'Sideload' überträgt eine Update-ZIP vom PC in die Recovery."),
        ("A/B-Slots",
         "Zwei Systemplätze ('a' und 'b'). Updates landen im inaktiven Slot. Vor dem Sperren sollten beide Slots "
         "identische, AVB-signierte Produktions-Images tragen."),
        ("Verified Boot / AVB 2.0",
         "Kryptografische Startprüfung. Grün = Hersteller, Gelb = eigener Schlüssel (VAU7OS gesperrt), "
         "Orange = entsperrt, Rot = Prüfung fehlgeschlagen."),
        ("Gelber Startbildschirm",
         "Normal und nicht abschaltbar bei eigenem AVB-Schlüssel. Zeigt den Anfang des SHA-256-Fingerabdrucks "
         "(54085da3...). Vergleiche ihn mit der Anzeige dieses Tools."),
        ("dm-verity",
         "Prüft Systempartitionen im Betrieb auf Änderungen. Unterschiedliche vbmeta-/super-Stände verursachen "
         "Neustarts — das Tool verhindert das über Extraktion direkt aus payload.bin."),
        ("Anti-Rollback-Index",
         "Zähler gegen das Einspielen älterer, unsicherer Versionen. Das Tool prüft vor dem Sperren, dass der "
         "Gerätezähler <= Image-Index ist."),
        ("SELinux (Enforcing)",
         "Zugriffsschutz, der Apps und Diensten nur erlaubte Rechte gibt. VAU7OS läuft im strengen Enforcing-Modus."),
        ("Root / KernelSU-Next",
         "Administrator-Rechte über KernelSU-Next. Nur vertrauenswürdigen Apps erlauben (z. B. CustomOtterControl, Backup-App)."),
        ("Hardware-Air-Gap",
         "USB-Daten (dwc3), WLAN (wcn6750) und Mobilfunkmodem (pil_modem) sind im Kernel-DTB abgeschaltet. "
         "Laden per USB-C (PMIC) sowie Bluetooth und NFC bleiben aktiv; der PC sieht kein USB-Datengerät."),
        ("Downgrade-Warnung (Recovery)",
         "Beim Wechsel von ShiftOS zu VAU7OS vergleicht die Recovery Build-Zeitstempel und warnt ggf. vor einem "
         "Downgrade. Nach bestandener Anti-Rollback-Prüfung sicher mit 'Yes' bestätigen."),
        ("Signature verification failed (Rückweg zu ShiftOS)",
         "Beim Sideload von offiziellem ShiftOS-L prüft die VAU7OS-Recovery ihren eigenen Schlüssel und warnt. "
         "Beim Zurückwechseln normal — nur bei offiziellen ZIPs von downloads.shiftphones.com mit 'Yes' bestätigen."),
        ("init_user0_failed",
         "Kann nach dem Wechsel 'orange' -> 'yellow' auftreten, falls /metadata alte Keys enthält. "
         "Das Tool führt vor dem Lock 'fastboot -w' aus; falls die Meldung doch erscheint: 'Factory data reset' wählen."),
        ("EDL / 9008 & Secure Boot",
         "Qualcomm-Notfallmodus. Beim SHIFTphone 8 gibt es keinen öffentlichen signierten Firehose-Loader — "
         "darum sperrt dieses Tool niemals ohne bestandene 7-Punkte-Prüfung."),
    ],
}

FAQ_RISKS_BY_LANG: dict[str, list[tuple[str, str]]] = {
    "en": [
        ("What can go wrong?",
         "Locking the bootloader with mismatched images or get_unlock_ability == 0 can permanently lock out recovery. "
         "This installer checks every gate first and refuses to lock otherwise."),
        ("Which data is erased?",
         "Unlocking, locking, factory reset, and clean installation erase all user data. Back up everything first."),
        ("What do I need on my computer?",
         "Android Platform-Tools (adb & fastboot) AND, on a clean Windows PC, the Google USB Driver — use both 1-click buttons in Step 1 (or Uninstall Step 1). "
         "For SHIFTphone 8 Fastboot (VID_18D1&PID_D00D), if Device Manager still shows a yellow '!', pick 'Have Disk...' -> ~/.vau7os/usb_driver/usb_driver/android_winusb.inf -> 'Android Bootloader Interface'. "
         "No Windows reboot or app restart is required; just unplug/replug USB into the SAME port and click 'Check Device'."),
        ("Why does 'Fetching super ... FAILED' appear in fastboot logs?",
         "Newer fastboot (v37+) attempts an optional 'fetch:super' query before flashing that SHIFTphone 8's bootloader doesn't support. "
         "It is completely harmless whenever the following 'Sending ... OKAY' and 'Writing ... OKAY' lines succeed."),
        ("Why can't the PC read the model name in ADB sideload mode?",
         "Android disables 'adb shell' during sideload mode for security. If you already verified your SHIFTphone 8 in Fastboot/ADB during this session, the installer remembers it automatically; otherwise it asks you to confirm."),
        ("Why is there no Wi-Fi or cellular?",
         "VAU7OS is intentionally air-gapped. Apps and offline content update via SD card and CustomOtterControl."),
        ("Does this work on other phones?",
         "No. Only SHIFTphone 8 (otter) is supported. Other devices trigger an explicit brick-risk warning."),
    ],
    "de": [
        ("Was kann schiefgehen?",
         "Sperren mit unpassenden Images oder get_unlock_ability == 0 kann das Gerät dauerhaft aussperren. "
         "Dieses Tool prüft vorher alle Sicherheits-Gates und blockiert sonst."),
        ("Welche Daten gehen verloren?",
         "Entsperren, Sperren, Werksreset und Erstinstallation löschen alle Daten. Vorher alles sichern."),
        ("Was braucht der Rechner?",
         "Android Platform-Tools (adb & fastboot) UND auf einem frischen Windows-PC den Google USB Driver — beide per 1-Klick in Schritt 1 (oder Deinstallieren Schritt 1). "
         "Falls im Geräte-Manager bei SHIFTphone 8 Fastboot (VID_18D1&PID_D00D) noch ein gelbes '!' steht: 'Datenträger...' -> ~/.vau7os/usb_driver/usb_driver/android_winusb.inf -> 'Android Bootloader Interface'. "
         "Kein Windows-Neustart und kein App-Neustart nötig; USB einfach am SELBEN Port ab-/anstecken und 'Gerät prüfen' klicken."),
        ("Warum erscheint 'Fetching super ... FAILED' im Fastboot-Log?",
         "Neuere fastboot-Versionen (v37+) senden eine optionale 'fetch:super'-Abfrage, die der Bootloader des SHIFTphone 8 nicht kennt. "
         "Das ist völlig harmlos, solange danach 'Sending ... OKAY' und 'Writing ... OKAY' erscheint."),
        ("Warum kann der PC im ADB-Sideload-Modus keinen Modellnamen lesen?",
         "Android deaktiviert 'adb shell' im Sideload-Modus aus Sicherheitsgründen. Wurde dein SHIFTphone 8 in dieser Sitzung bereits im Fastboot/ADB erkannt, merkt sich der Installer dies automatisch; sonst fragt er kurz nach."),
        ("Warum gibt es kein WLAN/Mobilfunk?",
         "VAU7OS ist bewusst air-gapped. Updates laufen offline über SD-Karte und CustomOtterControl."),
        ("Funktioniert es auf anderen Handys?",
         "Nein. Nur SHIFTphone 8 (otter) wird unterstützt. Andere Geräte lösen eine explizite Warnung aus."),
    ],
}

INSTALL_APPS_BY_LANG: dict[str, list[tuple[str, str]]] = {
    "en": [
        ("CustomOtterControl", "Control center: lock-readiness audit, SD-card bundle import, BT/NFC 5-min Radio Guard, Auto-Shutdown (BFU), and Hardening presets."),
        ("Material Files", "GPLv3 open-source local & root file manager (replaced MiXplorer)."),
        ("Neo Backup", "Offline encrypted Zstd app/data backups to microSD (in KernelSU-Next, set Mount Namespace to 'Global' if root is not detected)."),
        ("KernelSU", "Root permission manager. Review every prompt carefully."),
        ("Kiwix", "Offline encyclopedia and manual library without internet."),
        ("Briar", "Serverless encrypted messenger (works locally over Bluetooth)."),
        ("ParAnnoying", "Bundled VAU7OS companion app."),
        ("Jelly", "Bundled lightweight browser."),
        ("Collabora Office (SD Pack)", "Not pre-bundled due to trademark policy; add via tab '3 Prepare SD Card' (direct official F-Droid download)."),
        ("Launcher3", "Home screen launcher."),
    ],
    "de": [
        ("CustomOtterControl", "Steuerzentrale: Lock-Readiness-Check, SD-Karten-Import, BT/NFC Radio-Guard, Auto-Shutdown (BFU) und Hardening-Profile."),
        ("Material Files", "Freier GPLv3-Datei- und Root-Manager (ersetzt MiXplorer)."),
        ("Neo Backup", "Offline-Backups (Zstd, verschlüsselt) auf microSD (in KernelSU-Next ggf. Mount-Namespace auf 'Global' stellen)."),
        ("KernelSU", "Verwaltung der Root-Rechte. Jede Anfrage genau prüfen."),
        ("Kiwix", "Offline-Bibliothek (z. B. Wikipedia, Handbücher) ohne Internet."),
        ("Briar", "Verschlüsselter Messenger ohne Server (z. B. über Bluetooth)."),
        ("ParAnnoying", "Mitgelieferte VAU7OS-App."),
        ("Jelly", "Mitgelieferter Browser."),
        ("Collabora Office (SD-Paket)", "Aus Markenrechtsgründen nicht im ROM enthalten; per 1-Klick im Tab '3 SD-Karte vorbereiten' ladbar (offizielles F-Droid-Repo)."),
        ("Launcher3", "Startbildschirm."),
    ],
}

NEXT_STEPS_BY_LANG: dict[str, list[str]] = {
    "en": [
        "Complete the offline SetupWizard and open CustomOtterControl.",
        "In KernelSU, grant root ONLY to CustomOtterControl (and an offline backup app if you use one).",
        "Run the Lock Readiness Check in CustomOtterControl and confirm 0 blockers.",
        "Configure BT/NFC Radio Guard (2/5/15 min reminders with 1-tap disable) and Hardening preset (Standard / Hardened / Ultra, Auto-Shutdown BFU timer, Scramble PIN, Hide Password Chars).",
        "Back up data regularly to microSD using Neo Backup (if KernelSU-Next root is not detected, set Mount Namespace -> 'Global' & Umount Modules -> OFF in Neo Backup's KSU profile).",
        "Use tab '3 Prepare SD Card' to download Collabora Office directly from Collabora's official F-Droid repo and package APK/file updates for CustomOtterControl.",
        "Only turn 'OEM unlocking' OFF after a locked Yellow Verified Boot reaches the home screen cleanly.",
    ],
    "de": [
        "SetupWizard durchlaufen und CustomOtterControl öffnen.",
        "In KernelSU Root NUR für CustomOtterControl (und ggf. Neo Backup) freigeben.",
        "In CustomOtterControl den Lock-Readiness-Check starten (Ziel: 0 Blocker).",
        "BT/NFC Radio-Guard (2/5/15 Min. Erinnerung + 1-Tipp-Aus) und Hardening-Profil (Standard / Hardened / Ultra, Auto-Shutdown BFU-Timer, PIN-Mischen, Passwort-Vorschau aus) einstellen.",
        "Daten regelmäßig per Neo Backup auf microSD sichern (falls Root nicht erkannt wird: im KernelSU-Profil Mount-Namespace auf 'Global' und Umount Modules AUS stellen).",
        "Über '3 SD-Karte vorbereiten' Collabora Office direkt aus dem offiziellen F-Droid-Repo laden und Updates für CustomOtterControl paketieren.",
        "'OEM-Entsperrung' erst AUS schalten, wenn der gesperrte Yellow-Boot sauber im Homescreen angekommen ist.",
    ],
}

PHONE_PREP_STEPS_BY_LANG: dict[str, list[str]] = {
    "en": [
        "Charge the phone to >= 50% and back up all important data (unlocking later erases the phone).",
        "Settings -> About phone -> tap 'Build number' 7 times (this unlocks the hidden Developer Options menu).",
        "Settings -> System -> Developer options -> turn ON 'OEM unlocking' (allows unlocking the bootloader later; confirm PIN).",
        "Recommended: turn ON 'USB debugging' in Developer options, connect via a real USB-C data cable, and tap 'Allow' on the phone popup (lets the PC detect the phone and reboot to Bootloader automatically).",
        "Alternative (without USB debugging): power the phone OFF, hold Power + Volume Up until Fastboot appears, then connect via a real USB-C data cable.",
        "Click 'Check Device & Tools' — once it shows SHIFTphone 8 ('otter'), continue to Step 2.",
    ],
    "de": [
        "Akku auf >= 50 % laden und alle wichtigen Daten sichern (das Entsperren später löscht alle Daten).",
        "Einstellungen -> Über das Telefon -> 7× auf 'Build-Nummer' tippen (schaltet das Menü 'Entwickleroptionen' frei).",
        "Einstellungen -> System -> Entwickleroptionen -> 'OEM-Entsperrung' einschalten (erlaubt das spätere Entsperren des Bootloaders; PIN bestätigen).",
        "Empfohlen: 'USB-Debugging' aktivieren, mit einem echten USB-C-Datenkabel verbinden und am Handy auf 'Zulassen' tippen (so erkennt der PC das Handy und startet automatisch in den Bootloader).",
        "Alternative (ohne USB-Debugging): Handy ausschalten, Power + Lauter gedrückt halten bis Fastboot erscheint, dann per USB-C-Datenkabel verbinden.",
        "Auf 'Gerät & Werkzeuge prüfen' klicken — sobald SHIFTphone 8 ('otter') angezeigt wird, weiter zu Schritt 2.",
    ],
}

RECOVERY_STEPS_BY_LANG: dict[str, list[str]] = {
    "en": [
        "First install only: 'Factory reset' -> 'Format data / factory reset'.",
        "In Recovery main menu: 'Apply update' -> 'Apply from ADB'.",
        "If Recovery warns 'This package will downgrade your system', tap 'Yes / Install anyway'.",
        "Wait for transfer to finish (pausing near ~47% is normal).",
        "After completion, select 'Reboot system now' (or 'Advanced' -> 'Reboot to bootloader' for 2-slot sync).",
    ],
    "de": [
        "Nur bei Neuinstallation: 'Factory reset' -> 'Format data / factory reset'.",
        "Im Hauptmenü: 'Apply update' -> 'Apply from ADB'.",
        "Bei Warnung 'This package will downgrade your system': 'Yes / Install anyway' tippen.",
        "Warten, bis die Übertragung fertig ist (Pause bei ca. 47 % ist normal).",
        "Danach 'Reboot system now' (oder 'Advanced' -> 'Reboot to bootloader' für Slot-Sync) wählen.",
    ],
}

POST_BOOT_CHECKLIST_BY_LANG: dict[str, list[str]] = {
    "en": [
        "Phone reaches SetupWizard / home screen cleanly (no bootloop).",
        "No RED warning screen ('Operating system can't be trusted').",
        "CustomOtterControl Lock Readiness Check reports 0 blockers.",
        "SELinux reports 'Enforcing'.",
        "Optional: Bluetooth and NFC toggle on cleanly.",
    ],
    "de": [
        "Handy startet sauber bis SetupWizard / Homescreen (kein Bootloop).",
        "Kein ROTER Warnbildschirm ('Operating system can't be trusted').",
        "CustomOtterControl Lock-Readiness-Check zeigt 0 Blocker.",
        "SELinux steht auf 'Enforcing'.",
        "Optional: Bluetooth und NFC lassen sich einschalten.",
    ],
}

SHIFTOS_REVERT_STEPS_BY_LANG: dict[str, list[str]] = {
    "en": [
        "Step 1 (Choose ROM): Load official ShiftOS-L (recommended full OTA, e.g. 7.2.L) or select any compatible SHIFTphone 8 ROM ZIP.",
        "Step 2 (Unlock & Key): Ensure the bootloader is unlocked and click '2c  Erase VAU7OS AVB Key'.",
        "Step 3 (Flash ROM): Run '3a  Prep Recovery', tap 'Apply update' -> 'Apply from ADB', and run '3b  Sideload ROM' (tap 'Yes' on 'Signature verification failed').",
        "In Recovery, run 'Factory reset' -> 'Format data / factory reset', then boot the new OS cleanly once.",
        "Step 4 (Optional Reset & Lock): Optionally run '4a  Factory Reset' or '4b  Re-Lock Stock Bootloader' (official ShiftOS builds only).",
    ],
    "de": [
        "Schritt 1 (ROM wählen): Offizielles ShiftOS-L laden (empfohlenes vollständiges OTA, z. B. 7.2.L) oder eine kompatible SHIFTphone-8-ROM-ZIP wählen.",
        "Schritt 2 (Entsperren & Key): Sicherstellen, dass der Bootloader entsperrt ist, und '2c  VAU7OS AVB-Key löschen' klicken.",
        "Schritt 3 (ROM flashen): '3a  Recovery vorbereiten', am Handy 'Apply update' -> 'Apply from ADB' tippen und '3b  ROM per Sideload' starten ('Signature verification failed' mit 'Yes' bestätigen).",
        "In der Recovery 'Factory reset' -> 'Format data / factory reset' ausführen und das neue System einmal sauber starten.",
        "Schritt 4 (Optional Reset & Sperren): Optional '4a  Werksreset' oder '4b  Stock-Bootloader sperren' (nur offizielle ShiftOS-Builds).",
    ],
}

# Backwards-compatible default English exports
GLOSSARY = GLOSSARY_BY_LANG["en"]
FAQ_RISKS = FAQ_RISKS_BY_LANG["en"]
INSTALL_APPS = INSTALL_APPS_BY_LANG["en"]
NEXT_STEPS = NEXT_STEPS_BY_LANG["en"]
PHONE_PREP_STEPS = PHONE_PREP_STEPS_BY_LANG["en"]
RECOVERY_STEPS = RECOVERY_STEPS_BY_LANG["en"]
POST_BOOT_CHECKLIST = POST_BOOT_CHECKLIST_BY_LANG["en"]
SHIFTOS_REVERT_STEPS = SHIFTOS_REVERT_STEPS_BY_LANG["en"]


def get_content(name: str, lang: str = "en"):
    mapping = {
        "glossary": GLOSSARY_BY_LANG,
        "faq": FAQ_RISKS_BY_LANG,
        "apps": INSTALL_APPS_BY_LANG,
        "next_steps": NEXT_STEPS_BY_LANG,
        "phone_prep": PHONE_PREP_STEPS_BY_LANG,
        "recovery_steps": RECOVERY_STEPS_BY_LANG,
        "post_boot": POST_BOOT_CHECKLIST_BY_LANG,
        "shiftos_revert": SHIFTOS_REVERT_STEPS_BY_LANG,
    }[name]
    return mapping.get(lang) or mapping["en"]


def search_glossary(query: str, lang: str = "en") -> list[tuple[str, str]]:
    items = get_content("glossary", lang)
    q = query.strip().lower()
    if not q:
        return list(items)
    return [(t, d) for t, d in items if q in t.lower() or q in d.lower()]
