# Windows port — status and handoff

This is a **separate project**, forked from the Linux original
(`onn-4k-pro-2026-unlock-root`) so the original is never at risk. Goal: a
self-contained Windows bundle a non-technical friend can **extract and run**,
with Python, adb, the Android NDK and the image-build tools all supplied.

The device-facing logic, safety checks, profiles and journaling are **unchanged**.
Only host/OS-specific plumbing was made cross-platform.

---

## Offline end-to-end build test + new features (2026-11-30, overnight)

**Full offline DSU build ran on Windows, on real firmware, nothing flashed.**
Drove `tools/build_dsu.py` directly (the device-independent core) under the
bundle's embedded Python, placeholder ROW serial `JCATESTBUILD0001`, slot `_a`:
- Downloaded + verified the pinned OTA (869 MiB) and Magisk; extracted `init_boot`
  (`fetch-inputs`) and all five DSU partitions (`extract_dsu_ota.py`) — every
  partition hash matched the profile pins.
- `build.json`: `all_file_bytes_verified`, `all_original_inode_metadata_preserved`,
  `policy_compiled`, `avb_verified` **all true**; `stock_paths: 2461`;
  `firmware_written: false`. So NDK `clang.exe` built the device-bound ARM helper,
  secilc compiled the real 742 KB stock SELinux policy, mkfs/fsck.erofs round-tripped
  the real system image, and avbtool ran — all under the embeddable Python.
- **The stub-symlink fix is proven at scale:** 2461 real paths incl. every symlink
  round-tripped with no privilege and no name-dependent failures.

**New features added:**
- **Foolproof "enable Shell in Magisk":** rewrote `ROOT_ACCESS_HELP` to lead with
  the real trap (Magisk Settings → Superuser access must be **Apps and ADB**, or the
  request is denied silently with no prompt), and the `magisk_setup` guide step now
  tells the user to set that proactively so the Shell prompt actually appears.
- **Optional Magisk module install:** new `install-modules` command (in
  `root_workflow.py`, wired through `onn2026.py`) installs module `.zip`s from the
  bundle's `modules/` folder or `--module` paths, via Magisk's own `su`
  (`magisk --install-module`), after root is verified. Reuses the foolproof Shell
  help on denial; writes nothing to firmware; reboot activates. Logic unit-tested
  with a fake device (happy path, root-denied, non-module rejection, empty list).
  **Needs the user's actual audio + Dolby Vision module zips** dropped in `modules/`,
  and an on-device run to confirm (couldn't test: the box's adb is unauthorized).

**Device connectivity (incomplete):** the box `192.168.2.141` became reachable
after NordVPN's OpenVPN channel was dropped (adb 5555 open), but adb stays
`unauthorized` — the Android-TV network-adb "allow debugging" dialog never renders,
and only classic USB debugging is available. Pending: user does Developer options →
Revoke USB debugging authorizations, toggle USB debugging off/on, then accept the
prompt on reconnect. No device-interactive step (status/verify/module install) could
run until then.

## Validated natively on a Windows box (2026-11-30)

Ran the bundle's embedded Python (CPython 3.12.8 embeddable) on Windows 10:

- All app modules import cleanly; `connection.lan_interfaces()` (the IP Helper API
  path) is present; `onn2026.py --help` and the full subcommand set work.
- `onn2026.py verify-files` → `packaged_inputs_verified: true`.

**Bug found and fixed** (would have crashed in real use on Windows, not just tests):
the POSIX directory-fsync idiom `os.open(dir, os.O_RDONLY | os.O_DIRECTORY)` was
left unguarded in three host-Python spots — `onn2026.save()` and
`connection.replace_record()` / `connection.create_record()`. `O_DIRECTORY` does
not exist on Windows and Windows forbids fsync on a directory handle.
`create_record`/`replace_record` run during ordinary device connection, so this
was a live crash, not a test-only issue. All three are now guarded with
`if sys.platform != "win32":` (the file's own fsync still runs; only the
directory fsync, a POSIX durability refinement, is skipped). Linux behaviour
unchanged. A full scan confirmed no other unguarded POSIX-only host call remains
(`killpg`/signals in `host_build.py`, `fcntl` in `onn2026.py`, `termios`/`tty`/
`select` in `console_ui.py` are all already behind `sys.platform` branches).

