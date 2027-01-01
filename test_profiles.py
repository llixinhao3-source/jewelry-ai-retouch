import json
import unittest

import torch

from profiles import CONFIG, ROOT, apply, fixture


class Profiles(unittest.TestCase):
    def test_defaults_do_not_load_weights(self):
        x = fixture("component", 201)[0][None]
        self.assertIs(apply(x), x)
        self.assertIs(apply(x, "component", False), x)
        self.assertIs(apply(x, "original", True), x)

    def test_reject_unknown_profile(self):
        with self.assertRaises(ValueError):
            apply(torch.zeros(1, 32, 32, 3), "unknown", True)

    def test_limit(self):
        with self.assertRaises(ValueError):
            apply(torch.empty(2, 1024, 1024, 3), "document", True)

    def test_disjoint(self):
        self.assertFalse(set(CONFIG["test"]) & set(CONFIG["train"]))
        for kind in CONFIG["profiles"]:
            train = [fixture(kind, i)[1] for i in CONFIG["train"]]
            for i in CONFIG["test"]:
                self.assertFalse(
                    any(torch.equal(fixture(kind, i)[1], x) for x in train)
                )

    def test_default_graph(self):
        graph = json.loads((ROOT / "profile-workflow.json").read_text())
        self.assertIs(graph["2"]["inputs"]["confirmed"], False)
        self.assertEqual(graph["3"]["inputs"]["images"], ["2", 0])

    @unittest.skipUnless(
        (ROOT / "profile-chart.safetensors").is_file(), "train profiles first"
    )
    def test_inference(self):
        torch.set_num_threads(2)
        for kind in CONFIG["profiles"]:
            x = fixture(kind, CONFIG["test"][0])[0][None]
            out = apply(x, kind, True)
            self.assertEqual(out.shape, x.shape)
            self.assertTrue(
                torch.isfinite(out).all() and out.min() >= 0 and out.max() <= 1
            )
