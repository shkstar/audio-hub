"""Role switching, isolation and macOS device selection without hardware."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

here = Path(__file__).resolve().parent
if not (here / "studio.py").exists():
    sys.path.insert(0, str(here.parent / "scripts"))
import studio
import hub_room
import mac_audio


class Roles(unittest.TestCase):
    def test_isolated_host(self):
        room = hub_room.Room(listen=False)
        self.addCleanup(room.close)
        self.assertIsNone(room.inbound)
        self.assertFalse(room.members)

    def test_switch(self):
        d = studio.Desktop()
        self.addCleanup(d.disconnect)
        d.scan_due = float("inf")
        with tempfile.TemporaryDirectory() as tmp, patch.object(d, "join") as join:
            d.settings = Path(tmp) / "test"
            d.want_connection = True
            d.mode = "Client"
            d.n.epoch = 1
            d.update()
            d.choose_at(2, "Server")
            join.assert_called_once()
            self.assertEqual(d.settings.read_text(), "Server")
            d.n.output = "Example"
            d.update()
            self.assertFalse(d.selectors[2][2])
            d.choose_at(2, "Client")
            self.assertEqual(d.mode, "Server")

    def test_mac_panel(self):
        with patch.object(sys, "platform", "darwin"):
            d = studio.Desktop()
            self.addCleanup(d.disconnect)
            d.scan_due = float("inf")
            self.assertEqual(d.name, "Mac")
            self.assertEqual(d.update().menus[2][0], ("Server", "Client"))

    def test_mac_devices(self):
        class Fake:
            @staticmethod
            def query_devices():
                return [
                    dict(name=name, max_input_channels=i, max_output_channels=o)
                    for name, i, o in [
                        ("Mic", 2, 0),
                        ("Phones", 1, 2),
                        ("BlackHole 2ch", 2, 2),
                    ]
                ]

        self.assertEqual(
            mac_audio.endpoints(Fake),
            [(False, "Phones", 1), (True, "BlackHole 2ch", 2)],
        )

    def test_commands(self):
        cfg = {"ssh": "desktop", "remote": "Audio Hub", "code": "scripts"}
        self.assertTrue(
            hub_room.ssh_args(cfg=cfg, invite=True)[-1].endswith(
                'scripts/hub_room.py" --invite'
            )
        )
        with self.assertRaises(ValueError):
            hub_room.ssh_args(cfg=dict(cfg, remote="../other"))


if __name__ == "__main__":
    unittest.main()
