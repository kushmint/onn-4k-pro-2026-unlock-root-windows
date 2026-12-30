onn 4K Pro (2026) - Unlock and Root  -  Windows edition
========================================================

WHAT THIS IS
  A guided tool that unlocks and roots the 2026 onn 4K Pro (jarvis2 / jarvis2_row)
  over your network - no USB cable needed. Everything it needs is in this folder.

WHAT IT DOES (THE STEPS)
  The guide runs this whole flow for you and checks each step:
   1. You enable debugging on the onn and accept the risks.
   2. It checks your PC and the onn.
   3. It unlocks the bootloader - this forces a FACTORY RESET that you finish in
      the onn's recovery screen (use the small physical button on TOP of the box;
      the remote usually does not work there).
   4. You set Android back up and turn debugging back on.
   5. It downloads the matching firmware + Magisk 30.7 and builds two temporary
      (DSU) system images on your PC.
   6. FIRST DSU boot - a TEST: the onn boots the temporary system once so you can
      confirm it starts. No root yet; do not sign in.
   7. You pull the onn's power and plug it back in to return to normal Android.
   8. SECOND DSU boot - the ROOT INSTALLER: do the minimal manual setup, connect
      Wi-Fi/Ethernet, and STOP at the Google sign-in screen (do not sign in).
   9. It installs permanent root (backup, flash, verify) and reboots the onn.
  10. You finish Magisk setup: open Magisk, accept "Requires additional setup" and
      let it reboot, then set Superuser access to "Apps and ADB". Do NOT update the
      Magisk app - keep 30.7.
  11. It verifies root: choose "Grant" on the Shell request that pops up on the TV
      (it disappears after a few seconds, so be ready).
  12. It removes the temporary system and turns off automatic system updates.
  13. Optional: install apps and Magisk modules; the onn reboots to load them.
      The most useful are onn Updater (installs/updates everything from the onn
      itself), the Dolby Vision FEL module, and the lossless audio passthrough
      module (TrueHD/Atmos, DTS-HD MA). It also offers FEL players (VLC/Kodi/Felo),
      per-app DV FEL modules (Syncler, Nuvio, Stremio, Plex), a power menu and a
      task switcher (double-press Home for running apps).

  Done - the onn is unlocked and permanently rooted with Magisk 30.7. If a step
  stops, nothing destructive repeats: fix it and re-run, and the guide resumes.

BEFORE YOU START - READ THIS
  * Unlocking FACTORY-RESETS the onn: it erases all apps, accounts and settings.
  * Unlocking or rooting CAN BRICK the device permanently. There is no proven
    way to recover a bad install. Only continue if you accept that risk.
  * This works ONLY on the exact supported firmware builds. The tool checks the
    device and stops if it does not match. Do not try to force it past a mismatch.

HOW TO RUN
  1. Extract this whole zip somewhere (keep the folder together - do not move
     files out of it).
  2. On the onn: enable Developer options, turn on "USB/Network debugging",
     and connect it to the same network as this PC (Ethernet or Wi-Fi).
  3. Double-click  run_onn2026.bat  (no administrator rights needed).
  4. The first run downloads the Android build tools once (about 1 GB). After
     that it starts the guide. Follow the on-screen steps.

CONTROLS
  At the Accept / Decline prompts use the Left/Right arrow keys or Tab to choose,
  then press Enter. Decline is selected first. Press q or Esc to leave a step.

OPTIONAL - CHECK THE BUILD TOOLS FIRST
  To confirm the image-build tools work on your PC before touching the onn, open
  a Command Prompt in this folder and run:  run_onn2026.bat check-tools
  It should print "host_tools_verified": true. No device or download needed.

IF WINDOWS SMARTSCREEN WARNS
  The launcher is an ordinary .bat script. Click "More info" then "Run anyway",
  or right-click run_onn2026.bat > Properties > Unblock.

WHAT'S IN THE FOLDER
  run_onn2026.bat  - start here
  app\             - the program
  python\          - a private copy of Python (nothing is installed on your PC)
  bin\             - adb and the image-build tools
  ndk\             - Android build tools (filled in on first run)
  work\            - logs, backups and receipts from your runs are saved here

Your logs and a verified backup of the device partition are kept under work\.
Keep that folder if you ever need to inspect or resume a run.
