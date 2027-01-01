"""Bind a paired inspection to the exact bytes reviewed."""

import hashlib, io, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from inspect_pair import compare, POLICY
from structure import measure


def inspect(reference, candidate):
    def decode(path):
        raw = Path(path).read_bytes()
        with Image.open(io.BytesIO(raw)) as im:
            if (
                im.format not in ("PNG", "JPEG")
                or im.width * im.height > POLICY["max_pixels"]
            ):
                raise ValueError("unsupported input")
            return hashlib.sha256(raw).hexdigest(), np.array(im.convert("RGB"))

    a, x = decode(reference)
    b, y = decode(candidate)
    result = compare(x, y)
    result["structure"] = measure(x, y)
    if result["state"] == "no_alert" and result["structure"]["flagged"]:
        result["state"] = "structure_change"
    return dict(reference=a, asset=b, **result)


if __name__ == "__main__":
    print(json.dumps(inspect(**json.load(sys.stdin))))