**Manifest reconciled for the fork.** `NATIVE_SHA256.json` now records the ported
host files (the 7 listed below plus `connection.py` from the fix above). The
device-facing ARM binaries `bin/armeabi-v7a/{read_state,unlock_once}` and every
`native/*.c` source are **byte-for-byte unchanged** (asserted during the update).
`verify_files()` is a hard gate at the top of the guide, so this had to match or
the guide could not start on Windows.

**Bundle now ships `tests/`** so `verify_files()` can hash every manifest entry
(the integrity check covers the whole reviewed tree; tests are hashed, never
imported at runtime).

Windows test-suite status (`py -m unittest discover -s tests`): the POSIX-coupled
files still error on import (`pty`/`termios`/`fcntl`/`select` at top level) and a
few tests assert POSIX semantics (file mode bits `0o600`, process-group signals)
or pass a bare `SimpleNamespace` session that only mocks the `ip` subprocess path
(`test_connection` `NetworkBounds`, 2 errors) — all expected per item 4 below and
not runtime bugs. The O_DIRECTORY fix cleared ~22 of the `test_connection` errors.

---

## Done and verified on Linux

Full test suite still passes exactly as before the port: **194 pass, 3 pre-existing
errors** (a `push_large` test-double mismatch on Python 3.14, unrelated to this work).
Run: `python3 -m unittest discover -s tests -q`

Code changes (all guarded by `sys.platform`, so Linux behaviour is byte-for-byte unchanged):

| File | Change |
| --- | --- |
| `console_ui.py` | Added an `msvcrt` keyboard path for the Accept/Decline buttons (arrows/Tab/Enter/Esc) and enable ANSI VT on Windows. POSIX `termios` path untouched. |
| `onn2026.py` | `fcntl.flock` lock → `_lock_exclusive_nonblocking()` using `msvcrt.locking` on Windows. Added `ndk_clang()` / `ndk_clang_binary()` helpers that select the host NDK toolchain (`windows-x86_64` + `clang.exe --target=...`, since the `.cmd` wrapper can't be exec'd by CreateProcess). |
| `host_build.py` | Build cancellation `os.killpg`/`SIGKILL` → `taskkill /F /T` on Windows; process-group creation via `creationflags=CREATE_NEW_PROCESS_GROUP`. |
| `connection.py` | `ip -j -4 addr show` → `lan_interfaces()`; on Windows enumerates adapters via the IP Helper API (`GetAdaptersAddresses`, ctypes) and feeds the **unchanged** `active_lans()` parser. Still journaled as a receipt. |
| `guide.py` | Host gate now accepts Linux **or** Windows x86_64; drops the `ip` requirement on Windows; compiler check uses `ndk_clang_binary()`. |
| `tools/build_dsu.py`, `tools/build_native.py` | Use `o.ndk_clang()` instead of a hardcoded `linux-x86_64` path. |

No third-party Python dependencies anywhere — the official **embeddable CPython**
runs the app as-is (uses only stdlib: ctypes, urllib, bz2, lzma, mmap, …).

## Packaging

`windows/build_windows_bundle.py` assembles the bundle (runs on Linux or Windows):

```
python3 windows/build_windows_bundle.py --bin-dir <folder-with-windows-tool-exes> --zip
```

It downloads the pinned Python embeddable + adb platform-tools, copies the app,
folds in the EROFS/secilc binaries from `--bin-dir`, writes the launcher
(`run_onn2026.bat`), `README-FIRST.txt` and a SHA-256 manifest. The **NDK is not
zipped** (too large); `run_onn2026.bat` fetches it once on first run via
`windows/fetch_ndk.py`. Use `--skip-downloads` to lay out `app/` only for inspection.

Bundle layout and the friend-facing instructions are in `windows/README-FIRST.txt`.

---

## Windows build binaries — DONE (2026-11-30)

Both image-build tools now exist for Windows, are verified, and are bundled.
Provenance, hashes and the secilc build recipe are in `docs/HOST_TOOLS.md`; the
binaries live in `windows/prebuilt-bin/` and are folded into the bundle with
`build_windows_bundle.py --bin-dir windows\prebuilt-bin`.

