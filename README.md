<img src="assets/icon.png" alt="PICkit4 Programmer icon" width="96" align="right">

# PICkit4 Programmer

Last update: 04.12.2026 · Version 1.0.13

A simple desktop GUI for programming Microchip microcontrollers with a **PICkit 4**, written in Python / Tkinter. It also works with the PICkit 3, MPLAB Snap, ICD 3 / ICD 4, PICkit On Board 4 and REAL ICE.

Under the hood it drives the MPLAB IPE command line tool (`ipecmd`), so it supports every device family that has a Microchip device pack: PIC10/12/16/18, PIC24, dsPIC, **PIC32**, AVR and SAM.

Features:
- Program, verify, read to a hex file, erase, blank check, hex checksum, read device ID
- Power the target from the programmer (1.8–5.5 V)
- Finds the device by itself: from the project the hex file belongs to, or by trying devices on the connected board
- Portable: it can carry its own copy of `ipecmd`, so it runs on computers without MPLAB X
- English and Turkish user interface

## Screenshots

Main window: the device was filled in from the MPLAB X project of the selected hex file.

![Main window](docs/images/main_en.png)

| About window | Turkish user interface |
|---|---|
| ![About window](docs/images/about_en.png) | ![Turkish user interface](docs/images/main_tr.png) |

## Requirements

