"""Shared walkthrough for real and mock backends; contains no device transport."""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import signal
import threading

from console_ui import accept_decline, clear_screen


class Stop(RuntimeError):
    pass


class RootAccessUnavailable(Stop):
    """A read-only root request needs the user's attention before another check."""


class TemporarySystemPresent(Stop):
    """Offer an explicit, separately guarded restart of temporary-system setup."""


def require(condition, message):
    if not condition:
        raise Stop(message)


def now():
    return datetime.now(timezone.utc).isoformat()


SCHEMA = "onn26-guide-v1"
RISK_VERSION = 1
RISK_TEXT = (
    "Unlocking will factory-reset your onn and erase ALL user apps, accounts, settings and other data.\n"
    "After the unlock reboot, you must complete that factory reset in Android Recovery on the TV.\n"
    "Back up anything you want to keep before continuing. An already-unlocked onn skips the unlock step.\n\n"
    "Unlocking or rooting could brick your onn: it may stop working and may not be recoverable.\n"
    "A proven way to restore a bad root installation is not available for this workflow.\n"
    "Saving the original image does not guarantee that it can be restored.\n\n"
    "Continue only if you accept the factory reset, data loss and possibility of a permanently unusable onn."
)
DEBUGGING_SETUP = (
    "Use the TV remote to turn on Developer mode and two debugging switches:\n\n"
    "1. Open Settings > System > About.\n"
    "2. Select 'Android TV OS build' (or 'Build') seven times, until it says Developer mode is on.\n"
    "3. Go back to Settings > System > Developer options and leave Developer options on.\n"
    "4. Turn on USB debugging.\n"
    "5. Turn on Wireless debugging (sometimes called Network or Wi-Fi debugging).\n\n"
    "Keep the onn and this computer on the same network.\n"
    "When the TV shows a debugging request for this computer, choose Allow."
)
MAGISK_OPEN = (
    "On the TV, open Settings > Apps > See all apps > Magisk > Open.\n"
    "Magisk may not appear in the regular Google TV app list."
)
ROOT_ACCESS_HELP = (
    MAGISK_OPEN + "\n\n"
    "Then grant Shell (ADB) root access in Magisk, in order:\n\n"
    "1. Open Magisk's Settings (gear, top-right) and set 'Superuser access' to 'Apps and ADB'.\n"
    "   If it's on 'Apps only' or 'Disabled', this computer's request is refused silently with\n"
    "   NO prompt - the #1 reason people get stuck here.\n\n"
    "2. With the remote in hand, press Enter to retry. A 'Superuser Request' for 'Shell' pops up\n"
    "   on the TV - choose Grant. It disappears after a few seconds, so be ready.\n\n"
    "3. If no prompt appears (or you tapped Deny): open Magisk's Superuser tab (shield icon, bottom).\n"
    "   - If 'Shell' is listed, turn its switch ON (green), then retry.\n"
    "   - To force a fresh prompt, swipe the 'Shell' row away to delete it, then retry.\n\n"
    "If Shell is already allowed, the check can pass without a new prompt."
)
PHASES = (
    "consent", "host", "baseline", "unlock", "unlock_reboot", "unlock_return", "debugging_after_unlock", "unlocked_check", "fetch", "patch", "build",
    "stock_stage", "stock_wait", "stock_boot", "stock_seen", "stock_return_prompt", "stock_return",
    "root_stage", "root_wait", "root_boot", "root_setup", "root_ready", "flash_consent", "install",
    "install_reboot", "normal_return", "normal_check", "magisk_setup", "verify", "cleanup", "updates", "updates_check", "complete",
)
PAGE_TITLES = {
    "consent": "Read and accept the risks", "host": "Check your computer", "baseline": "Check your onn",
    "unlock": "Unlock your onn", "unlock_reboot": "Restart after unlocking", "unlock_return": "Complete the recovery reset and Android setup",
    "debugging_after_unlock": "Turn debugging back on", "unlocked_check": "Confirm the unlock",
    "fetch": "Download the matching files", "patch": "Prepare root for this onn",
    "build": "Prepare the temporary Android systems", "stock_stage": "Prepare the DSU test image",
    "stock_wait": "Check the DSU test image", "stock_boot": "First DSU boot: test temporary Android",
    "stock_seen": "DSU test: watch for the setup screen", "stock_return_prompt": "Finish the DSU test: return to original Android",
    "stock_return": "Check that your original Android returned", "root_stage": "Prepare the DSU root installation image",
    "root_wait": "Check the root installation image", "root_boot": "Second DSU boot: install root",
    "root_setup": "Stay in the DSU root installation system", "root_ready": "Check that the system is ready",
    "flash_consent": "Confirm the root installation", "install": "Back up and install root",
    "install_reboot": "Restart into your original Android", "normal_return": "Wait for your original Android",
    "normal_check": "Check the original Android",
    "magisk_setup": "Finish Magisk setup", "verify": "Verify permanent root",
    "cleanup": "Remove the temporary system", "updates": "Turn off automatic system updates",
    "updates_check": "Check the update setting", "complete": "Setup complete",
}
# Only checks and host-only preparation can be repeated after an interruption.
REPEATABLE = {"host", "baseline", "unlocked_check", "fetch", "patch", "build", "stock_wait", "root_wait",
              "stock_return", "root_ready", "normal_check", "verify", "updates_check"}