1. **`mkfs.erofs.exe` + `fsck.erofs.exe`** — community Cygwin build of
   erofs-utils 1.8.10 (`sekaiacg/erofs-tools`, `v1.8.10-251217`). Archive and
   per-file SHA-256 verified. Both run correctly (build + extract) against the
   bundled `cygwin1.dll`. `check_erofs_tools` runs them with the real flags.

2. **`secilc.exe`** — built from SELinux userspace **3.11** source under Cygwin
   (gcc 14.x), libsepol statically linked (only `cygwin1.dll` needed). Verified:
   compiles a CIL policy at version 30 with the exact `build_dsu` flags
   (`-m -M true -G -N -c 30`), output carries the policydb magic `8c ff 7c f9`
   and version field 30.

All three are Cygwin builds sharing **one** `cygwin1.dll` (the newer gcc-14
runtime; the erofs tools are forward-compatible with it — verified).

### Symlink handling — stub symlinks, NO admin (final approach)
`fsck.erofs --extract` recreates the stock filesystem's symlinks. The first plan
was UAC elevation + `CYGWIN=winsymlinks:nativestrict` (real NTFS symlinks), but
testing found a **deterministic erofs-utils bug**: `fsck.erofs --extract` fails
to create native symlinks for many ordinary names, reproducible even elevated
with the privilege held (and in both 1.8.10 and 1.9.4), while Cygwin's own
`ln -s` creates the same names fine. A real `system` image has thousands of
symlinks, so native mode is unusable.

Final approach: the app sets `CYGWIN=winsymlinks:sys`, so erofs writes each
symlink as a `!<symlink>` **stub file** (always succeeds, no privilege, no
name-dependent failures). New helpers `onn2026.read_link()` / `onn2026.is_link()`
read those stubs, used by `build_dsu.py` (tar packing + round-trip verify) and
`erofs_tools.check_erofs_tools`. The rebuilt device image gets correct symlinks
(targets read from the stubs); the round-trip verify confirms it. **No admin /
UAC / Developer Mode needed.** `run_onn2026.bat` no longer elevates.

### New: `check-tools` subcommand (no device, brick-safety gate)
`onn2026.py check-tools` validates both image-build tools without a device:
runs the real EROFS build+extract probe (incl. a symlink) and compiles a tiny
CIL policy with secilc, checking magic + version 30. **Verified PASS on this box,
non-elevated** (`host_tools_verified: true`). The launcher skips the NDK download
for it, so `run_onn2026.bat check-tools` is a one-click pre-flight check.

## Still open / optional

3. **NDK `clang.exe` ARM output — exercised 2026-11-30; RECORDED.** NDK r28c
   `clang.exe --target=armv7a-linux-androideabi28` compiles `read_state.c` and
   `unlock_once.c` cleanly into valid ARM PIE binaries, but they are **not
   byte-identical** to the reviewed binaries (`read_state` 6896 vs 6736 B,
   `unlock_once` 11796 vs 12044 B; thousands of bytes differ from offset ~24).
   Cause: Linux builds them via the NDK triple-wrapper (`armv7a-linux-
   androideabi28-clang`), which adds default flags; Windows calls `clang.exe`
   directly because the `.cmd` wrapper can't be exec'd, so codegen/section layout
   differ. **Decision: acceptable.** The tool ships the reviewed prebuilt
   `bin/armeabi-v7a/{read_state,unlock_once}` and pushes *those* to the device —
   it never rebuilds them at runtime — so the device always gets the audited
   binaries. `build-dsu` compiles only `dsu_console.c` (device-bound, no fixed
   hash). Byte-for-byte reproduction of the reviewed helpers still requires the
   Linux toolchain; `build_native.py` on Windows will always report a mismatch.

4. **Full test suite on Windows** (optional) — the POSIX-coupled test files still
   error on import (`pty`/`termios`/`fcntl`/`select`); app code is guarded.
   Not a blocker.

### Final validation before real hardware
1. `run_onn2026.bat check-tools` → must print `host_tools_verified: true`
   (already verified on this box).
2. Double-click `run_onn2026.bat`; let it fetch the NDK; confirm the guide starts
   and the Accept/Decline buttons respond.
3. With the device images staged, a dry `build-dsu` must pass `check_erofs_tools`,
   `policy_compiled` and `avb_verified` **before** anything is flashed.
