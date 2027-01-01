import unittest, sqlite3
import numpy as np
from inspect_pair import compare, record


class PairTests(unittest.TestCase):
    def test_border(self):
        a = np.zeros((65, 65, 3), np.uint8)
        self.assertEqual(compare(a, a)["state"], "no_alert")
        self.assertEqual(compare(a, 255 - a)["state"], "global_change")
        b = a.copy()
        b[30:34, 30:34, 1] = 45
        self.assertIn([30, 30, 34, 34], compare(a, b)["boxes"])
        with self.assertRaises(ValueError):
            compare(a, b[:50])

    def test_history(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        a = np.zeros((64, 64, 3), np.uint8)
        result = compare(a, 255 - a)
        with self.assertRaises(ValueError):
            record(db, result, "accept")
        record(db, result, "rework", "color")
        self.assertEqual(len(record(db, result, "accept", "intentional")), 2)
        self.assertFalse(record(db, compare(255 - a, a)))


class ProjectPair(unittest.TestCase):
    def test_bytes(self):
        import tempfile
        from pathlib import Path
        from PIL import Image
        from project_check import inspect

        with tempfile.TemporaryDirectory() as root:
            a, b = Path(root) / "a.png", Path(root) / "b.png"
            Image.new("RGB", (64, 64), "red").save(a)
            Image.new("RGB", (64, 64), "blue").save(b)
            self.assertEqual(inspect(a, a)["state"], "no_alert")
            result = inspect(a, b)
            self.assertNotEqual(result["asset"], result["reference"])
            self.assertEqual(result["state"], "global_change")
