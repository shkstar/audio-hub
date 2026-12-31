"""Playback route tests using fake endpoints only."""

import sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from output_route import Route, CABLE


class Devices:
    def __init__(self):
        self.selected = {0: "speaker", 1: "usb", 2: "call"}
        self.active_list = {
            "speaker": "Speaker",
            "usb": "Headset",
            "cable": CABLE,
            "other": "Manual",
        }

    def active(self):
        return self.active_list.copy()

    def defaults(self):
        return {r: self.selected[r] for r in (0, 1)}

    def set(self, role, value):
        self.selected[role] = value


class TestRoute(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "state.json"
        self.route = Route(self.path)
        self.d = Devices()
        self.before = self.d.selected.copy()

    def start(self):
        self.route.apply(self.d, True)

    def stop(self):
        self.route.apply(self.d, False)

    def test_roundtrip(self):
        self.start()
        self.start()
        self.assertEqual(self.d.selected, {0: "cable", 1: "cable", 2: "call"})
        self.stop()
        self.stop()
        self.assertEqual(self.before, self.d.selected)
        self.assertFalse(self.path.exists())

    def test_manual(self):
        self.start()
        self.d.selected[0] = "other"
        self.start()
        self.stop()
        self.assertEqual(self.d.selected, {0: "other", 1: "usb", 2: "call"})

    def test_restart(self):
        self.start()
        self.route = Route(self.path)
        self.start()
        self.stop()
        self.assertEqual(self.before, self.d.selected)

    def test_missing(self):
        self.start()
        del self.d.active_list["usb"]
        with self.assertRaises(OSError):
            self.stop()
        self.assertTrue(self.path.exists())
        self.d.active_list["usb"] = "Headset"
        self.stop()
        self.assertEqual(self.before, self.d.selected)

    def test_ambiguous(self):
        self.d.active_list["duplicate"] = CABLE
        with self.assertRaises(OSError):
            self.start()
        self.assertEqual(self.before, self.d.selected)

    def test_rollback(self):
        def fail(role, target):
            if role == 1 and target == "cable":
                raise OSError()
            self.d.selected[role] = target

        self.d.set = fail
        with self.assertRaises(OSError):
            self.start()
        self.assertEqual(self.before, self.d.selected)

    def test_existing_cable(self):
        self.d.selected[0] = "cable"
        self.start()
        self.stop()
        self.assertEqual(self.d.selected[0], "cable")


if __name__ == "__main__":
    unittest.main()
