# 2026 onn 4K Pro — unlock and permanent root (Windows port)

> **This is the Windows port** of my Linux tool,
> **[kushmint/onn-4k-pro-2026-unlock-root](https://github.com/kushmint/onn-4k-pro-2026-unlock-root)**.
> The device-side steps and every safety check are the same as the Linux original. Only the
> PC side was changed, so it runs natively on Windows 10/11 with no Linux, WSL or Python install needed.
> For the full background, measured results and Linux instructions, see the
> [Linux original](https://github.com/kushmint/onn-4k-pro-2026-unlock-root).

## What it does, step by step

`run_onn2026.bat` runs the whole unlock-to-root flow for you and checks every step. In order:

1. **Connect and accept the risks.** You turn on Developer mode + USB/Wireless debugging on the onn,
   enter its IP, and accept the warning (unlocking factory-resets the box and can permanently brick it).
2. **Check the computer and the onn.** Confirms your PC has the tools and free space, and reads the
   onn's firmware, free space and lock state.
3. **Unlock the bootloader.** Unlocks the onn once. This **requires a factory reset**: the onn reboots
   into Android Recovery, where you complete a *Factory data reset* (using the small physical button on
   **top** of the box — the remote usually does not work in recovery).
4. **Set Android back up.** After the wipe you finish the fresh Android setup, reconnect to the network,
   and turn Developer mode + both debugging switches back on.
5. **Download and build.** Downloads the matching stock firmware and Magisk 30.7, then builds two
   temporary **DSU** (Dynamic System Update) images on your PC.
6. **First DSU boot — test.** Installs the first DSU image and boots it once as a *test* to confirm
   temporary Android starts. No root is installed here — you just confirm you see the setup screen
   (do not sign in).
7. **Power-cycle back.** You unplug the onn's power and plug it back in to return to your normal
   Android, which the guide then verifies.
8. **Second DSU boot — root installer.** Installs the second DSU image and boots into it. You do a
   minimal manual setup (pair the remote, connect Wi-Fi/Ethernet) and **stop at the Google sign-in
   screen** — do not sign in.
9. **Install permanent root.** After your final confirmation, it backs up the original image, flashes
   the patched image once, verifies it, and reboots the onn into your normal Android.
10. **Finish Magisk setup.** On the onn, open Magisk; accept its *"Requires additional setup"* and let
    it reboot; then set **Superuser access → Apps and ADB**. (Do not let Magisk update itself — keep
    30.7; a newer version changes these screens.)
11. **Verify root.** The PC asks the onn for root and a *Superuser Request* for **Shell** pops up on
    the TV — choose **Grant** (it disappears after a few seconds). The guide then confirms permanent root.
12. **Clean up.** Removes the temporary DSU system and turns off automatic system updates to protect
    the setup.
13. **Optional extras.** Offers optional apps and Magisk modules (installing modules reboots the onn
    to load them). The most useful are:
    - **onn Updater** — installs and updates the players and modules from the onn itself.
    - **Dolby Vision FEL** module — proper Dolby Vision (FEL) output.
    - **Lossless audio passthrough** module — TrueHD/Atmos and DTS-HD MA bitstream.

    It also offers FEL media players (VLC/Kodi/Felo), per-app DV FEL modules (Syncler, Nuvio,
    Stremio, Plex), a power menu and a task switcher — see the full list below.

At the end the onn is unlocked, permanently rooted with Magisk 30.7, and back on normal Android. If any
step stops, nothing destructive is repeated — you can fix the problem and re-run, and the guide resumes
from where it left off.

## Windows quick start

Download **`onn2026-windows.zip`** from the
[latest release](https://github.com/kushmint/onn-4k-pro-2026-unlock-root-windows/releases/latest)
and run **`run_onn2026.bat`** from it. The batch file walks you through everything else.

### Modules and players are installed at the end

Once root is verified, the guide offers two optional extras before it finishes:

1. **Apps**, each downloaded from its GitHub release and checked against a pinned hash:
   - **onn Updater** ([ONN4k-Module-Updater](https://github.com/kushmint/ONN4k-Module-Updater)): installs and updates the players
     and modules on the onn itself. See [onn Updater](#onn-updater).
   - **VLC FEL** v0.1.3 and **Kodi FEL** v22.0 experimental.4, players with Dolby Vision FEL, by
     **[signde](https://github.com/signde)** ([VLC](https://github.com/signde/vlc-fel-android/releases),
     [Kodi](https://github.com/signde/xbmc/releases)). They install alongside any stock VLC/Kodi. signde's builds now
     support the onn directly and replace the ONN4k-FEL-Players builds used here before.
   - **Felo** v0.3.0, a player for a [Silo](https://github.com/Silo-Server) media server with Dolby Vision FEL, also by
     **signde** ([releases](https://github.com/signde/silo-android/releases)). signde made it work
     on the onn and tested it there.

   signde marks all three as experimental. Kodi is also given access to all files, so it can play local and USB media.
2. **Magisk modules** bundled in `modules/`. Pick all of them or just the ones you want; the onn
   restarts to load them.
   - **Dolby Vision FEL** ([ONN4k-Dolby-Vision-FEL](https://github.com/kushmint/ONN4k-Dolby-Vision-FEL)),
     bundled version **2026.12.28.1** (a Dolby Vision TV no longer stays on LLDV after a wake, new look for its settings app, no more green flashes in FEL videos at 60 Hz, no black screen after leaving
     a player, *Off* fixed, *Stock DV* check with a one-press fix, *Save bug report*)
   - **Lossless audio passthrough**, TrueHD/Atmos and DTS-HD MA
     ([ONN4k-Lossless-Audio](https://github.com/kushmint/ONN4k-Lossless-Audio)),
     bundled version **v2.3** (7.1 DTS-HD MA and DTS:X now bitstream in ExoPlayer apps such as Nuvio and Just Player)
   - **Syncler DV FEL** ([ONN4k-SynclerPatchModule](https://github.com/kushmint/ONN4k-SynclerPatchModule)),
     bundled version **2026.12.24.1** (with Syncler's *Enable auto refresh rate* on, 24 fps
     FEL titles switch the display to 23.976 Hz soon after they start)
   - **Nuvio DV FEL** ([ONN4k-NuvioPatchModule](https://github.com/kushmint/ONN4k-NuvioPatchModule)). In Nuvio, set
     *Dolby Vision Handling* to *Off (native)*.
   - **Stremio DV FEL** ([ONN4k-StremioPatchModule](https://github.com/kushmint/ONN4k-StremioPatchModule))
   - **Plex DV FEL** by **[krishabang](https://github.com/krishabang)**
     ([onn-plex-fel](https://github.com/krishabang/onn-plex-fel)), bundled version **2026.12.18.1**. Its author tested it with
     Plex 10.26.0.2578 only; I haven't tested it. It loads only into Plex. The file has to direct play: a server transcode removes the FEL layer.
   - **Power menu** ([ONN-4k-PowerMenu](https://github.com/kushmint/ONN-4k-PowerMenu)), bundled version **v2.0**: hold the
     remote's power button for Android's Power off / Restart menu. A short press still sleeps the onn. It doesn't need Zygisk or
     the Dolby Vision FEL module. **After Power off the remote can't wake the onn: you have to unplug it and plug it back in.**
   - **Task switcher** ([ONN4k-Task-Switcher](https://github.com/kushmint/ONN4k-Task-Switcher)), bundled version **v1.3**:
     double-press the remote's Home button for a list of running apps — switch to one, close one, or close them all. One press
     still goes Home, and holding Home still opens Google TV's side panel. It doesn't need Zygisk. **Another app that uses the
     Home button (such as TV Recents) will clash with it — remove or disable that first.**

   The Syncler, Nuvio, Stremio and Plex modules play Dolby Vision FEL in each app's built-in player. They need **Zygisk**
   turned on in Magisk's settings and the Dolby Vision FEL module installed.

Both are optional. Press Enter to skip, and install them any time later with
`run_onn2026.bat install-apps` and `run_onn2026.bat install-modules`. Modules only add files under
`/data/adb/modules` and never touch firmware. If a module causes trouble, boot Magisk safe mode by
holding the remote's Back button or a direction button during start-up.

These commands use the onn the guide saved, so no options are needed. If several onns are saved, the command
lists them; add `--connection <file>` to pick one. For an onn the guide never saw, add
`--target <onn IP address>:5555` (for example `--target 192.168.1.50:5555`).

**Already rooted with an older bundle?** Either install the new module zip from its
[release page](https://github.com/kushmint/ONN4k-Dolby-Vision-FEL/releases/latest) in the Magisk app, or download
the latest `onn2026-windows.zip` and run `run_onn2026.bat install-modules` (it installs every module in the zip's
`modules/` folder over the installed ones). Then restart the onn. The Dolby Vision FEL module keeps its settings.

**Unlocking factory-resets the onn and could brick it.** Read the warnings below before you start.

---

## onn Updater

[onn Updater](https://github.com/kushmint/ONN4k-Module-Updater) keeps the players and modules up to date without a computer. Pick items
with the remote and press **Install selected**. It checks GitHub every 6 hours and shows a notification when there is
something new; you choose what to install. It needs Magisk root, so choose **Grant** when Magisk asks. Modules become
active after a restart.

**Have VLC or Kodi from ONN4k-FEL-Players?** signde's builds have a different signing key, so Android can't install them
over the old ones. `install-apps` leaves the old player alone and tells you. Open onn Updater and install the player
there: it moves you to signde's build and keeps your settings. It can't do that if another profile on the onn has used
that player.

### Credits for the players and modules

- **[signde](https://github.com/signde)**: VLC FEL, Kodi FEL and Felo, and the Fire TV FEL work the onn support builds on.
- **[krishabang](https://github.com/krishabang)**: the Plex DV FEL module.
- **[djnice](https://github.com/djnice)**: the original VLC FEL for Android and the FEL kernel module design.

## About the original tool

**v1.0.0** — Full network-only unlock and root for both US (`jarvis2`) and Canada/ROW (`jarvis2_row`).

> **This fork adds Canada/ROW (`jarvis2_row`) support** with full network-only DSU root — no USB cable required. See the [Canada/ROW section](#canadarow-variant-jarvis2_row) below.
> Original work by [openensemble](https://github.com/openensemble/onn-4k-pro-2026-unlock-root) — full credit to them for discovering the AVB TA unlock method and building the guided installer. This fork extends it.

---

[**Project website — compatibility, setup and measured results**](https://kushmint.github.io/onn-4k-pro-2026-unlock-root/)

<p align="center">
  <img src="assets/images/onn-4k-pro-us-and-canada.jpg" width="620" alt="US and Canadian 2026 onn 4K Pro boxes side by side — both supported">
</p>

**US and Canadian 2026 onn 4K Pro — both fully supported.** Left: US model (JUSA serial). Right: Canadian/ROW model (JCA serial, bilingual packaging).

A guided, network-only unlock and root installer for the **2026 onn 4K Pro
(`jarvis2`)**. Run `run_onn2026.bat` and follow the instructions in its window.
The guide runs the commands and restarts, keeps track of the files, looks for the
same onn after IP changes, verifies permanent root, and turns off automatic system updates.
A USB data cable or USB drive is not required.

**Measured result, November 10, 2026:** persistent unlock and permanent
**Magisk 30.7** root worked on one replacement unit on **slot B**. Root survived normal Android
boot and Magisk's additional-setup reboot. The original Android installation
returned, SELinux remained **Enforcing**, the flashed image matched its readback,
and the temporary DSU installation was removed. No temporary-root exploit or
custom startup script was used.

### 🇺🇸 US model (`jarvis2`)

| Item | Value |
| --- | --- |
| Device | 2026 onn 4K Pro, `jarvis2`, AMLS905X5M / S7D |
| Android | **14**, API **34** |
| Build ID / incremental | **URO3.260203.035.A1 / 15640252** |
| Security patch | **2026-06-01** |
| Bootloader | **01.01.260525.135322** |
| Serial prefix | **JUSA** |
| Active slot | **`_a` or `_b`**, detected and bound for the entire workflow |
| Userspace | **ARM32 / `armeabi-v7a`** |
| Root target | Active **`init_boot_a`** (`mmcblk0p22`) or **`init_boot_b`** (`mmcblk0p23`), 8 MiB |

### 🇨🇦 Canada/ROW model (`jarvis2_row`)

| Item | Value |
| --- | --- |
| Device | 2026 onn 4K Pro, `jarvis2_row`, AMLS905X5M / S7D |
| Android | **14**, API **34** |
| Build ID / incremental | **URO3.260203.009.A2 / 15016191** |
| Bootloader | **01.01.260304.134947** |
| Serial prefix | **JCA** |
| Partition layout | Identical to US (`init_boot_a` = `mmcblk0p22`, `init_boot_b` = `mmcblk0p23`) |
| Userspace | **ARM32 / `armeabi-v7a`** |
| Root target | Active **`init_boot_a`** (`mmcblk0p22`) or **`init_boot_b`** (`mmcblk0p23`), 8 MiB |

This is support for those **exact builds**, not every Android 14 firmware.
Other builds, Android versions, and the older 2024 `jarvis` are
outside the supported profile. The script checks these values and stops on a
mismatch. Do not edit the profile to bypass a mismatch.

**Both active slots have successful unlock and root results on the supported
firmware.** The project maintainer confirmed successful community slot-A
installations on November 13, 2026. Slot B has the measured hardware results above.
See [the results and community update](docs/RESULTS.md).

The installer uses the current active slot and never switches slots. Its DSU
helper, backup, flash and verification are bound to that slot and physical unit.
Before flashing, it checks the active partition's mapping, 8 MiB size and exact
pinned stock-image hash, and saves a verified backup. If any check fails it
stops. A slot change also stops the saved workflow; the inactive slot is not
used as a fallback. Existing slot-B connection and installation records remain
valid, including completed or uncertain attempt journals.

**Unlocking will factory-reset your onn and erase its apps, accounts, settings
and other data. Unlocking or rooting could brick it: it may stop working and
may not be recoverable.** Back up anything you want to keep before starting.
After the unlock reboot, **complete the factory reset in Android Recovery on
the TV**, following its on-screen controls to confirm the data wipe. Then finish
Android setup, connect Ethernet or Wi-Fi, and re-enable debugging when prompted.

The guide shows **Accept / Decline** buttons for both factory reset/data loss and
possible permanent bricking. Use the arrow keys or Tab to choose, then press
Enter; you do not need to type a confirmation phrase. Decline is selected
initially. The same buttons confirm unlocking and installing root. An
already-unlocked onn skips the unlock step. Acceptance is saved for the selected device.

An independent way to restore a bad root installation has **not been proven**.
A stock backup does not guarantee recovery. Read the [recovery details](docs/RECOVERY.md).

---

## Canada/ROW variant (`jarvis2_row`)

**Hardware verified on:** a jarvis2_row unit, URO3.260203.009.A2 / 15016191, bootloader 01.01.260304.134947, November 15, 2026.

The Canadian/international onn 4K Pro ships with a `jarvis2_row` firmware variant. It uses
identical hardware to the US model — same Amlogic S905X5M SoC, same partition layout, same
AVB Trusted Application misconfiguration. The guide auto-detects the ROW variant from the
device fingerprint and applies the correct identity values.

**The full network-only DSU path works on ROW hardware.** No USB cable is needed. The guide
downloads the US OTA, builds a temporary Android system from it, boots it on the ROW device
via DSU, installs Magisk from inside that temporary system, and reboots back to the original
Canadian Android with permanent root. The US init_boot and DSU system image are fully
compatible with ROW hardware — both models share the same S905X5M GKI ramdisk.

Inside the DSU on ROW hardware, the device reports a hybrid fingerprint
(`jarvis2_row` vendor + US build number). The guide handles this automatically.

| Item | Canada/ROW value |
| --- | --- |
| Device codename | `jarvis2` (same hardware as US) |
| Firmware variant | `jarvis2_row` |
| Build ID / incremental | **URO3.260203.009.A2 / 15016191** |
| Bootloader | **01.01.260304.134947** |
| Serial prefix | **JCA** (US is JUSA) |
| Partition layout | Identical to US (`init_boot_a` = `mmcblk0p22`, `init_boot_b` = `mmcblk0p23`) |
| ABI | `armeabi-v7a` (identical to US) |

### What was verified on hardware

- AVB TA unlock: `secure_lock_state` 1→0, 1 write invocation ✅
- Full network-only DSU path (no USB cable): stock DSU boot + return, root DSU boot + Magisk flash ✅
- Magisk 30.7 root installed and verified ✅
- Widevine L1 preserved post-unlock ✅
- SELinux: Enforcing ✅
- DSU cleanup (temporary system removed, uploads deleted) ✅
- Automatic OTA updates disabled ✅

### How to run it

The guide works exactly the same as for the US model — no flags or changes needed:

Run **`run_onn2026.bat`** from the zip.

The guide detects `jarvis2_row` automatically and displays a note explaining
that the US OTA is used as the firmware source (the init_boot image is fully
compatible — both models share the same S905X5M GKI ramdisk).

### Alternative: fastboot (requires USB-A cable)

If you prefer to skip the DSU path (e.g. you already have a USB-A cable handy),
you can flash the Magisk-patched init_boot directly via fastboot after the
guide completes the unlock:

```sh
# After unlock, the guide will have produced a Magisk-patched init_boot.
# Connect the onn via USB-A cable, then:
adb reboot fastboot
# Wait for fastbootd prompt
fastboot flash init_boot_a <path-to-magisk-patched-init_boot.img>
fastboot reboot
# Open Magisk on the TV and complete additional setup
```

The patched image is saved in `work/<session>/patched-init_boot.img` after the
`prepare-root` step completes.

---

## Support this fork

If this saved you time or a USB cable, consider a donation. Building and testing
Canada/ROW support took real hardware, real time, and a lot of debugging.

**Bitcoin:** `bc1qneqyj49zvxceyxt4vupnqlet2n7kxppgelqv8w9qdf3xzw98t5tqcqw7xy`

---

## What you need

- A 64-bit Windows 10 or 11 PC with at least **12 GiB free** and an internet connection.
- The supported onn firmware listed above, with at least **8 GiB free**.
- The onn connected to a TV you can watch, its remote, and a steady power supply.
- The PC and onn on the same trusted network.
- **`onn2026-windows.zip`** from the
  [latest release](https://github.com/kushmint/onn-4k-pro-2026-unlock-root-windows/releases/latest).

That's all. You don't need to install Python, adb, the Android NDK or any other tools; the
batch file includes or fetches them all. It downloads what it needs as it goes (the Android
build tools once, then about 911 MB of matching firmware), and it checks the tools before
anything on the onn is unlocked.

Using Linux instead? Follow the
[Linux original](https://github.com/kushmint/onn-4k-pro-2026-unlock-root).

## Start the guided walkthrough

Run **`run_onn2026.bat`** from the zip. **It starts the whole walkthrough, from unlocking through root.**

Follow the script's on-screen instructions to complete each step.

When it asks you to open Magisk, use **Settings > Apps > See all apps > Magisk >
Open** on the TV. Magisk may not appear in Google TV's regular app list.
Finish its additional setup and restart, then stay at the TV with the remote
before starting root verification. Select **Grant** for **Shell** when prompted.

If you miss the prompt, Magisk can remember a denial. Open Magisk's **Superuser**
screen and allow **Shell**, or remove only Shell's saved entry to request a fresh
prompt. The guide waits for Enter before the first check and each permission
retry. You can also type `q`, rerun `run_onn2026.bat`, and select the same onn
to resume verification. An existing grant can pass without another TV prompt.

## Leaving and returning

Type **q** at a prompt to leave. To return, run `run_onn2026.bat` again and
select the same onn. Its completed steps and file paths are remembered. During a
critical device operation, Ctrl-C asks the guide to finish and save that step,
then stop before the next one.

If a write or restart has an uncertain result, the guide stops. Restarting the
guide **does not repeat that action**. Keep the onn in its current state and
preserve the saved receipts for inspection. If a completed result was saved
before the window closed, the guide can continue after that completed step.
Ordinary connection failures and read-only checks can be checked again.

Keep the `work\` folder next to `run_onn2026.bat`. It contains device identities, acceptance,
progress, attempt records and backups. A completed guide reports its last saved
successful result when reopened; that is not a fresh live device check.

### Remove temporary leftovers and start again

If an upload or temporary-system installation was interrupted, the guide offers
**Remove temporary system and start again**. You can also choose **R** when
reopening unfinished setup, or request that option directly:

```bat
run_onn2026.bat guide --restart-dsu
```

Select the same onn and review the removal prompt. This requires the supported,
unlocked **original Android** to be running, with any temporary system disabled.
The guide removes the temporary DSU image/data and its `onn26-stock-…raw.gz` /
`onn26-root-…raw.gz` downloads, including incomplete uploads. It then prepares
and uploads fresh images and repeats the two temporary boots. An already-unlocked
onn skips unlocking.

Previous progress, logs, attempt records and backups stay in `work/`. Each restart
uses new temporary-system attempt records; old receipts cannot authorize the new
attempt. A freshly extracted zip can remove device-side leftovers with this option, but
cannot recover records that were deleted. Keep your original work folder.

This option refuses an attempted permanent-root write, an existing permanent-root
installation, a running/enabled guest, or an unresolved reboot on the same boot.
It does not bypass firmware or stock-image checks. If cleanup loses its connection,
rerun the guide to inspect the current state and explicitly confirm recovery again.
See [recovery and failure handling](docs/RECOVERY.md) before changing a device
whose firmware write or reboot is uncertain.

### The two temporary boots

The **first DSU boot is a test** to check that temporary Android starts and that
the onn can return to original Android. Observe the setup screen, skip setup,
sign-in and debugging settings, then follow the prompt to power-cycle once back
into original Android. **Root is not installed during this test.** The guide
checks the original system after it returns, then prepares and starts a second
DSU boot for root installation. ADB inside the test system is not required.

The **second DSU boot is for root installation**: pair the remote if needed,
connect Ethernet or Wi-Fi, and **stay in this system with the power on**. This image
already starts network ADB on **port 5555** with the computer's public key included.
Continue in the guide once the network is connected so it can try that prepared
connection before you open debugging settings or sign in to Google. Google
account setup is not a step in this guide. If it cannot connect, use the
reconnection screen's debugging/pairing instructions as troubleshooting.

## More than one onn, or a changed IP

Use the same guide for multiple supported **2026** units, **one at a time**.
Choose the intended unit from the saved-device list, or choose **Add another onn**.
Each has its own serial, progress, prepared images, backups and attempt records.
Stock downloads can be reused. The older 2024 onn needs its separate installer.

**Enter the IP address once when adding each new onn.** The first connection
does not automatically discover new units. Once saved, the guide can look for
that same onn automatically after an address change. Room names are yours to
choose; leaving the name blank uses the hardware serial.

Before a device action, the guide checks the saved serial, firmware, bootloader
and slot. After an IP change it looks for that same unit. Another onn taking the
old address is rejected, even if its firmware is identical. If discovery cannot
confirm one device, the guide asks you to check Wi-Fi/debugging or enter its new
address; it does not select a different onn automatically.

When the saved address is unavailable, discovery also checks ADB's mDNS
advertisements for a changed wireless connection port and tries the prepared
image's port 5555 at the saved IP. Paired devices are recognized when ADB lists
their connection service name instead of an IP address. Pairing ports are excluded,
and a discovered address must pass the same device checks. If multicast discovery
is unavailable, enter the **IP:connection-port**
shown on the TV. If pairing is needed, open a Command Prompt in the zip's `bin\`
folder, run `adb pair IP:PAIRING_PORT` and enter the code shown on the TV, then use the separate connection port
in the guide. See [Android's wireless ADB instructions](https://developer.android.com/tools/adb#connect-to-a-device-over-wi-fi).

## Preview and advanced use

For a text overview without contacting any device:

```bat
run_onn2026.bat guide --preview
```

### Common options

Open a Command Prompt in the zip folder and add options after `run_onn2026.bat`.

| Flag | Description |
| --- | --- |
| `--target IP:PORT` | Connect to a specific device address (default: auto-detect) |
| `--adb C:\path\to\adb.exe` | Custom ADB binary (default: the bundled `adb`) |
| `--work C:\path\to\dir` | Working directory for progress, backups and receipts (default: `work\` in the zip folder) |
| `--ndk C:\path\to\ndk` | Android NDK folder (default: the bundled one, downloaded on first run) |
| `--reinstall` | Skip the existing-root check; use when re-running on an already-rooted device |
| `--restart-dsu` | Remove leftover temporary Android/uploads and start the DSU process again |
| `--preview` | Show a text overview of all steps without contacting any device |

Example with all common options:

```bat
run_onn2026.bat --target 192.168.1.50:5555 --work D:\onn-root-work guide
```

The [advanced command reference](docs/MANUAL.md) retains the individual commands
for inspection and reviewed manual work. Use `run_onn2026.bat --help` for
the full list. Do not mix manual mutations into an active guide.

## If the temporary-system build stops

`build-offline-dsu` prepares the temporary Android images on your computer.
Build time depends on CPU and storage speed. This step now shows its current
stage and compression progress and has a **20-minute overall limit**. A tool
failure stops it immediately. Reaching the limit or pressing Ctrl-C stops the
build and its tools and preserves the logs.

After a failed or cancelled build, run `run_onn2026.bat` again from the same
folder and keep the existing `work\` folder. The guide retries the local build
in a fresh session and reuses the completed unlock and on-device patch records.
It will only stage a temporary system after the new build passes validation.

For a tool failure, the error gives its exit code and the combined
`NNN-build-offline-dsu.log` path. The named tool log under that session's
`dsu-build/` directory contains the tool's detailed output. Existing timeout
receipts from older versions remain available for diagnosis.

The zip's bundled EROFS tools are the tested versions. If a build tool is reported
missing or fails its version check, extract a fresh copy of the zip and copy your
`work\` folder across, then resume the guide.

The image is now packed **single-threaded** (`mkfs.erofs --workers=1`). This avoids a
deadlock in the bundled EROFS tools' multithreaded compressor on PCs with many CPU
cores — see the [changelog](#changelog). The packed image is byte-identical; only the
hang is removed. A stalled build showing no CPU use and a 0-byte `mkfs.log` was the old
symptom.

### "Building the temporary Android filesystem failed (exit 2816)": Microsoft Defender

Exit code **2816** means the bundled `mkfs.erofs` crashed (Cygwin reports a crash
from signal 11, a segmentation fault, as 2816). A normal tool error exits with 1.
On a reported fresh Windows 11 PC the cause was **Microsoft Defender real-time
protection** scanning the image while `mkfs.erofs` was writing it. With Defender
paused, the same build went through.

Rather than turning Defender off, exclude just the tool's folder. Open
**PowerShell as administrator** and run this, changing the path to wherever you
extracted the zip:

```powershell
Add-MpPreference -ExclusionPath "C:\Temp\onn2026-windows"
```

Then run `run_onn2026.bat` again from the same folder. The build is a
computer-only step and is safe to rerun. Remove the exclusion once the onn is
rooted:

```powershell
Remove-MpPreference -ExclusionPath "C:\Temp\onn2026-windows"
```

If you paused real-time protection instead, turn it back on afterwards (Windows
also turns it back on by itself after a while). Other antivirus products can
cause the same crash; exclude the folder in them the same way.

## If a download fails with `CERTIFICATE_VERIFY_FAILED`

Use release **v2026.12.12.1 or later**. A fresh Windows install holds only a
few root certificates and downloads the rest the first time Edge or another
Windows component needs them. Python never triggers that download, so older
bundles could stop with `certificate verify failed: unable to get local issuer
certificate`, even with every update installed. The tool now also trusts a
bundled copy of Mozilla's CA list (`app/certs/cacert.pem`). Every download is
still checked against its pinned SHA-256. Your saved progress carries over:
extract the new zip, copy your `work\` folder across, and run
`run_onn2026.bat` again.

## Collect a slot-A diagnostic report

Run the separate read-only collector. It accepts **slot A or B**, including a
locked 2026 `jarvis2` or `jarvis2_row`. The report distinguishes slots accepted
by the installer from slots with hardware-verified unlock/root results.
It uses the zip's bundled Python and `adb`; no root, NDK or firmware download is required.

Enable debugging on the onn, open a Command Prompt in the zip folder, then replace
`ONN_IP` with its IP address:

```bat
python\python.exe app\tools\slot_report.py --adb bin\adb.exe --target ONN_IP
```

The default ADB port is 5555; use `--target ONN_IP:PORT` if needed. Accept the
debugging prompt on that onn and rerun if the collector reports unauthorized. It connects only to the address
you specify and checks the same physical unit, firmware, slot and boot throughout
collection. Optional `--expect-serial SERIAL` also checks the initial physical
identity. Neither the address nor serial appears in the shareable report.

The collector reads firmware and AVB properties, both slots' partition mappings,
accessible partition sizes, available boot-control/update status, and init_boot
hashes when ordinary shell access and the expected partition length permit it.
Permission denials and missing tools are recorded as unavailable information.
An unreadable partition is not evidence that the slot is damaged or unsupported.

Results are saved in a new `app\work\slot-reports\` folder inside the zip folder:

- **`slot-report.txt` or `slot-report.json`:** review and attach one to the issue.
  These contain selected diagnostic facts, with address, serial and boot ID omitted.
- **`private.json`:** raw command receipts containing device identifiers; keep
  this file local. Do not attach the entire output directory.

This script does not request root, install an app, write settings or firmware,
reboot, switch slots, or run the unlock installer. A completed report means the
collection finished; it does **not** establish that slot A is safe to unlock/root
or that the inactive slot contains a usable installation. Leave the firmware
profile and active slot unchanged when collecting a report.

## What was tested

**US jarvis2 (openensemble):** The underlying unlock, DSU return, DSU root console,
single init_boot flash, readback, Magisk setup and subsequent root were measured on
one supported unit. The packaged builder completed a clean build and metadata/content
round trip; its helper's loaded ELF sections match the tested helper for the same binding.
The packaged permanent-root verifier was also run on that unit.

**Canada/ROW jarvis2_row (this fork):** AVB TA unlock, full network-only DSU root path
(stock DSU boot + return, root DSU boot + Magisk install + flash + readback + cleanup),
Magisk 30.7 permanent root, Widevine L1 preservation, SELinux Enforcing, and OTA update
blocking were all verified on hardware (a jarvis2_row unit, slot A, November 15, 2026).
The complete DSU lifecycle was tested: OTA download, DSU image build, stock rehearsal
boot, root installation boot, init_boot flash with readback verification, DSU removal,
and upload cleanup. Fastboot flash of Magisk-patched US init_boot was also independently
verified on the same unit.

The host tests cover identity/slot/boot mismatches, prior attempts, enable/reboot
failures, interrupted writes, changed IP addresses, other onns at an old address,
unauthorized devices, ambiguous identities and separate household profiles.
The guide tests also cover required risk acceptance, saving progress, resuming
confirmed results, and refusing to repeat uncertain operations. The new guide,
automatic restarts and reconnect behavior have been tested with simulated device
responses. See the
[validation details and rebuild commands](docs/BUILD.md).

## What was not tested

- Recovery after a power loss or an unbootable modified `init_boot` image.
- ROW slot B (slot A verified; slot B partition layout is identical but has not been hardware-tested on ROW).

Passing the tests does not guarantee bug-free behavior or recovery from a failed
installation. See the [recovery limitations](docs/RECOVERY.md).

## Changelog

### 2026-12-28

- **Updated: Dolby Vision FEL module 2026.12.27.1 → 2026.12.28.1** (release v2026.12.28.1)
  ([release](https://github.com/kushmint/ONN4k-Dolby-Vision-FEL/releases/tag/v2026.12.28.1)): a Dolby Vision TV could
  stay on LLDV after a wake until a reboot, and its settings app now shows the installed release. Already rooted? Update it
  with onn Updater, run `run_onn2026.bat install-modules` again, or install the module zip in the Magisk app. Your settings are kept.

### 2026-12-27

- **Updated: Dolby Vision FEL module 2026.12.23.1 → 2026.12.27.1** (release v2026.12.27.1)
  ([release](https://github.com/kushmint/ONN4k-Dolby-Vision-FEL/releases/tag/v2026.12.27.1)): its settings app has a
  new look, and pressing *Apply* no longer moves the highlight to the brightness slider. Already rooted? Update it with
  onn Updater, run `run_onn2026.bat install-modules` again, or install the module zip in the Magisk app. Your settings are kept.

### 2026-12-24

- **Changed: VLC and Kodi are now [signde](https://github.com/signde)'s own builds**
  ([VLC FEL v0.1.3](https://github.com/signde/vlc-fel-android/releases/tag/v0.1.3-fc3-experimental),
  [Kodi FEL experimental.4](https://github.com/signde/xbmc/releases/tag/v22.0-fel-experimental.4)), which now support the
  onn. In my test a TrueHD clip played at full speed in this VLC; in the old one it ran at about half speed. If you have the old
  players, move to these with onn Updater to keep your settings.
- **Added: [onn Updater](https://github.com/kushmint/ONN4k-Module-Updater)**, an app that installs and updates the players and modules on
  the onn itself.
- **Added: Felo v0.3.0** by signde, a player for a Silo server with Dolby Vision FEL. signde made it work on the onn too.
- **Added: Plex DV FEL module 2026.12.18.1** by [krishabang](https://github.com/krishabang/onn-plex-fel). Needs Zygisk and the
  Dolby Vision FEL module.
- `install-apps` never uninstalls anything. It leaves a player alone if it has another signing key or is already newer.
- **Added: Power menu module v2.0** ([ONN-4k-PowerMenu](https://github.com/kushmint/ONN-4k-PowerMenu)): hold the remote's power
  button for Power off / Restart. After Power off the remote can't wake the onn: unplug it and plug it back in.
- **Updated: Syncler DV FEL module 2026.11.26.2 → 2026.12.24.1**
  ([release](https://github.com/kushmint/ONN4k-SynclerPatchModule/releases/tag/v2026.12.24.1)): 24 fps FEL titles switch the
  display to 23.976 Hz soon after they start, only with Syncler's *Enable auto refresh rate* setting on.

### 2026-12-23

- **Updated: FEL players** (VLC and Kodi) v2026.12.16 → v2026.12.23 (release v2026.12.23.2)
  ([release](https://github.com/kushmint/ONN4k-FEL-Players/releases/tag/v2026.12.23)): Kodi showed no picture for
  Dolby Vision profile 7 films on some setups when FEL was not available, for example with the module's
  output set to *Off*. Already rooted? Run `run_onn2026.bat install-apps` from the new zip, or install the APKs over
  the old ones. Your settings are kept.
- **Updated: Dolby Vision FEL module 2026.12.07.2 → 2026.12.23.1** (release v2026.12.23.1)
  ([release](https://github.com/kushmint/ONN4k-Dolby-Vision-FEL/releases/tag/v2026.12.23.1)): fixes green
  flashes and hitching in FEL videos at 60 Hz, a black screen after leaving a player, and a green picture
  with the output set to *Off*. Already rooted? Run `run_onn2026.bat install-modules` again, or install the module zip
  in the Magisk app. Your settings are kept.

### 2026-12-16

- **Fixed: `install-modules` and `install-apps` stopped with "Supply one explicit --target"** when run
  with no options, as this README says to (release v2026.12.16.4). They now use the onn the guide saved;
  with several saved onns they list them for `--connection`. A failed module install at the end of the
  guide now shows a retry page instead of ending as a stop, and a missing module file says so.
- **Updated: Lossless Audio module v2.2 → v2.3**
  ([release](https://github.com/kushmint/ONN4k-Lossless-Audio/releases/tag/v2.3)), bundled as
  `modules/onn-lossless-passthrough-v2.3.zip`.
  - **Fixed: 7.1 DTS-HD MA and DTS:X tracks were decoded to 7.1 PCM in ExoPlayer apps**
    (Nuvio, Just Player and others) instead of being bitstreamed. MKV DTS tracks are read as
    plain DTS, and the box only advertised plain DTS up to 5.1, so ExoPlayer refused
    passthrough for 8-channel tracks. The module now adds a 7.1 DTS profile to the audio
    policy. No binary changes. 5.1 tracks and other players (Stremio, Kodi) were not affected.
  - Tested in Nuvio on the Canadian unit with a Denon AVR: DTS:X 7.1 now shows DTS:X on the
    receiver; TrueHD 7.1 Atmos and DTS-HD MA 5.1 still bitstream.
  - **Already rooted?** Flash `onn-lossless-passthrough-v2.3.zip` in the Magisk app, or run
    `run_onn2026.bat install-modules` from the new zip, then restart the onn.
- **Added: Nuvio and Stremio DV FEL modules** (2026.12.15.1). Both need Zygisk and the Dolby
  Vision FEL module, like Syncler.
- **Updated: FEL players** (VLC and Kodi) to
  [ONN4k-FEL-Players v2026.12.16](https://github.com/kushmint/ONN4k-FEL-Players/releases/tag/v2026.12.16),
  with the frame-cadence fix.

### 2026-12-12

- **Fixed: downloads failing with `CERTIFICATE_VERIFY_FAILED` on fresh Windows
  installs** (release v2026.12.12.1). The tool now also trusts a bundled copy of
  Mozilla's CA list (`certs/cacert.pem`) alongside the Windows store. Downloads
  are still SHA-256 pinned. See
  [If a download fails](#if-a-download-fails-with-certificate_verify_failed).
- **Documented: `mkfs.erofs` crash (exit 2816) caused by Microsoft Defender.**
  Excluding the tool's folder from real-time scanning lets the build finish. See
  [exit 2816](#building-the-temporary-android-filesystem-failed-exit-2816-microsoft-defender).
- A test that could loop forever and use up all memory now ends normally. This
  affects only the tests, not the tool.

### 2026-12-04

- **Fixed: temporary-system build could hang forever on multi-core PCs.** During
  *Building the temporary Android filesystem*, the bundled `mkfs.erofs`
  (erofs-utils 1.8.10) deadlocked in its multithreaded `--tar` + lz4hc compression
  path when it defaulted to one worker per CPU core (for example 16 workers on a
  16-core PC). The step stalled with no CPU use and a 0-byte `mkfs.log` until the
  20-minute limit tripped. The builder now passes `mkfs.erofs --workers=1`, forcing
  single-threaded packing, which sidesteps the deadlock. **The packed image is
  byte-identical** — only the hang is removed — so there is no change to device-side
  behaviour or any safety check. Single-core PCs were never affected. Files:
  `tools/build_dsu.py` (added `--workers=1`) and `NATIVE_SHA256.json` (updated the
  bundled-input hash to match the patched script, so the guide's integrity check
  still passes).

## Credits

Original unlock method, guided installer, safety architecture, and all initial
hardware verification by [openensemble](https://github.com/openensemble/onn-4k-pro-2026-unlock-root).
Canada/ROW (`jarvis2_row`) support, slot diagnostic extension, and ROW hardware
verification by [kushmint](https://github.com/kushmint).

## Licenses

See [third-party license information](THIRD_PARTY.md).