PREVIEW = """2026 onn unlock and root guide

The exact supported firmware may run on active slot A or B. The guide keeps
that slot throughout. Slot A has successful community unlock/root reports;
slot B has measured hardware verification.

1. Enable Developer mode, USB debugging and Wi-Fi/network debugging, then choose your onn.
2. Read and accept the factory-reset, data-loss and bricking warning.
3. Check the computer, Android version and selected onn.
4. Unlock once if needed and restart into Android Recovery. Complete the factory reset on the TV;
   it erases all user apps, accounts, settings and other local data. Finish Android setup and enable debugging again.
5. Download the matching files and prepare root for this specific onn.
6. First DSU boot is a test: observe setup, then power-cycle once back to original Android.
   The guide verifies the return before preparing a second DSU boot. Root is not installed during the test.
7. Second DSU boot is for root installation: stay in it and connect Ethernet/Wi-Fi.
   Continue once connected; debugging is prepared automatically, without Google sign-in.
8. Review the final warning, back up the original image, and install root once.
9. Restart automatically into normal Android, then finish Magisk's setup and its restart.
10. Verify permanent root, remove the temporary system, and turn off automatic system updates.

The guide runs the commands and remembers the files for you. It checks the same
serial after IP changes. Type q at a prompt to leave and run the same command to
return. An uncertain write or reboot is never automatically repeated.
For abandoned temporary-system setup, guide --restart-dsu offers a checked
removal and fresh upload from original Android, preserving previous records.
"""


class Paused(Exception):
    pass


class UI:
    def __init__(self, read=input, emit=print, choose=accept_decline, clear=clear_screen):
        self.read, self.emit, self.choose = read, emit, choose
        self.clear = clear
        self.title = "Get started"
        self.device_label = ""

    def page(self, title, message=""):
        self.title = title
        self.clear()
        self.say("onn 2026 | Unlock and root\n")
        self.say(title)
        if self.device_label:
            self.say(self.device_label)
        self.say("-" * 72)
        if message:
            self.say(message + "\n")

    def say(self, message):
        self.emit(message)

    def ask(self, message):
        try:
            answer = self.read(message).strip()
        except (EOFError, KeyboardInterrupt):
            raise Paused() from None
        self.page(self.title)
        if answer.lower() == "q":
            raise Paused()
        return answer

    def wait(self, message, title=None):
        self.page(title or self.title, message)
        while self.ask("Press Enter when ready, or q to leave: "):
            self.page(title or self.title, message + "\n\nPress Enter to continue, or type q to leave.")

    def accept(self, message, title=None):
        self.page(title or self.title, message)
        try:
            approved = self.choose()
        except (EOFError, KeyboardInterrupt):
            raise Paused() from None
        self.page(self.title)
        if approved is not True:
            self.say("Declined. This step was not started.")
            raise Paused()


