# -*- coding: utf-8 -*-
"""Build a portable copy of MPLAB IPE command line (ipecmd) inside this folder.

Copies from an installed MPLAB X into .\\ipe\\ only what ipecmd needs:
  ipe\\mplab_platform\\...   IPE jars and the MPLAB libraries they use
  ipe\\sys\\java\\...        the Java runtime shipped with MPLAB X
  ipe\\packs\\Microchip\\... tool packs (PICkit4 by default) and device packs
                            without compiler folders (xc8, xc16, xc32 ...)
  ipe\\surucu\\              Microchip WinUSB driver for PICkit4 / Snap / ICD4

ipecmd.jar sets the pack folder itself from its own location
(<root>\\mplab_platform\\mplab_ipe\\ipecmd.jar -> <root>\\packs), so the copy uses
ipe\\packs and not the installed MPLAB X packs (checked: a pdsc version changed
only in ipe\\packs shows up in "DFP Version Used").

The folder is not committed to git (size, Microchip license). Copy the whole
program folder, ipe\\ included, to another computer and it runs without MPLAB X.

Usage:  python -I hazirla_ipe.py [--mplab <MPLAB X folder>] [--tum-araclar]
"""

import argparse
import glob
import os
import re
import shutil
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(SCRIPT_DIR, "ipe")

# mplab_platform folders used by ipecmd.jar (manifest Class-Path) and their native libs
PLATFORM_DIRS = ["mplab_ipe", "mplablibs", "mdbcore", "platform", "lib"]
# single files from mplab_platform\ide used by ipecmd.jar
IDE_FILES = [os.path.join("modules", "org-netbeans-api-debugger.jar")]
# device pack sub folders that only the compilers need
DFP_SKIP_DIRS = {"xc8", "xc16", "xc32", "xc-dsc", "include", "templates"}
# tool packs copied by default; --tum-araclar copies every *_TP
DEFAULT_TOOL_PACKS = ["PICkit4_TP"]


def version_key(path):
    match = re.search(r"v(\d+)\.(\d+)", os.path.basename(path))
    return (int(match.group(1)), int(match.group(2))) if match else (0, 0)


