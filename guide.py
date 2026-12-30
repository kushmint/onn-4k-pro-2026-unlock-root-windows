"""Live-device adapters for the shared guided walkthrough."""
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import subprocess
import sys
from types import SimpleNamespace

import connection
import dsu_recovery
import onn2026 as o
import root_workflow as flow
from tools.erofs_tools import check_erofs_tools
from guide_core import (Guide as CoreGuide, Paused, UI, TemporarySystemPresent, RootAccessUnavailable, accepted,
                        initial_state, validate_state, working, PREVIEW, RISK_TEXT, RISK_VERSION,
                        show_debugging_setup, ask_device_name, confirm_device, show_stopped, PAGE_TITLES, now)


class HostStore:
    @staticmethod
    def replace(path, value):
        connection.replace_record(path, value)

    @staticmethod
    def write_once(path, value):
        o.save(path, value, exclusive=True)

    @staticmethod
    def read_optional(path):
        return json.loads(Path(path).read_text()) if Path(path).is_file() else None


def load_state(path, record):
    return validate_state(json.loads(Path(path).read_text()), record)


class Guide(CoreGuide):
    def __init__(self, path, state, backend, ui):
        super().__init__(path, state, backend, ui, HostStore())


def find_ndk(explicit=None):
    if explicit:
        return Path(explicit).expanduser()
    candidates = [os.environ.get("ANDROID_NDK_HOME"), os.environ.get("ANDROID_NDK_ROOT")]
    sdk_roots = [os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT"),
                 str(Path.home() / "Android/Sdk"), str(Path.home() / "android-sdk")]
    candidates += [str(Path(root) / "ndk" / o.PROFILE["ndk_version"]) for root in sdk_roots if root]
    return next((Path(p) for p in candidates if p and (Path(p) / "source.properties").is_file()), None)


ARM_EMULATION_WARNING = (
    "============================================================\n"
    "  EXPERIMENTAL: Windows on ARM (Snapdragon / Copilot+) detected\n"
    "============================================================\n"
    "This tool and its helpers are x86-64 and are running under Windows'\n"
    "built-in x64 emulation. It will be slower, and the full unlock-to-root\n"
    "flow has NOT been tested on an ARM computer. Unlocking and flashing can\n"
    "permanently brick the onn. If anything looks wrong, stop and run this on\n"
    "an Intel/AMD PC instead. Continuing is at your own risk.")