def show_debugging_setup(ui):
    ui.wait(DEBUGGING_SETUP, title="Enable debugging on your onn")


def ask_device_name(ui, serial):
    ui.page("Name your onn", "Found supported 2026 onn | Android 14 | build 15640252\nHardware serial: " + serial)
    return ui.ask("Give this onn a name, such as Living room (Enter uses its serial): ") or serial


def confirm_device(ui, name, serial):
    ui.accept("Use this onn for the guided unlock and root?\nName: " + name + " | serial " + serial,
              title="Confirm your onn")


def show_stopped(ui):
    ui.page("Walkthrough stopped", "Run the script again when you are ready to continue.")


def slot_notice(binding):
    slot = binding.get("ro.boot.slot_suffix")
    require(slot in ("_a", "_b"), "The selected onn has no supported active slot")
    if slot == "_a":
        return "Active slot A: unlock and root have been confirmed by community reports for this firmware.\n\n"
    return "Active slot B: unlock and root have been verified on hardware for this firmware.\n\n"


@contextmanager
def working(ui, protect=False):
    """Keep long operations understandable; Ctrl-C cannot interrupt a critical write."""
    stopped = threading.Event()
    cancellation = {"requested": False}
    def heartbeat():
        while not stopped.wait(20):
            ui.say("Still working on this step. Keep the onn powered on and leave this window open.")
    def interrupt(signum, frame):
        cancellation["requested"] = True
        ui.say("This will finish the current step, save its result, and stop before the next step.")
    old = None
    if protect and threading.current_thread() is threading.main_thread():
        old = signal.signal(signal.SIGINT, interrupt)
    thread = threading.Thread(target=heartbeat, daemon=True)
    thread.start()
    try:
        yield cancellation
    finally:
        stopped.set()
        thread.join()
        if old is not None:
            signal.signal(signal.SIGINT, old)


def accepted(state):
    consent = state.get("consent", {})
    return (consent.get("version") == RISK_VERSION and consent.get("factory_reset_and_data_loss") is True
            and consent.get("possible_permanent_brick") is True and consent.get("binding") == state["binding"])


def validate_state(state, record):
    require(isinstance(state, dict) and state.get("schema") == SCHEMA and state.get("phase") in PHASES,
              "Saved guide progress is not recognized. Keep it for inspection; no operation was started.")
    require(state.get("binding") == record["binding"] and isinstance(state.get("results"), dict),
              "This saved guide belongs to another onn or firmware. No operation was started.")
    require(state["phase"] == "consent" or accepted(state), "The required risk acceptance is missing.")
    return state


def initial_state(record, connection_file):
    return {"schema": SCHEMA, "binding": record["binding"], "name": record.get("name", record["binding"]["ro.serialno"]),
            "connection_file": str(Path(connection_file).resolve()), "phase": "consent", "created_at": now(),
            "results": {}, "pending": None, "history": []}


