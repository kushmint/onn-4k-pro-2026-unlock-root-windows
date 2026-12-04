# Compatible EROFS host tools

The DSU build uses `mkfs.erofs --tar=f` with LZ4HC compression and
`fsck.erofs --extract=DIR --no-preserve`. **erofs-utils 1.7.1 is tested.** The guide
checks these capabilities by building and extracting a tiny image before
unlocking. The standalone builder repeats the check, including on resumed runs.

Older `fsck.erofs` versions use `--extract` only to check encoded file data.
They reject a destination argument before reading the image. Directory extraction
was added in [erofs-utils 1.5](https://lkml.iu.edu/2206.1/05030.html), and tar input
in [1.7](https://lkml.iu.edu/2309.2/05170.html). Removing the destination argument
would leave the files needed by the builder unextracted.

Check which tools your terminal selects:

```sh
command -v fsck.erofs mkfs.erofs
fsck.erofs -V
```

Upgrade both tools to a compatible package from your distribution. If its package
is too old, build the tested release in your home directory using the
[upstream build procedure](https://erofs.docs.kernel.org/en/latest/install.html).
For Debian/Ubuntu:

```sh
sudo apt-get install build-essential git autoconf automake libtool pkg-config liblz4-dev uuid-dev
mkdir -p "$HOME/.cache/onn2026-host-tools"
git clone --depth 1 --branch v1.7.1 https://git.kernel.org/pub/scm/linux/kernel/git/xiang/erofs-utils.git "$HOME/.cache/onn2026-host-tools/erofs-utils-1.7.1"
cd "$HOME/.cache/onn2026-host-tools/erofs-utils-1.7.1"
./autogen.sh
./configure --prefix="$HOME/.local/onn2026-erofs-1.7.1" --enable-lz4
make -j2
make install
export PATH="$HOME/.local/onn2026-erofs-1.7.1/bin:$PATH"
fsck.erofs -V
```

If you already cloned that release, use the existing source folder. Check that
each build command succeeds before continuing. `make install` uses the home
directory prefix above and needs no `sudo`.

In that same terminal, return to the installer checkout and rerun
`python3 onn2026.py`. Keep its existing `work/` folder and select the same onn;
the guide resumes the build using its saved unlock and patch records. Export
the same `PATH` again if you open a new terminal. If you previously selected
explicit tool paths, those saved paths must point to compatible binaries too.

---

# Windows host tools (bundled)

The Windows bundle ships these in `bin/` so there is nothing to install. They
are also kept in the repo under `windows/prebuilt-bin/` and folded into the
bundle by `build_windows_bundle.py --bin-dir windows\prebuilt-bin`. All three
are Cygwin builds and share a single `cygwin1.dll`. Verified SHA-256:

```
mkfs.erofs.exe  e2bd628cefd10cc3abca747a65f344b21fc6ce2ae0ec36e5cfb9bc64d521202c
fsck.erofs.exe  81890a95aa6e9dd710119b22c674d089a311cd48474d270923873fbc37c05afa
dump.erofs.exe  85456613664605b40e752fc22eb2a6a24e2966a5c4029af442a52adf7b4286cb
secilc.exe      68d2f23a0aa5b22b04385d1c56be2c438cacc5a55d551bbb99b209dd00bd4c5f
cygwin1.dll     ed9d5379061e5de79c3375cc62246c2142ea1c97d94f4d16bfbea6fb1b7fc889
```

## erofs-utils (mkfs.erofs / fsck.erofs / dump.erofs)

Upstream has no official Windows release, so these are the community Cygwin
build of **erofs-utils 1.8.10** (`gee46dd74`), from
`sekaiacg/erofs-tools`, release `v1.8.10-251217`, asset
`erofs-utils-v1.8.10-gee46dd74-251217-Cygwin_x86_64.zip`
(SHA-256 `b6a24de0cfe49a95283cf306db1d158bdb63850e0687c8a8b0f4c4a540ba35ba`,
5,146,583 bytes). `check_erofs_tools` validates the exact flags
(`--tar=f -zlz4hc,9 -C4096`, `--extract --no-preserve`) **including a symlink**,
so capability — not version — is what is checked.

## secilc (SELinux CIL compiler)

No prebuilt Windows binary exists anywhere, so `secilc.exe` is built from the
official **SELinux userspace 3.11** source under Cygwin (gcc 14.x). libsepol is
statically linked, so the only runtime dependency is `cygwin1.dll`.

```sh
# In a Cygwin shell with: gcc-core make flex bison
tar xzf libsepol-3.11.tar.gz      # SELinuxProject/selinux release 3.11
tar xzf secilc-3.11.tar.gz        #   (libsepol SHA-256 79f3d2c8…, secilc 1fb7de00…)
# libsepol static archive (CPPFLAGS works around Cygwin's reallocarray probe):
make -C libsepol-3.11/src libsepol.a CPPFLAGS=-DHAVE_REALLOCARRAY
# Stage the CIL headers under the installed <sepol/cil/...> layout:
mkdir -p libsepol-3.11/include/sepol/cil
cp libsepol-3.11/cil/include/cil/*.h libsepol-3.11/include/sepol/cil/
# Compile + statically link secilc against libsepol.a (only cygwin1.dll remains):
cc -D_GNU_SOURCE -D_FILE_OFFSET_BITS=64 -O2 -I libsepol-3.11/include \
   -DHAVE_REALLOCARRAY -c -o secilc.o secilc-3.11/secilc.c
cc -O2 -static-libgcc -o secilc.exe secilc.o libsepol-3.11/src/libsepol.a
```

Validate before any real hardware: `secilc.exe -m -M true -G -N -c 30 -o out.bin
-f fc.out <cil>` must exit 0 and produce a binary starting with the policydb
magic `8c ff 7c f9` and a version field of `30`.

## Symlinks on Windows

`fsck.erofs --extract` recreates the stock filesystem's **symlinks**. The app
sets `CYGWIN=winsymlinks:sys`, so the Cygwin erofs tools write each symlink as a
small `!<symlink>` **stub file** (a SYSTEM-attribute file holding the target).
This needs **no administrator rights and no Developer Mode**. `onn2026.read_link()`
understands these stubs, so the DSU builder reads every symlink target and writes
a correct symlink into the rebuilt image exactly as on Linux; the builder's
round-trip verify confirms every symlink survives unchanged.

**Why not native NTFS symlinks:** the Cygwin erofs-utils builds (tested 1.8.10
and 1.9.4) have a deterministic bug where `fsck.erofs --extract` *fails* to
create native symlinks for many ordinary names — reproducible even elevated,
with the privilege held, while Cygwin's own `ln -s` creates the same names
fine. A real `system` image has thousands of symlinks, so native mode is not
usable; the stub representation above is reliable and privilege-free.
