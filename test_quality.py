import tempfile, unittest, json
from pathlib import Path
from unittest.mock import patch
import torch
from quality import p, collect, route
from feedback import review


class TestQuality(unittest.TestCase):
    def test_holdout(self):
        torch.set_num_threads(2)
        for row in json.loads(Path("quality-results.json").read_text()):
            src, clean = p.fixture(row["kind"], row["seed"])
            x = {"clean": clean, "dark": src * 0.08, "cast": src}[row["mode"]][None]
            out, action, reason = route(x, True)
            self.assertEqual((action, reason), (row["action"], row["reason"]))
            if action in ("review", "keep"):
                self.assertIs(x, out)
            else:
                self.assertEqual(action, row["kind"])
                self.assertLess((out - clean).abs().mean(), (x - clean).abs().mean())

    def test_guard(self):
        x = p.fixture("document", 303)[0][None]
        self.assertIs(route(x)[0], x)
        with patch.object(p, "apply", return_value=torch.zeros_like(x)):
            self.assertEqual(route(x, True)[2], "output_drift")

    def test_queue(self):
        with tempfile.TemporaryDirectory() as d:
            x = torch.zeros(1, 64, 64, 3)
            key = collect(x, d)
            review(Path(d), key, "chart")
            self.assertEqual(collect(x, d), key)
            record = Path(d) / (key + ".json")
            self.assertEqual(json.loads(record.read_text())["status"], "candidate")
            review(Path(d), key, "reject")
            self.assertEqual(json.loads(record.read_text())["status"], "rejected")