def find_mplab():
    roots = [os.environ.get("ProgramFiles", r"C:\Program Files"),
             os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")]
    found = []
    for root in roots:
        found += [p for p in glob.glob(os.path.join(root, "Microchip", "MPLABX", "v*"))
                  if os.path.isfile(os.path.join(p, "mplab_platform", "mplab_ipe", "ipecmd.jar"))]
    return sorted(found, key=version_key, reverse=True)


def folder_size(path):
    total = 0
    for dp, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return total


def copy_tree(src, dst, skip_dirs=None):
    skip = {d.lower() for d in (skip_dirs or ())}

    def ignore(_dir, names):
        return [n for n in names if n.lower() in skip and os.path.isdir(os.path.join(_dir, n))]

    shutil.copytree(src, dst, ignore=ignore if skip else None, dirs_exist_ok=True)


def latest_version_dirs(pack_dir):
    """Version sub folders of a pack (all of them; ipecmd picks the newest)."""
    return [d for d in glob.glob(os.path.join(pack_dir, "*")) if os.path.isdir(d)]


def copy_packs(src_roots, dst_root, all_tools):
    copied = []
    os.makedirs(dst_root, exist_ok=True)
    for src_root in src_roots:
        # pack root files (index.idx catalog) and the small CMSIS 'arm' folder
        for entry in os.listdir(src_root):
            src = os.path.join(src_root, entry)
            dst = os.path.join(dst_root, entry)
            # the MPLAB X install root comes first; a user pack root never overwrites it
            if os.path.isfile(src) and not os.path.exists(dst):
                shutil.copy2(src, dst)
            elif entry.lower() == "arm":
                copy_tree(src, os.path.join(dst_root, entry))
        vendor_dirs = [d for d in glob.glob(os.path.join(src_root, "*"))
                       if os.path.isdir(d) and os.path.basename(d).lower() != "arm"]
        for vendor in vendor_dirs:
            for pack in glob.glob(os.path.join(vendor, "*")):
                name = os.path.basename(pack)
                if not os.path.isdir(pack):
                    continue
                is_tool = name.endswith("_TP")
                if is_tool and not all_tools and name not in DEFAULT_TOOL_PACKS:
                    continue
                if not is_tool and not name.endswith("_DFP"):
                    continue
                dst = os.path.join(dst_root, os.path.basename(vendor), name)
                for ver in latest_version_dirs(pack):
                    copy_tree(ver, os.path.join(dst, os.path.basename(ver)),
                              None if is_tool else DFP_SKIP_DIRS)
                copied.append(name)
                print(f"  paket: {name}")
    return copied


def main():
    ap = argparse.ArgumentParser(description="Tasinabilir ipecmd kopyasi hazirlar (.\\ipe).")
    ap.add_argument("--mplab", help="MPLAB X klasoru (ornek: C:\\Program Files\\Microchip\\MPLABX\\v6.00)")
    ap.add_argument("--tum-araclar", action="store_true",
                    help="Butun arac paketleri (Snap, ICD4, PKOB4 ...); varsayilan yalniz PICkit4")
    args = ap.parse_args()

    mplab = args.mplab or (find_mplab() or [None])[0]
    if not mplab or not os.path.isfile(os.path.join(mplab, "mplab_platform", "mplab_ipe", "ipecmd.jar")):
        sys.exit("MPLAB X bulunamadi. --mplab ile klasoru verin.")
    print(f"Kaynak: {mplab}")
    print(f"Hedef : {TARGET}")

    if os.path.isdir(TARGET):
        print("Eski ipe klasoru siliniyor...")
        shutil.rmtree(TARGET)

    platform_src = os.path.join(mplab, "mplab_platform")
    platform_dst = os.path.join(TARGET, "mplab_platform")
    for d in PLATFORM_DIRS:
        src = os.path.join(platform_src, d)
        if os.path.isdir(src):
            print(f"  kopya: mplab_platform\\{d}")
            copy_tree(src, os.path.join(platform_dst, d))
    for rel in IDE_FILES:
        src = os.path.join(platform_src, "ide", rel)
        dst = os.path.join(platform_dst, "ide", rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        print(f"  kopya: mplab_platform\\ide\\{rel}")

    # ipecmd.exe reads an absolute JDK path from jdkloc, so the program runs
    # ipe\sys\java\...\bin\java.exe -jar ipecmd.jar instead of the exe
    java_dirs = glob.glob(os.path.join(mplab, "sys", "java", "*"))
    if not java_dirs:
        sys.exit("MPLAB X icinde Java bulunamadi (sys\\java).")
    for jd in java_dirs:
        print(f"  kopya: sys\\java\\{os.path.basename(jd)}")
        copy_tree(jd, os.path.join(TARGET, "sys", "java", os.path.basename(jd)))

    print("Paketler (derleyici klasorleri haric):")
    pack_roots = [os.path.join(mplab, "packs"),
                  os.path.join(os.path.expanduser("~"), ".mchp_packs")]
    copy_packs([r for r in pack_roots if os.path.isdir(r)],
               os.path.join(TARGET, "packs"), args.tum_araclar)

    driver_src = os.path.join(mplab, "Switcher", "64Bit", "winusb", "amd64")
    if os.path.isdir(driver_src):
        copy_tree(driver_src, os.path.join(TARGET, "surucu"))
        print("  kopya: Microchip WinUSB surucusu -> ipe\\surucu")

    with open(os.path.join(TARGET, "KAYNAK.txt"), "w", encoding="utf-8") as fh:
        fh.write(f"Kaynak MPLAB X: {mplab}\nhazirla_ipe.py ile olusturuldu.\n")

    print(f"Bitti. Boyut: {folder_size(TARGET) / 1048576:.0f} MB")


if __name__ == "__main__":
    main()
