"""Check the EROFS features used by the DSU builder without device access."""
from io import BytesIO
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

import onn2026 as o

HELP = ("Use compatible erofs-utils tools (1.7.1 tested). Older packages may lack "
        "directory extraction or tar input. See docs/HOST_TOOLS.md for upgrade "
        "instructions, then resume with the existing work folder.")

DISK_FULL_HELP = ("This means the computer ran out of free disk space while building the image "
                  "(\"No space left on device\"). Free up space on the drive this tool runs from - "
                  "the full build needs about 15 GiB free - then run it again.")


def run_probe(argv, description, env=None):
    try:
        result = subprocess.run([str(value) for value in argv], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors="replace", timeout=30, env=env)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise o.Stop(f"EROFS host check could not {description}: {error}.\n{HELP}") from error
    if result.returncode != 0:
        lowered = result.stdout.lower()
        hint = (DISK_FULL_HELP if ("no space left on device" in lowered or "error 28" in lowered
                                   or "errno 28" in lowered) else HELP)
        raise o.Stop(f"EROFS host check could not {description} using {argv[0]} "
                     f"(exit {result.returncode}):\n{result.stdout[-4096:].strip()}\n{hint}")


def check_erofs_tools(mkfs_erofs, fsck_erofs, scratch_parent=None):
    """Build and extract a tiny compressed tar image with the actual DSU flags.

    Test capabilities rather than version strings: distributions can backport
    features, and mkfs.erofs and fsck.erofs can come from different installations.
    The short probe limit does not change the full build's 20-minute deadline.

    The probe mirrors the real build: single-threaded (--workers=1). The Cygwin
    erofs tools' multi-threaded path stages output through a 'diskbuf' temp file
    under $TMPDIR (or a '/tmp' that may be missing or full on the host, which
    surfaces as "failed to initialize diskbuf: No space left on device"); the
    real build never uses that path, so neither should the probe. As extra
    insurance, $TMPDIR is pinned beside the probe files, on whatever drive the
    caller runs from (scratch_parent, normally the work folder) rather than the
    system temp, so any scratch always has a writable home with free space.
    """
    resolved = []
    for tool in (mkfs_erofs, fsck_erofs):
        path = shutil.which(tool)
        o.require(path, f"EROFS tool is missing or not executable: {tool}.\n{HELP}")
        resolved.append(path)
    temp_kwargs = {"prefix": "onn26-erofs-check-"}
    if scratch_parent is not None:
        Path(scratch_parent).mkdir(parents=True, exist_ok=True)
        temp_kwargs["dir"] = str(scratch_parent)
    with tempfile.TemporaryDirectory(**temp_kwargs) as directory:
        root = Path(directory)
        env = {**os.environ, "TMPDIR": root.as_posix()}
        archive, image, extracted = root / "probe.tar", root / "probe.erofs", root / "extracted"
        payload = b"onn2026 EROFS host compatibility check\n" * 2048
        with tarfile.open(archive, "w", format=tarfile.PAX_FORMAT) as stream:
            folder = tarfile.TarInfo(".")
            folder.type, folder.mode = tarfile.DIRTYPE, 0o755
            stream.addfile(folder)
            item = tarfile.TarInfo("probe.txt")
            item.mode, item.size = 0o644, len(payload)
            stream.addfile(item, BytesIO(payload))
            link = tarfile.TarInfo("probe-link")
            link.type, link.mode, link.linkname = tarfile.SYMTYPE, 0o777, "probe.txt"
            stream.addfile(link)
        run_probe([resolved[0], "--tar=f", "-zlz4hc,9", "-C4096", "-T1230768000", "--workers=1", image, archive],
                  "build a compressed image from tar input", env)
        run_probe([resolved[1], "--extract=" + str(extracted), "--no-preserve", image],
                  "extract files into a directory", env)
        file, link = extracted / "probe.txt", extracted / "probe-link"
        o.require(file.is_file() and not o.is_link(file) and file.read_bytes() == payload and
                  o.is_link(link) and o.read_link(link) == "probe.txt",
                  "EROFS tools exited successfully but did not extract the expected files.\n" + HELP)
