# -*- coding: utf-8 -*-
"""PICkit4 Programmer - Tkinter front end for Microchip MPLAB IPE ipecmd.

Drives PICkit4 (and the other tools ipecmd knows: PICkit3, SNAP, ICD4, PKOB4 ...)
for every device family that has an installed device pack (PIC10/12/16/18,
PIC24, dsPIC, PIC32, AVR ...).

Code identifiers and comments are English / ASCII. Screen texts are in the
TEXTS table below, Turkish and English; the language is chosen from the menu.
"""

import glob
import json
import math
import os
import platform
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

APP_VERSION = "1.0.13"
APP_DATE = "04.12.2026"
APP_AUTHOR = "Elfatek - Dr. S\u00fcleyman Canan"
PROJECT_URL = "https://github.com/bemelab/pickit4-programmer"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(SCRIPT_DIR, "settings.json")
# settings file of versions up to 1.0.4; read once when settings.json is missing
OLD_SETTINGS_FILE = os.path.join(SCRIPT_DIR, "ayarlar.json")
# Portable ipecmd copy made by prepare_ipe.py; used first when present
BUNDLED_IPE_DIR = os.path.join(SCRIPT_DIR, "ipe")
ICON_ICO = os.path.join(SCRIPT_DIR, "assets", "icon.ico")
ICON_PNG = os.path.join(SCRIPT_DIR, "assets", "icon.png")
WORK_DIR = os.path.join(tempfile.gettempdir(), "pickit4_programmer")

LANGUAGES = [("tr", "T\u00fcrk\u00e7e"), ("en", "English")]