class Guide:
    def __init__(self, path, state, backend, ui, store):
        self.path, self.state, self.backend, self.ui = Path(path), state, backend, ui
        self.store = store

    def persist(self):
        self.state["updated_at"] = now()
        self.store.replace(self.path, self.state)

    def advance(self, phase):
        require(phase in PHASES, "Unknown guide step")
        self.state["phase"] = phase
        self.persist()

    def finish_action(self, receipt):
        require(receipt.get("schema") == SCHEMA and receipt.get("binding") == self.state["binding"]
                  and receipt.get("phase") == self.state["phase"] and receipt.get("next") in PHASES,
                  "The saved operation result does not belong to this step or onn.")
        required = {"install": "verified_flash", "verify": "root_verified", "cleanup": "cleanup_completed",
                    "updates_check": "automatic_system_updates_disabled"}.get(receipt["phase"])
        require(not required or receipt["result"].get(required) is True,
                  "The saved operation result does not prove that this step completed.")
        if receipt["phase"] in ("unlock_reboot", "install_reboot"):
            result = receipt["result"]
            require(type(result.get("reboot_requests")) is int and result["reboot_requests"] in (0, 1)
                    and result.get("already_rebooted") is (result["reboot_requests"] == 0),
                    "The saved restart result is not confirmed. It will not be repeated.")
        self.state["results"][receipt["phase"]] = receipt["result"]
        self.state["phase"] = receipt["next"]
        self.state["pending"] = None
        self.persist()

    def recover_pending(self):
        pending = self.state.get("pending")
        if not pending:
            return
        require(pending.get("phase") == self.state["phase"], "Interrupted step does not match saved progress")
        receipt = Path(pending["receipt"])
        completed = self.store.read_optional(receipt)
        if completed is not None:
            self.finish_action(completed)
            self.ui.say("The previous step finished and saved a confirmed result. Continuing after it.")
        elif pending["phase"] in REPEATABLE:
            self.ui.say("The last check or computer-only preparation was interrupted. It can be checked again.")
            self.state["pending"] = None
            self.persist()
        else:
            error = TemporarySystemPresent if pending["phase"] in (
                "stock_stage", "root_stage", "stock_boot", "root_boot") else Stop
            raise error("The last device operation has no confirmed completion. It will not be repeated. "
                         "Keep the onn in its current state; do not restart it or delete the saved records. "
                         "Review the receipts in " + str(receipt.parent) +
                         ". For abandoned temporary-system setup, use guide --restart-dsu.")

    def act(self, next_phase, **values):
        phase = self.state["phase"]
        require(accepted(self.state), "Accept factory reset, data loss and possible bricking before continuing")
        # Reconnect first. A connection failure must not consume a device-write attempt.
        context = self.backend.prepare(phase)
        result_path = context.s.path / "guide-result.json"
        pending = {"phase": phase, "receipt": str(result_path), "started_at": now()}
        self.state["pending"] = pending
        self.state["history"].append(dict(pending))
        self.persist()
        with working(self.ui, protect=phase not in REPEATABLE) as cancellation:
            result = self.backend.invoke(phase, context, values)
            if phase == "install":
                require(result.get("verified_flash") is True, "Root installation was not verified; do not restart.")
            if phase == "verify":
                require(result.get("root_verified") is True, "Permanent root has not been verified.")
            if phase == "updates_check":
                require(result.get("automatic_system_updates_disabled") is True,
                          "Automatic system updates are not confirmed disabled.")
            following = next_phase(result) if callable(next_phase) else next_phase
            receipt = {"schema": SCHEMA, "binding": self.state["binding"], "phase": phase,
                       "next": following, "result": result, "completed_at": now()}
            self.store.write_once(result_path, receipt)
            self.finish_action(receipt)
        if cancellation["requested"]:
            raise Paused()
        return result

    def verify(self):
        message = ("Before this check, be at the TV with its remote - the Shell permission prompt disappears fast.\n\n"
                   + ROOT_ACCESS_HELP)
        while True:
            self.ui.wait(message, title=PAGE_TITLES["verify"])
            self.ui.say("Checking permanent root. Watch the TV and grant Shell access if asked...")
            try:
                results = self.state["results"]
                self.act("cleanup", patch_result=results["patch"]["patch_result"],
                         before=results["normal_check"]["boot_id"])
                return
            except RootAccessUnavailable as error:
                # Only this read-only request can return here. Keep every failed
                # session and history entry; the next request waits for Enter.
                self.recover_pending()
                message = (str(error) + "\n\nAfter checking Shell's permission, press Enter to retry verification.\n"
                           "This repeats only the root check. You can also type q and resume later.")

    def run(self):
        support_notice = slot_notice(self.state["binding"])
        self.ui.device_label = (self.state["name"] + " | serial " + self.state["binding"]["ro.serialno"] +
                                " | slot " + self.state["binding"]["ro.boot.slot_suffix"][-1].upper())
        self.ui.page("Continue your walkthrough")
        self.recover_pending()
        while True:
            phase, results = self.state["phase"], self.state["results"]
            self.ui.page(PAGE_TITLES.get(phase, "Check saved progress"))
            if phase == "consent":
                self.ui.accept(support_notice + RISK_TEXT)
                self.state["consent"] = {"version": RISK_VERSION, "binding": dict(self.state["binding"]),
                                         "factory_reset_and_data_loss": True, "possible_permanent_brick": True,
                                         "method": "accept_decline_buttons",
                                         "at": now()}
                self.advance("host")
            elif phase == "host":
                self.ui.say("\nChecking the computer and the tools needed to prepare this onn...")
                self.act("baseline")
            elif phase == "baseline":
                self.ui.say("\nChecking this onn's Android version, free space and unlock status...")
                self.act(lambda r: "unlock" if r["secure_lock_state"] == 1 else (
                    "unlocked_check" if r["unlocked_on_current_boot"] else "unlock_reboot"))
            elif phase == "unlock":
                self.ui.accept(support_notice + "Ready to unlock " + self.state["name"] + ".\n"
                               "Unlocking requires a factory reset in Android Recovery on the TV.\n"
                               "This erases ALL user apps, accounts, settings and other data stored on the onn.\n"
                               "Back up anything you want to keep before accepting.\n\n"
                               "The guide will unlock once and restart the onn. You must then complete the factory reset\n"
                               "using the recovery screen's instructions before setting up Android again.")
                self.ui.say("Unlocking once and checking the result...")
                self.act(lambda r: "unlocked_check" if r.get("already_unlocked") else "unlock_reboot")
            elif phase == "unlock_reboot":
                self.ui.say("Checking the confirmed unlock and requesting one automatic restart...")
                self.act("unlock_return", proof=results.get("unlock", results.get("baseline")))
            elif phase == "unlock_return":
                if "unlock_reboot" not in results:
                    # Older saved guides waited here for a manual restart.
                    self.advance("unlock_reboot")
                    continue
                restart = ("The onn has already restarted." if results["unlock_reboot"]["already_rebooted"]
                           else "The automatic restart was requested once - watch the TV for Android Recovery.")
                self.ui.wait(restart + "\n\n"
                             "Complete the factory reset in Android Recovery on the TV.\n\n"
                             "The TV remote usually does NOT work in recovery. Use the small physical button on TOP of the onn box:\n"
                             "  - Short press = move the highlight DOWN one item.\n"
                             "  - Press and HOLD = select the highlighted item.\n\n"
                             "Steps:\n"
                             "  1. Short-press until 'Factory data reset' is highlighted, then press and hold to select it.\n"
                             "  2. On the confirmation screen, short-press to highlight 'Factory data reset' again, then press and hold to select it.\n"
                             "  (If your remote DOES work in recovery, just select 'Factory data reset' and confirm the data wipe.)\n\n"
                             "When the wipe finishes, let the onn reboot into Android (choose reboot if asked). If it already\n"
                             "rebooted, just continue.\n"
                             "Finish the fresh Android setup and connect Ethernet or Wi-Fi.\n"
                             "The next screen walks you through turning debugging back on.")
                self.advance("debugging_after_unlock")
            elif phase == "debugging_after_unlock":
                self.ui.wait("The factory reset turned Developer mode and the debugging switches off again. Turn them back on:\n\n"
                             + DEBUGGING_SETUP)
                self.advance("unlocked_check")
            elif phase == "unlocked_check":
                self.ui.say("\nFinding the same onn and confirming that it is unlocked...")
                self.act("fetch")
            elif phase == "fetch":
                self.ui.say("\nDownloading the matching Android files and Magisk. This may take several minutes...")
                self.act("patch")
            elif phase == "patch":
                self.ui.say("\nPreparing the root image on your selected onn and installing the Magisk app...")
                self.act("build", **results["fetch"])
            elif phase == "build":
                self.ui.say("\nPreparing and checking two temporary Android systems for this onn. This can take a while...")
                self.act("stock_stage", **results["host"])
            elif phase in ("stock_stage", "root_stage"):
                kind = "stock" if phase == "stock_stage" else "root"
                image = "DSU test image" if kind == "stock" else "DSU root installation image"
                self.ui.say("\nCopying the " + image + " to the onn. It stays on until the next restart step...")
                self.act(kind + "_wait", build=results["build"]["build"], kind=kind,
                         rehearsal=results.get("stock_return", {}).get("rehearsal"))
            elif phase in ("stock_wait", "root_wait"):
                kind = "stock" if phase == "stock_wait" else "root"
                self.ui.say("\nChecking whether the temporary Android installation has finished...")
                result = self.act(lambda r: kind + "_boot" if r["installed_disabled_verified"] else phase,
                                  stage=results[kind + "_stage"]["stage"])
                if not result["installed_disabled_verified"]:
                    self.ui.wait("It is still installing. Keep the onn on and wait for installation to finish.\n"
                                 "Press Enter to check again. This does not restart installation.")
            elif phase in ("stock_boot", "root_boot"):
                kind = "stock" if phase == "stock_boot" else "root"
                if kind == "stock":
                    message = ("This FIRST DSU boot is a test to confirm temporary Android starts. No root is installed on this boot.\n\n"
                               "When the onn restarts, it shows an Android setup screen. Do NOT complete setup or sign in -\n"
                               "just confirm you can see that screen.\n"
                               "The next prompt has you power-cycle back to your normal Android, and then the guide does the\n"
                               "SECOND boot, which installs root.")
                else:
                    message = ("The DSU test passed and your normal Android was verified.\n"
                               "This SECOND DSU boot installs root - it runs after your final confirmation.\n\n"
                               "When the onn restarts, it boots into the installation system. Stay in it and leave the power on.\n"
                               "Have the TV remote ready in case you need to connect Wi-Fi or Ethernet.")
                self.ui.wait(message)
                self.ui.say("Requesting the one restart. A lost connection during restart is expected.")
                self.act("stock_seen" if kind == "stock" else "root_setup", stage=results[kind + "_stage"]["stage"])
            elif phase == "stock_seen":
                self.ui.wait("You should now be on the temporary system's Android setup screen (the DSU test).\n"
                             "Do NOT complete setup, sign in to Google, or change debugging - nothing is installed on this test boot.\n\n"
                             "Continue only once you have actually seen that setup screen. Next you'll power-cycle back to normal Android.")
                self.advance("stock_return_prompt")
            elif phase == "stock_return_prompt":
                self.ui.wait("Test passed. Now unplug the onn's power, wait a few seconds, and plug it back in once.\n"
                             "Let your normal Android come back.\n\n"
                             "The guide will confirm normal Android returned, then prepare the SECOND boot that installs root.\n"
                             "If you've already power-cycled, just leave it running and continue once normal Android is back.")
                self.advance("stock_return")
            elif phase == "stock_return":
                self.ui.say("\nChecking that your original Android returned...")
                self.act("root_stage", stage=results["stock_stage"]["stage"], observed_setup=True, power_cycled_back=True)
            elif phase == "root_setup":
                self.ui.wait("This SECOND temporary boot is the root installation system. Stay in it and leave the power on.\n\n"
                             "On the TV, do ONLY these steps, in order:\n"
                             "  1. Pair the remote when it asks.\n"
                             "  2. Choose 'Set up manually' - do NOT use a phone or Quick Setup.\n"
                             "  3. Connect Wi-Fi (or plug in Ethernet).\n"
                             "  4. STOP at the Google sign-in screen. Do NOT sign in.\n\n"
                             "This computer's debugging access is already built into this temporary image, so do NOT open\n"
                             "developer/debugging settings and do NOT sign in to Google.\n\n"
                             "When Wi-Fi (or Ethernet) is connected and you're at the sign-in screen, press Enter to continue.\n"
                             "The guide will check the connection, then ask you to confirm before installing root.")
                self.advance("root_ready")
            elif phase == "root_ready":
                self.ui.say("\nChecking the temporary system before installation...")
                self.act("flash_consent", stage=results["root_stage"]["stage"])
            elif phase == "flash_consent":
                self.ui.accept(support_notice + "Ready to install permanent root on " + self.state["name"] + ".\n\n"
                               "The guide will:\n"
                               "  1. Back up and check your original image.\n"
                               "  2. Install the prepared root image once, and verify it.\n"
                               "  3. Restart the onn automatically once verification passes.\n\n"
                               "This write could brick the onn, and a backup does not guarantee recovery.\n"
                               "Keep the power and network connection steady until the result is shown.")
                self.state["install_accepted"] = True
                self.advance("install")
            elif phase == "install":
                require(self.state.get("install_accepted") is True, "The final installation was not accepted")
                self.ui.say("\nSaving the original image, installing root once, and verifying the installed image...")
                self.act("install_reboot", stage=results["root_stage"]["stage"], patch_result=results["patch"]["patch_result"],
                         accept_unproven_recovery=True)
            elif phase == "install_reboot":
                require(results["install"].get("verified_flash") is True, "Installation not verified; do not restart")
                self.ui.say("Checking the installed image again and requesting one automatic restart...")
                self.act("normal_return", proof=results["install"])
            elif phase == "normal_return":
                require(results["install"].get("verified_flash") is True, "Installation not verified; do not restart")
                if "install_reboot" not in results:
                    self.advance("install_reboot")
                    continue
                restart = ("Your original Android has already restarted." if results["install_reboot"]["already_rebooted"]
                           else "The installed image passed verification and the automatic restart was requested once.")
                self.ui.wait(restart + "\n\nWait for your normal Android to come back. Don't open Magisk yet - that's the next step.")
                self.advance("normal_check")
            elif phase == "normal_check":
                self.ui.say("\nConfirming that the original Android has returned...")
                self.act("magisk_setup", patch_result=results["patch"]["patch_result"], install=results["install"])
            elif phase == "magisk_setup":
                self.ui.wait(
                    "Finish Magisk's own setup, then turn on ADB root. Step by step:\n\n"
                    "1. Open Magisk: on the TV, Settings > Apps > See all apps > Magisk > Open.\n"
                    "   (Magisk may not appear in the regular Google TV app list.)\n\n"
                    "   IMPORTANT: Do NOT update the Magisk app if it offers to - keep version\n"
                    "   30.7. A newer version (31+) changes these screens and can break the setup.\n\n"
                    "2. If Magisk shows 'Requires additional setup', tap OK/Install and let it\n"
                    "   reboot the box. That finishes the root install - it is NOT a module, and\n"
                    "   you install no modules here (the guide offers those at the very end).\n"
                    "   When Android returns, open Magisk again the same way. If that reboot\n"
                    "   already happened, just continue.\n\n"
                    "3. In Magisk, open Settings (the gear, top-right) and set 'Superuser access'\n"
                    "   to 'Apps and ADB'. This is the #1 place people get stuck: if it is left on\n"
                    "   'Apps only' or 'Disabled', the computer's root request is refused silently,\n"
                    "   with NO prompt on the TV.\n\n"
                    "Heads up for the next step: the computer asks the box for root, and a\n"
                    "'Superuser Request' for 'Shell' pops up ON THE TV. Choose Grant - it\n"
                    "disappears after a few seconds, so keep the remote in hand and be ready.")
                self.advance("verify")
            elif phase == "verify":
                self.verify()
            elif phase == "cleanup":
                self.ui.say("\nRoot is verified. Saving the stock backup and removing the temporary Android system...")
                self.act("updates", install_result=results["install"]["install_result"])
            elif phase == "updates":
                self.ui.say("\nTurning off automatic system updates to protect this setup. App updates are separate...")
                self.act("updates_check")
            elif phase == "updates_check":
                self.act("complete")
            elif phase == "complete":
                require(all(results.get(step, {}).get(flag) is True for step, flag in (
                    ("install", "verified_flash"), ("verify", "root_verified"), ("cleanup", "cleanup_completed"),
                    ("updates_check", "automatic_system_updates_disabled"))), "Saved completion proof is incomplete.")
                self.ui.say("\nDone! " + self.state["name"] + " is unlocked and rooted:\n"
                            "  - Permanent Magisk 30.7 root, verified after restart.\n"
                            "  - Temporary Android removed; automatic system updates turned off.\n\n"
                            "Keep this computer's work folder - it holds your backups and progress.\n"
                            "To set up another onn, run the guide again and choose that device.")
                return
            else:
                raise Stop("Unknown saved guide step. No operation was started.")
