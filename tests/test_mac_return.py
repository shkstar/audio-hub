"""Mac controls and PCM plumbing without any live device, mic or SSH session."""

import sys
import tempfile
import threading
import unittest
from array import array
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import mac_return as m
from test_presentation import READY, hub_ui
from unified import Unified


class MacTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        pref = patch.object(m, "PREF", Path(tmp.name) / "choice")
        pref.start()
        self.addCleanup(pref.stop)
        self.c = hub_ui.Controller()
        self.mac = self.c.mac = m.Return(hub_ui.ssh_command)
        self.u = Unified(self.c, False)
        self.u.room.name = self.u.role = "Mac"
        self.u.room.begin = Mock()
        self.u.room.scan = Mock()
        self.addCleanup(self.u.room.disconnect)

    def state(self, **kw):
        self.c.events.put(("status", dict(READY, desktop_server="Ubuntu") | kw))
        return self.u.update()

    def test_control_windows_and_mac(self):
        self.assertEqual(self.state().subtitles[2], "Ubuntu → Windows 11")
        self.u.toggle(2)
        self.assertEqual(self.c.commands.get_nowait(), "mic-on")
        self.c.busy = False
        self.u.change_page()
        self.state()
        self.u.choose_at(4, "This Mac")
        self.assertTrue(self.mac.owner)
        self.assertEqual(m.Return(None).owner, self.mac.owner)
        self.u.change_page()
        self.assertEqual(self.state().subtitles[2], "Ubuntu → Mac")
        self.u.toggle(2)
        self.assertEqual(self.c.commands.get_nowait(), "mac-on")
        self.c.busy = False
        live = self.state(mic="ON", mic_target="Mac", mic_remembered=True)
        self.assertFalse(live.menus[4][2])
        self.assertIn(m.DEVICE, live.diagnostics)
        self.u.toggle(2)
        self.assertEqual(self.c.commands.get_nowait(), "mic-off")
        self.assertTrue(self.mac.cancel.is_set())

    def test_saved_can_be_cancelled_from_any_panel(self):
        self.c.mac = None
        v = self.state(mic_target="Mac", mic_remembered=True)
        self.assertEqual(v.values[2], "SAVED")
        self.assertEqual(v.subtitles[2], "Ubuntu → Mac")
        self.u.toggle(2)
        self.assertEqual(self.c.commands.get_nowait(), "mic-off")

    def test_remote_playback_cannot_capture_mac(self):
        v = self.state(desktop_server="Windows")
        self.assertFalse(v.actions[1])
        self.assertFalse(self.u.started)

    def test_resume_only_once_for_same_owner(self):
        self.mac.choose(True)
        d = dict(READY, mac_ticket="example", mac_resume="different")
        with patch.object(threading.Thread, "start") as start:
            self.mac.sync(d)
            start.assert_not_called()
            d["mac_resume"] = self.mac.owner
            self.mac.sync(d)
            self.mac.sync(d)
            start.assert_called_once()
            self.mac.sync({})
            self.assertTrue(self.mac.cancel.is_set())

    def test_no_physical_or_ambiguous_endpoint(self):
        sd = Mock()
        sd.default.device = (-1, 0)
        devices = [{"name": "Speakers"}, {"name": "BlackHole 2ch"}]
        sd.query_devices.return_value = devices
        self.assertRaises(ValueError, m.output, sd)
        devices.append(
            {"name": m.DEVICE, "max_input_channels": 16, "max_output_channels": 16}
        )
        m.output(sd)
        self.assertEqual(sd.RawOutputStream.call_args.kwargs["device"], 2)
        sd.default.device = (-1, 2)
        self.assertRaises(ValueError, m.output, sd)
        devices.append(devices[-1])
        self.assertRaises(ValueError, m.output, sd)

    def test_framed_audio(self):
        block = array("h", range(960)).tobytes()
        pipe, device = Mock(), Mock()
        pipe.read.side_effect = [b"AH", b"M1" + block[:43], block[43:], b""]
        with patch.object(m.select, "select", return_value=([pipe], [], [])):
            m.receive(pipe, device, threading.Event())
            pipe.read.side_effect = [b"junk" + block]
            self.assertRaises(ValueError, m.receive, pipe, device, threading.Event())
        device.write.assert_called_once_with(
            array("h", [i for i in range(960) for _ in range(2)]).tobytes()
        )

    def test_stale_manual_request(self):
        self.mac.choose(True)
        self.mac.requested = "previous"
        with patch.object(threading.Thread, "start") as start:
            self.mac.sync(dict(READY, mac_ticket="changed"), True)
            start.assert_not_called()
            self.mac.requested = "changed"
            self.mac.sync(dict(READY, mac_ticket="changed"), True)
            start.assert_called_once()

    def test_strict_ssh(self):
        cfg = {"ssh": "desktop", "remote": "Audio Hub"}
        with (
            patch.object(hub_ui, "windows", False),
            patch("hub_room.targets", return_value=[cfg]),
        ):
            args = hub_ui.ssh_command("mac_stream")
            self.assertIn("StrictHostKeyChecking=yes", args)
            self.assertIn("scripts/mac_stream.py", args[-1])
            cfg["remote"] = "../outside"
            self.assertRaises(ValueError, hub_ui.ssh_command)


if __name__ == "__main__":
    unittest.main()