# Screen texts: key -> (Turkish, English). Placeholders use str.format.
TEXTS = {
    "app_name": ("PICkit4 Programlay\u0131c\u0131", "PICkit4 Programmer"),
    # menus
    "menu_file": ("Dosya", "File"),
    "menu_exit": ("\u00c7\u0131k\u0131\u015f", "Exit"),
    "menu_language": ("Dil", "Language"),
    "menu_help": ("Yard\u0131m", "Help"),
    "menu_about": ("Hakk\u0131nda", "About"),
    # main window
    "frame_ipecmd": ("MPLAB IPE (ipecmd)", "MPLAB IPE (ipecmd)"),
    "btn_browse": ("Se\u00e7...", "Browse..."),
    "btn_find": ("Bul", "Find"),
    "frame_device": ("\u0130\u015flemci ve programlay\u0131c\u0131", "Device and programmer"),
    "lbl_part": ("\u0130\u015flemci:", "Device:"),
    "btn_detect": ("Karttan bul", "Detect on board"),
    "lbl_tool": ("Programlay\u0131c\u0131:", "Programmer:"),
    "lbl_serial": ("Seri no (bo\u015f = ilk bulunan):", "Serial no (empty = first found):"),
    "lbl_avr_if": ("AVR/SAM aray\u00fcz:", "AVR/SAM interface:"),
    "frame_hex": ("Hex dosyas\u0131", "Hex file"),
    "frame_options": ("Se\u00e7enekler", "Options"),
    "opt_power": ("Kart\u0131 programlay\u0131c\u0131dan besle", "Power target from programmer"),
    "lbl_voltage": ("Gerilim (V):", "Voltage (V):"),
    "note_verify": ("(Programla yazarken do\u011frular)", "(Program verifies while writing)"),
    "opt_verify_id": ("Yazmadan \u00f6nce cihaz kimli\u011fini denetle", "Check device ID before writing"),
    "opt_release": ("Bitince reset'ten b\u0131rak", "Release from reset when done"),
    "opt_keep_ee": ("EEPROM'u koru", "Preserve EEPROM"),
    "opt_lvp": ("D\u00fc\u015f\u00fck gerilim programlama (LVP)", "Low voltage programming (LVP)"),
    "opt_vdd_first": ("\u00d6nce VDD (VPP yerine)", "VDD first (instead of VPP)"),
    "opt_quick": ("H\u0131zl\u0131 biti\u015f (sonu\u00e7tan sonra ipecmd'yi kapat)",
                  "Quick finish (close ipecmd after the result)"),
    "btn_read_id": ("Kimlik oku", "Read ID"),
    "btn_program": ("Programla", "Program"),
    "btn_verify": ("Do\u011frula", "Verify"),
    "btn_read": ("Oku (hex'e)", "Read (to hex)"),
    "btn_erase": ("Sil", "Erase"),
    "btn_blank": ("Bo\u015f mu?", "Blank check"),
    "btn_checksum": ("Hex checksum", "Hex checksum"),
    "btn_stop": ("Durdur", "Stop"),
    "btn_clear_log": ("G\u00fcnl\u00fc\u011f\u00fc temizle", "Clear log"),
    "frame_log": ("\u00c7\u0131kt\u0131", "Output"),
    "status_ready": ("Haz\u0131r", "Ready"),
    # operation titles
    "op_read_id": ("Kimlik okuma", "Read ID"),
    "op_program": ("Programlama", "Programming"),
    "op_verify": ("Do\u011frulama", "Verify"),
    "op_read": ("Okuma", "Read"),
    "op_erase": ("Silme", "Erase"),
    "op_blank": ("Bo\u015f denetimi", "Blank check"),
    "op_checksum": ("Hex checksum", "Hex checksum"),
    "op_detect": ("\u0130\u015flemci arama", "Device detection"),
    "status_running": ("{title} s\u00fcr\u00fcyor...", "{title} running..."),
    "status_done": ("{title} tamam", "{title} done"),
    "status_failed": ("{title} ba\u015far\u0131s\u0131z (kod {code})", "{title} failed (code {code})"),
    "status_detecting": ("\u0130\u015flemci aran\u0131yor...", "Detecting device..."),
    "status_phase": ("{title}: {phase}... %{pct}", "{title}: {phase}... {pct}%"),
    # progress phases, recognized from the ipecmd output
    "phase_start": ("ipecmd ba\u015flat\u0131l\u0131yor", "Starting ipecmd"),
    "phase_connect": ("Programlay\u0131c\u0131ya ba\u011flan\u0131l\u0131yor",
                      "Connecting to the programmer"),
    "phase_device": ("\u0130\u015flemci bulundu", "Device found"),
    "phase_erase": ("Siliniyor", "Erasing"),
    "phase_program": ("Yaz\u0131l\u0131yor", "Programming"),
    "phase_verify": ("Do\u011frulan\u0131yor", "Verifying"),
    "phase_read": ("Okunuyor", "Reading"),
    "phase_finish": ("Tamamlan\u0131yor", "Finishing"),
    "phase_close": ("ipecmd kapan\u0131yor", "Closing ipecmd"),
    "log_done": ("{title} TAMAM ({secs:.1f} sn)", "{title} OK ({secs:.1f} s)"),
    "log_failed": ("{title} BA\u015eARISIZ, \u00e7\u0131k\u0131\u015f kodu {code} ({secs:.1f} sn)",
                   "{title} FAILED, exit code {code} ({secs:.1f} s)"),
    # ipecmd location and device list
    "log_local_ipecmd": ("Yerel ipecmd kullan\u0131l\u0131yor (MPLAB X gerekmez): {path}",
                         "Using the local ipecmd (no MPLAB X needed): {path}"),
    "log_ipecmd_found": ("ipecmd bulundu: {path}", "ipecmd found: {path}"),
    "msg_ipecmd_missing": ("ipecmd bulunamad\u0131. Program klas\u00f6r\u00fcnde ipe\\ yok, "
                           "MPLAB X / IPE de kurulu de\u011fil.",
                           "ipecmd not found. There is no ipe\\ in the program folder "
                           "and MPLAB X / IPE is not installed."),
    "log_ipecmd_missing": ("ipecmd bulunamad\u0131: program klas\u00f6r\u00fcnde ipe\\ yok, MPLAB X de "
                           "kurulu de\u011fil. MPLAB X olan bir bilgisayarda "
                           "'python -I prepare_ipe.py' ile ipe\\ haz\u0131rlay\u0131n.",
                           "ipecmd not found: there is no ipe\\ in the program folder and MPLAB X "
                           "is not installed. Build ipe\\ with 'python -I prepare_ipe.py' on a "
                           "computer that has MPLAB X."),
    "log_devices": ("Kurulu paketlerde {count} i\u015flemci: {summary}",
                    "{count} devices in the installed packs: {summary}"),
    "family_other": ("di\u011fer", "other"),
    "log_no_pic32": ("Not: PIC32 paketi yok. MPLAB X > Tools > Packs ile PIC32MX_DFP / "
                     "PIC32MZ-EF_DFP ... kurun",
                     "Note: no PIC32 pack. Install PIC32MX_DFP / PIC32MZ-EF_DFP ... with "
                     "MPLAB X > Tools > Packs"),
    "log_no_pic32_local": (", sonra 'python -I prepare_ipe.py' ile ipe\\ yi yenileyin.",
                           ", then rebuild ipe\\ with 'python -I prepare_ipe.py'."),
    "log_no_pic32_installed": ("; listeye kendili\u011finden gelir.",
                               "; they appear in the list by themselves."),
    "dlg_ipecmd": ("ipecmd se\u00e7", "Select ipecmd"),
    "dlg_hex": ("Hex dosyas\u0131 se\u00e7", "Select hex file"),
    "dlg_all_files": ("T\u00fcm\u00fc", "All files"),
    "dlg_save_read": ("Okunan i\u00e7eri\u011fi kaydet", "Save the read content"),
    # processor from hex / board
    "log_hex_part_unknown": ("Hex'in i\u015flemcisi proje dosyalar\u0131ndan bulunamad\u0131; "
                             "elle se\u00e7in ya da 'Karttan bul'.",
                             "The device of the hex was not found in the project files; "
                             "select it by hand or use 'Detect on board'."),
    "log_hex_part": ("\u0130\u015flemci hex'ten: {part}  ({source})",
                     "Device from the hex: {part}  ({source})"),
    "log_hex_part_same": ("Hex'in i\u015flemcisi se\u00e7ili i\u015flemciyle ayn\u0131: {part}",
                          "The hex device matches the selected device: {part}"),
    "log_detect_list": ("Denenecek: {parts}  (her biri ~{secs} sn)", "To try: {parts}  (~{secs} s each)"),
    "log_none_matched": ("Bilinen i\u015flemcilerden hi\u00e7biri de\u011fil: i\u015flemciyi elle se\u00e7in "
                         "(bir kez bulunan sonra listeye eklenir).",
                         "None of the known devices: select the device by hand "
                         "(once found it is added to the list)."),
    "log_trying_group": ("--- {index}/{total}: {part} ile deneniyor ({count} i\u015flemcilik grup) ---",
                         "--- {index}/{total}: trying with {part} (group of {count} devices) ---"),
    "log_id_read": ("Kart\u0131n kimli\u011fi {id}: {parts}", "Board device ID {id}: {parts}"),
    "log_id_unknown": ("Kart\u0131n kimli\u011fi {id}, ama bu grupta bu kimlikte i\u015flemci yok.",
                       "Board device ID {id}, but no device in this group has that ID."),
    "log_no_answer_group": ("Bu grupta yan\u0131t yok.", "No answer in this group."),
    "log_no_groups": ("Ara\u00e7 paketinde scripts.xml bulunamad\u0131; yaln\u0131z aday i\u015flemciler tek tek denenecek.",
                      "No scripts.xml in the tool pack; only the candidate devices are tried one by one."),
    "log_candidates_failed": ("Aday i\u015flemcilerin gruplar\u0131nda bulunamad\u0131.",
                              "Not found in the groups of the candidate devices."),
    "log_full_scan": ("B\u00fct\u00fcn gruplar taran\u0131yor: {count} deneme, en \u00e7ok ~{minutes} dk.",
                      "Scanning all groups: {count} tries, up to ~{minutes} min."),
    "msg_full_scan": ("Aday i\u015flemcilerin gruplar\u0131nda bulunamad\u0131.\n\n"
                      "B\u00fct\u00fcn i\u015flemci gruplar\u0131 taran\u0131n m\u0131? Bu birka\u00e7 dakika s\u00fcrebilir "
                      "(Durdur ile kesilebilir).\n\nUyar\u0131: tarama s\u0131ras\u0131nda baz\u0131 gruplar MCLR'ye "
                      "y\u00fcksek programlama gerilimi (VPP) uygular. Bunlar en sona b\u0131rak\u0131l\u0131r, ama "
                      "ba\u011flant\u0131 sorunu varsa karttaki i\u015flemci bu gerilimi g\u00f6rebilir. "
                      "Ba\u011flant\u0131dan emin de\u011filseniz \u00f6nce i\u015flemciyi elle se\u00e7ip Kimlik oku ile deneyin.",
                      "Not found in the groups of the candidate devices.\n\n"
                      "Scan all device groups? This can take several minutes (Stop cancels it).\n\n"
                      "Warning: during the scan some groups put a high programming voltage (VPP) "
                      "on MCLR. They are tried last, but with a connection problem the device on "
                      "the board may see that voltage. If you are not sure about the connection, "
                      "select the device by hand first and try Read ID."),
    "log_detected": ("Karttaki i\u015flemci: {part}", "Device on the board: {part}"),
    "log_stopped": ("\u0130\u015flem durduruldu.", "Operation stopped."),
    "log_cannot_run": ("\u00c7al\u0131\u015ft\u0131r\u0131lamad\u0131: {error}", "Could not run: {error}"),
    "log_no_response": ("Kart yan\u0131t vermiyor: PICkit-kart ba\u011flant\u0131s\u0131n\u0131 (pin 1 MCLR), "
                        "beslemeyi ve se\u00e7ili i\u015flemciyi denetleyin.",
                        "The board does not answer: check the PICkit-board connection "
                        "(pin 1 MCLR), the power and the selected device."),
    # input checks and confirmations
    "msg_bad_ipecmd": ("ipecmd yolu ge\u00e7ersiz (ipecmd.jar ise yan\u0131nda Java da olmal\u0131).",
                       "Invalid ipecmd path (for ipecmd.jar the Java runtime must be next to it)."),
    "msg_select_part": ("\u0130\u015flemci se\u00e7in ya da 'Karttan bul'a bas\u0131n.",
                        "Select a device or press 'Detect on board'."),
    "msg_part_not_installed": ("'{part}' kurulu paketlerde yok. Yine de denensin mi?",
                               "'{part}' is not in the installed packs. Try anyway?"),
    "msg_bad_voltage": ("Gerilim ge\u00e7ersiz.", "Invalid voltage."),
    "msg_voltage_range": ("Gerilim 1.8 - 5.5 V aras\u0131nda olmal\u0131.",
                          "Voltage must be between 1.8 and 5.5 V."),
    "msg_select_hex": ("Hex dosyas\u0131 se\u00e7in.", "Select a hex file."),
    "msg_hex_missing": ("Hex dosyas\u0131 yok:\n{path}", "Hex file not found:\n{path}"),
    "confirm_part": ("\u0130\u015flemci", "Device"),
    "confirm_tool": ("Programlay\u0131c\u0131", "Programmer"),
    "confirm_power_tool": ("Kart beslemesi: programlay\u0131c\u0131dan {volt} V",
                           "Target power: from the programmer, {volt} V"),
    "confirm_power_ext": ("Kart beslemesi: harici", "Target power: external"),
    "confirm_continue": ("Devam edilsin mi?", "Continue?"),
    "confirm_program": ("Kart PROGRAMLANACAK (eski i\u00e7erik silinir).",
                        "The board will be PROGRAMMED (old content is erased)."),
    "confirm_erase": ("Kart\u0131n flash'\u0131 tamamen S\u0130L\u0130NECEK.",
                      "The board flash will be completely ERASED."),
    "msg_verify_cp": ("Bu hex'te kod korumas\u0131 (CP) a\u00e7\u0131k: programlanm\u0131\u015f kart okunamaz, "
                      "do\u011frulama ba\u015far\u0131s\u0131z \u00e7\u0131kar.\n(Programla zaten yazarken do\u011frular.)\n\n"
                      "Yine de denensin mi?",
                      "Code protection (CP) is on in this hex: a programmed board cannot be "
                      "read back, so verify fails.\n(Program already verifies while writing.)\n\n"
                      "Try anyway?"),
    "msg_busy_exit": ("\u0130\u015flem s\u00fcr\u00fcyor. Yine de \u00e7\u0131k\u0131ls\u0131n m\u0131?",
                      "An operation is running. Exit anyway?"),
    "msg_busy_language": ("\u0130\u015flem s\u00fcrerken dil de\u011fi\u015ftirilemez.",
                          "The language cannot be changed while an operation is running."),
    "hint_7": ("Do\u011frulama ba\u015far\u0131s\u0131z. Hex'te kod korumas\u0131 (CP) a\u00e7\u0131ksa programlamadan "
               "sonra okunan i\u00e7erik 0 gelir; bu durumda ayr\u0131 do\u011frulama yap\u0131lamaz.",
               "Verify failed. With code protection (CP) on in the hex, the content read "
               "after programming is 0, so a separate verify is not possible."),
    "hint_9": ("Programlay\u0131c\u0131 bulunamad\u0131: PICkit USB'ye tak\u0131l\u0131 m\u0131, MPLAB X / IPE a\u00e7\u0131k m\u0131 "
               "(a\u00e7\u0131ksa kapat\u0131n), seri no do\u011fru mu?",
               "Programmer not found: is the PICkit plugged into USB, is MPLAB X / IPE open "
               "(close it), is the serial number right?"),
    # about window
    "about_title": ("Hakk\u0131nda", "About"),
    "about_version": ("S\u00fcr\u00fcm {version} \u00b7 {date}", "Version {version} \u00b7 {date}"),
    "about_desc": ("Microchip PICkit 4 (ve PICkit 3, Snap, ICD 3/4, PKOB4, REAL ICE) i\u00e7in "
                   "programlama aray\u00fcz\u00fc. Arka u\u00e7 MPLAB IPE komut sat\u0131r\u0131 (ipecmd): "
                   "PIC10/12/16/18, PIC24, dsPIC, PIC32, AVR ve SAM, cihaz paketi bulunan "
                   "b\u00fct\u00fcn aileler.",
                   "Programming front end for Microchip PICkit 4 (and PICkit 3, Snap, ICD 3/4, "
                   "PKOB4, REAL ICE). Back end: the MPLAB IPE command line (ipecmd): "
                   "PIC10/12/16/18, PIC24, dsPIC, PIC32, AVR and SAM, every family that has "
                   "a device pack."),
    "about_author": ("Geli\u015ftiren", "Developed by"),
    "about_ipecmd": ("ipecmd", "ipecmd"),
    "about_ipecmd_local": ("yerel kopya (ipe\\)", "local copy (ipe\\)"),
    "about_ipecmd_installed": ("kurulu MPLAB X", "installed MPLAB X"),
    "about_ipecmd_none": ("bulunamad\u0131", "not found"),
    "about_devices": ("\u0130\u015flemci say\u0131s\u0131", "Devices"),
    "about_runtime": ("\u00c7al\u0131\u015fma ortam\u0131", "Runtime"),
    "about_project": ("Proje", "Project"),
    "about_license": ("MPLAB IPE, Java ve cihaz paketleri Microchip Technology Inc.'e aittir; "
                      "depoda bulunmaz, prepare_ipe.py ile kurulu MPLAB X'ten kopyalan\u0131r.",
                      "MPLAB IPE, Java and the device packs belong to Microchip Technology Inc.; "
                      "they are not in the repository and are copied from an installed "
                      "MPLAB X by prepare_ipe.py."),
    "about_close": ("Kapat", "Close"),
}

