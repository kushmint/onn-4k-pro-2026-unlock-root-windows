#!/usr/bin/env python3
"""Assemble a self-contained Windows bundle: extract the folder and run.

The finished bundle lays out as:

    onn2026-windows/
      run_onn2026.bat        double-click launcher (puts bin/ and python/ on PATH)
      README-FIRST.txt       plain instructions for the person running it
      app/                   this project's Python files and data
      python/                official embeddable CPython (python.exe, stdlib)
      bin/                   adb.exe, mkfs.erofs.exe, fsck.erofs.exe, secilc.exe (+ DLLs)
      ndk/                   Android NDK r28c (fetched on first run if absent)
      work/                  created at runtime; receipts, backups, build cache

This script runs on Linux or Windows. It downloads the official Python
embeddable and Android platform-tools, copies the app, and folds in the EROFS
and secilc Windows binaries you point it at. Those two tools have no canonical
download, so you supply them with --bin-dir (see windows/WINDOWS_PORT notes).

Nothing here is device-specific; it only packages. Run the guide itself, and all
of its safety checks, from inside the finished bundle.
"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]

# Pinned official downloads. The NDK is fetched on first run (large), not here.
PYTHON_VERSION = "3.12.8"
PYTHON_EMBED_URL = f"https://www.python.org/ftp/python/{PYTHON_VERSION}/python-{PYTHON_VERSION}-embed-amd64.zip"
PLATFORM_TOOLS_URL = "https://dl.google.com/android/repository/platform-tools-latest-windows.zip"

# The app's own files and the data it reads. Runtime, VCS and host-build dirs are excluded.
APP_INCLUDE = [
    "onn2026.py", "guide.py", "guide_core.py", "connection.py", "connection_identity.py",
    "console_ui.py", "host_build.py", "root_workflow.py", "dsu_recovery.py",
    "profile.json", "NATIVE_SHA256.json", "THIRD_PARTY.md", "README.md",
    "tools", "native", "bin", "docs", "modules", "certs",
    # Shipped so verify_files() can hash every manifest entry (the integrity
    # check covers the whole reviewed tree). They are hashed, never imported at
    # runtime, so their POSIX-only top-level imports don't matter on Windows.
    "tests",
]
# Required Windows binaries that --bin-dir must supply (plus any DLLs beside them).
REQUIRED_BINS = ["adb.exe", "mkfs.erofs.exe", "fsck.erofs.exe", "secilc.exe"]


def download(url, dest):
    print(f"[fetch] {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "onn2026-bundle-builder"})
    with urllib.request.urlopen(req) as response, dest.open("wb") as out:
        shutil.copyfileobj(response, out)
    print(f"        -> {dest} ({dest.stat().st_size // 1024} KiB)")


def unzip(archive, dest):
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(dest)


def copy_app(bundle):
    app = bundle / "app"
    app.mkdir(parents=True, exist_ok=True)
    for name in APP_INCLUDE:
        src = ROOT / name
        if not src.exists():
            print(f"[warn] app source missing, skipped: {name}")
            continue
        target = app / name
        if src.is_dir():
            shutil.copytree(src, target, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)
    # Ship the launcher helper that fetches the NDK on first run.
    shutil.copy2(ROOT / "windows" / "fetch_ndk.py", app / "fetch_ndk.py")
    print(f"[app ] copied {len(APP_INCLUDE)} entries into {app}")


def setup_python(bundle, cache):
    archive = cache / f"python-{PYTHON_VERSION}-embed-amd64.zip"
    if not archive.exists():
        download(PYTHON_EMBED_URL, archive)
    python_dir = bundle / "python"
    unzip(archive, python_dir)
    # The embeddable restricts sys.path through a ._pth file. Add the app folder
    # (relative to python.exe) so `import onn2026`, connection, etc. resolve, and
    # enable `import site` so standard imports behave normally.
    for pth in python_dir.glob("python*._pth"):
        lines = pth.read_text().splitlines()
        if "..\\app" not in lines:
            lines.append("..\\app")
        lines = ["import site" if l.strip() == "#import site" else l for l in lines]
        pth.write_text("\n".join(lines) + "\n")
        print(f"[py  ] patched {pth.name}: added ..\\app, enabled site")
    print(f"[py  ] embeddable Python {PYTHON_VERSION} ready in {python_dir}")


def setup_platform_tools(bundle, cache):
    archive = cache / "platform-tools-latest-windows.zip"
    if not archive.exists():
        download(PLATFORM_TOOLS_URL, archive)
    tmp = cache / "platform-tools-extract"
    if tmp.exists():
        shutil.rmtree(tmp)
    unzip(archive, tmp)
    bin_dir = bundle / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    pt = tmp / "platform-tools"
    # adb needs its DLLs and the two AdbWinApi files beside it.
    for item in pt.iterdir():
        if item.suffix.lower() in (".exe", ".dll"):
            shutil.copy2(item, bin_dir / item.name)
    print(f"[adb ] adb.exe and DLLs copied into {bin_dir}")


def fold_in_tool_binaries(bundle, bin_source):
    bin_dir = bundle / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    if bin_source is None:
        print("[tool] --bin-dir not given: mkfs.erofs.exe / fsck.erofs.exe / secilc.exe NOT bundled.")
        print("       The bundle will not build DSU root until you add them to bin/.")
        return
    bin_source = Path(bin_source)
    for item in bin_source.iterdir():
        if item.is_file():
            shutil.copy2(item, bin_dir / item.name)
    missing = [name for name in REQUIRED_BINS if not (bin_dir / name).exists()]
    if missing:
        print(f"[tool] WARNING: still missing from bin/: {', '.join(missing)}")
    else:
        print(f"[tool] all required Windows binaries present in {bin_dir}")


def write_launcher_and_readme(bundle):
    shutil.copy2(ROOT / "windows" / "run_onn2026.bat", bundle / "run_onn2026.bat")
    shutil.copy2(ROOT / "windows" / "README-FIRST.txt", bundle / "README-FIRST.txt")
    print("[pack] launcher and README-FIRST copied to bundle root")


def manifest(bundle):
    lines = []
    for path in sorted(bundle.rglob("*")):
        if path.is_file():
            rel = path.relative_to(bundle).as_posix()
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            lines.append(f"{sha}  {rel}")
    (bundle / "BUNDLE_MANIFEST.sha256").write_text("\n".join(lines) + "\n")
    print(f"[pack] wrote BUNDLE_MANIFEST.sha256 ({len(lines)} files)")


def make_zip(bundle, out_zip):
    print(f"[zip ] creating {out_zip} ...")
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in sorted(bundle.rglob("*")):
            if path.is_file():
                zf.write(path, Path(bundle.name) / path.relative_to(bundle))
    print(f"[zip ] done: {out_zip} ({out_zip.stat().st_size // (1024*1024)} MiB)")


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, default=ROOT / "dist",
                   help="Output directory for the assembled bundle (default: ./dist)")
    p.add_argument("--cache", type=Path, default=ROOT / "dist" / "_downloads",
                   help="Where to cache the downloaded archives")
    p.add_argument("--bin-dir", type=Path,
                   help="Folder with mkfs.erofs.exe, fsck.erofs.exe, secilc.exe and their DLLs")
    p.add_argument("--skip-downloads", action="store_true",
                   help="Only lay out app/, launcher and README (no Python/adb download); for inspection")
    p.add_argument("--zip", action="store_true", help="Also produce onn2026-windows.zip")
    args = p.parse_args()

    bundle = args.out / "onn2026-windows"
    if bundle.exists():
        shutil.rmtree(bundle)
    bundle.mkdir(parents=True)
    args.cache.mkdir(parents=True, exist_ok=True)

    copy_app(bundle)
    write_launcher_and_readme(bundle)
    if not args.skip_downloads:
        setup_python(bundle, args.cache)
        setup_platform_tools(bundle, args.cache)
    else:
        print("[skip] downloads skipped; python/ and bin/adb.exe not populated")
    fold_in_tool_binaries(bundle, args.bin_dir)
    (bundle / "work").mkdir(exist_ok=True)

    manifest(bundle)
    if args.zip:
        make_zip(bundle, args.out / "onn2026-windows.zip")
    print(f"\nBundle assembled at: {bundle}")
    print("Test it on Windows: open the folder and double-click run_onn2026.bat")


if __name__ == "__main__":
    main()