def host_setup(args, ui):
    is_windows = sys.platform == "win32"
    machine = platform.machine()
    native_x86_64 = machine in ("x86_64", "AMD64")
    # Windows on ARM (Snapdragon/Copilot+) runs the bundled x86-64 Python and the
    # x86-64 helpers under the OS x64 emulator. Reaching this line already proves the
    # emulator works, because this interpreter is itself that emulated x86-64 build,
    # so allow it with a warning rather than rejecting the whole machine.
    windows_on_arm = is_windows and machine in ("ARM64", "aarch64")
    o.require(platform.system() in ("Linux", "Windows") and (native_x86_64 or windows_on_arm),
              "This release needs an Intel/AMD (x86-64) computer. This one reports '" + machine +
              "'. On an ARM/Snapdragon Linux machine, use an Intel or AMD Windows/Linux PC instead.")
    if windows_on_arm and not native_x86_64 and ui is not None:
        ui.say("\n" + ARM_EMULATION_WARNING + "\n")
    # Windows has no iproute2; connection.scan enumerates local subnets natively there.
    required = (args.mkfs_erofs, args.fsck_erofs, args.secilc) if is_windows \
        else ("ip", args.mkfs_erofs, args.fsck_erofs, args.secilc)
    missing = [name for name in required if not shutil.which(name)]
    install_hint = (". The Windows bundle supplies these; run it through run_onn2026.bat so they are on PATH."
                    if is_windows else
                    ". On Debian/Ubuntu: sudo apt-get install adb iproute2 erofs-utils secilc")
    o.require(not missing, "Install these computer tools before continuing: " + ", ".join(missing) + install_hint)
    # Check free space before the EROFS probe: on a full disk the probe fails with a cryptic
    # ENOSPC, so surface the clear space message first. (work already exists by this point.)
    for path in (o.ROOT, args.work):
        o.require(shutil.disk_usage(path).free >= 12 * 1024 ** 3, "Free at least 12 GiB on the computer before continuing")
    check_erofs_tools(args.mkfs_erofs, args.fsck_erofs, args.work)
    ndk = find_ndk(args.ndk)
    if ndk is None:
        ui.page("Find the Android build tools", "The Android build tools (NDK " + o.PROFILE["ndk_version"] +
                ") are needed once on this computer.")
        value = ui.ask("Enter the folder containing that NDK, or q to leave: ")
        o.require(value, "No Android NDK folder was selected")
        ndk = Path(value).expanduser()
    o.require((ndk / "source.properties").is_file() and
              re.search(r"^Pkg\.Revision\s*=\s*" + re.escape(o.PROFILE["ndk_version"]) + r"\s*$",
                        (ndk / "source.properties").read_text(), re.M),
              "That folder is not Android NDK " + o.PROFILE["ndk_version"])
    compiler = o.ndk_clang_binary(ndk)
    o.require(compiler.is_file() and (is_windows or os.access(compiler, os.X_OK)),
              "The NDK's host compiler is missing: " + str(compiler))
    key = args.adb_public_key.expanduser().resolve()
    o.require(key.is_file(), "Authorize this computer for debugging first; its ADB public key is missing")
    contents = key.read_bytes()
    o.require(len(contents.splitlines()) == 1 and b"PRIVATE" not in contents and
              len(base64.b64decode(contents.split()[0], validate=True)) == 524,
              "Use this computer's ADB public key (adbkey.pub), never its private key")
    return {"ndk": str(ndk.resolve()), "adb_public_key": str(key), "mkfs_erofs": args.mkfs_erofs,
            "fsck_erofs": args.fsck_erofs, "secilc": args.secilc}


