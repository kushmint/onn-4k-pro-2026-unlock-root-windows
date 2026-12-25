"""Optional extras after root: module/app menus and choosing the saved onn."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import onn2026 as o  # noqa: E402
sys.modules["onn2026"] = o
import guide as g  # noqa: E402
import root_workflow as flow  # noqa: E402
from guide_core import RootAccessUnavailable  # noqa: E402


class FakeUI:
    def __init__(self, answers):
        self.answers, self.pages, self.texts, self.said = list(answers), [], [], []

    def page(self, title, text=""):
        self.pages.append(title)
        self.texts.append(text)

    def ask(self, prompt):
        return self.answers.pop(0)

    def say(self, text):
        self.said.append(text)


class FakeBackend:
    def __init__(self):
        self.prepared = []

    def prepare(self, phase):
        self.prepared.append(phase)
        return SimpleNamespace(device="device")


@contextlib.contextmanager
def no_spinner(ui, **kwargs):
    yield


@mock.patch.object(g, "working", no_spinner)
class OfferTests(unittest.TestCase):
    def modules(self, answers, error=None):
        ui, backend, calls = FakeUI(answers), FakeBackend(), []

        def install(device, args):
            if error:
                raise error
            calls.append(([p.name for p in args.module], args.reboot))
            return {"count": len(args.module), "modules_installed": [{"file": p.name} for p in args.module]}
        with mock.patch.object(flow, "install_modules", install):
            g.offer_modules(backend, ui, {})
        return calls, ui, backend

    def apps(self, answers, error=None):
        ui, backend, calls = FakeUI(answers), FakeBackend(), []

        def install(device, args):
            if error:
                raise error
            calls.append(args.app)
            return {"count": len(args.app), "apps_installed": [{"file": a} for a in args.app]}
        with mock.patch.object(flow, "install_apps", install):
            g.offer_apps(backend, ui)
        return calls, ui, backend

    def bundled(self):
        return [p.name for p in sorted((o.ROOT / "modules").glob("*.zip"))]

    def test_all_seven_bundled_modules_are_offered(self):
        names = self.bundled()
        for prefix in ("onn-dvfel-magisk-", "onn-lossless-passthrough-", "onn-nuvio-fel-",
                       "onn-stremio-fel-", "onn-syncler-fel-", "onn-plex-fel-", "ONN-4k-PowerMenu-"):
            self.assertTrue(any(n.startswith(prefix) for n in names), prefix)

    def test_power_menu_warning_is_shown_only_with_the_power_menu(self):
        names = self.bundled()
        menu = next(i for i, n in enumerate(names, 1) if "PowerMenu" in n)
        other = next(i for i, n in enumerate(names, 1) if "PowerMenu" not in n)
        for pick, warned in ((menu, True), (other, False)):
            calls, ui, backend = self.modules([str(pick)])
            self.assertIn("unplug it", ui.texts[0])
            self.assertEqual(ui.pages[-1], "Modules installed")
            self.assertEqual("unplug it" in ui.texts[-1], warned)

    def test_updater_and_fel_players_are_pinned(self):
        owners = {"com.kushmint.onnupdater": "kushmint", "org.videolan.vlc.fel": "signde",
                  "org.xbmc.kodi.fel": "signde", "net.signde.felo": "signde"}
        players = {p["package"]: p for p in o.PROFILE["fel_players"]}
        self.assertEqual(set(players), set(owners))
        for package, player in players.items():
            self.assertRegex(player["sha256"], r"^[0-9a-f]{64}$")
            self.assertTrue(player["url"].startswith("https://github.com/" + owners[package] + "/"))
            self.assertTrue(player["url"].endswith("/" + player["name"]))

    def test_enter_skips_without_touching_the_device(self):
        calls, ui, backend = self.modules([""])
        self.assertEqual((calls, backend.prepared), ([], []))
        calls, ui, backend = self.apps([""])
        self.assertEqual((calls, backend.prepared), ([], []))

    def test_all_installs_every_module_then_reboots(self):
        calls, ui, backend = self.modules(["a"])
        self.assertEqual(calls, [(self.bundled(), True)])

    def test_numbers_pick_modules_and_bad_answers_ask_again(self):
        names = self.bundled()
        calls, ui, backend = self.modules(["x", "0", "99", "3, 1 3"])
        self.assertEqual(calls, [([names[0], names[2]], True)])
        self.assertEqual(len(ui.said), 3)

    def test_pick_one_player(self):
        calls, ui, backend = self.apps(["2"])
        self.assertEqual(calls, [["VLC-FEL-v0.1.3-experimental.apk"]])

    def test_denied_root_shows_grant_help(self):
        calls, ui, backend = self.modules(["a"], RootAccessUnavailable("denied"))
        self.assertEqual(ui.pages[-1], "Grant Shell access, then install modules")

    def test_failed_module_install_does_not_end_the_guide_as_a_stop(self):
        calls, ui, backend = self.modules(["a"], o.Stop("Magisk could not install module"))
        self.assertEqual(ui.pages[-1], "Module install did not finish")

    def test_failed_player_install_does_not_end_the_guide_as_a_stop(self):
        calls, ui, backend = self.apps(["a"], OSError("network down"))
        self.assertEqual(ui.pages[-1], "App install did not finish")

    def install(self, outputs):
        """Run install_apps with adb's answer for each package; return its report and the adb commands."""
        commands = []

        class Device:
            binding, s = {}, SimpleNamespace(path=Path("/receipts"))

            def identify(self, unlocked=False):
                pass

            def shell(self, label, *args, **kwargs):
                commands.append(args)
                return {"returncode": 0}

            def call(self, label, *args, **kwargs):
                commands.append(args)
                package = next(p["package"] for p in o.PROFILE["fel_players"] if p["name"] == Path(args[-1]).name)
                text = outputs.get(package, "Success")
                return {"returncode": 0 if text == "Success" else 1, "stdout": "", "stderr": text}
        with mock.patch.object(o, "download", lambda url, path, sha, size: path), mock.patch.object(o, "save"), \
             contextlib.redirect_stdout(io.StringIO()):
            return flow.install_apps(Device(), SimpleNamespace(app=None)), commands

    def test_player_with_another_key_is_left_for_onn_updater(self):
        report, commands = self.install({
            "org.videolan.vlc.fel": "Failure [INSTALL_FAILED_UPDATE_INCOMPATIBLE: signatures do not match]",
            "org.xbmc.kodi.fel": "Failure [INSTALL_FAILED_VERSION_DOWNGRADE]"})
        self.assertEqual(report["needs_onn_updater"], ["VLC-FEL-v0.1.3-experimental.apk"])
        self.assertEqual(report["already_newer"], ["Kodi-Piers-FEL-v22.0-RC2-experimental.4.apk"])
        self.assertEqual([a["package"] for a in report["apps_installed"]], ["com.kushmint.onnupdater", "net.signde.felo"])
        self.assertEqual({c[0] for c in commands}, {"install"})
        self.assertIn("Open onn Updater", report["next"])

    def test_only_kodi_gets_all_files_access(self):
        report, commands = self.install({})
        self.assertEqual(report["count"], 4)
        self.assertEqual([c for c in commands if c[0] == "appops"],
                         [("appops", "set", "org.xbmc.kodi.fel", "MANAGE_EXTERNAL_STORAGE", "allow")])

    def test_other_install_failures_still_stop(self):
        with self.assertRaises(o.Stop):
            self.install({"net.signde.felo": "Failure [INSTALL_FAILED_INSUFFICIENT_STORAGE]"})

    def test_windows_commands_are_shown(self):
        text = (o.ROOT / "guide.py").read_text()
        self.assertIn("run_onn2026.bat install-modules", text)


