import unittest
import cv2 as cv
import numpy as np
from registration import register


class Aligned(unittest.TestCase):
    def test_unknown(self):
        a = np.zeros((120, 120, 3), dtype=np.uint8)
        self.assertEqual(register(a, a)["state"], "manual_review")
        with self.assertRaises(ValueError):
            register(a, a[1:])

    def test_shift(self):
        rng = np.random.default_rng(18)
        a = cv.GaussianBlur(
            rng.integers(0, 256, (320, 320, 3), dtype=np.uint8), (5, 5), 1
        )

        def move(image, x):
            return cv.warpAffine(image, np.float32([[1, 0, x], [0, 1, -5]]), (320, 320))

        self.assertEqual(register(a, move(a, 10))["state"], "no_alert_in_overlap")
        self.assertEqual(register(a, move(a, 95))["state"], "manual_review")
        b = a.copy()
        b[80:92, 190:205] = 0
        result = register(a, move(b, 10))
        self.assertEqual(result["state"], "local_review")
        self.assertTrue(
            any(
                x <= 196 < r and y <= 85 < t
                for x, y, r, t in (i["box"] for i in result["regions"])
            )
        )
