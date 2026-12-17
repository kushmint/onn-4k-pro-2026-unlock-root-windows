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
        self.answers, self.pages, self.said = list(answers), [], []

    def page(self, title, text=""):
        self.pages.append(title)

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

    def test_all_five_bundled_modules_are_offered(self):
        names = self.bundled()
        for prefix in ("onn-dvfel-magisk-", "onn-lossless-passthrough-", "onn-nuvio-fel-",
                       "onn-stremio-fel-", "onn-syncler-fel-"):
            self.assertTrue(any(n.startswith(prefix) for n in names), prefix)

    def test_both_fel_players_are_pinned(self):
        players = {p["name"]: p for p in o.PROFILE["fel_players"]}
        self.assertEqual(set(players), {"VLC-onn.apk", "Kodi-onn.apk"})
        for player in players.values():
            self.assertRegex(player["sha256"], r"^[0-9a-f]{64}$")
            self.assertTrue(player["url"].startswith("https://github.com/kushmint/ONN4k-FEL-Players/releases/download/"))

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
        self.assertEqual(calls, [["Kodi-onn.apk"]])

    def test_denied_root_shows_grant_help(self):
        calls, ui, backend = self.modules(["a"], RootAccessUnavailable("denied"))
        self.assertEqual(ui.pages[-1], "Grant Shell access, then install modules")

    def test_failed_module_install_does_not_end_the_guide_as_a_stop(self):
        calls, ui, backend = self.modules(["a"], o.Stop("Magisk could not install module"))
        self.assertEqual(ui.pages[-1], "Module install did not finish")

    def test_failed_player_install_does_not_end_the_guide_as_a_stop(self):
        calls, ui, backend = self.apps(["a"], OSError("network down"))
        self.assertEqual(ui.pages[-1], "FEL player install did not finish")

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
