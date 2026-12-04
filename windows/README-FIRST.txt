onn 4K Pro (2026) - Unlock and Root  -  Windows edition
========================================================

WHAT THIS IS
  A guided tool that unlocks and roots the 2026 onn 4K Pro (jarvis2 / jarvis2_row)
  over your network - no USB cable needed. Everything it needs is in this folder.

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
