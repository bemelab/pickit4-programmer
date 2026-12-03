# -*- coding: utf-8 -*-
"""PICkit4 Programlayici - Tkinter front end for Microchip MPLAB IPE ipecmd.exe.

Drives PICkit4 (and the other tools ipecmd knows: PICkit3, SNAP, ICD4, PKOB4 ...)
for every device family that has an installed device pack (PIC10/12/16/18,
PIC24, dsPIC, PIC32, AVR ...).

Code identifiers and comments are English / ASCII; screen texts are Turkish.
"""

import glob
import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

APP_NAME = "PICkit4 Programlayici"
APP_VERSION = "1.0.3"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(SCRIPT_DIR, "ayarlar.json")
# Portable ipecmd copy made by hazirla_ipe.py; used first when present
BUNDLED_IPE_DIR = os.path.join(SCRIPT_DIR, "ipe")
WORK_DIR = os.path.join(tempfile.gettempdir(), "pickit4_programlayici")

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

# Exit codes observed from ipecmd, with a Turkish hint for the user
EXIT_HINTS = {
    7: "Dogrulama basarisiz. Hex'te kod korumasi (CP) aciksa programlamadan sonra "
       "okunan icerik 0 gelir; bu durumda ayri dogrulama yapilamaz.",
    9: "Programlayici bulunamadi: PICkit USB'ye takili mi, MPLAB X / IPE acik mi "
       "(aciksa kapatin), seri no dogru mu?",
}

# ipecmd is a Java program; with a Turkish locale it cannot parse "-W3.3" and
# silently falls back to the default VDD. Force an English locale.
JAVA_LOCALE_OPTIONS = "-Duser.language=en -Duser.country=US"

# AVR / SAM interfaces for -ORI
AVR_INTERFACES = ["", "UPDI", "ISP", "JTAG", "SWD", "PDI", "TPI"]