# Short tool names accepted by ipecmd -TP<name>
TOOLS = [
    ("PK4", "PICkit 4"),
    ("PK3", "PICkit 3"),
    ("SNAP", "MPLAB Snap"),
    ("ICD4", "MPLAB ICD 4"),
    ("ICD3", "MPLAB ICD 3"),
    ("PKOB4", "PICkit On Board 4"),
    ("RICE", "REAL ICE"),
]

# Exit codes observed from ipecmd that have a hint text (TEXTS key)
EXIT_HINTS = {7: "hint_7", 9: "hint_9"}

# Progress of an ipecmd operation. ipecmd prints no percentage, so the bar
# follows the phases seen in its output: (pattern, percent, phase TEXTS key),
# checked in order, first match wins. Percentages are spread by the measured
# time of each phase: about 5 s loading the device database, 4 s connecting,
# under a second for the operation itself and about 9 s shutting down.
PROGRESS_STEPS = [
    (re.compile(r"Operation (Succeeded|Failed)", re.I), 66, "phase_close"),
    (re.compile(r"^DFP Version Used", re.I), 20, "phase_connect"),
    (re.compile(r"^Connecting to", re.I), 25, "phase_connect"),
    (re.compile(r"Target device \S+ found", re.I), 45, "phase_device"),
    (re.compile(r"^Erasing", re.I), 50, "phase_erase"),
    (re.compile(r"will be programmed", re.I), 54, "phase_program"),
    (re.compile(r"will be verified", re.I), 54, "phase_verify"),
    (re.compile(r"will be read|^Reading", re.I), 54, "phase_read"),
    (re.compile(r"complete$|Succeeded\.?$|Passed", re.I), 62, "phase_finish"),
]
# Detect on board: ipecmd is closed as soon as one of these lines tells the
# result of an ID read, instead of waiting about 9 s for it to shut down.
DETECT_STOP = re.compile(r"Operation (Succeeded|Failed)|Target Device ID \(|"
                         r"Target device \S+ found|programmer not found", re.I)
DETECT_TRY_SECS = 10    # one try: ~5 s device database, ~4 s connecting

PROGRESS_MARKS = sorted({step[1] for step in PROGRESS_STEPS})
PROGRESS_LAST = 98      # the bar waits here until ipecmd has exited
PROGRESS_TAU = 3.0      # seconds; how fast the bar creeps toward the next mark

# ipecmd is a Java program; with a Turkish locale it cannot parse "-W3.3" and
# silently falls back to the default VDD. Force an English locale.
JAVA_LOCALE_OPTIONS = "-Duser.language=en -Duser.country=US"

# AVR / SAM interfaces for -ORI
AVR_INTERFACES = ["", "UPDI", "ISP", "JTAG", "SWD", "PDI", "TPI"]

DEFAULT_SETTINGS = {
    "language": "en",
    "ipecmd": "",
    "part": "",
    "tool": "PK4",
    "serial": "",
    "hex": "",
    "recent_hex": [],
    "power_target": True,
    "voltage": "3.0",
    "verify_after_program": True,
    "verify_id": True,
    "release_reset": True,
    "lvp": False,
    "preserve_eeprom": False,
    "vdd_first": False,
    "quick_finish": True,
    "avr_interface": "",
    # Parts tried by "Detect on board", after the selected and the recently found ones.
    # Add the devices you use in settings.json, e.g. ["PIC16F1939", "PIC18F45K22"].
    "known_parts": [],
    "recent_parts": [],
    # Project files that name the device of a hex: searched in the hex folder and
    # the folders above it. "file" is relative to such a folder, "pattern" is a
    # regular expression whose first group is the device name.
    "device_files": [
        # MPLAB X project: <targetDevice>PIC18F45K22</targetDevice>
        {"file": "nbproject/configurations.xml",
         "pattern": r"<targetDevice>\s*([0-9A-Za-z]+)\s*</targetDevice>"},
        # plain text file holding only the device name: PIC16F1939
        {"file": "device.txt", "pattern": r"^\s*([0-9A-Za-z]+)\s*$"},
    ],
}

_language = "en"


def set_language(code):
    global _language
    _language = code if code in dict(LANGUAGES) else "en"


def t(key, **kwargs):
    """Screen text in the current language."""
    pair = TEXTS.get(key)
    if pair is None:
        return key
    text = pair[1] if _language == "en" else pair[0]
    return text.format(**kwargs) if kwargs else text


class Lazy:
    """Text built when shown, so log lines and the status follow a language change."""

    def __init__(self, func):
        self.func = func

    def __str__(self):
        return self.func()

    def __format__(self, spec):
        return format(str(self), spec)


def msg(key, **kwargs):
    """Lazy t(key, **kwargs); kwargs may hold other Lazy texts (operation titles)."""
    return Lazy(lambda: t(key, **kwargs))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _version_key(path):
    """Sort key: numbers found in an MPLAB X install path (v6.00 -> (6, 0))."""
    match = re.search(r"[\\/]v(\d+)\.(\d+)", path)
    return (int(match.group(1)), int(match.group(2))) if match else (0, 0)


def bundled_ipecmd():
    """ipecmd.jar of the portable copy in .\\ipe (made by prepare_ipe.py), or None."""
    jar = os.path.join(BUNDLED_IPE_DIR, "mplab_platform", "mplab_ipe", "ipecmd.jar")
    return jar if os.path.isfile(jar) and java_for(jar) else None