class Backend:
    def __init__(self, args, connection_file, ui):
        self.args, self.path, self.ui = args, Path(connection_file).resolve(), ui
        self.binding = connection.load(self.path)["binding"]

    def prepare(self, phase):
        o.verify_files()
        session = o.Session(self.args.work, "guide-" + phase)
        if phase in ("host", "fetch"):
            return SimpleNamespace(s=session, device=None)
        candidate = None
        task_title = self.ui.title
        while True:
            record = connection.load(self.path)
            o.require(record["binding"] == self.binding, "The saved device identity changed; no action was started")
            device = o.Device(session, record["target"], self.args.adb)
            device.binding, device.connection_path = dict(self.binding), self.path
            try:
                found = connection.reconnect(device, self.path, candidate=candidate, scan_lan=candidate is None)
                if found["ip_changed"]:
                    self.ui.say("Found your same onn at its new address: " + (found.get("network_address") or found["target"]))
                if self.ui.title != task_title:
                    self.ui.page(task_title, "The selected onn is connected. Continuing this step...")
                return SimpleNamespace(s=session, device=device)
            except (o.Stop, OSError, ValueError) as error:
                self.ui.page("Reconnect your onn", "The selected onn could not be reached and verified.\n"
                             "The installation image normally starts network debugging automatically on port 5555.\n"
                             "Try its current IP:5555 once the network is connected. If that fails:\n"
                             "Check Developer mode, USB debugging and Wi-Fi/network debugging.\n"
                             "Wireless debugging can use a new connection port after each reboot.\n"
                             "If pairing is required, choose 'Pair device with pairing code' on the TV,\n"
                             "then run adb pair IP:PAIRING_PORT in another terminal and enter the code.\n"
                             "Use IP:CONNECTION_PORT from the main Wireless debugging screen here.\n"
                             "Accept this computer on the TV if asked.\n\nConnection details: " + str(error))
                value = self.ui.ask("Press Enter to look again, enter its new IP:port, or q to leave: ")
                candidate = connection.network_target(value) if value else None

    def invoke(self, phase, context, values):
        device = context.device
        args = SimpleNamespace(**{key: Path(value) if key in (
            "ndk", "adb_public_key", "build", "rehearsal", "stage", "patch_result", "install_result") and value else value
            for key, value in values.items()})
        if phase == "host":
            return host_setup(self.args, self.ui)
        if phase in ("baseline", "unlocked_check"):
            result = o.status(device)
            if flow.state(device) != "normal":
                raise TemporarySystemPresent("The onn already has a temporary Android installation. " + dsu_recovery.HINT)
            if phase == "baseline":
                if not getattr(self.args, "reinstall", False):
                    root = device.shell("existing-root", "test", "-x", "/debug_ramdisk/su", check=False)
                    o.require(root["returncode"] == 1 and not root["timed_out"],
                              "Root is already present, or could not be checked. This guide will not reinstall over it.")
                if dsu_recovery.downloads(device):
                    raise TemporarySystemPresent("Temporary-system uploads from earlier work are still present. " + dsu_recovery.HINT)
                space = device.text("free-space", "df", "-k", "/data").splitlines()[-1].split()
                o.require(len(space) >= 4 and space[3].isdigit() and int(space[3]) >= 8 * 1024 ** 2,
                          "Free at least 8 GiB on the onn before continuing.")
                props = device.identify()
                if o.is_row_device(props):
                    self.ui.say("\n" + o.ROW_OTA_NOTE + "\n")
            else:
                o.require(result["unlocked_on_current_boot"] and result["boot_completed"] == "1",
                          "Android has not finished an unlocked boot. Finish setup, then resume this check.")
            return result
        if phase == "unlock":
            return o.unlock(device, True)
        if phase in ("unlock_reboot", "install_reboot"):
            return flow.reboot_verified(device, phase.removesuffix("_reboot"), values["proof"])
        if phase == "fetch":
            binding = connection.load(self.path)["binding"]
            if o.is_row_device(binding):
                self.ui.say("\n" + o.ROW_OTA_NOTE + "\n")
            return o.fetch_inputs(context.s)
        if phase == "patch":
            return o.prepare_root(device, values["stock_init_boot"], values["magisk_apk"])
        if phase == "build":
            return flow.build_dsu(device, args)
        if phase in ("stock_stage", "root_stage"):
            return flow.stage_dsu(device, args)
        if phase in ("stock_wait", "root_wait"):
            return flow.dsu_status(device, args)
        if phase in ("stock_boot", "root_boot"):
            return flow.boot_dsu(device, args)
        if phase == "stock_return":
            return flow.stock_return(device, args)
        if phase == "root_ready":
            stage = flow.read(args.stage)
            flow.bound(device, stage)
            dsu_recovery.check_stage(device, stage)
            o.require(stage["kind"] == "root" and flow.state(device) == "running\ninstalled\ndisabled"
                      and device.boot_id() != stage["boot_id"], "The expected one-boot temporary system is not ready.")
            return {"temporary_system_ready": True}
        if phase == "install":
            return flow.install_root(device, args)
        if phase == "normal_check":
            patch, _ = flow.patch_receipt(device, args.patch_result)
            boot = device.boot_id()
            o.require(boot != values["install"]["boot_id"] and flow.state(device) == "installed\ndisabled"
                      and device.text("original-android", "settings", "get", "secure", "android_id") == patch["android_id"],
                      "The original Android has not returned yet. Resume this check once it has started.")
            return {"boot_id": boot, "original_android_verified": True}
        if phase == "verify":
            o.require(device.boot_id() != values["before"],
                      "No restart after Magisk setup has been observed. Finish that setup, then resume the check.")
            return flow.verify_root(device, args)
        if phase == "cleanup":
            return flow.cleanup_root(device, args)
        if phase in ("updates", "updates_check"):
            return flow.automatic_updates(device, SimpleNamespace(command="disable-updates" if phase == "updates" else "updates-status"))
        raise o.Stop("Unknown guide operation")


