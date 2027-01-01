"""Local paired inspection for aligned captures. No automatic release."""

import argparse, hashlib, json, sqlite3
from pathlib import Path
import numpy as np
from PIL import Image

POLICY = json.loads(
    Path(__file__).with_name("business").joinpath("inspection.json").read_text()
)


def load(path):
    with Image.open(path) as im:
        if im.mode not in ("RGB", "L") or im.width * im.height > POLICY["max_pixels"]:
            raise ValueError("expected RGB within size limit")
        return np.array(im.convert("RGB"))


def compare(a, b):
    if (
        a.shape != b.shape
        or a.dtype != np.uint8
        or b.dtype != np.uint8
        or a.ndim != 3
        or a.shape[-1] != 3
    ):
        raise ValueError("expected aligned 8-bit RGB images")
    h, w = a.shape[:2]
    if not h * w or h * w > POLICY["max_pixels"]:
        raise ValueError("size")
    # Preserve channel-specific shifts and score each tile without downsampling.
    delta = np.max(np.abs(a.astype(np.int16) - b), axis=2)
    mask = delta >= POLICY["pixel_delta"]
    step = POLICY["tile"]
    regions = []
    if mask.mean() >= POLICY["global_fraction"]:
        state = "global_change"
    elif mask.sum() < POLICY["min_pixels"]:
        state = "no_alert"
    else:
        # Half-tile overlap catches scratches on a tile boundary.
        for y in range(0, h, step // 2):
            for x in range(0, w, step // 2):
                yy, xx = np.nonzero(mask[y : y + step, x : x + step])
                if len(xx) >= POLICY["min_pixels"]:
                    box = [
                        int(x + xx.min()),
                        int(y + yy.min()),
                        int(x + xx.max() + 1),
                        int(y + yy.max() + 1),
                    ]
                    regions.append((len(xx), tuple(box)))
        state = "local_change" if regions else "scattered"
    boxes = [list(box) for _, box in sorted(set(regions), reverse=True)[:20]]
    digest = hashlib.sha256(
        json.dumps([a.shape, POLICY, "pair-v1"], sort_keys=True).encode()
    )
    digest.update(a.tobytes())
    digest.update(b.tobytes())
    return dict(
        pair=digest.hexdigest(), state=state, pixels=int(mask.sum()), boxes=boxes
    )


def record(db, result, decision=None, note=""):
    if decision not in (None, "accept", "rework"):
        raise ValueError("unknown decision")
    key = result["pair"]
    with db:
        db.execute(
            "create table if not exists history(pair text,decision text,note text,created text default CURRENT_TIMESTAMP)"
        )
        if decision:
            if not note.strip():
                raise ValueError("review note required")
            db.execute(
                "insert into history(pair,decision,note) values(?,?,?)",
                (key, decision, note),
            )
    return db.execute(
        "select decision,note,created from history where pair=? order by rowid", (key,)
    ).fetchall()


def experiment(src):
    x = load(src)
    if hashlib.sha256(src.read_bytes()).hexdigest() not in {
        "cc02f8ca188b167c775a7101b5d767d1e71792cf762c33d6fa15a4599b5a8de7",
        "f029226b28b642e80113d86622e9b215ee067a0966feaf5e60604a1e05733955",
    }:
        raise ValueError("expected scikit-image coffee.png or clock_motion.png")
    h, w = x.shape[:2]
    rows = []
    for n in (0, 2, 4, 8, 16):
        for left, top in [(0, 0), (126, 126), (290, 193), (w - n, h - n)]:
            candidate = x.copy()
            candidate[top : top + n, left : left + n] ^= 128
            result = compare(x, candidate)
            found = any(
                l <= left and t <= top and r >= left + n and b >= top + n
                for l, t, r, b in result["boxes"]
            )
            rows.append(
                dict(size=n, point=[left, top], state=result["state"], located=found)
            )
            if not n:
                break
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("reference", type=Path)
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--decision", choices=["accept", "rework"])
    p.add_argument("--note", default="")
    args = p.parse_args()
    if not args.candidate:
        if args.decision:
            p.error("candidate required")
        out = experiment(args.reference)
    else:
        out = compare(load(args.reference), load(args.candidate))
        Path("data").mkdir(exist_ok=True)
        db = sqlite3.connect("data/inspection.sqlite")
        out["history"] = record(db, out, args.decision, args.note)
        db.close()
    print(json.dumps(out, ensure_ascii=False, indent=1))