def java_for(jar_path):
    """java.exe of the MPLAB X tree a given ipecmd.jar belongs to, or None."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(jar_path)))
    found = sorted(glob.glob(os.path.join(root, "sys", "java", "*", "bin", "java.exe")))
    return found[-1] if found else None


def ipecmd_command(path):
    """Command prefix that runs ipecmd: the exe itself, or java -jar for ipecmd.jar."""
    if path.lower().endswith(".jar"):
        java = java_for(path)
        if not java:
            return None
        return [java, "-jar", path]
    return [path]


def find_ipecmd_candidates():
    """Portable copy first, then every installed ipecmd.exe, newest first."""
    roots = [os.environ.get("ProgramFiles", r"C:\Program Files"),
             os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")]
    found = []
    for root in roots:
        pattern = os.path.join(root, "Microchip", "MPLABX", "v*", "mplab_platform",
                               "mplab_ipe", "ipecmd.exe")
        found.extend(glob.glob(pattern))
    found = sorted(set(found), key=_version_key, reverse=True)
    local = bundled_ipecmd()
    return ([local] if local else []) + found


def pack_dirs_for(ipecmd_path):
    """Device pack roots: the MPLAB X install packs and the user pack cache."""
    dirs = []
    if ipecmd_path:
        mplab_root = os.path.dirname(os.path.dirname(os.path.dirname(ipecmd_path)))
        dirs.append(os.path.join(mplab_root, "packs"))
    dirs.append(os.path.join(os.path.expanduser("~"), ".mchp_packs"))
    return [d for d in dirs if os.path.isdir(d)]


def scan_devices(ipecmd_path):
    """List device names that have an .PIC description file in an installed pack."""
    names = set()
    for root in pack_dirs_for(ipecmd_path):
        for path in glob.glob(os.path.join(root, "*", "*_DFP", "*", "edc", "*.PIC")):
            names.add(os.path.splitext(os.path.basename(path))[0].upper())
    return sorted(names)


# ---------------------------------------------------------------------------
# Board detection data (the pk2cmd auto-detect idea, adapted to ipecmd)
#
# pk2cmd enters programming mode with each family's script, reads the raw
# device ID and looks it up in its device table. ipecmd cannot run raw scripts,
# but when it is given a device whose programming entry and device ID scripts
# are the same as those of the device on the board, it reports the real ID
# ("Target Device ID (0x....) is a valid Device ID but does not match ...").
# So the devices are grouped by those scripts (from the tool pack scripts.xml),
# one device per group is tried, and the reported ID is looked up in the
# DeviceIDSector values of the device packs.
# ---------------------------------------------------------------------------

# scripts that decide whether two devices answer the same ID read
DETECT_SCRIPT_KEYS = ("EnterTMOD_HV", "EnterTMOD_LV", "GetDeviceID", "ExitTMOD")
# tool pack folder per -TP tool name; the first one found is used
TOOL_PACKS = {"PK4": "PICkit4_TP", "SNAP": "Snap_TP", "ICD4": "ICD4_TP", "PKOB4": "PKOB4_TP"}


def _cache_path(name):
    os.makedirs(WORK_DIR, exist_ok=True)
    return os.path.join(WORK_DIR, name)


def find_scripts_xml(ipecmd_path, tool="PK4"):
    """scripts.xml of the tool pack (selected tool first, then PICkit4, then any)."""
    names = [TOOL_PACKS.get(tool), "PICkit4_TP"] + sorted(set(TOOL_PACKS.values()))
    for root in pack_dirs_for(ipecmd_path):
        for name in [n for n in names if n]:
            found = sorted(glob.glob(os.path.join(root, "*", name, "*", "firmware", "scripts.xml")))
            if found:
                return found[-1]
    return None


def load_detect_groups(scripts_xml):
    """{DEVICE: (group key, has HV entry)} from scripts.xml, cached in WORK_DIR."""
    import hashlib
    import xml.etree.ElementTree as ET
    st = os.stat(scripts_xml)
    stamp = f"{os.path.abspath(scripts_xml)}|{st.st_size}|{int(st.st_mtime)}"
    cache = _cache_path("detect_groups.json")
    try:
        with open(cache, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if data.get("stamp") == stamp:
            return {k: tuple(v) for k, v in data["groups"].items()}
    except (OSError, ValueError, KeyError):
        pass
    scripts = {}
    for _event, el in ET.iterparse(scripts_xml, events=("end",)):
        if el.tag != "script":
            continue
        func = el.findtext("function") or ""
        if func in DETECT_SCRIPT_KEYS:
            body = "".join((b.text or "").strip() for b in el.iter("byte"))
            digest = hashlib.md5(body.encode("ascii")).hexdigest()[:12]
            for p in el.findall("processor"):
                scripts.setdefault((p.text or "").strip().upper(), {})[func] = digest
        el.clear()
    groups = {}
    for part, funcs in scripts.items():
        if "GetDeviceID" in funcs:
            key = "-".join(funcs.get(k) or "x" for k in DETECT_SCRIPT_KEYS)
            groups[part] = (key, "EnterTMOD_HV" in funcs)
    try:
        with open(cache, "w", encoding="utf-8") as fh:
            json.dump({"stamp": stamp, "groups": groups}, fh)
    except OSError:
        pass
    return groups


_DEVID_RE = re.compile(r"<edc:DeviceIDSector\b([^>]*)>", re.I)
_ATTR_RE = re.compile(r'edc:(mask|value)="(0x[0-9A-Fa-f]+)"')


def load_device_ids(ipecmd_path):
    """{DEVICE: (id value, id mask)} from the edc files of the device packs, cached."""
    files = []
    for root in pack_dirs_for(ipecmd_path):
        files += glob.glob(os.path.join(root, "*", "*_DFP", "*", "edc", "*.PIC"))
    stamp = f"{len(files)}|" + "|".join(sorted({os.path.dirname(os.path.dirname(f)) for f in files}))
    cache = _cache_path("device_ids.json")
    try:
        with open(cache, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if data.get("stamp") == stamp:
            return {k: tuple(v) for k, v in data["ids"].items()}
    except (OSError, ValueError, KeyError):
        pass
    ids = {}
    for path in files:
        match = None
        try:
            # the DeviceIDSector entry is near the start; stop reading once found
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                text = ""
                while not match:
                    chunk = fh.read(65536)
                    if not chunk:
                        break
                    text = text[-512:] + chunk
                    match = _DEVID_RE.search(text)
        except OSError:
            continue
        if not match:
            continue
        attrs = dict(_ATTR_RE.findall(match.group(1)))
        if "value" in attrs:
            value = int(attrs["value"], 16)
            mask = int(attrs.get("mask", "0xFFFFFFFF"), 16)
            ids[os.path.splitext(os.path.basename(path))[0].upper()] = (value, mask)
    try:
        with open(cache, "w", encoding="utf-8") as fh:
            json.dump({"stamp": stamp, "ids": ids}, fh)
    except OSError:
        pass
    return ids


def match_device_id(raw_id, parts, device_ids):
    """Devices among parts whose DeviceIDSector value matches raw_id under its mask."""
    return [p for p in parts if p in device_ids
            and (raw_id & device_ids[p][1]) == (device_ids[p][0] & device_ids[p][1])]


def part_argument(name):
    """Convert a device name to the form ipecmd -P expects (PIC16F1939 -> 16F1939)."""
    name = name.strip().upper()
    if name.startswith("DSPIC"):
        return name[5:]
    if name.startswith("PIC"):
        return name[3:]
    return name


def device_family(name):
    """Rough family name for the status line."""
    n = name.strip().upper()
    for prefix, family in (("PIC32", "PIC32"), ("DSPIC", "dsPIC"), ("PIC24", "PIC24"),
                           ("PIC18", "PIC18"), ("PIC16", "PIC16"), ("PIC12", "PIC12"),
                           ("PIC10", "PIC10"), ("ATSAM", "SAM"), ("AT", "AVR")):
        if n.startswith(prefix):
            return family
    return ""


def read_hex_bytes(path):
    """Parse an Intel hex file into {address: byte}."""
    data = {}
    base = 0
    with open(path, "r", encoding="ascii", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line.startswith(":") or len(line) < 11:
                continue
            count = int(line[1:3], 16)
            addr = int(line[3:7], 16)
            rtype = int(line[7:9], 16)
            payload = bytes.fromhex(line[9:9 + 2 * count])
            if rtype == 4:
                base = int.from_bytes(payload, "big") << 16
            elif rtype == 2:
                base = int.from_bytes(payload, "big") << 4
            elif rtype == 0:
                for i, b in enumerate(payload):
                    data[base + addr + i] = b
    return data


def pic18_code_protected(path):
    """True when a PIC18 (K40/Q family) hex sets CP in CONFIG5L (0x300008 bit0 = 0)."""
    try:
        cfg = read_hex_bytes(path).get(0x300008)
    except (OSError, ValueError):
        return False
    return cfg is not None and not (cfg & 0x01)


def normalize_part(name):
    """16F1939 / pic16f1939 -> PIC16F1939 (AVR, SAM and memory parts unchanged)."""
    n = name.strip().upper()
    if re.match(r"^(10|12|16|18|24|32)[A-Z]", n):
        n = "PIC" + n
    elif re.match(r"^(30|33)[A-Z]", n):
        n = "DSPIC" + n
    return n.replace("DSPIC", "dsPIC")


def compile_device_files(entries):
    """[(relative path, compiled regex)] from the device_files setting; bad entries skipped."""
    result = []
    for entry in entries or []:
        try:
            rel = os.path.normpath(entry["file"])
            result.append((rel, re.compile(entry["pattern"], re.I | re.M)))
        except (KeyError, TypeError, re.error):
            continue
    return result


def part_from_hex(hex_path, device_files, max_up=6):
    """Find the processor of a hex file from the project files around it.

    Walks from the hex folder upwards (max_up folders) and returns (part, source
    file) for the first file of device_files whose pattern matches.
    """
    folder = os.path.dirname(os.path.abspath(hex_path))
    for _ in range(max_up):
        for rel, pattern in device_files:
            path = os.path.join(folder, rel)
            if os.path.isfile(path):
                try:
                    with open(path, "r", encoding="utf-8", errors="replace") as fh:
                        match = pattern.search(fh.read())
                except OSError:
                    match = None
                if match:
                    return normalize_part(match.group(1)), path
        parent = os.path.dirname(folder)
        if parent == folder:
            break
        folder = parent
    return None, None


def load_settings():
    settings = dict(DEFAULT_SETTINGS)
    path = SETTINGS_FILE
    migrated = not os.path.isfile(path) and os.path.isfile(OLD_SETTINGS_FILE)
    if migrated:
        path = OLD_SETTINGS_FILE
    try:
        with open(path, "r", encoding="utf-8") as fh:
            loaded = json.load(fh)
        if migrated:
            # versions up to 1.0.4 were Turkish only
            loaded.setdefault("language", "tr")
        settings.update(loaded)
    except (OSError, ValueError):
        pass
    return settings


def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as fh:
            json.dump(settings, fh, indent=2, ensure_ascii=False)
    except OSError:
        pass


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        set_language(self.settings.get("language", "en"))
        self.geometry("900x700")
        try:
            # default= also gives the icon to the About window and dialogs
            self.iconbitmap(default=ICON_ICO)
        except tk.TclError:
            pass
        self.minsize(760, 560)

        self.devices = []
        self.process = None
        self._prog = None       # progress state of the running ipecmd operation
        self._quick_finish = True
        self.out_queue = queue.Queue()
        self.busy = False
        self.stop_requested = False
        self.body = None

        self._build_vars()
        self._build_menu()
        self._build_ui()
        self._init_ipecmd()
        self._poll_id = self.after(100, self._poll_output)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # -- variables ----------------------------------------------------------
    def _build_vars(self):
        s = self.settings
        self.v_language = tk.StringVar(value=s.get("language", "en"))
        self.v_ipecmd = tk.StringVar(value=s["ipecmd"])
        self.v_part = tk.StringVar(value=s["part"])
        self.v_tool = tk.StringVar(value=s["tool"])
        self.v_serial = tk.StringVar(value=s["serial"])
        self.v_hex = tk.StringVar(value=s["hex"])
        self.v_power = tk.BooleanVar(value=s["power_target"])
        self.v_voltage = tk.StringVar(value=s["voltage"])
        self.v_verify = tk.BooleanVar(value=s["verify_after_program"])
        self.v_verify_id = tk.BooleanVar(value=s["verify_id"])
        self.v_release = tk.BooleanVar(value=s["release_reset"])
        self.v_lvp = tk.BooleanVar(value=s["lvp"])
        self.v_keep_ee = tk.BooleanVar(value=s["preserve_eeprom"])
        self.v_vdd_first = tk.BooleanVar(value=s["vdd_first"])
        self.v_quick = tk.BooleanVar(value=s["quick_finish"])
        self.v_avr_if = tk.StringVar(value=s["avr_interface"])
        self.v_status = tk.StringVar(value=t("status_ready"))
        self._status_text = msg("status_ready")
        self.log_entries = []
        self.v_family = tk.StringVar(value="")
        self.v_part.trace_add("write", lambda *_: self._on_part_changed())

    # -- menu ---------------------------------------------------------------
    def _build_menu(self):
        self.title(f"{t('app_name')} {APP_VERSION}")
        menubar = tk.Menu(self)
        m_file = tk.Menu(menubar, tearoff=False)
        m_file.add_command(label=t("menu_exit"), command=self._on_close)
        menubar.add_cascade(label=t("menu_file"), menu=m_file)
        m_lang = tk.Menu(menubar, tearoff=False)
        for code, name in LANGUAGES:
            m_lang.add_radiobutton(label=name, value=code, variable=self.v_language,
                                   command=self._on_language_changed)
        menubar.add_cascade(label=t("menu_language"), menu=m_lang)
        m_help = tk.Menu(menubar, tearoff=False)
        m_help.add_command(label=t("menu_about"), command=self.show_about)
        menubar.add_cascade(label=t("menu_help"), menu=m_help)
        self.configure(menu=menubar)

    # -- layout -------------------------------------------------------------
    def _build_ui(self):
        pad = {"padx": 6, "pady": 4}
        self.body = ttk.Frame(self)
        self.body.pack(fill="both", expand=True)
        main = ttk.Frame(self.body, padding=8)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)

        # ipecmd
        f_ipe = ttk.LabelFrame(main, text=t("frame_ipecmd"))
        f_ipe.grid(row=0, column=0, sticky="ew", **pad)
        f_ipe.columnconfigure(0, weight=1)
        ttk.Entry(f_ipe, textvariable=self.v_ipecmd).grid(row=0, column=0, sticky="ew", **pad)
        ttk.Button(f_ipe, text=t("btn_browse"), command=self._browse_ipecmd).grid(row=0, column=1, **pad)
        ttk.Button(f_ipe, text=t("btn_find"), command=self._autodetect_ipecmd).grid(row=0, column=2, **pad)

        # device + tool
        f_dev = ttk.LabelFrame(main, text=t("frame_device"))
        f_dev.grid(row=1, column=0, sticky="ew", **pad)
        f_dev.columnconfigure(1, weight=1)
        ttk.Label(f_dev, text=t("lbl_part")).grid(row=0, column=0, sticky="w", **pad)
        self.cb_part = ttk.Combobox(f_dev, textvariable=self.v_part, height=20, values=self.devices)
        self.cb_part.grid(row=0, column=1, sticky="ew", **pad)
        self.cb_part.bind("<KeyRelease>", self._filter_parts)
        self.btn_detect = ttk.Button(f_dev, text=t("btn_detect"), command=self.do_detect_part)
        self.btn_detect.grid(row=0, column=2, **pad)
        ttk.Label(f_dev, textvariable=self.v_family, width=8).grid(row=0, column=3, sticky="w", **pad)

        ttk.Label(f_dev, text=t("lbl_tool")).grid(row=1, column=0, sticky="w", **pad)
        tool_values = [f"{code} - {label}" for code, label in TOOLS]
        self.cb_tool = ttk.Combobox(f_dev, values=tool_values, state="readonly", width=28)
        self.cb_tool.grid(row=1, column=1, sticky="w", **pad)
        for i, (code, _) in enumerate(TOOLS):
            if code == self.v_tool.get():
                self.cb_tool.current(i)
        if self.cb_tool.current() < 0:
            self.cb_tool.current(0)
        self.cb_tool.bind("<<ComboboxSelected>>", self._on_tool_changed)

        ttk.Label(f_dev, text=t("lbl_serial")).grid(row=2, column=0, sticky="w", **pad)
        ttk.Entry(f_dev, textvariable=self.v_serial, width=30).grid(row=2, column=1, sticky="w", **pad)

        ttk.Label(f_dev, text=t("lbl_avr_if")).grid(row=3, column=0, sticky="w", **pad)
        ttk.Combobox(f_dev, textvariable=self.v_avr_if, values=AVR_INTERFACES,
                     state="readonly", width=10).grid(row=3, column=1, sticky="w", **pad)

        # hex
        f_hex = ttk.LabelFrame(main, text=t("frame_hex"))
        f_hex.grid(row=2, column=0, sticky="ew", **pad)
        f_hex.columnconfigure(0, weight=1)
        self.cb_hex = ttk.Combobox(f_hex, textvariable=self.v_hex,
                                   values=self.settings.get("recent_hex", []))
        self.cb_hex.grid(row=0, column=0, sticky="ew", **pad)
        self.cb_hex.bind("<<ComboboxSelected>>", lambda _e: self._part_from_hex())
        self.cb_hex.bind("<FocusOut>", lambda _e: self._part_from_hex())
        ttk.Button(f_hex, text=t("btn_browse"), command=self._browse_hex).grid(row=0, column=1, **pad)

        # options
        f_opt = ttk.LabelFrame(main, text=t("frame_options"))
        f_opt.grid(row=3, column=0, sticky="ew", **pad)
        ttk.Checkbutton(f_opt, text=t("opt_power"), variable=self.v_power).grid(
            row=0, column=0, sticky="w", **pad)
        f_v = ttk.Frame(f_opt)
        f_v.grid(row=0, column=1, sticky="w", **pad)
        ttk.Label(f_v, text=t("lbl_voltage")).pack(side="left")
        ttk.Combobox(f_v, textvariable=self.v_voltage, width=5,
                     values=["5.0", "3.3", "3.0", "2.5", "1.8"]).pack(side="left", padx=4)
        ttk.Label(f_opt, text=t("note_verify")).grid(row=0, column=2, sticky="w", **pad)
        ttk.Checkbutton(f_opt, text=t("opt_verify_id"),
                        variable=self.v_verify_id).grid(row=1, column=0, sticky="w", **pad)
        ttk.Checkbutton(f_opt, text=t("opt_release"), variable=self.v_release).grid(
            row=1, column=1, sticky="w", **pad)
        ttk.Checkbutton(f_opt, text=t("opt_keep_ee"), variable=self.v_keep_ee).grid(
            row=1, column=2, sticky="w", **pad)
        ttk.Checkbutton(f_opt, text=t("opt_lvp"), variable=self.v_lvp).grid(
            row=2, column=0, sticky="w", **pad)
        ttk.Checkbutton(f_opt, text=t("opt_vdd_first"), variable=self.v_vdd_first).grid(
            row=2, column=1, sticky="w", **pad)
        ttk.Checkbutton(f_opt, text=t("opt_quick"), variable=self.v_quick).grid(
            row=2, column=2, sticky="w", **pad)

        # actions
        f_act = ttk.Frame(main)
        f_act.grid(row=4, column=0, sticky="ew", **pad)
        self.action_buttons = []
        for key, cmd in (("btn_read_id", self.do_read_id),
                         ("btn_program", self.do_program),
                         ("btn_verify", self.do_verify),
                         ("btn_read", self.do_read),
                         ("btn_erase", self.do_erase),
                         ("btn_blank", self.do_blank_check),
                         ("btn_checksum", self.do_checksum)):
            b = ttk.Button(f_act, text=t(key), command=cmd)
            b.pack(side="left", padx=3)
            self.action_buttons.append(b)
        self.btn_stop = ttk.Button(f_act, text=t("btn_stop"), command=self.do_stop, state="disabled")
        self.btn_stop.pack(side="right", padx=3)
        ttk.Button(f_act, text=t("btn_clear_log"),
                   command=self.clear_log).pack(side="right", padx=3)

        # log
        f_log = ttk.LabelFrame(main, text=t("frame_log"))
        f_log.grid(row=5, column=0, sticky="nsew", **pad)
        main.rowconfigure(5, weight=1)
        f_log.columnconfigure(0, weight=1)
        f_log.rowconfigure(0, weight=1)
        self.txt = tk.Text(f_log, wrap="word", font=("Consolas", 9), height=12)
        self.txt.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(f_log, command=self.txt.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.txt.configure(yscrollcommand=sb.set)
        self.txt.tag_configure("cmd", foreground="#555555")
        self.txt.tag_configure("ok", foreground="#0a7d14", font=("Consolas", 9, "bold"))
        self.txt.tag_configure("err", foreground="#c0141e", font=("Consolas", 9, "bold"))

        # status bar
        self.progress = ttk.Progressbar(self.body, mode="determinate", value=0)
        self.progress.pack(fill="x", side="bottom")
        ttk.Label(self.body, textvariable=self.v_status, anchor="w", padding=(8, 2)).pack(
            fill="x", side="bottom")

    def _on_language_changed(self):
        code = self.v_language.get()
        if code == _language:
            return
        if self.busy:
            self.v_language.set(_language)
            messagebox.showinfo(t("app_name"), t("msg_busy_language"))
            return
        set_language(code)
        self.settings["language"] = code
        self.body.destroy()
        self._build_menu()
        self._build_ui()
        # rebuild the log from its entries: own messages come out in the new language
        for text, tag in self.log_entries:
            self.txt.insert("end", str(text) + "\n", tag)
        self.txt.see("end")
        self.set_status(self._status_text)
        self._store_settings()

    # -- about --------------------------------------------------------------
    def show_about(self):
        win = tk.Toplevel(self)
        win.title(t("about_title"))
        win.resizable(False, False)
        win.transient(self)
        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)

        head = ttk.Frame(frame)
        head.pack(anchor="w", fill="x")
        try:
            self._about_icon = tk.PhotoImage(file=ICON_PNG).subsample(4)  # 256 -> 64 px
            ttk.Label(head, image=self._about_icon).pack(side="left", padx=(0, 12))
        except tk.TclError:
            pass
        ttk.Label(head, text=t("app_name"), font=("Segoe UI", 14, "bold")).pack(side="left")
        ttk.Label(frame, text=t("about_version", version=APP_VERSION, date=APP_DATE)).pack(
            anchor="w", pady=(0, 8))
        ttk.Label(frame, text=t("about_desc"), wraplength=440, justify="left").pack(
            anchor="w", pady=(0, 10))

        ipe = self.v_ipecmd.get().strip()
        if ipe and os.path.isfile(ipe):
            where = (t("about_ipecmd_local") if os.path.normcase(ipe).startswith(
                os.path.normcase(BUNDLED_IPE_DIR)) else t("about_ipecmd_installed"))
        else:
            where = t("about_ipecmd_none")
        rows = [
            (t("about_author"), APP_AUTHOR),
            (t("about_ipecmd"), where),
            (t("about_devices"), str(len(self.devices))),
            (t("about_runtime"), f"Python {platform.python_version()}, Tk {tk.TkVersion}, "
                                 f"{platform.system()} {platform.release()}"),
        ]
        grid = ttk.Frame(frame)
        grid.pack(anchor="w", fill="x")
        for i, (label, value) in enumerate(rows):
            ttk.Label(grid, text=label + ":").grid(row=i, column=0, sticky="nw", padx=(0, 8), pady=1)
            ttk.Label(grid, text=value, wraplength=320, justify="left").grid(
                row=i, column=1, sticky="w", pady=1)
        i = len(rows)
        ttk.Label(grid, text=t("about_project") + ":").grid(row=i, column=0, sticky="nw",
                                                            padx=(0, 8), pady=1)
        link = tk.Label(grid, text=PROJECT_URL, fg="#0645ad", cursor="hand2")
        link.grid(row=i, column=1, sticky="w", pady=1)
        link.bind("<Button-1>", lambda _e: webbrowser.open(PROJECT_URL))

        ttk.Label(frame, text=t("about_license"), wraplength=440, justify="left",
                  foreground="#555555").pack(anchor="w", pady=(10, 10))
        btn = ttk.Button(frame, text=t("about_close"), command=win.destroy)
        btn.pack(anchor="e")
        btn.focus_set()
        win.bind("<Escape>", lambda _e: win.destroy())
        win.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - win.winfo_width()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - win.winfo_height()) // 3
        win.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        win.grab_set()

    # -- init ---------------------------------------------------------------
    def _init_ipecmd(self):
        local = bundled_ipecmd()
        if local:
            # the portable copy always wins: the saved path belongs to one computer
            self.v_ipecmd.set(local)
            self.log(msg("log_local_ipecmd", path=local))
            self._load_devices()
        elif os.path.isfile(self.v_ipecmd.get()):
            self._load_devices()
        else:
            self._autodetect_ipecmd(quiet=True)
        self._on_part_changed()

    def _autodetect_ipecmd(self, quiet=False):
        candidates = find_ipecmd_candidates()
        if candidates:
            self.v_ipecmd.set(candidates[0])
            self.log(msg("log_ipecmd_found", path=candidates[0]))
            self._load_devices()
        elif not quiet:
            messagebox.showwarning(t("app_name"), t("msg_ipecmd_missing"))
        else:
            self.log(msg("log_ipecmd_missing"), "err")

    def _load_devices(self):
        self.devices = scan_devices(self.v_ipecmd.get())
        self.cb_part["values"] = self.devices
        families = {}
        for d in self.devices:
            fam = device_family(d)  # "" = other, named in the current language when shown
            families[fam] = families.get(fam, 0) + 1
        summary = Lazy(lambda: ", ".join(
            f"{k or t('family_other')} {v}" for k, v in sorted(families.items(), key=lambda kv: kv[0] or "~")))
        self.log(msg("log_devices", count=len(self.devices), summary=summary))
        if not any(device_family(d) == "PIC32" for d in self.devices):
            suffix = "log_no_pic32_local" if bundled_ipecmd() else "log_no_pic32_installed"
            self.log(Lazy(lambda: t("log_no_pic32") + t(suffix)))

    # -- events -------------------------------------------------------------
    def _on_part_changed(self):
        fam = device_family(self.v_part.get())
        self.v_family.set(fam)

    def _filter_parts(self, event):
        if event.keysym in ("Up", "Down", "Return", "Escape"):
            return
        text = self.v_part.get().strip().upper()
        if not text:
            self.cb_part["values"] = self.devices
            return
        self.cb_part["values"] = [d for d in self.devices if text in d][:400]

    def _on_tool_changed(self, _event=None):
        self.v_tool.set(TOOLS[self.cb_tool.current()][0])

    def _browse_ipecmd(self):
        path = filedialog.askopenfilename(title=t("dlg_ipecmd"),
                                          filetypes=[("ipecmd", "ipecmd.exe ipecmd.jar")])
        if path:
            self.v_ipecmd.set(os.path.normpath(path))
            self._load_devices()

    def _browse_hex(self):
        start = os.path.dirname(self.v_hex.get()) if self.v_hex.get() else SCRIPT_DIR
        path = filedialog.askopenfilename(title=t("dlg_hex"), initialdir=start,
                                          filetypes=[("Hex", "*.hex"), (t("dlg_all_files"), "*.*")])
        if path:
            self.v_hex.set(os.path.normpath(path))
            self._part_from_hex()

    def _part_from_hex(self):
        """Fill the processor from the project files around the selected hex."""
        path = self.v_hex.get().strip().strip('"')
        if not path or not os.path.isfile(path) or path == getattr(self, "_last_hex_scan", None):
            return
        self._last_hex_scan = path
        part, source = part_from_hex(path, compile_device_files(self.settings.get("device_files")))
        if not part:
            self.log(msg("log_hex_part_unknown"))
            return
        if part.upper() != self.v_part.get().strip().upper():
            self.v_part.set(part)
            self.log(msg("log_hex_part", part=part, source=source), "ok")
        else:
            self.log(msg("log_hex_part_same", part=part))

    def _remember_part(self, part):
        recent = [p for p in self.settings.get("recent_parts", []) if p.upper() != part.upper()]
        recent.insert(0, part)
        self.settings["recent_parts"] = recent[:10]

    def _remember_hex(self, path):
        recent = [p for p in self.settings.get("recent_hex", []) if p != path]
        recent.insert(0, path)
        self.settings["recent_hex"] = recent[:15]
        self.cb_hex["values"] = self.settings["recent_hex"]

    # -- logging ------------------------------------------------------------
    def log(self, text, tag=None):
        """Append a line; text is a str (ipecmd output) or a Lazy (own message)."""
        self.log_entries.append((text, tag))
        self.txt.insert("end", str(text) + "\n", tag)
        self.txt.see("end")

    def clear_log(self):
        self.log_entries = []
        self.txt.delete("1.0", "end")

    def set_status(self, text):
        self._status_text = text
        self.v_status.set(str(text))

    # -- command building ---------------------------------------------------
    def _base_args(self, part=None):
        """Common arguments: part, tool, power and interface options. None on error.

        With part given the part checks are skipped; part="" leaves -P out (board
        detection adds it per try).
        """
        ipe = self.v_ipecmd.get().strip()
        prefix = ipecmd_command(ipe) if os.path.isfile(ipe) else None
        if not prefix:
            messagebox.showerror(t("app_name"), t("msg_bad_ipecmd"))
            return None
        if part is None:
            part = self.v_part.get().strip()
            if not part:
                messagebox.showerror(t("app_name"), t("msg_select_part"))
                return None
            if self.devices and part.upper() not in self.devices:
                if not messagebox.askyesno(t("app_name"), t("msg_part_not_installed", part=part)):
                    return None
        args = prefix + (["-P" + part_argument(part)] if part else [])
        serial = self.v_serial.get().strip()
        args.append("-TS" + serial if serial else "-TP" + self.v_tool.get())
        if self.v_power.get():
            volt = self.v_voltage.get().strip().replace(",", ".")
            try:
                v = float(volt)
            except ValueError:
                messagebox.showerror(t("app_name"), t("msg_bad_voltage"))
                return None
            if not 1.8 <= v <= 5.5:
                messagebox.showerror(t("app_name"), t("msg_voltage_range"))
                return None
            args.append("-W" + volt)
        if self.v_lvp.get():
            args.append("-L")
        if self.v_vdd_first.get():
            args.append("-OD")
        if self.v_release.get():
            args.append("-OL")
        if self.v_avr_if.get():
            args.append("-ORI" + self.v_avr_if.get())
        return args

    def _hex_path(self, must_exist=True):
        path = self.v_hex.get().strip().strip('"')
        if not path:
            messagebox.showerror(t("app_name"), t("msg_select_hex"))
            return None
        if must_exist and not os.path.isfile(path):
            messagebox.showerror(t("app_name"), t("msg_hex_missing", path=path))
            return None
        return path

    def _confirm(self, action, extra=""):
        part = self.v_part.get().strip()
        tool = self.cb_tool.get()
        msg = f"{action}\n\n{t('confirm_part')}: {part}\n{t('confirm_tool')}: {tool}"
        if self.v_power.get():
            msg += "\n" + t("confirm_power_tool", volt=self.v_voltage.get())
        else:
            msg += "\n" + t("confirm_power_ext")
        if extra:
            msg += "\n" + extra
        return messagebox.askyesno(t("app_name"), msg + "\n\n" + t("confirm_continue"),
                                   icon="warning")

    # -- actions ------------------------------------------------------------
    def do_read_id(self):
        args = self._base_args()
        if args:
            self._run(args + ["-I"], msg("op_read_id"))

    def do_program(self):
        args = self._base_args()
        hex_path = self._hex_path()
        if not args or not hex_path:
            return
        if not self._confirm(t("confirm_program"), f"Hex: {hex_path}"):
            return
        self._remember_hex(hex_path)
        # -M already programs and verifies; a separate -Y fails on code-protected parts
        args += ["-F" + hex_path, "-M"]
        if self.v_verify_id.get():
            args.append("-OV")
        if self.v_keep_ee.get():
            args.append("-Z")
        self._run(args, msg("op_program"))

    def do_verify(self):
        args = self._base_args()
        hex_path = self._hex_path()
        if not args or not hex_path:
            return
        if pic18_code_protected(hex_path) and not messagebox.askyesno(
                t("app_name"), t("msg_verify_cp")):
            return
        self._run(args + ["-F" + hex_path, "-Y"], msg("op_verify"))

    def do_read(self):
        args = self._base_args()
        if not args:
            return
        default = time.strftime("read_%Y%m%d_%H%M%S.hex")
        path = filedialog.asksaveasfilename(title=t("dlg_save_read"), defaultextension=".hex",
                                            initialfile=default, filetypes=[("Hex", "*.hex")])
        if path:
            self._run(args + ["-GF" + os.path.normpath(path)], msg("op_read"))

    def do_erase(self):
        args = self._base_args()
        if args and self._confirm(t("confirm_erase")):
            self._run(args + ["-E"], msg("op_erase"))

    def do_blank_check(self):
        args = self._base_args()
        if args:
            self._run(args + ["-C"], msg("op_blank"))

    def do_checksum(self):
        args = self._base_args()
        hex_path = self._hex_path()
        if args and hex_path:
            self._run(args + ["-F" + hex_path, "-K"], msg("op_checksum"))

    def do_detect_part(self):
        """Find the device on the board (see the board detection notes above)."""
        if self.busy:
            return
        args = self._base_args(part="")
        if not args:
            return
        candidates = []
        for p in ([self.v_part.get()] + self.settings.get("recent_parts", [])
                  + self.settings.get("known_parts", [])):
            p = normalize_part(p).upper() if p.strip() else ""
            if p and p not in candidates and (not self.devices or p in self.devices):
                candidates.append(p)
        self._store_settings()
        title = msg("op_detect")
        stamp = time.strftime('%H:%M:%S')
        self.log(Lazy(lambda: f"\n=== {title} ({stamp}) ==="), "cmd")
        self._set_busy(True, msg("status_detecting"))
        job = {"title": title, "candidates": candidates, "base": args,
               "ipecmd": self.v_ipecmd.get().strip(), "tool": self.v_tool.get(),
               "devices": list(self.devices)}
        threading.Thread(target=self._detect_worker, args=(job, False), daemon=True).start()

    @staticmethod
    def _detect_plan(job, full):
        """Ordered [(device to try, group parts)]: candidate groups, then (full) the rest.

        The rest goes like pk2cmd's search order: groups that never raise MCLR to a
        high programming voltage first, then the high-voltage groups, larger first.
        """
        scripts_xml = find_scripts_xml(job["ipecmd"], job["tool"])
        groups = load_detect_groups(scripts_xml) if scripts_xml else {}
        installed = set(job["devices"]) if job["devices"] else set(groups)
        members = {}
        for part, (key, _hv) in groups.items():
            if part in installed:
                members.setdefault(key, []).append(part)
        plan, used = [], set()
        for p in job["candidates"]:
            key = groups.get(p, (None,))[0]
            if key is None:
                plan.append((p, [p]))
            elif key not in used:
                used.add(key)
                plan.append((p, sorted(members.get(key, [p]))))
        if full:
            # the candidate groups were tried in the first pass
            plan = []
            rest = [k for k in members if k not in used]
            hv = {k: any(groups[p][1] for p in members[k]) for k in rest}
            rest.sort(key=lambda k: (hv[k], -len(members[k])))
            for k in rest:
                parts = sorted(members[k])
                plan.append((parts[0], parts))
        return plan, bool(groups)

    def _detect_worker(self, job, full):
        start = time.time()
        title = job["title"]
        try:
            plan, have_groups = self._detect_plan(job, full)
            device_ids = load_device_ids(job["ipecmd"])
        except (OSError, ValueError) as exc:
            self.out_queue.put(("line", msg("log_cannot_run", error=exc)))
            self.out_queue.put(("done", (title, 1, time.time() - start)))
            return
        if not have_groups:
            self.out_queue.put(("line", msg("log_no_groups")))
        if full:
            self.out_queue.put(("line", msg("log_full_scan", count=len(plan),
                                          minutes=max(1, round(len(plan) * DETECT_TRY_SECS
                                                               / 60)))))
        elif plan:
            self.out_queue.put(("line", msg("log_detect_list",
                                          parts=", ".join(p for p, _ in plan),
                                          secs=DETECT_TRY_SECS)))
        found = None
        for i, (part, parts) in enumerate(plan, 1):
            if self.stop_requested:
                break
            self.out_queue.put(("line", msg("log_trying_group", part=part, count=len(parts),
                                          index=i, total=len(plan))))
            args = job["base"] + ["-P" + part_argument(part), "-I"]
            # only the ID answer is needed: stop ipecmd at it, success or not
            code, lines = self._exec(args, echo=False, stop_on=DETECT_STOP)
            text = "\n".join(lines)
            match = re.search(r"Target device (\S+) found", text, re.I)
            if match:
                found = normalize_part(match.group(1)).upper()
                break
            if "programmer not found" in text.lower():
                self.out_queue.put(("line", "Programmer not found."))
                self.out_queue.put(("done", (title, 9, time.time() - start)))
                return
            match = re.search(r"Target Device ID \((0x[0-9A-Fa-f]+)\)", text)
            raw = int(match.group(1), 16) if match else 0
            if raw:
                hits = match_device_id(raw, parts, device_ids)
                if hits:
                    found = hits[0]
                    self.out_queue.put(("line", msg("log_id_read", id=f"0x{raw:X}",
                                                  parts=", ".join(hits[:6]))))
                    break
                self.out_queue.put(("line", msg("log_id_unknown", id=f"0x{raw:X}")))
            else:
                self.out_queue.put(("line", msg("log_no_answer_group")))
        if found:
            self.out_queue.put(("detected", found))
            self.out_queue.put(("done", (title, 0, time.time() - start)))
        elif not full and not self.stop_requested:
            self.out_queue.put(("ask_full", job))
        else:
            self.out_queue.put(("line", msg("log_none_matched")))
            self.out_queue.put(("done", (title, 1, time.time() - start)))

    def do_stop(self):
        self.stop_requested = True
        if self.process and self.process.poll() is None:
            self.process.kill()
            self.log(msg("log_stopped"), "err")

    # -- process handling ---------------------------------------------------
    def _set_busy(self, busy, status=None, phases=None, full=False):
        """phases: title of an ipecmd operation whose progress follows its output
        (determinate bar); otherwise a busy bar. full: leave the bar full when idle."""
        self.busy = busy
        state = "disabled" if busy else "normal"
        for b in self.action_buttons + [self.btn_detect]:
            b.configure(state=state)
        if busy:
            self.stop_requested = False
        self.btn_stop.configure(state="normal" if busy else "disabled")
        self.progress.stop()
        self._prog = None
        if busy and phases is not None:
            self.progress.configure(mode="determinate", value=0)
            self._prog = {"title": phases, "floor": 0, "since": time.time(),
                          "phase": "phase_start", "pct": -1,
                          # quick finish skips the shutdown phase: stretch the marks
                          "scale": 100 / PROGRESS_STEPS[0][1] if self._quick_finish else 1}
        elif busy:
            self.progress.configure(mode="indeterminate")
            self.progress.start(12)
        else:
            # an idle indeterminate bar still shows its block; show an empty bar
            self.progress.configure(mode="determinate", value=100 if full else 0)
        if status:
            self.set_status(status)
        if self._prog:
            self._tick_progress()

    def _progress_line(self, line):
        """Move the progress bar to the phase that an ipecmd output line starts."""
        if not self._prog:
            return
        for pattern, pct, phase in PROGRESS_STEPS:
            if pattern.search(line):
                if pct > self._prog["floor"]:
                    self._prog.update(floor=pct, since=time.time(), phase=phase)
                return

    def _tick_progress(self):
        """Creep toward the next mark so the bar keeps moving inside a phase."""
        prog = self._prog
        if not prog:
            return
        floor = prog["floor"]
        ceil = next((m for m in PROGRESS_MARKS if m > floor), PROGRESS_LAST)
        elapsed = time.time() - prog["since"]
        value = ceil - (ceil - floor) * math.exp(-elapsed / PROGRESS_TAU)
        value = min(value * prog["scale"], PROGRESS_LAST)
        self.progress.configure(value=value)
        pct = int(value)
        if pct != prog["pct"]:
            prog["pct"] = pct
            self.set_status(msg("status_phase", title=prog["title"],
                                phase=msg(prog["phase"]), pct=pct))

    def _run(self, args, title):
        if self.busy:
            return
        self._store_settings()
        os.makedirs(WORK_DIR, exist_ok=True)
        shown = " ".join(f'"{a}"' if " " in a else a for a in args)
        stamp = time.strftime('%H:%M:%S')
        self.log(Lazy(lambda: f"\n=== {title} ({stamp}) ==="), "cmd")
        self.log(shown, "cmd")
        self._set_busy(True, msg("status_running", title=title), phases=title)
        threading.Thread(target=self._worker, args=(args, title), daemon=True).start()

    def _exec(self, args, echo=True, stop_on=None):
        """Run ipecmd, optionally streaming its lines to the log. Returns (code, lines).
        stop_on: regex; ipecmd is closed at the first matching line (code 0)."""
        lines = []
        try:
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            env = dict(os.environ)
            env["JAVA_TOOL_OPTIONS"] = JAVA_LOCALE_OPTIONS
            self.process = subprocess.Popen(args, cwd=WORK_DIR, stdout=subprocess.PIPE,
                                            stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                            creationflags=flags, env=env)
            for raw in self.process.stdout:
                line = raw.decode("cp1254", errors="replace").rstrip()
                if line and not line.startswith("Picked up JAVA_TOOL_OPTIONS"):
                    lines.append(line)
                    if echo:
                        self.out_queue.put(("line", line))
                    if stop_on is not None and stop_on.search(line):
                        self.process.kill()
                        self.process.wait()
                        return 0, lines
                    if self._quick_finish and line.startswith("Operation Succeeded"):
                        # The work is done here; ipecmd still needs about 9 s to
                        # shut down. A failure is left to finish, for its exit code.
                        self.process.kill()
                        self.process.wait()
                        return 0, lines
            code = self.process.wait()
        except OSError as exc:
            self.out_queue.put(("line", msg("log_cannot_run", error=exc)))
            code = -1
        return code, lines

    def _worker(self, args, title):
        start = time.time()
        code, lines = self._exec(args)
        for line in lines:
            match = re.search(r"Target device (\S+) found", line, re.I)
            if match:
                self.out_queue.put(("seen", normalize_part(match.group(1))))
        self.out_queue.put(("done", (title, code, time.time() - start)))

    def _poll_output(self):
        try:
            while True:
                kind, data = self.out_queue.get_nowait()
                if kind == "line":
                    tag = None
                    low = str(data).lower()
                    if "complete" in low or "succeeded" in low or "passed" in low:
                        tag = "ok"
                    elif "error" in low or "failed" in low or "fail" in low:
                        tag = "err"
                    self.log(data, tag)
                    self._progress_line(str(data))
                    if "invalid device id" in low and "(0x0)" in low:
                        self.log(msg("log_no_response"), "err")
                elif kind == "seen":
                    self._remember_part(data)
                elif kind == "ask_full":
                    self.log(msg("log_candidates_failed"))
                    if messagebox.askyesno(t("app_name"), t("msg_full_scan"), icon="warning"):
                        threading.Thread(target=self._detect_worker, args=(data, True),
                                         daemon=True).start()
                    else:
                        self.log(msg("log_none_matched"))
                        self._set_busy(False, msg("status_failed", title=data["title"], code=1))
                elif kind == "detected":
                    self.v_part.set(data)
                    self._remember_part(data)
                    self.log(msg("log_detected", part=data), "ok")
                else:
                    title, code, secs = data
                    if code == 0:
                        self.log(msg("log_done", title=title, secs=secs), "ok")
                        self._set_busy(False, msg("status_done", title=title),
                                       full=self._prog is not None)
                    else:
                        self.log(msg("log_failed", title=title, code=code, secs=secs), "err")
                        if code in EXIT_HINTS:
                            self.log(msg(EXIT_HINTS[code]), "err")
                        self._set_busy(False, msg("status_failed", title=title, code=code))
                    self.process = None
        except queue.Empty:
            pass
        self._tick_progress()
        self._poll_id = self.after(100, self._poll_output)

    # -- settings -----------------------------------------------------------
    def _store_settings(self):
        s = self.settings
        s["language"] = _language
        s["ipecmd"] = self.v_ipecmd.get().strip()
        s["part"] = self.v_part.get().strip()
        s["tool"] = self.v_tool.get()
        s["serial"] = self.v_serial.get().strip()
        s["hex"] = self.v_hex.get().strip()
        s["power_target"] = self.v_power.get()
        s["voltage"] = self.v_voltage.get().strip()
        s["verify_after_program"] = self.v_verify.get()
        s["verify_id"] = self.v_verify_id.get()
        s["release_reset"] = self.v_release.get()
        s["lvp"] = self.v_lvp.get()
        s["preserve_eeprom"] = self.v_keep_ee.get()
        s["vdd_first"] = self.v_vdd_first.get()
        s["quick_finish"] = self.v_quick.get()
        # read here, on the GUI thread; the worker threads only read the bool
        self._quick_finish = s["quick_finish"]
        s["avr_interface"] = self.v_avr_if.get()
        save_settings(s)

    def _on_close(self):
        if self.busy and not messagebox.askyesno(t("app_name"), t("msg_busy_exit")):
            return
        self.do_stop()
        self._store_settings()
        self.after_cancel(self._poll_id)
        self.destroy()


def set_app_user_model_id():
    """Give the process its own taskbar identity.

    Without it Windows groups the window under pythonw.exe and shows the
    Python icon in the taskbar instead of the window icon.
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "bemelab.PICkit4Programmer")
    except (AttributeError, OSError):
        pass


def main():
    set_app_user_model_id()
    App().mainloop()


if __name__ == "__main__":
    main()
