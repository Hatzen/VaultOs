"""Beginner-friendly wiki, glossary and post-install guide (German, English terms in brackets)."""

from __future__ import annotations

GLOSSARY: list[tuple[str, str]] = [
    ("Bootloader",
     "Das allererste Programm, das beim Einschalten laeuft. Es startet Android und entscheidet, ob "
     "fremde Software geladen werden darf. Du erreichst ihn mit Power + Lautstaerke oder per 'adb reboot bootloader'."),
    ("Entsperrter Bootloader (unlocked)",
     "Der Bootloader laedt auch Software, die nicht vom Hersteller stammt. Noetig, um VaultOs zu installieren. "
     "Beim Entsperren werden alle Nutzerdaten geloescht. Beim Start erscheint eine orange Warnung."),
    ("Gesperrter Bootloader (locked)",
     "Der Bootloader startet nur Software, deren Signatur zum hinterlegten Schluessel passt. Schuetzt gegen "
     "Manipulation, wenn jemand dein Handy in die Finger bekommt. Bei VaultOs ist das dein eigener Schluessel."),
    ("OEM-Entsperrung (OEM unlocking)",
     "Schalter in Android unter Entwickleroptionen. Nur wenn er AN war, darf der Bootloader per Fastboot "
     "entsperrt werden ('get_unlock_ability = 1'). Schalte ihn erst AUS, wenn VaultOs gesperrt sauber gestartet ist - "
     "danach gibt es keinen Notausgang mehr."),
    ("Fastboot",
     "Der Wartungsmodus des Bootloaders. Das Handy zeigt einen Text-Bildschirm, der PC kann mit dem Programm "
     "'fastboot' Befehle senden (z.B. entsperren, Partitionen schreiben)."),
    ("Fastbootd",
     "Ein zweiter Fastboot-Modus, der in der Recovery laeuft und dynamische Partitionen (system, vendor ...) "
     "bearbeiten kann. Dieses Tool braucht ihn nicht: VaultOs wird per ADB-Sideload installiert."),
    ("Recovery",
     "Mini-System zur Wartung (Update einspielen, Werksreset). VaultOs nutzt die LineageOS-Recovery. "
     "Dort waehlst du 'Apply update' -> 'Apply from ADB'."),
    ("ADB & Sideload",
     "ADB ist das Programm, mit dem der PC mit Android spricht. 'Sideload' schickt eine Update-ZIP vom PC in die Recovery."),
    ("A/B-Slots",
     "Das Handy hat zwei Systemplaetze (a und b). Ein Update landet im inaktiven Slot; wenn er nicht bootet, wird der alte "
     "Slot wieder benutzt. Ein Slot kann nach mehreren Fehlstarts als 'unbootable' markiert werden."),
    ("Verified Boot / AVB 2.0",
     "Beim Start wird jede Systemdatei kryptografisch geprueft. Farben: Gruen = Hersteller-Signatur, "
     "Gelb = eigener Schluessel (so ist VaultOs gesperrt), Orange = Bootloader entsperrt, Rot = Pruefung fehlgeschlagen."),
    ("Gelber Startbildschirm",
     "Bei gesperrtem Bootloader mit eigenem Schluessel normal und nicht abschaltbar. Er zeigt den Anfang des "
     "SHA-256-Fingerabdrucks deines Schluessels. Vergleiche ihn mit dem Wert, den dieses Tool anzeigt."),
    ("dm-verity",
     "Prueft waehrend des Betriebs, ob System-Dateien veraendert wurden. Passen Images und System nicht zusammen, "
     "startet das Handy immer wieder neu."),
    ("Anti-Rollback-Index",
     "Zaehler im Handy, der verhindert, dass aeltere (unsichere) Software gestartet wird. Er steigt nur. "
     "Dieses Tool prueft vor dem Sperren, dass der Index nicht hoeher ist als der des VaultOs-Images."),
    ("SELinux (Enforcing)",
     "Zusaetzlicher Schutz, der jeder App und jedem Dienst nur erlaubte Zugriffe gibt. VaultOs laeuft im strengen Modus."),
    ("Root / KernelSU-Next",
     "Root bedeutet Administrator-Rechte. VaultOs bringt KernelSU-Next mit. Gib Root nur Apps, denen du vertraust und "
     "die es wirklich brauchen (z.B. CustomOtterControl, ein Backup-Tool)."),
    ("Hardware-Air-Gap",
     "Im VaultOs-Kernel sind USB-Datenverbindung, WLAN-Chip und Mobilfunk-Modem abgeschaltet. Laden per USB-C funktioniert weiter, "
     "der PC sieht aber kein Datengeraet. Deshalb gibt es im normalen Betrieb kein ADB. Bluetooth und NFC bleiben aktiv."),
    ("Downgrade-Warnung in der Recovery",
     "Beim Installieren warnt die Recovery evtl. 'This package will downgrade your system'. Das ist beim Wechsel von "
     "ShiftOS zu VaultOs normal, weil die Build-Zeitstempel verglichen werden. Es ist unkritisch, solange dieses Tool "
     "den Anti-Rollback-Index vorher geprueft hat. Bestaetige mit 'Yes'/'Install anyway'."),
    ("init_user0_failed",
     "Meldung der Recovery: 'Can't load Android system ... Reason: init_user0_failed'. Trat beim ersten Start nach dem Sperren "
     "auf. Loesung: in der Recovery 'Factory data reset' waehlen und neu starten."),
    ("EDL / 9008 & Secure Boot",
     "Qualcomm-Notfallmodus. Beim SHIFTphone 8 gibt es keinen oeffentlichen, signierten Loader dafuer. Ist das Handy "
     "nach dem Sperren nicht mehr zu retten, bleibt nur der SHIFT-Reparaturservice. Darum die strengen Pruefungen."),
]