- Windows 64-bit
- Python 3.10 or newer (with Tkinter, included in the standard python.org installer)
- `ipecmd`, from one of:
  - the portable copy in the program folder (`ipe\`, see below), or
  - an installed MPLAB X IDE / MPLAB IPE
- The device pack (DFP) of the family you want to program. The program counts the devices it found in its log at start-up. Missing packs can be installed in MPLAB X under *Tools → Packs* (for example `PIC32MX_DFP`, `PIC24F-GA-GB_DFP`); rebuild the portable copy afterwards.

## Quick start

1. Install MPLAB X (or IPE) and Python.
2. Download or clone this repository.
3. Double-click `PICkit4.bat`, or run:

   ```powershell
   python -I pickit4_programmer.py
   ```

4. Select a hex file, check the device, press **Program**.

## Portable copy (computers without MPLAB X)

The `ipe\` folder is not part of the repository: it is large (about 1.1 GB) and its contents are Microchip's. Build it once on a computer that has MPLAB X:

```powershell
python -I prepare_ipe.py
```

The script finds the newest MPLAB X under `Program Files`. To use another installation, give its folder:

```powershell
python -I prepare_ipe.py --mplab "<MPLAB X folder>"
```

for example `--mplab "C:\Program Files\Microchip\MPLABX\vX.YY"`.

It copies only what `ipecmd` needs:
- MPLAB IPE and the MPLAB libraries it uses
- the Java runtime shipped with MPLAB X
- the PICkit 4 tool pack (`--all-tools` adds Snap, ICD 4, PKOB4 …)
- all installed device packs, without the compiler folders (`xc8`, `xc16` …)
- the Microchip WinUSB driver

Then copy the whole program folder, `ipe\` included, to the other computer. There:
1. Install Python 3.10 or newer.
2. If Windows does not recognize the PICkit 4 (no "Microchip WinUSB Device" in Device Manager), run `Install_Driver.bat`. It asks for administrator rights. Unplug the PICkit and plug it in again.
3. Start `PICkit4.bat`. The log should say "Using the local ipecmd".

When `ipe\` exists, the program always uses it. `ipecmd` locates its device packs relative to its own folder, so the copy uses `ipe\packs` and not the packs of an installed MPLAB X.

## Usage

1. **Device.** Usually filled in for you:
   - **From the hex file:** when you select a hex, the program looks in its folder and up to five folders above it for a project file that names the device. By default it recognizes:
     - an MPLAB X project (`nbproject\configurations.xml`, the `<targetDevice>` entry), so a hex in `dist\default\production\` of an MPLAB X project works directly;
     - a `device.txt` file that contains only the device name, for example `PIC16F1939`.

     You can add your own file formats in `settings.json` (see *Settings*).
   - **Detect on board:** reads the device ID of the connected board and looks it up, similar to the auto-detect of `pk2cmd`:
     - Devices are grouped by how they enter programming mode and read their device ID (taken from the tool pack's `scripts.xml`). When `ipecmd` is given any device of the right group, it reports the real device ID of the board, which is then looked up in the device packs. So one try covers a whole group (for example all PIC18 K40 / K42 / K83 devices).
     - First the groups of the selected device, the recently found ones and `known_parts` are tried. If that fails, the program offers to scan all groups of the installed device packs (about 15 groups, about 10 s each; *Stop* cancels).
     - Like `pk2cmd`, the scan tries the groups that never put a high programming voltage (VPP) on MCLR first and the high-voltage groups last. Still, scan only with a good programming connection; if unsure, select the device by hand and use *Read ID*.
     - The first detection builds the group and ID tables (a few seconds) and caches them.
   - **By hand:** type in the device box; the list filters as you type (for example `PIC16F1939`, `PIC32MX795F512L`).
2. **Programmer.** Default `PK4 - PICkit 4`. With more than one programmer connected, enter the serial number of the one to use.
3. **Hex file.** The last 15 files stay in the list.
4. **Options.** Power the target from the programmer (on by default, 3.0 V), check the device ID before writing (on by default), release from reset when done, preserve EEPROM, low voltage programming (LVP), VDD first, quick finish (on by default, see below), AVR / SAM interface (UPDI, ISP, JTAG, SWD, PDI, TPI).
5. **Buttons.** Read ID · Program · Verify · Read (to hex) · Erase · Blank check · Hex checksum · Stop.

Program and Erase ask for confirmation and show the device, the programmer and the power setting. The full `ipecmd` command line of every operation is written to the log.

During an operation the progress bar and the status bar show its phase (starting `ipecmd`, connecting, device found, erasing, programming, verifying, closing) and a percentage. `ipecmd` reports no percentage of its own, so the bar follows the phases in its output.

**Quick finish.** After printing "Operation Succeeded", `ipecmd` takes about 9 more seconds to shut down. With *Quick finish* on, the program closes `ipecmd` as soon as that line appears. On a PIC18 board with a PICkit 4 this cut Program from about 22 s to 13 s and Read ID from about 18 s to 9.5 s. A failed operation is always left to finish, so its exit code and hint are still shown. If your programmer or device behaves oddly after an operation, turn it off.

**Menus**
- **File → Exit**
- **Language → English / Türkçe.** Changes every screen text, dialog and log message; the output of `ipecmd` itself stays in English. The program starts in English the first time; after that it starts in the language selected last. The language cannot be changed while an operation is running.
- **Help → About.** Version, the `ipecmd` in use (local copy or installed MPLAB X), number of devices, Python / Tk version and the project link.

## Settings

Settings are saved in `settings.json` next to the program (not in git). Most of them are set from the window. Two lists are edited in the file:

```json
{
  "known_parts": ["PIC16F1939", "PIC18F45K22"],
  "device_files": [
    {"file": "nbproject/configurations.xml",
     "pattern": "<targetDevice>\\s*([0-9A-Za-z]+)\\s*</targetDevice>"},
    {"file": "device.txt", "pattern": "^\\s*([0-9A-Za-z]+)\\s*$"},
    {"file": "build/settings.ini", "pattern": "device\\s*=\\s*([0-9A-Za-z]+)"}
  ]
}
```

- `known_parts`: devices tried by *Detect on board*.
- `device_files`: project files that name the device of a hex. `file` is relative to the hex folder or a folder above it; `pattern` is a regular expression (case-insensitive) whose first group is the device name. `16F1939` and `PIC16F1939` are both accepted. The last entry above is only an example of a custom format.

## Notes

- `ipecmd` is a Java program, so every operation takes about 10–15 seconds with *Quick finish* (about 20 s without): about 5 s to load the device database and 4 s to connect to the programmer, before the operation itself.
- On a computer with a non-English locale (for example Turkish), `ipecmd` misreads decimal voltages such as `3.3` and falls back to its default; the program therefore starts it with an English locale.
- With a code-protected hex, **Program** verifies while writing. A separate **Verify** afterwards fails (exit code 7), because a protected device reads back as zeros.
- On the first connection `ipecmd` may update the PICkit 4 firmware.
- MPLAB X or MPLAB IPE keeps the programmer busy while open. If you get "Programmer not found (code 9)", close them.
- If the log shows "Target Device ID (0x0) is an Invalid Device ID", the board does not answer: check the connection (pin 1 is MCLR), the power and the selected device.

## Contributing

Code identifiers and comments are in English. Screen texts are in the `TEXTS` table of `pickit4_programmer.py`, in Turkish and English; add both when you add a text.

## License

MPLAB IPE, its Java runtime, the device packs and the WinUSB driver belong to Microchip Technology Inc. They are not part of this repository; `prepare_ipe.py` copies them from your own MPLAB X installation.

## History

| Version | Date | Changes |
|---|---|---|
| 1.0.13 | 04.12.2026 | *Detect on board* is about twice as fast: every try closes ipecmd as soon as it has the ID answer, also when the try fails (a wrong group used to wait about 9 s for ipecmd to shut down). Tested on a PIC18 board with a PICkit 4: same-group device 9.4 s, wrong device selected 19.6 s (was 37 s), full scan with no known devices 58 s. |
| 1.0.12 | 04.12.2026 | *Quick finish* option (on by default): ipecmd is closed right after "Operation Succeeded" instead of waiting about 9 s for it to shut down. Tested on a PIC18 board with a PICkit 4: Program 22 s → 13 s, Read ID 18 s → 9.5 s, Read to hex file complete, next connection fine. Progress bar scaled for it. Progress bar tested on a board (1.0.11). |
| 1.0.11 | 04.12.2026 | Progress bar for ipecmd operations: it follows the phases in the ipecmd output (starting, connecting, device found, erasing, programming, closing) and the status bar shows the phase and the percentage. Tested with recorded ipecmd output; not yet on a board. |
| 1.0.10 | 04.12.2026 | The taskbar shows the program icon instead of the Python icon (own Windows AppUserModelID). |
| 1.0.9 | 04.12.2026 | Temporary work folder renamed to `%TEMP%\pickit4_programmer` (its caches are rebuilt). |
| 1.0.8 | 04.12.2026 | The program's own log messages and the status bar follow a language change (ipecmd output stays as it is). Program icon (`assets\icon.ico`, `assets\icon.png`) in the title bar, taskbar and About window. |
| 1.0.7 | 04.12.2026 | *Detect on board* reads the board's device ID per programming group (from the tool pack `scripts.xml`) and looks it up in the device packs, like the `pk2cmd` auto-detect; optional scan of all groups, high-voltage groups last. Tested with a simulated `ipecmd`; not yet tested on a board. Empty progress bar when idle. Screenshots in the README. |
| 1.0.6 | 04.12.2026 | Device-from-hex sources are configurable (`device_files`); built in: MPLAB X projects and `device.txt`. `known_parts` empty by default. README rewritten for general use. |
| 1.0.5 | 03.12.2026 | Repository in English: README, scripts and file names (`pickit4_programmer.py`, `prepare_ipe.py`, `Install_Driver.bat`, `settings.json`). English is the default language. |
| 1.0.4 | 03.12.2026 | English / Turkish user interface (Language menu). Help → About window. File → Exit. |
| 1.0.3 | 03.12.2026 | Portable `ipecmd`: `prepare_ipe.py` builds `ipe\` (Java, IPE, packs, driver); the program uses it first. Driver install script. Hint for an unanswering board. Tested: device ID read and a code-protected hex programmed through the portable copy. |
| 1.0.2 | 03.12.2026 | Default target power 3.0 V from the programmer. Automatic device: from project files next to the hex, and *Detect on board*. |
| 1.0.1 | 03.12.2026 | Tested on a PIC18 board with a PICkit 4. `ipecmd` runs with an English locale (fixes the voltage on non-English systems). Program no longer runs a separate verify; Verify warns on a code-protected hex. |
| 1.0.0 | 03.12.2026 | First version: program, verify, read, erase, blank check, checksum; device list from the installed packs. |
