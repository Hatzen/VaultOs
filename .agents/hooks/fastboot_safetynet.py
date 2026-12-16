#!/usr/bin/env python3
"""PreToolUse safety-net hook guarding fastboot commands in the VaultOs workspace."""

from __future__ import annotations

import json
import re
import shlex
import sys

CRITICAL_PARTITIONS = {
    "xbl",
    "xbl_config",
    "abl",
    "tz",
    "hyp",
    "devcfg",
    "aop",
    "keymaster",
    "uefisecapp",
    "frp",
    "persist",
    "modemst1",
    "modemst2",
    "fsg",
    "devinfo",
    "cdt",
    "ddr",
}

MUTATING_SUBCOMMANDS = {
    "flash",
    "erase",
    "format",
    "set_active",
    "flashing",
    "boot",
    "update",
}

READONLY_FLASHING_SUBCOMMANDS = {"get_unlock_ability", "get_unlock_bootloader_nonce"}

SEGMENT_SPLIT_RE = re.compile(r"\s*(?:&&|\|\||;|\||\r?\n)+\s*")


def _emit(decision: str, reason: str) -> int:
    print(json.dumps({"decision": decision, "reason": reason}))
    return 0


def _tokenize(segment: str) -> list[str]:
    try:
        return shlex.split(segment, posix=False)
    except ValueError:
        return segment.split()


def _strip_slot_suffix(part: str) -> str:
    lower = part.strip("\"'").lower()
    if lower.endswith("_a") or lower.endswith("_b"):
        return lower[:-2]
    return lower


def _has_serial_flag(tokens: list[str], fb_idx: int) -> bool:
    i = fb_idx + 1
    while i < len(tokens):
        tok = tokens[i].strip("\"'")
        if tok == "-s" and i + 1 < len(tokens):
            return True
        if tok.startswith("-s") and len(tok) > 2:
            return True
        i += 1
    return False


def _extract_positional_args(tokens: list[str], fb_idx: int) -> tuple[bool, list[str]]:
    has_wipe = False
    pos: list[str] = []
    i = fb_idx + 1
    while i < len(tokens):
        tok = tokens[i].strip("\"'")
        if tok == "-w":
            has_wipe = True
            i += 1
        elif tok in {"-s", "--slot", "-S"}:
            i += 2
        elif tok.startswith("-"):
            i += 1
        else:
            pos.append(tok)
            i += 1
    return has_wipe, pos


def evaluate_command(command_line: str) -> tuple[str, str]:
    """Evaluate a shell command string and return ('allow'|'ask'|'deny', reason)."""
    if not command_line or "fastboot" not in command_line.lower():
        return "allow", "No fastboot invocation detected."

    worst_decision = "allow"
    worst_reason = "Read-only fastboot command allowed."

    for raw_seg in SEGMENT_SPLIT_RE.split(command_line.strip()):
        if not raw_seg or "fastboot" not in raw_seg.lower():
            continue
        tokens = _tokenize(raw_seg)
        fb_idx = next(
            (idx for idx, t in enumerate(tokens) if t.strip("\"'").lower().endswith(("fastboot", "fastboot.exe"))),
            None,
        )
        if fb_idx is None:
            continue

        has_wipe, pos = _extract_positional_args(tokens, fb_idx)
        subcmd = pos[0].lower() if pos else ""

        # Allow read-only queries
        if subcmd in {"devices", "getvar", "--version", "--help", "help"} and not has_wipe:
            continue
        if subcmd == "oem" and len(pos) >= 2 and pos[1].lower() == "device-info":
            continue
        if subcmd == "flashing" and len(pos) >= 2 and pos[1].lower() in READONLY_FLASHING_SUBCOMMANDS:
            continue

        # Block raw lock commands outright
        if (subcmd == "flashing" and len(pos) >= 2 and pos[1].lower() in {"lock", "lock_critical"}) or (
            subcmd == "oem" and len(pos) >= 2 and pos[1].lower() == "lock"
        ):
            return (
                "deny",
                "Blocked raw fastboot lock command. Use 'python tools/installer/vaultos_installer.py --lock' "
                "after passing all 7 pre-lock checks in AGENTS.md.",
            )

        # Block writes/erases on critical bootloader/firmware/identity partitions
        if subcmd in {"flash", "erase", "format"} and len(pos) >= 2:
            target_part = _strip_slot_suffix(pos[1])
            if target_part in CRITICAL_PARTITIONS:
                return (
                    "deny",
                    f"Blocked fastboot {subcmd} on critical partition '{pos[1]}'. "
                    "Modifying bootloader/firmware/identity partitions can permanently hard-brick SHIFTphone 8.",
                )

        # Require -s <serial> on all mutating fastboot commands
        if (subcmd in MUTATING_SUBCOMMANDS or has_wipe) and not _has_serial_flag(tokens, fb_idx):
            return (
                "deny",
                f"Blocked fastboot '{subcmd or '-w'}' without '-s <serial>'. "
                "Always target the exact device serial to avoid touching emulators or other devices.",
            )

        # Prompt before flashing flash storage partitions
        if subcmd in {"flash", "erase", "format", "update"} or has_wipe:
            worst_decision = "ask"
            worst_reason = (
                f"Fastboot {subcmd or '-w'} modifies device storage. Confirm backup A/B slot is intact, "
                "OTA/image hashes match (extract_ota_images.py), and prefer 'fastboot boot' for test kernels."
            )

    return worst_decision, worst_reason


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return _emit("allow", "Could not parse PreToolUse stdin payload.")

    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or {}
    cmd = args.get("CommandLine") or args.get("commandLine") or ""
    decision, reason = evaluate_command(cmd)
    return _emit(decision, reason)


if __name__ == "__main__":
    sys.exit(main())
