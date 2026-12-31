"""No audio devices or network required."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import presentation as ui
import hub_ui

READY = dict(
    state="connected",
    enabled=True,
    live=True,
    net="Ethernet",
    play="ON",
    mic="OFF",
    output="USB",
    choice="Auto",
    devices=["Bluetooth", "USB"],
    health="Healthy",
    receiver="active",
    sending=True,
)


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.c = hub_ui.Controller()
        self.p = ui.Presenter(self.c, False)
        self.show()

    def show(self, **changes):
        self.c.events.put(("status", dict(READY, **changes)))
        return self.p.update()

    def test_alignment(self):
        for state in [
            dict(),
            dict(mic="ON"),
            dict(live=False),
            dict(play="OFF", sending=True),
        ]:
            v = self.show(**state)
            other = ui.Presenter(self.c, True).update()
            self.assertEqual(v.actions, other.actions)
            self.assertEqual(v.values, other.values)
            self.assertNotEqual(v.role, other.role)
        self.assertEqual(v.values[1], "SYNCING")

    def test_choice(self):
        self.p.choose("Unknown")
        self.p.choose("Auto")
        self.assertTrue(self.c.commands.empty())
        self.p.choose("USB")
        self.assertEqual(self.c.commands.get_nowait(), "select:USB")

    def test_windows_single_click(self):
        panel = ui.Presenter(self.c, True)
        panel.update()
        self.assertTrue(self.c.commands.empty())
        panel.toggle(2, lambda _: self.fail("Unexpected confirmation"))
        self.assertEqual(self.c.commands.get_nowait(), "mic-on")
        self.assertTrue(self.c.commands.empty())

    def test_windows_rechecks_before_sending(self):
        for changes in (
            dict(live=False),
            dict(output="Bluetooth"),
            dict(mic_available=False),
        ):
            self.show()
            panel = ui.Presenter(self.c, True)
            panel.update()
            self.c.events.put(("status", dict(READY, **changes)))
            panel.toggle(2)
            self.assertTrue(self.c.commands.empty())

    def test_confirmation(self):
        self.p.toggle(2, lambda _: False)
        self.assertTrue(self.c.commands.empty())

        def switched(_):
            self.show(output="Bluetooth")
            return True

        self.p.toggle(2, switched)
        self.assertTrue(self.c.commands.empty())
        self.p.toggle(2, lambda _: True)
        self.assertEqual(self.c.commands.get_nowait(), "mic-on")

    def test_live(self):
        v = self.show(mic="ON")
        self.assertTrue(v.selectable)
        self.assertEqual(v.switch(2)[0], "Live")
        self.p.toggle(2, None)
        self.assertEqual(self.c.commands.get_nowait(), "mic-off")

    def test_minimize_prompt(self):
        def minimized(_):
            self.p.minimize()
            return True

        self.p.toggle(2, minimized)
        self.assertEqual(self.c.commands.get_nowait(), "release")
        self.assertTrue(self.c.commands.empty())

    def test_timeout(self):
        self.c.seen = 0
        v = self.p.update()
        self.assertFalse(any(v.actions))
        self.assertFalse(v.selectable)
        self.assertEqual(v.status, "Checking")

    def test_stale_event(self):
        self.c.events.put(("status", READY, 0))
        self.assertFalse(any(self.p.update().actions))
        self.assertFalse(self.c.send("mic-on"))

    def test_disconnect_during_confirmation(self):
        def changed(_):
            self.show(live=False)
            self.show()
            return True

        self.p.toggle(2, changed)
        self.assertTrue(self.c.commands.empty())

    def test_exit(self):
        self.p.disconnect()
        self.assertEqual(self.c.commands.get_nowait(), "disconnect")
        self.assertFalse(any(self.p.update().actions))
        self.c.events.put(
            (
                "disconnect",
                dict(
                    READY,
                    live=False,
                    enabled=False,
                    play="OFF",
                    sending=False,
                    receiver="inactive",
                    state="offline",
                ),
            )
        )
        with patch.object(self.c, "finished", return_value=True):
            self.assertIsNone(self.p.update())
        self.assertTrue(self.c.stopped)

    def test_theme_selection(self):
        self.assertTrue(ui.desktop_dark("prefer-dark", "Light", False))
        self.assertFalse(ui.desktop_dark("prefer-light", "Dark", True))
        self.assertTrue(ui.desktop_dark("default", "Desktop-dark", False))
        self.assertFalse(ui.desktop_dark("default", None, False))
        for token in (ui.INK, ui.BG, ui.CARD, ui.GREEN, ui.BLUE, ui.WARM):
            self.assertEqual(ui.tint(token, False), token)
            self.assertNotEqual(ui.tint(token, True), token)

    def test_output_intent(self):
        for event in (
            {},
            {"error": "timeout"},
            dict(READY, live=False),
            dict(READY, live=False, play="OFF", playback_requested=True),
            dict(READY, play="OFF", output="Unavailable", playback_requested=True),
        ):
            self.assertIsNone(hub_ui.output_request(event))
        self.assertIs(hub_ui.output_request(READY), True)
        self.assertIs(hub_ui.output_request(dict(READY, enabled=False)), False)
        self.assertIs(
            hub_ui.output_request(dict(READY, playback_requested=False, play="OFF")),
            False,
        )

    def test_gate_does_not_flap(self):
        good = dict(READY, playback_requested=True)
        self.assertTrue(hub_ui.gate_request(good))
        for reason in ("connected", "checking return"):
            self.assertIsNone(hub_ui.gate_request(dict(good, live=False, state=reason)))
        for change in (
            dict(play="OFF"),
            dict(state="waiting"),
            dict(enabled=False),
            dict(playback_requested=False),
        ):
            self.assertIs(hub_ui.gate_request(dict(good, **change)), False)

    def test_images(self):
        for name in (*ui.ICONS, "logo", "switch-on", "switch-off"):
            self.assertTrue(ui.artwork(name).startswith(b"\x89PNG"))


if __name__ == "__main__":
    unittest.main()