FAQ_RISKS: list[tuple[str, str]] = [
    ("Was kann schiefgehen?",
     "Wird der Bootloader gesperrt, obwohl Images nicht zusammenpassen oder die Notfall-Entsperrung aus ist, kann das Handy "
     "unbrauchbar werden. Dieses Tool prueft das vorher und sperrt sonst nicht."),
    ("Welche Daten gehen verloren?",
     "Entsperren, Sperren, Werksreset und Erstinstallation loeschen alle Daten auf dem Handy. Sichere vorher alles."),
    ("Was braucht der Rechner?",
     "Android Platform-Tools (adb & fastboot). Unter Windows evtl. ein Fastboot-Treiber (Geraete-Manager -> "
     "'Android Bootloader Interface'). Der Treiber haengt oft am USB-Port: nutze danach denselben Port."),
    ("Warum kein WLAN/Internet am Handy?",
     "VaultOs ist bewusst ein Air-Gap-System. Updates kommen ueber SD-Karte und CustomOtterControl."),
    ("Funktioniert das mit anderen Handys?",
     "Nein. Das Tool unterstuetzt nur das SHIFTphone 8 (otter). Andere Geraete nur nach ausdruecklicher Warnung und auf eigenes Risiko."),
]

INSTALL_APPS: list[tuple[str, str]] = [
    ("CustomOtterControl", "Steuerzentrale: Sperr-Pruefung, SD-Karten-Import, Pflicht-Updates der Apps."),
    ("KernelSU", "Verwaltung der Root-Rechte. Pruefe jede Anfrage genau."),
    ("Kiwix", "Offline-Bibliothek (z.B. Wikipedia, Anleitungen) ohne Internet."),
    ("Briar", "Verschluesselter Messenger ohne Server (Bluetooth/Tor)."),
    ("ParAnnoying", "Mitgelieferte VaultOs-App."),
    ("Jelly", "Mitgelieferter Browser."),
    ("Collabora", "Office-Dokumente offline ansehen und bearbeiten."),
    ("Launcher3", "Startbildschirm."),
]

NEXT_STEPS: list[str] = [
    "Richte das Handy ein (SetupWizard) und oeffne CustomOtterControl.",
    "Erlaube in KernelSU nur CustomOtterControl (und ggf. ein Backup-Tool) Root-Zugriff.",
    "Starte in CustomOtterControl den Lock-Readiness-Check: er sollte 0 Blocker zeigen.",
    "Sicherung: Daten regelmaessig auf SD-Karte oder per Backup-App sichern; ohne Cloud gibt es kein automatisches Backup.",
    "Updates: Mit Tab 'SD-Karte vorbereiten' ein Bundle bauen, SD-Karte einlegen und in CustomOtterControl importieren.",
    "OEM-Entsperrung erst AUS stellen, wenn VaultOs gesperrt (gelber Bildschirm) sauber bis zum Homescreen gestartet ist.",
]

PHONE_PREP_STEPS: list[str] = [
    "Akku auf mindestens 50 % laden und wichtige Daten sichern (alles wird geloescht).",
    "Einstellungen -> Ueber das Telefon -> 7x auf 'Build-Nummer' tippen (Entwickleroptionen aktivieren).",
    "Einstellungen -> System -> Entwickleroptionen -> 'OEM-Entsperrung' einschalten (PIN bestaetigen).",
    "Optional: 'USB-Debugging' einschalten (erlaubt 'adb reboot bootloader').",
    "Mit einem Datenkabel am PC anschliessen (kein reines Ladekabel).",
    "Handy ausschalten und mit Power + Lauter in den Bootloader (Fastboot) starten, falls kein ADB.",
]

RECOVERY_STEPS: list[str] = [
    "Nur bei Neuinstallation: 'Factory reset' -> 'Format data / factory reset'.",
    "Im Hauptmenue: 'Apply update' -> 'Apply from ADB'.",
    "Warnung 'This package will downgrade your system'? Mit 'Yes'/'Install anyway' bestaetigen (siehe Glossar).",
    "Warte, bis das Tool die ZIP uebertragen hat. Bei ca. 47 % kann der Balken stehenbleiben - das ist normal.",
    "Danach 'Reboot system now' waehlen.",
]

POST_BOOT_CHECKLIST: list[str] = [
    "Das Handy startet bis zum SetupWizard/Homescreen (kein Neustart-Schleife).",
    "Kein ROTER Warnbildschirm ('Operating system can't be trusted').",
    "CustomOtterControl zeigt im Lock-Readiness-Check keine Blocker.",
    "SELinux steht auf 'Enforcing'.",
    "Optional: Bluetooth und NFC lassen sich einschalten.",
]


def search_glossary(query: str) -> list[tuple[str, str]]:
    q = query.strip().lower()
    if not q:
        return list(GLOSSARY)
    return [(t, d) for t, d in GLOSSARY if q in t.lower() or q in d.lower()]
