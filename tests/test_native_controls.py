"""No device, subprocess or networking. Exercise the original switch handlers."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

here = Path(__file__).resolve().parent
if not (here / "studio.py").exists():
    sys.path.insert(0, str(here.parent / "scripts"))
import studio


class TestPanel(unittest.TestCase):
    def setUp(self):
        self.d = studio.Desktop()
        self.d.scan_due = float("inf")
        self.addCleanup(self.d.disconnect)

    def test_idle(self):
        self.assertEqual(self.d.update().actions, (True, False, False, False))

    def test_cancel_retry(self):
        d = self.d
        d.linux = False
        d.mode = "Client"
        d.want_connection = True
        d.stamp = studio.time.monotonic()
        self.assertEqual(d.update().switch(0)[0], "Retrying")
        d.toggle(0)
        d.stamp = 0
        with patch.object(d, "join") as join:
            d.update()
            join.assert_not_called()
            d.toggle(0)
            join.assert_called_once()

    def test_route_required(self):
        d = self.d
        d.n.epoch = 3
        d.n.members = ["Ubuntu", "Windows"]
        self.assertFalse(d.update().actions[3])
        d.n.hub = "Ubuntu"
        d.n.output = "Windows"
        self.assertTrue(d.update().actions[3])
        with patch.object(d.media, "request") as share:
            d.n.epoch += 1
            d.toggle(3)
            share.assert_not_called()
            d.update()
            d.toggle(3)
            share.assert_called_once_with(True, "test")

    def test_no_default_output(self):
        d = self.d
        d.n.epoch = 1
        d.catalog[1]["Example"] = "xyz"
        self.assertFalse(d.update().actions[2])
        d.choose_at(1, "Example")
        self.assertTrue(d.update().actions[2])
        with patch.object(
            studio.audio,
            "devices",
            return_value=({"Test tone": "test"}, {"Choose…": None}),
        ):
            d.scan()
        self.assertFalse(d.update().actions[2])


if __name__ == "__main__":
    unittest.main()