class SavedOnnTests(unittest.TestCase):
    def run_main(self, rows, argv=("install-modules",)):
        with tempfile.TemporaryDirectory() as work:
            seen = {}

            def run(device, args):
                seen["connection"] = args.connection
                return {}

            def load(path):
                return {"target": "192.168.1.50:5555", "binding": {"ro.serialno": "JUSA1"}}
            stderr = io.StringIO()
            with mock.patch("connection.devices", return_value={"saved_devices": rows}), \
                 mock.patch("connection.load", side_effect=load), \
                 mock.patch("root_workflow.run", side_effect=run), \
                 mock.patch.object(o, "operation_lock", lambda work: contextlib.nullcontext()), \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                code = o.main(["--work", work, *argv])
            return code, seen, stderr.getvalue()

    def row(self, name):
        return {"name": name, "serial": "JUSA1", "last_target": "192.168.1.50:5555",
                "connection_file": "/saved/" + name + "/connection.json"}

    def test_one_saved_onn_is_used_automatically(self):
        code, seen, err = self.run_main([self.row("Living room")])
        self.assertEqual(code, 0, err)
        self.assertEqual(seen["connection"], Path("/saved/Living room/connection.json"))

    def test_apps_use_the_saved_onn_too(self):
        code, seen, err = self.run_main([self.row("Den")], ("install-apps",))
        self.assertEqual(code, 0, err)
        self.assertEqual(seen["connection"], Path("/saved/Den/connection.json"))

    def test_several_saved_onns_must_be_chosen(self):
        code, seen, err = self.run_main([self.row("Den"), self.row("Bedroom")])
        self.assertEqual(code, 2)
        self.assertIn("More than one onn is saved", err)
        self.assertIn("/saved/Bedroom/connection.json", err)

    def test_no_saved_onn_explains_target(self):
        code, seen, err = self.run_main([])
        self.assertEqual(code, 2)
        self.assertIn("--target", err)


if __name__ == "__main__":
    unittest.main()