def select_connection(args, ui):
    if args.connection:
        connection.load(args.connection)
        return args.connection.resolve()
    rows = connection.devices(args.work)["saved_devices"]
    if rows and not args.target:
        while True:
            ui.page("Choose your onn", "Each unit keeps its own progress and backups.")
            for number, row in enumerate(rows, 1):
                ui.say(f"  {number}. {row['name']} | serial {row['serial']} | last address {row['last_target']}")
            ui.say("  N. Add another onn\n")
            choice = ui.ask("Enter a number, N for another onn, or q to leave: ")
            if choice.lower() == "n":
                break
            if choice.isdigit() and 1 <= int(choice) <= len(rows):
                return Path(rows[int(choice) - 1]["connection_file"])
            ui.say("Choose one of the listed numbers, N, or q.")
    show_debugging_setup(ui)
    ui.page("Connect your onn", "Find the onn's IP address under Settings > Network & Internet - select your network to see it.")
    target = args.target or ui.ask("Enter the onn's IP address, or q to leave: ")
    session = o.Session(args.work, "guide-select")
    while True:
        try:
            ui.page("Connect your onn", "Connecting to the selected address and checking this onn...")
            target = connection.network_target(target)
            device = o.Device(session, target, args.adb)
            session.run("adb-connect", [device.adb, "connect", target], timeout=5, check=False)
            current = connection.adb_devices(session.run("adb-devices", [device.adb, "devices", "-l"], timeout=5)["stdout"])
            device.target = connection.connected_target(device, current, target)
            device.network_address = target
            o.require(current.get(device.target) == "device", "Accept this computer's debugging request on the TV first.")
            props = device.identify()
            break
        except (o.Stop, OSError, ValueError) as error:
            ui.page("Check the connection", "This onn is not connected and verified yet: " + str(error))
            value = ui.ask("Press Enter to check that address again, enter a different IP, or q to leave: ")
            target = value or target
    name = ask_device_name(ui, props["ro.serialno"])
    confirm_device(ui, name, props["ro.serialno"])
    return Path(connection.remember(device, name))


