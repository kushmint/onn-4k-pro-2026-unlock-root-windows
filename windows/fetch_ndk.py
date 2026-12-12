#!/usr/bin/env python3
"""Download and unpack the pinned Android NDK r28c for Windows into the bundle.

Run on first launch when ndk/ is empty. The guide re-validates the NDK revision
(Pkg.Revision in source.properties) before it ever compiles, so a wrong or
corrupt download is caught there as well as here.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import ssl
import sys
import tempfile
import urllib.request
import zipfile

NDK_VERSION = "28.2.13676358"            # r28c, matches profile.json ndk_version
NDK_DIRNAME = "android-ndk-r28c"
NDK_URL = "https://dl.google.com/android/repository/android-ndk-r28c-windows.zip"


def tls_context():
    # Windows system roots plus the bundled Mozilla CA list (app/certs in the
    # bundle, certs/ in the repo): some PCs lack Google's root until Windows fetches it.
    context = ssl.create_default_context()
    here = Path(__file__).resolve().parent
    for bundled in (here / "certs" / "cacert.pem", here.parent / "certs" / "cacert.pem"):
        if bundled.is_file():
            context.load_verify_locations(cafile=str(bundled))
            break
    return context


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dest", type=Path, required=True, help="The bundle's ndk/ folder")
    args = p.parse_args()
    args.dest.mkdir(parents=True, exist_ok=True)
    target = args.dest / NDK_DIRNAME
    if (target / "source.properties").is_file():
        print(f"NDK already present: {target}")
        return 0

    with tempfile.TemporaryDirectory(prefix="onn26-ndk-") as tmp:
        archive = Path(tmp) / "ndk.zip"
        print(f"Downloading NDK r28c (this is ~1 GB and happens only once)...\n  {NDK_URL}")
        req = urllib.request.Request(NDK_URL, headers={"User-Agent": "onn2026-ndk-fetch"})
        with urllib.request.urlopen(req, context=tls_context()) as response, archive.open("wb") as out:
            total = int(response.headers.get("Content-Length") or 0)
            done = 0
            while chunk := response.read(1024 * 1024):
                out.write(chunk)
                done += len(chunk)
                if total:
                    pct = done * 100 // total
                    print(f"\r  {done // (1024*1024)} / {total // (1024*1024)} MiB ({pct}%)",
                          end="", flush=True)
        print("\nExtracting...")
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(args.dest)

    props = target / "source.properties"
    if not props.is_file():
        print(f"[error] Expected {target} after extraction; the archive layout changed.", file=sys.stderr)
        return 1
    if f"Pkg.Revision = {NDK_VERSION}" not in props.read_text():
        print(f"[error] Downloaded NDK is not revision {NDK_VERSION}.", file=sys.stderr)
        return 1
    print(f"NDK r28c ready: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
