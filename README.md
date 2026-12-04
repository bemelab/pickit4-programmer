# PICkit4 Programmer

Last update: 04.12.2026 · Version 1.0.5

A desktop programming front end for the Microchip **PICkit 4** (and PICkit 3, Snap, ICD 3/4, PKOB4, REAL ICE), written in Python / Tkinter. The back end is the MPLAB IPE command line (`ipecmd`). That gives you the PICkit4 and every device family that has a device pack (DFP): PIC10/12/16/18, PIC24, dsPIC, **PIC32**, AVR and SAM.

The user interface is available in English and Turkish (menu **Language**).

## Requirements

- Windows 64-bit, Python 3.10+ (with Tkinter)
- `ipecmd`: either the portable copy in the program folder (**`ipe\`**, no MPLAB X needed) or an installed MPLAB X / IPE. When `ipe\` exists it is always used.
- The device pack of the family you program. The packs found are counted in the log at start-up.
  If PIC32, PIC24 or dsPIC devices are missing, install their packs in MPLAB X → *Tools → Packs* (`PIC32MX_DFP`, `PIC32MZ-EF_DFP`, `PIC24F-GA-GB_DFP`, `dsPIC33E-GM-GP-MC-MU_DFP` …), then rebuild `ipe\`.

## Portable copy (computer without MPLAB X)

`ipe\` is not in the repository (~1.1 GB, Microchip license). Build it once on a computer that has MPLAB X:

```powershell
python -I prepare_ipe.py
```

It finds the newest MPLAB X under `Program Files` by itself. To use another installation, give its folder:

```powershell
python -I prepare_ipe.py --mplab "<MPLAB X folder>"
```

for example `--mplab "C:\Program Files\Microchip\MPLABX\vX.YY"`.

The script copies only what `ipecmd` needs from the installed MPLAB X:
- IPE and the MPLAB libraries it uses
- the Java runtime shipped with MPLAB X
- the PICkit4 tool pack (`--all-tools` adds Snap / ICD4 / PKOB4 …)
- every device pack, without the compiler folders (`xc8`, `xc16` …)
- the Microchip WinUSB driver

Then copy the whole program folder (`ipe\` included) to a USB stick or network share and put it on the other computer.

On the new computer:
1. Python 3.10+ must be installed.
2. If Windows does not recognize the PICkit4 (no "Microchip WinUSB Device" in Device Manager), run **`Install_Driver.bat`**. It asks for administrator rights. Then unplug the PICkit4 and plug it in again.
3. Start it with `PICkit4.bat`. The log should say "Using the local ipecmd".

`ipecmd` computes its pack folder from its own location (`ipe\mplab_platform\mplab_ipe\ipecmd.jar` → `ipe\packs`). Checked on the development computer: after changing the version of a pack only in `ipe\packs`, "DFP Version Used" showed that version. A PIC18 board was also read and programmed through the portable copy (03.12.2026). It has not yet been tried on a computer that never had MPLAB X.

## Running

Double-click `PICkit4.bat`, or:

```powershell
python -I pickit4_programmer.py
```

## Usage

1. **Device**: usually you do not have to select it by hand:
   - **From the hex:** when a hex is selected, its folder and up to five folders above it are searched for a project file that names the device, and the device is filled in. Recognized files and lines (`<device>` is for example `16F1939` or `PIC16F1939`):
     - `settings.ini` with a line `deviceid:<device>`
     - `Araclar\yukleyici_ayar.py` with a line `PARCA = "<device>"` or `PART = "<device>"`
     - `Araclar\build_ayar.py` with a line `deviceid:<device>`

     If none is found, select the device by hand or use *Detect on board*.
   - **Detect on board:** the selected device, the recently found ones and the known devices (`settings.json` → `known_parts`; default `["PIC18F65K40", "PIC18F6310"]`, replace them with the devices you use, for example `["PIC16F1939", "PIC18F45K22"]`) are tried one by one with an ID read; the one reported as "found" is selected (~18 s per try). `ipecmd` does not show the real device ID when it is given the wrong device, so scanning the whole list is not practical. Select a device that is not in the list by hand once; after a successful ID read it is added to the recent devices.
   - **By hand:** from the list, which filters as you type (e.g. `PIC16F1939`, `PIC32MX795F512L`).
2. **Programmer**: default `PK4 - PICkit 4`. If more than one PICkit is connected, enter the serial number.
3. **Hex file**: select it; the last 15 files stay in the list.
4. **Options**: power the target from the PICkit (on by default, 3.0 V; 1.8–5.5 V), check the device ID before writing (`-OV`, on by default), release from reset, preserve EEPROM, LVP, VDD first, AVR/SAM interface (UPDI, ISP …).
5. **Buttons**: Read ID · Program · Verify · Read (to hex) · Erase · Blank check · Hex checksum · Stop.

Program and Erase open a confirmation window that shows the device, the programmer and the power setting. The full `ipecmd` command line of every operation is written to the log.

**Menus:**
- **File → Exit**
- **Language → Türkçe / English:** every screen text, confirmation window and log message switches to the selected language; the output of `ipecmd` itself stays in English. The choice is saved in `settings.json`; the default is English. The language cannot be changed while an operation is running.
- **Help → About:** version, author, the `ipecmd` in use (local copy / installed MPLAB X), number of devices, Python / Tk version, project link and the Microchip license note.

## Notes

- `ipecmd` is a Java program: every operation takes 10–20 s. With a Turkish locale it cannot parse `-W3.3` and falls back to the default (3.00 V), so the program starts it with an English locale.
- With a code-protected (CP) hex, Program verifies while writing; a separate Verify fails (exit code 7).
- On the first connection `ipecmd` updates the PICkit4 firmware by itself.
- MPLAB X or IPE holds the PICkit while open; if you see "Programmer not found (code 9)", close them.
- Settings are kept in `settings.json` (not in git). Settings from versions up to 1.0.4 (`ayarlar.json`) are read once.
- Code identifiers and comments are in English. Screen texts are in the `TEXTS` table in English and Turkish; add both languages together when adding a text.

## License

MPLAB IPE, its Java runtime, the device packs and the WinUSB driver belong to Microchip Technology Inc. They are not part of this repository; `prepare_ipe.py` copies them from your own MPLAB X installation.

## History

| Version | Date | Changes |
|---|---|---|
| 1.0.5 | 03.12.2026 | Everything in the repository in English: README, scripts, file names (`pickit4_programmer.py`, `prepare_ipe.py`, `Install_Driver.bat`, `settings.json`, `ipe\driver`). Default language English; old `ayarlar.json` settings are taken over with Turkish kept. |
| 1.0.4 | 03.12.2026 | Turkish / English language option (Language menu, all screen texts and messages; Turkish texts now with Turkish letters). Help → About window. File → Exit. Both languages and the About window checked on screen; board operations unchanged. |
| 1.0.3 | 03.12.2026 | Portable `ipecmd`: `ipe\` (Java + IPE + packs + driver, 1.1 GB); the program uses `ipe\` first and runs Java directly. Driver install script. Hint for "Invalid Device ID (0x0)". Board ID read through the local copy (PIC18F65K40 board, 3.00 V from the PICkit, "Target device PIC18F65K40 found", DFP 1.5.114 from `ipe\packs`), then a code-protected hex programmed (`-M -OV`, 3.00 V): "Programming/Verify complete", "Program Succeeded", ID read again. |
| 1.0.2 | 03.12.2026 | Default power: 3.0 V from the PICkit. Automatic device: from the project files when a hex is selected, and "Detect on board" trying the known devices (tested on a board: not 6310 → 65K40 found, 35.8 s). |
| 1.0.1 | 03.12.2026 | Tested on a board with a PICkit4: a PIC18F65K40 board (3.3 V from the PICkit) programmed and its user ID read back. `ipecmd` runs with an English locale (a 3.3 V request gives 3.25 V instead of 3.00 V). Program no longer sends a separate `-Y`; Verify warns on a code-protected hex; exit code 7 hint. |
| 1.0.0 | 03.12.2026 | First version: `ipecmd` back end, device list from the installed packs, program / verify / read / erase / blank check / checksum. Tested without a board (code 9 handled). |