def offer_modules(backend, ui, record):
    """After a completed root, optionally install the bundled Magisk modules.

    Shown whenever the walkthrough reaches its finished state, so re-running the
    guide on an already-rooted onn offers this again. It is optional and never
    touches firmware: a module only adds files under /data/adb/modules and can be
    disabled from Magisk safe mode. Declining leaves the verified root untouched.
    """
    folder = o.ROOT / "modules"
    zips = sorted(p for p in folder.glob("*.zip")) if folder.is_dir() else []
    if not zips:
        return
    warning = flow.power_menu_warning(z.name for z in zips)
    while True:
        listing = "\n".join("  " + str(i) + ". " + z.name for i, z in enumerate(zips, 1))
        ui.page("Install your modules (optional)",
                "Your onn is rooted. Choose which Magisk modules to install now:\n"
                + listing + ("\n\n" + warning if warning else "") +
                "\n\nInstall all, or just the ones you want (for example only audio, or only Dolby Vision).\n\n"
                "Modules only add files under /data/adb/modules - they do not touch firmware. If a module\n"
                "causes trouble, boot Magisk safe mode (hold the remote's Back or a direction button during\n"
                "start-up) to disable all modules. You can also install any time later with:  run_onn2026.bat install-modules")
        answer = ui.ask("Enter the number(s) to install (e.g. 1  or  1 2), A for all, or just Enter to skip: ").strip().lower()
        if answer == "":
            ui.say("Skipped. Install any later with:  run_onn2026.bat install-modules "
                   "(add --module <file>.zip for just one).")
            return
        if answer in ("a", "all"):
            selected = list(zips)
            break
        try:
            picks = sorted({int(token) for token in re.split(r"[\s,]+", answer) if token})
        except ValueError:
            ui.say("Please enter numbers like 1 or 1 2, A for all, or Enter to skip.")
            continue
        if not picks or picks[0] < 1 or picks[-1] > len(zips):
            ui.say("Those numbers are out of range for the list above. Try again.")
            continue
        selected = [zips[i - 1] for i in picks]
        break
    context = backend.prepare("modules")
    ui.page("Installing your modules",
            "Installing the selected module(s) now - do NOT close this window.\n"
            "Each module is uploaded and installed with Magisk; this can take up to a minute per\n"
            "module, and the onn restarts automatically once they are all installed.\n"
            "Progress appears below:\n")
    try:
        with working(ui):
            report = flow.install_modules(context.device, SimpleNamespace(module=selected, reboot=True))
    except RootAccessUnavailable as error:
        ui.page("Grant Shell access, then install modules", str(error) +
                "\n\nAfter granting it, run:  run_onn2026.bat install-modules")
        return
    except (o.Stop, OSError, ValueError, subprocess.SubprocessError) as error:
        ui.page("Module install did not finish", str(error) +
                "\n\nYour root is unaffected. Try again later with:  run_onn2026.bat install-modules --reboot")
        return
    warning = flow.power_menu_warning(item["file"] for item in report["modules_installed"])
    ui.page("Modules installed",
            "Installed " + str(report["count"]) + " module(s):\n"
            + "\n".join("  - " + item["file"] for item in report["modules_installed"]) +
            ("\n\n" + warning if warning else "") +
            "\n\nThe onn is restarting to load them. If it does not start normally, hold the remote's\n"
            "Back or a direction button during start-up to enter Magisk safe mode, which disables all\n"
            "modules so a bad one can be removed.")


def offer_apps(backend, ui):
    """After a completed root, optionally sideload onn Updater and the FEL player apps.

    Runs before offer_modules (which reboots), so the device is still up. The
    APKs are downloaded at runtime from the pinned releases and verified; they
    install like ordinary apps and need no reboot. Declining changes nothing.
    """
    players = o.PROFILE.get("fel_players") or []
    if not players:
        return
    while True:
        listing = "\n".join("  " + str(i) + ". " + p["name"] + "  (" + p.get("label", p["name"]) + ")"
                            for i, p in enumerate(players, 1))
        ui.page("Install onn Updater and FEL players (optional)",
                "These are optional extras - none of this touches your root or firmware.\n\n"
                "  - onn Updater: installs and updates the players and modules later, from the onn itself.\n"
                "  - FEL players: signde's Dolby Vision builds; they sit alongside any stock VLC/Kodi.\n\n"
                "Each is downloaded from its GitHub release and verified by hash.\n"
                "Choose which to install now:\n"
                + listing +
                "\n\nInstalling needs internet (up to about 75 MB each). Dolby Vision FEL also needs the onn-dvfel\n"
                "Magisk module active (offered on the next screen). You can install these any time later with:\n"
                "  run_onn2026.bat install-apps")
        answer = ui.ask("Enter the number(s) to install (e.g. 1  or  1 2), A for all, or just Enter to skip: ").strip().lower()
        if answer == "":
            ui.say("Skipped. Install them any time later with:  run_onn2026.bat install-apps")
            return
        if answer in ("a", "all"):
            selected = [p["name"] for p in players]
            break
        try:
            picks = sorted({int(token) for token in re.split(r"[\s,]+", answer) if token})
        except ValueError:
            ui.say("Please enter numbers like 1 or 1 2, A for all, or Enter to skip.")
            continue
        if not picks or picks[0] < 1 or picks[-1] > len(players):
            ui.say("Those numbers are out of range for the list above. Try again.")
            continue
        selected = [players[i - 1]["name"] for i in picks]
        break
    context = backend.prepare("apps")
    ui.page("Installing apps",
            "Downloading and installing the selected app(s) now - do NOT close this window.\n"
            "Each is fetched (up to about 75 MB) then installed; this can take a minute per app.\n"
            "Progress appears below:\n")
    try:
        with working(ui):
            report = flow.install_apps(context.device, SimpleNamespace(app=selected))
    except (o.Stop, OSError, ValueError, subprocess.SubprocessError) as error:
        ui.page("App install did not finish", str(error) +
                "\n\nYour root is unaffected. You can try again later with:  run_onn2026.bat install-apps")
        return
    kept = ""
    if report.get("needs_onn_updater"):
        kept += ("\n\nNot replaced, because your current version has another signing key:\n"
                 + "\n".join("  - " + name for name in report["needs_onn_updater"]) +
                 "\nOpen onn Updater on the onn and install them there. It keeps their settings.")
    if report.get("already_newer"):
        kept += ("\n\nLeft alone, because the onn already has a newer version:\n"
                 + "\n".join("  - " + name for name in report["already_newer"]))
    ui.page("App install finished",
            "Installed " + str(report["count"]) + " app(s):\n"
            + "\n".join("  - " + item["file"] for item in report["apps_installed"]) + kept +
            "\n\nonn Updater needs root: choose Grant when Magisk asks. Dolby Vision FEL works only\n"
            "while the onn-dvfel Magisk module is installed and active.")


