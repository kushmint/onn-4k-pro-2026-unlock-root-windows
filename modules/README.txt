Optional Magisk modules
=======================

Put any Magisk module .zip files you want installed in THIS folder (for example
your audio module and your Dolby Vision / "dv" module). Each must be a real
Magisk module zip (it contains a "module.prop" file inside).

After your onn is rooted and root has been verified, install them with:

    run_onn2026.bat install-modules

That installs every .zip in this folder. To pick specific files instead:

    run_onn2026.bat install-modules --module C:\path\to\audio.zip --module C:\path\to\dv.zip

Add --reboot to restart the onn automatically afterwards:

    run_onn2026.bat install-modules --reboot

Notes
-----
- This only runs after root works: it uses Magisk's own Shell root access (the
  same "allow Shell" grant from the verify step). If Magisk has not granted it,
  the command prints the step-by-step instructions to fix it.
- Modules are installed with "magisk --install-module" and take effect on the
  next reboot. Nothing is written to firmware partitions.
- The Syncler, Nuvio, Stremio and Plex modules (onn-syncler-fel-*.zip,
  onn-nuvio-fel-*.zip, onn-stremio-fel-*.zip, onn-plex-fel-*.zip) need Magisk's Zygisk turned on,
  and need the onn_dvfel (Dolby Vision FEL) module installed too. To turn
  Zygisk on: open the Magisk app > Settings (gear icon) > switch on "Zygisk",
  then reboot the onn. Without Zygisk these modules do nothing.
- Nuvio: set Nuvio's "Dolby Vision Handling" to "Off (native)".
- The Plex module is by krishabang (https://github.com/krishabang/onn-plex-fel,
  GPL-2.0-or-later). It is tested with Plex 10.26.0.2578 only, and the file has
  to direct play.
- The power menu (ONN-4k-PowerMenu-*.zip) makes holding the remote's power button
  show Android's Power off / Restart menu. A short press still sleeps the onn. It
  needs no Zygisk and no Dolby Vision FEL module. CAREFUL: after "Power off" the
  remote can't wake the onn. You have to unplug it and plug it back in.
- The task switcher (onn-task-switcher-*.zip): double-press the remote's Home button
  for a list of running apps - switch to one, close one, or close them all. One press
  still goes Home; holding Home still opens Google TV's side panel. Needs no Zygisk.
  CAREFUL: another app that uses the Home button (such as TV Recents) will clash with
  it - remove or disable that one first.
- If the onn ever fails to boot after adding a module, boot Magisk SAFE MODE
  (hold a direction/Back button on the remote during startup). Safe mode
  disables all modules so you can remove the bad one, then reboot normally.
