# Windows port — status and handoff

This is a **separate project**, forked from the Linux original
(`onn-4k-pro-2026-unlock-root`) so the original is never at risk. Goal: a
self-contained Windows bundle a non-technical friend can **extract and run**,
with Python, adb, the Android NDK and the image-build tools all supplied.

The device-facing logic, safety checks, profiles and journaling are **unchanged**.
Only host/OS-specific plumbing was made cross-platform.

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

## NOT done — needs a Windows box tonight

These are the pieces I could not build or validate from Linux. They gate whether
the **root build** works; unlock/flash plumbing itself is ported.

1. **`mkfs.erofs.exe` + `fsck.erofs.exe` (erofs-utils) for Windows.**
   - Needed with the exact features the builder uses: `mkfs.erofs --tar=f -zlz4hc,9 -C4096`
     and `fsck.erofs --extract=<dir> --no-preserve`.
   - Upstream erofs-utils supports Windows builds; a Cygwin build with `mkfs.erofs.exe`
     also exists (littlecoca/erofs_tool_win). Either cross-compile with mingw-w64 or
     bundle the Cygwin build **with its `cygwin1.dll`** beside the exe (still extract-and-run).
   - **Validate:** from the bundle, `python app\onn2026.py ...` runs `check_erofs_tools`
     in `tools/erofs_tools.py` — it builds and re-extracts a tiny image with the real
     flags **including a symlink**. It must pass.
   - **Watch out:** `fsck.erofs --extract` recreates **symlinks**. Windows needs
     Developer Mode (or admin) to create symlinks. If extraction fails on symlinks,
     enable Developer Mode, or we adjust the extractor. This is the most likely snag.

2. **`secilc.exe` (SELinux CIL compiler) for Windows.** The real unknown.
   - Used once: `tools/build_dsu.py` → `secilc -m -M true -G -N -c 30 -o compiled-sepolicy -f compiled-file-contexts <*.cil>`.
   - No canonical Windows binary exists. `libsepol`+`secilc` is portable C with no kernel
     dependency; build under MSYS2/Cygwin or cross-compile with mingw-w64.
   - **Validate (critical):** the compiled policy is flashed. Confirm the Windows-built
     `secilc` produces a policy that passes the builder's `avb_verified` / `policy_compiled`
     checks and, ideally, is **byte-identical** to the Linux-built one for the same inputs.
     Do not trust an unvalidated policy compiler on a brick-capable tool.

3. **NDK `clang.exe` ARM output.** Confirm `clang.exe --target=armv7a-linux-androideabi28`
   compiles `native/dsu_console.c`, `native/read_state.c`, `native/unlock_once.c` cleanly.
   `tools/build_native.py --ndk <ndk>` reports whether `read_state`/`unlock_once` match the
   reviewed SHA-256 in `NATIVE_SHA256.json`. If Windows-hosted clang differs byte-wise from
   Linux, decide whether that matters (these run on the device) and record it.

4. **Running the test suite on Windows** (optional, for confidence): a few test files
   (`tests/test_console_ui.py`, `tests/test_guide.py`, `tests/test_connection.py`) import
   `pty`/`termios`/`fcntl`/`select` at top level and will fail to import on Windows. Either
   skip those, or guard their imports. App code itself is already guarded.

### Suggested order tonight
1. Build the bundle skeleton: `python windows\build_windows_bundle.py` (no `--bin-dir`).
2. Double-click `run_onn2026.bat`; let it fetch the NDK; confirm the guide starts and the
   Accept/Decline buttons work.
3. Drop in erofs + secilc exes (+DLLs), re-run the builder with `--bin-dir`, and get
   `check_erofs_tools` and a dry `build-dsu` to pass before touching real hardware.