def stop_report(path, error):
    """Record a shareable failure file and build the on-screen "send me this" block.

    Before, a stop printed only the error text and pointed at guide.json, and on a
    host-check failure no result file was ever written (the receipt is saved only on
    success), so the attempt folders people were told to send were empty. This writes
    guide-error.json next to the saved guide with the failing step, the error and the
    computer's OS/architecture, and returns a short block naming exactly what to send.
    """
    environment = {
        "os": platform.system(),
        "os_release": platform.release(),
        "machine": platform.machine(),
        "python_version": platform.python_version(),
        "python_bits": "64-bit" if sys.maxsize > 2 ** 32 else "32-bit",
    }
    phase = name = error_file = None
    if path:
        binding = None
        try:
            state = json.loads(Path(path).read_text())
            phase, name, binding = state.get("phase"), state.get("name"), state.get("binding")
        except (OSError, ValueError):
            pass
        try:
            error_file = Path(path).parent / "guide-error.json"
            error_file.write_text(json.dumps({
                "schema": "onn26-guide-error-v1", "at": now(),
                "phase": phase, "step": PAGE_TITLES.get(phase, phase), "name": name, "binding": binding,
                "error_type": type(error).__name__, "error": str(error), "environment": environment,
            }, indent=2, sort_keys=True))
        except OSError:
            error_file = None
    lines = []
    if phase:
        lines.append("Where it stopped:  " + str(PAGE_TITLES.get(phase, phase)) + "  (step: " + str(phase) + ")")
    lines.append("Your computer:     " + environment["os"] + " " + environment["os_release"] +
                 " / " + environment["machine"] + " / " + environment["python_bits"] + " Python")
    lines.append("")
    lines.append("To get help, send this to whoever is helping you:")
    if error_file:
        lines.append("  1. " + str(error_file) + "   <- what failed, on what computer")
        lines.append("  2. " + str(path) + "   <- your saved progress")
    elif path:
        lines.append("  - " + str(path) + "   <- your saved progress")
    else:
        lines.append("  - Copy the message above; no file was saved yet.")
    return "\n".join(lines)