DEFAULT_SETTINGS = {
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
    "avr_interface": "",
    # Parts tried by "Bul" (board auto detection), after the recently found ones.
    # Default list of devices tried by board detection.
    "known_parts": ["PIC18F65K40", "PIC18F6310"],
    "recent_parts": [],
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _version_key(path):
    """Sort key: numbers found in an MPLAB X install path (v6.00 -> (6, 0))."""
    match = re.search(r"[\\/]v(\d+)\.(\d+)", path)
    return (int(match.group(1)), int(match.group(2))) if match else (0, 0)


def bundled_ipecmd():
    """ipecmd.jar of the portable copy in .\\ipe (made by hazirla_ipe.py), or None."""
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
    """18F65K40 / pic18f65k40 -> PIC18F65K40 (AVR, SAM and memory parts unchanged)."""
    n = name.strip().upper()
    if re.match(r"^(10|12|16|18|24|32)[A-Z]", n):
        n = "PIC" + n
    elif re.match(r"^(30|33)[A-Z]", n):
        n = "DSPIC" + n
    return n.replace("DSPIC", "dsPIC")


_PART_PATTERNS = [
    # settings.ini with a line deviceid:<device>
    ("settings.ini", re.compile(r"deviceid\s*:\s*([0-9A-Za-z]+)", re.I)),
    # project loader settings: PARCA = "PIC18F65K40" (or PART = ...)
    (os.path.join("Araclar", "yukleyici_ayar.py"),
     re.compile(r"^\s*(?:PARCA|PART)\s*=\s*[\"']([0-9A-Za-z]+)[\"']", re.M)),
    (os.path.join("Araclar", "build_ayar.py"), re.compile(r"deviceid\s*:\s*([0-9A-Za-z]+)", re.I)),
]


def part_from_hex(hex_path, max_up=6):
    """Find the processor of a hex file from the project files around it.

    Walks from the hex folder upwards and returns (part, source file) for the first
    settings.ini / Araclar\\yukleyici_ayar.py / Araclar\\build_ayar.py naming a device.
    """
    folder = os.path.dirname(os.path.abspath(hex_path))
    for _ in range(max_up):
        for rel, pattern in _PART_PATTERNS:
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
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as fh:
            settings.update(json.load(fh))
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
        self.title(f"{APP_NAME} {APP_VERSION}")
        self.geometry("900x680")
        self.minsize(760, 560)

        self.settings = load_settings()
        self.devices = []
        self.process = None
        self.out_queue = queue.Queue()
        self.busy = False
        self.stop_requested = False

        self._build_vars()
        self._build_ui()
        self._init_ipecmd()
        self.after(100, self._poll_output)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # -- variables ----------------------------------------------------------
    def _build_vars(self):
        s = self.settings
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
        self.v_avr_if = tk.StringVar(value=s["avr_interface"])
        self.v_status = tk.StringVar(value="Hazir")
        self.v_family = tk.StringVar(value="")
        self.v_part.trace_add("write", lambda *_: self._on_part_changed())

    # -- layout -------------------------------------------------------------
    def _build_ui(self):
        pad = {"padx": 6, "pady": 4}
        main = ttk.Frame(self, padding=8)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)

        # ipecmd
        f_ipe = ttk.LabelFrame(main, text="MPLAB IPE (ipecmd.exe)")
        f_ipe.grid(row=0, column=0, sticky="ew", **pad)
        f_ipe.columnconfigure(0, weight=1)
        ttk.Entry(f_ipe, textvariable=self.v_ipecmd).grid(row=0, column=0, sticky="ew", **pad)
        ttk.Button(f_ipe, text="Sec...", command=self._browse_ipecmd).grid(row=0, column=1, **pad)
        ttk.Button(f_ipe, text="Bul", command=self._autodetect_ipecmd).grid(row=0, column=2, **pad)

        # device + tool
        f_dev = ttk.LabelFrame(main, text="Islemci ve programlayici")
        f_dev.grid(row=1, column=0, sticky="ew", **pad)
        f_dev.columnconfigure(1, weight=1)
        ttk.Label(f_dev, text="Islemci:").grid(row=0, column=0, sticky="w", **pad)
        self.cb_part = ttk.Combobox(f_dev, textvariable=self.v_part, height=20)
        self.cb_part.grid(row=0, column=1, sticky="ew", **pad)
        self.cb_part.bind("<KeyRelease>", self._filter_parts)
        self.btn_detect = ttk.Button(f_dev, text="Karttan bul", command=self.do_detect_part)
        self.btn_detect.grid(row=0, column=2, **pad)
        ttk.Label(f_dev, textvariable=self.v_family, width=8).grid(row=0, column=3, sticky="w", **pad)

        ttk.Label(f_dev, text="Programlayici:").grid(row=1, column=0, sticky="w", **pad)
        tool_values = [f"{code} - {label}" for code, label in TOOLS]
        self.cb_tool = ttk.Combobox(f_dev, values=tool_values, state="readonly", width=28)
        self.cb_tool.grid(row=1, column=1, sticky="w", **pad)
        for i, (code, _) in enumerate(TOOLS):
            if code == self.v_tool.get():
                self.cb_tool.current(i)
        if self.cb_tool.current() < 0:
            self.cb_tool.current(0)
        self.cb_tool.bind("<<ComboboxSelected>>", self._on_tool_changed)

        ttk.Label(f_dev, text="Seri no (bos = ilk bulunan):").grid(row=2, column=0, sticky="w", **pad)
        ttk.Entry(f_dev, textvariable=self.v_serial, width=30).grid(row=2, column=1, sticky="w", **pad)

        ttk.Label(f_dev, text="AVR/SAM arayuz:").grid(row=3, column=0, sticky="w", **pad)
        ttk.Combobox(f_dev, textvariable=self.v_avr_if, values=AVR_INTERFACES,
                     state="readonly", width=10).grid(row=3, column=1, sticky="w", **pad)

        # hex
        f_hex = ttk.LabelFrame(main, text="Hex dosyasi")
        f_hex.grid(row=2, column=0, sticky="ew", **pad)
        f_hex.columnconfigure(0, weight=1)
        self.cb_hex = ttk.Combobox(f_hex, textvariable=self.v_hex,
                                   values=self.settings.get("recent_hex", []))
        self.cb_hex.grid(row=0, column=0, sticky="ew", **pad)
        self.cb_hex.bind("<<ComboboxSelected>>", lambda _e: self._part_from_hex())
        self.cb_hex.bind("<FocusOut>", lambda _e: self._part_from_hex())
        ttk.Button(f_hex, text="Sec...", command=self._browse_hex).grid(row=0, column=1, **pad)

        # options
        f_opt = ttk.LabelFrame(main, text="Secenekler")
        f_opt.grid(row=3, column=0, sticky="ew", **pad)
        ttk.Checkbutton(f_opt, text="Karti programlayicidan besle", variable=self.v_power).grid(
            row=0, column=0, sticky="w", **pad)
        f_v = ttk.Frame(f_opt)
        f_v.grid(row=0, column=1, sticky="w", **pad)
        ttk.Label(f_v, text="Gerilim (V):").pack(side="left")
        ttk.Combobox(f_v, textvariable=self.v_voltage, width=5,
                     values=["5.0", "3.3", "3.0", "2.5", "1.8"]).pack(side="left", padx=4)
        ttk.Label(f_opt, text="(Programla yazarken dogrular)").grid(
            row=0, column=2, sticky="w", **pad)
        ttk.Checkbutton(f_opt, text="Yazmadan once cihaz kimligini denetle",
                        variable=self.v_verify_id).grid(row=1, column=0, sticky="w", **pad)
        ttk.Checkbutton(f_opt, text="Bitince reset'ten birak", variable=self.v_release).grid(
            row=1, column=1, sticky="w", **pad)
        ttk.Checkbutton(f_opt, text="EEPROM'u koru", variable=self.v_keep_ee).grid(
            row=1, column=2, sticky="w", **pad)
        ttk.Checkbutton(f_opt, text="Dusuk gerilim programlama (LVP)", variable=self.v_lvp).grid(
            row=2, column=0, sticky="w", **pad)
        ttk.Checkbutton(f_opt, text="Once VDD (VPP yerine)", variable=self.v_vdd_first).grid(
            row=2, column=1, sticky="w", **pad)

        # actions
        f_act = ttk.Frame(main)
        f_act.grid(row=4, column=0, sticky="ew", **pad)
        self.action_buttons = []
        for text, cmd in (("Kimlik oku", self.do_read_id),
                          ("Programla", self.do_program),
                          ("Dogrula", self.do_verify),
                          ("Oku (hex'e)", self.do_read),
                          ("Sil", self.do_erase),
                          ("Bos mu?", self.do_blank_check),
                          ("Hex checksum", self.do_checksum)):
            b = ttk.Button(f_act, text=text, command=cmd)
            b.pack(side="left", padx=3)
            self.action_buttons.append(b)
        self.btn_stop = ttk.Button(f_act, text="Durdur", command=self.do_stop, state="disabled")
        self.btn_stop.pack(side="right", padx=3)
        ttk.Button(f_act, text="Gunlugu temizle",
                   command=lambda: self.txt.delete("1.0", "end")).pack(side="right", padx=3)

        # log
        f_log = ttk.LabelFrame(main, text="Cikti")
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
        self.progress = ttk.Progressbar(self, mode="indeterminate")
        self.progress.pack(fill="x", side="bottom")
        ttk.Label(self, textvariable=self.v_status, anchor="w", padding=(8, 2)).pack(
            fill="x", side="bottom")

    # -- init ---------------------------------------------------------------
    def _init_ipecmd(self):
        local = bundled_ipecmd()
        if local:
            # the portable copy always wins: the saved path belongs to one computer
            self.v_ipecmd.set(local)
            self.log(f"Yerel ipecmd kullaniliyor (MPLAB X gerekmez): {local}")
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
            self.log(f"ipecmd bulundu: {candidates[0]}")
            self._load_devices()
        elif not quiet:
            messagebox.showwarning(APP_NAME, "ipecmd bulunamadi. Program klasorunde ipe\\ yok, "
                                             "MPLAB X / IPE de kurulu degil.")
        else:
            self.log("ipecmd bulunamadi: program klasorunde ipe\\ yok, MPLAB X de kurulu degil. "
                     "MPLAB X olan bir bilgisayarda 'python -I hazirla_ipe.py' ile ipe\\ hazirlayin.",
                     "err")

    def _load_devices(self):
        self.devices = scan_devices(self.v_ipecmd.get())
        self.cb_part["values"] = self.devices
        families = {}
        for d in self.devices:
            fam = device_family(d) or "diger"
            families[fam] = families.get(fam, 0) + 1
        summary = ", ".join(f"{k} {v}" for k, v in sorted(families.items()))
        self.log(f"Kurulu paketlerde {len(self.devices)} islemci: {summary}")
        if not any(device_family(d) == "PIC32" for d in self.devices):
            self.log("Not: PIC32 paketi yok. MPLAB X > Tools > Packs ile PIC32MX_DFP / "
                     "PIC32MZ-EF_DFP ... kurun"
                     + (", sonra 'python -I hazirla_ipe.py' ile ipe\\ yi yenileyin."
                        if bundled_ipecmd() else "; listeye kendiliginden gelir."))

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
        path = filedialog.askopenfilename(title="ipecmd sec",
                                          filetypes=[("ipecmd", "ipecmd.exe ipecmd.jar")])
        if path:
            self.v_ipecmd.set(os.path.normpath(path))
            self._load_devices()

    def _browse_hex(self):
        start = os.path.dirname(self.v_hex.get()) if self.v_hex.get() else SCRIPT_DIR
        path = filedialog.askopenfilename(title="Hex dosyasi sec", initialdir=start,
                                          filetypes=[("Hex", "*.hex"), ("Tumu", "*.*")])
        if path:
            self.v_hex.set(os.path.normpath(path))
            self._part_from_hex()

    def _part_from_hex(self):
        """Fill the processor from the project files around the selected hex."""
        path = self.v_hex.get().strip().strip('"')
        if not path or not os.path.isfile(path) or path == getattr(self, "_last_hex_scan", None):
            return
        self._last_hex_scan = path
        part, source = part_from_hex(path)
        if not part:
            self.log("Hex'in islemcisi proje dosyalarindan bulunamadi; elle secin ya da 'Karttan bul'.")
            return
        if part.upper() != self.v_part.get().strip().upper():
            self.v_part.set(part)
            self.log(f"Islemci hex'ten: {part}  ({source})", "ok")
        else:
            self.log(f"Hex'in islemcisi secili islemciyle ayni: {part}")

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
        self.txt.insert("end", text + "\n", tag)
        self.txt.see("end")

    # -- command building ---------------------------------------------------
    def _base_args(self, part=None):
        """Common arguments: part, tool, power and interface options. None on error.

        With part given (board auto detection) the part checks are skipped.
        """
        ipe = self.v_ipecmd.get().strip()
        prefix = ipecmd_command(ipe) if os.path.isfile(ipe) else None
        if not prefix:
            messagebox.showerror(APP_NAME, "ipecmd yolu gecersiz (ipecmd.jar ise yaninda Java da olmali).")
            return None
        if part is None:
            part = self.v_part.get().strip()
            if not part:
                messagebox.showerror(APP_NAME, "Islemci secin ya da 'Karttan bul'a basin.")
                return None
            if self.devices and part.upper() not in self.devices:
                if not messagebox.askyesno(APP_NAME,
                                           f"'{part}' kurulu paketlerde yok. Yine de denensin mi?"):
                    return None
        args = prefix + ["-P" + part_argument(part)]
        serial = self.v_serial.get().strip()
        args.append("-TS" + serial if serial else "-TP" + self.v_tool.get())
        if self.v_power.get():
            volt = self.v_voltage.get().strip().replace(",", ".")
            try:
                v = float(volt)
            except ValueError:
                messagebox.showerror(APP_NAME, "Gerilim gecersiz.")
                return None
            if not 1.8 <= v <= 5.5:
                messagebox.showerror(APP_NAME, "Gerilim 1.8 - 5.5 V arasinda olmali.")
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
            messagebox.showerror(APP_NAME, "Hex dosyasi secin.")
            return None
        if must_exist and not os.path.isfile(path):
            messagebox.showerror(APP_NAME, f"Hex dosyasi yok:\n{path}")
            return None
        return path

    def _confirm(self, action, extra=""):
        part = self.v_part.get().strip()
        tool = self.cb_tool.get()
        msg = f"{action}\n\nIslemci: {part}\nProgramlayici: {tool}"
        if self.v_power.get():
            msg += f"\nKart beslemesi: programlayicidan {self.v_voltage.get()} V"
        else:
            msg += "\nKart beslemesi: harici"
        if extra:
            msg += "\n" + extra
        return messagebox.askyesno(APP_NAME, msg + "\n\nDevam edilsin mi?", icon="warning")

    # -- actions ------------------------------------------------------------
    def do_read_id(self):
        args = self._base_args()
        if args:
            self._run(args + ["-I"], "Kimlik okuma")

    def do_program(self):
        args = self._base_args()
        hex_path = self._hex_path()
        if not args or not hex_path:
            return
        if not self._confirm("Kart PROGRAMLANACAK (eski icerik silinir).", f"Hex: {hex_path}"):
            return
        self._remember_hex(hex_path)
        # -M already programs and verifies; a separate -Y fails on code-protected parts
        args += ["-F" + hex_path, "-M"]
        if self.v_verify_id.get():
            args.append("-OV")
        if self.v_keep_ee.get():
            args.append("-Z")
        self._run(args, "Programlama")

    def do_verify(self):
        args = self._base_args()
        hex_path = self._hex_path()
        if not args or not hex_path:
            return
        if pic18_code_protected(hex_path) and not messagebox.askyesno(
                APP_NAME, "Bu hex'te kod korumasi (CP) acik: programlanmis kart okunamaz, "
                          "dogrulama basarisiz cikar.\n(Programla zaten yazarken dogrular.)\n\n"
                          "Yine de denensin mi?"):
            return
        self._run(args + ["-F" + hex_path, "-Y"], "Dogrulama")

    def do_read(self):
        args = self._base_args()
        if not args:
            return
        default = time.strftime("okunan_%Y%m%d_%H%M%S.hex")
        path = filedialog.asksaveasfilename(title="Okunan icerigi kaydet", defaultextension=".hex",
                                            initialfile=default, filetypes=[("Hex", "*.hex")])
        if path:
            self._run(args + ["-GF" + os.path.normpath(path)], "Okuma")

    def do_erase(self):
        args = self._base_args()
        if args and self._confirm("Kartin flash'i tamamen SILINECEK."):
            self._run(args + ["-E"], "Silme")

    def do_blank_check(self):
        args = self._base_args()
        if args:
            self._run(args + ["-C"], "Bos denetimi")

    def do_checksum(self):
        args = self._base_args()
        hex_path = self._hex_path()
        if args and hex_path:
            self._run(args + ["-F" + hex_path, "-K"], "Hex checksum")

    def do_detect_part(self):
        """Find the processor on the board by trying candidate parts with -I."""
        if self.busy:
            return
        candidates = []
        for p in ([self.v_part.get()] + self.settings.get("recent_parts", [])
                  + self.settings.get("known_parts", [])):
            p = normalize_part(p) if p.strip() else ""
            if p and p.upper() not in (c.upper() for c in candidates):
                if not self.devices or p.upper() in self.devices:
                    candidates.append(p)
        if not candidates:
            messagebox.showinfo(APP_NAME, "Denenecek islemci yok. Islemciyi bir kez elle secin.")
            return
        jobs = []
        for p in candidates:
            args = self._base_args(part=p)
            if not args:
                return
            jobs.append((p, args + ["-I"]))
        self._store_settings()
        os.makedirs(WORK_DIR, exist_ok=True)
        self.log(f"\n=== Islemci arama ({time.strftime('%H:%M:%S')}) ===", "cmd")
        self.log("Denenecek: " + ", ".join(candidates) + f"  (her biri ~18 sn)", "cmd")
        self._set_busy(True, "Islemci araniyor...")
        threading.Thread(target=self._detect_worker, args=(jobs,), daemon=True).start()

    def _detect_worker(self, jobs):
        start = time.time()
        found = None
        for part, args in jobs:
            if self.stop_requested:
                break
            self.out_queue.put(("line", f"--- {part} deneniyor ---"))
            code, lines = self._exec(args, echo=False)
            text = "\n".join(lines)
            if re.search(r"Target device \S+ found", text, re.I):
                found = part
                for line in lines:
                    if "found" in line.lower() or "revision" in line.lower() or "volt" in line.lower():
                        self.out_queue.put(("line", line))
                break
            if "programmer not found" in text.lower():
                self.out_queue.put(("line", "Programmer not found."))
                code = 9
                self.out_queue.put(("done", ("Islemci arama", code, time.time() - start)))
                return
            self.out_queue.put(("line", f"{part} degil."))
        if found:
            self.out_queue.put(("detected", found))
        else:
            self.out_queue.put(("line", "Bilinen islemcilerden hicbiri degil: islemciyi elle secin "
                                        "(bir kez bulunan sonra listeye eklenir)."))
        self.out_queue.put(("done", ("Islemci arama", 0 if found else 1, time.time() - start)))

    def do_stop(self):
        self.stop_requested = True
        if self.process and self.process.poll() is None:
            self.process.kill()
            self.log("Islem durduruldu.", "err")

    # -- process handling ---------------------------------------------------
    def _set_busy(self, busy, status=None):
        self.busy = busy
        state = "disabled" if busy else "normal"
        for b in self.action_buttons + [self.btn_detect]:
            b.configure(state=state)
        if busy:
            self.stop_requested = False
        self.btn_stop.configure(state="normal" if busy else "disabled")
        if busy:
            self.progress.start(12)
        else:
            self.progress.stop()
        if status:
            self.v_status.set(status)

    def _run(self, args, title):
        if self.busy:
            return
        self._store_settings()
        os.makedirs(WORK_DIR, exist_ok=True)
        shown = " ".join(f'"{a}"' if " " in a else a for a in args)
        self.log(f"\n=== {title} ({time.strftime('%H:%M:%S')}) ===", "cmd")
        self.log(shown, "cmd")
        self._set_busy(True, f"{title} suruyor...")
        threading.Thread(target=self._worker, args=(args, title), daemon=True).start()

    def _exec(self, args, echo=True):
        """Run ipecmd, optionally streaming its lines to the log. Returns (code, lines)."""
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
            code = self.process.wait()
        except OSError as exc:
            self.out_queue.put(("line", f"Calistirilamadi: {exc}"))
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
                    low = data.lower()
                    if "complete" in low or "succeeded" in low or "passed" in low:
                        tag = "ok"
                    elif "error" in low or "failed" in low or "fail" in low:
                        tag = "err"
                    self.log(data, tag)
                    if "invalid device id" in low and "(0x0)" in low:
                        self.log("Kart yanit vermiyor: PICkit-kart baglantisini (pin 1 MCLR), "
                                 "beslemeyi ve secili islemciyi denetleyin.", "err")
                elif kind == "seen":
                    self._remember_part(data)
                elif kind == "detected":
                    self.v_part.set(data)
                    self._remember_part(data)
                    self.log(f"Karttaki islemci: {data}", "ok")
                else:
                    title, code, secs = data
                    if code == 0:
                        self.log(f"{title} TAMAM ({secs:.1f} sn)", "ok")
                        self._set_busy(False, f"{title} tamam")
                    else:
                        self.log(f"{title} BASARISIZ, cikis kodu {code} ({secs:.1f} sn)", "err")
                        if code in EXIT_HINTS:
                            self.log(EXIT_HINTS[code], "err")
                        self._set_busy(False, f"{title} basarisiz (kod {code})")
                    self.process = None
        except queue.Empty:
            pass
        self.after(100, self._poll_output)

    # -- settings -----------------------------------------------------------
    def _store_settings(self):
        s = self.settings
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
        s["avr_interface"] = self.v_avr_if.get()
        save_settings(s)

    def _on_close(self):
        if self.busy and not messagebox.askyesno(APP_NAME, "Islem suruyor. Yine de cikilsin mi?"):
            return
        self.do_stop()
        self._store_settings()
        self.destroy()


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
