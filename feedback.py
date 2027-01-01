"""Explicit review of local, authorized RGB inputs. No automatic training."""

import argparse, json, hashlib, re
from pathlib import Path
import torch
from PIL import Image
import numpy as np
from quality import collect, p


def review(folder, key, decision):
    if not re.fullmatch("[0-9a-f]{64}", key) or decision not in [
        "reject",
        *p.CONFIG["profiles"],
    ]:
        raise ValueError("invalid review")
    path = folder / (key + ".json")
    record = json.loads(path.read_text())
    data = (folder / (key + ".rgb32")).read_bytes()
    if record["id"] != key or hashlib.sha256(data).hexdigest() != key:
        raise ValueError("source changed")
    record.update(
        status="rejected" if decision == "reject" else "candidate", decision=decision
    )
    path.write_text(json.dumps(record))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("image", nargs="?", type=Path)
    parser.add_argument("--review", nargs=2, metavar=("ID", "PROFILE"))
    args = parser.parse_args()
    folder = Path("data/review")
    if args.image:
        with Image.open(args.image) as img:
            if img.size != (64, 64) or img.mode != "RGB":
                raise ValueError("expected 64x64 RGB")
            print(
                collect(torch.tensor(np.array(img))[None] / 255, folder) or "no review"
            )
    elif args.review:
        review(folder, *args.review)
    else:
        for path in sorted(folder.glob("*.json")):
            record = json.loads(path.read_text())
            if record["status"] == "candidate":
                print(json.dumps(record))