def start(args, ui=None):
    ui = ui or UI()
    if args.preview:
        ui.say(PREVIEW + "\n" + RISK_TEXT + "\n\nPreview only. No device was contacted or changed.")
        return 0
    path = None
    try:
        o.require(sys.stdin.isatty(), "Open a terminal to use the interactive guide. Use guide --preview for an offline overview.")
        o.verify_files()
        o.require(shutil.which(args.adb or "adb"), "ADB is missing. Install Android platform-tools or use --adb /path/to/adb.")
        args.work = args.work.resolve()
        args.work.mkdir(parents=True, exist_ok=True)
        with o.operation_lock(args.work):
            ui.page("Get started", "This walks you through unlocking and rooting your onn, one step at a time, and keeps\n"
                    "track of the files and your progress.\n"
                    "Keep the TV and its remote within reach - you'll go back and forth between this window and the TV.\n"
                    "Don't close this window until it says setup is complete.")
            selected = select_connection(args, ui)
            record = connection.load(selected)
            directory = args.work / "devices" / hashlib.sha256(record["binding"]["ro.serialno"].encode()).hexdigest()
            path = directory / "guide.json"
            restarting = args.restart_dsu or bool(dsu_recovery.pending(directory))
            if path.exists():
                state = load_state(path, record)
                o.require(restarting or Path(state["connection_file"]).resolve() == selected.resolve(),
                          "Saved progress uses another connection file; select its original saved device. " + dsu_recovery.HINT)
                ui.say("Resuming this onn's saved progress.")
            else:
                attempts = list(directory.glob("*-attempt.json"))
                if attempts and all(p.name.startswith("dsu-") for p in attempts):
                    restarting = True
                o.require(restarting or not attempts,
                          "This onn has records from earlier work outside the guide. " + dsu_recovery.HINT)
                state = initial_state(record, selected)
            backend = Backend(args, selected, ui)
            if not restarting and path.exists() and state["phase"] in dsu_recovery.RESTART_PHASES:
                ui.page("Continue or restart temporary setup", "Your previous progress and backups are saved.\n"
                        "Press Enter to continue. R removes the temporary system and starts its setup again.")
                while True:
                    choice = ui.ask("Enter to continue, R to remove and start again, or q to leave: ").lower()
                    if choice in ("", "r"):
                        restarting = choice == "r"
                        break
            while True:
                if restarting:
                    state = dsu_recovery.restart(backend, path, state, record, selected, ui,
                                                 skip_root_check=getattr(args, "reinstall", False))
                guide = Guide(path, state, backend, ui)
                guide.persist()
                try:
                    guide.run()
                    offer_apps(backend, ui)
                    offer_modules(backend, ui, record)
                    return 0
                except TemporarySystemPresent as error:
                    ui.say(str(error))
                    # The restart path inspects the device, then asks explicit
                    # consent before any cleanup. No failed action is replayed.
                    restarting = True
    except (Paused, KeyboardInterrupt):
        show_stopped(ui)
        if path:
            ui.say("Saved progress: " + str(path))
        return 0
    except (o.Stop, OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError) as error:
        ui.page("Stopped before the next step",
                "No failed action will be automatically repeated.\n\nWhat went wrong:\n  " + str(error))
        ui.say(stop_report(path, error))
        return 2


def add_parser(sub):
    parser = sub.add_parser("guide", help="Complete guided unlock-to-root walkthrough; manages commands and files for you")
    parser.add_argument("--preview", action="store_true", help="Explain the steps without device access")
    parser.add_argument("--restart-dsu", action="store_true",
                        help="Review removal of temporary Android/uploads and start again; keep prior records and backups")
    parser.add_argument("--reinstall", action="store_true",
                        help="Skip the existing-root check; use when re-testing on an already-rooted device")
    parser.add_argument("--ndk", type=Path, help="Optional NDK folder; otherwise detected or requested")
    parser.add_argument("--adb-public-key", type=Path, default=Path.home() / ".android/adbkey.pub")
    parser.add_argument("--mkfs-erofs", default="mkfs.erofs")
    parser.add_argument("--fsck-erofs", default="fsck.erofs")
    parser.add_argument("--secilc", default="secilc")
