"""Directional RGB edge retention on pixel-aligned captures."""

from pathlib import Path
import json
import numpy as np

POLICY = json.loads((Path(__file__).parent / "business/structure.json").read_text())


def measure(a, b):
    if (
        a.shape != b.shape
        or a.ndim != 3
        or a.shape[2] != 3
        or a.dtype != np.uint8
        or b.dtype != np.uint8
        or not a.size
    ):
        raise ValueError("aligned RGB pair required")
    h, w = a.shape[:2]
    step = POLICY["tile"]
    lost = added = kept = 0
    cells = np.zeros(
        ((h + step - 1) // step, (w + step - 1) // step, 2), dtype=np.int32
    )
    # Read one extra row across strip boundaries to retain vertical gradients.
    for top in range(0, h, step):
        for axis in (0, 1):

            def edges(x):
                strip = x[top : top + step + int(axis == 0)]
                return (
                    np.max(np.abs(np.diff(strip.astype(np.int16), axis=axis)), axis=-1)
                    >= POLICY["edge_threshold"]
                )

            old, new = edges(a), edges(b)
            kept += int((old & new).sum())
            for k, mask in enumerate((old & ~new, new & ~old)):
                if mask.size:
                    cells[top // step, :, k][: (mask.shape[1] + step - 1) // step] += (
                        np.add.reduceat(
                            mask.sum(axis=0, dtype=np.int32),
                            np.arange(0, mask.shape[1], step),
                        )
                    )
    lost, added = map(int, cells.sum(axis=(0, 1)))
    counts = cells.sum(axis=2)
    issues = np.flatnonzero(counts >= POLICY["min_changes"])
    regions = []
    for i in issues[
        np.argsort(-counts.flat[issues], kind="stable")[: POLICY["max_boxes"]]
    ]:
        y, x = map(int, divmod(int(i), cells.shape[1]))
        regions.append(
            dict(
                box=[
                    x * step,
                    y * step,
                    min(w, (x + 1) * step + 1),
                    min(h, (y + 1) * step + 1),
                ],
                lost=int(cells[y, x, 0]),
                added=int(cells[y, x, 1]),
            )
        )
    return dict(
        retention=round(kept / (kept + lost), 6) if kept + lost else None,
        kept=kept,
        lost=lost,
        added=added,
        regions=regions,
        flagged=int(issues.size),
    )


def exercise():
    from PIL import Image, ImageDraw

    picture = Image.new("RGB", (512, 512), (232, 232, 232))
    draw = ImageDraw.Draw(picture)
    draw.ellipse((80, 80, 432, 432), outline="#404040", width=5)
    draw.line((256, 256, 256, 118), fill="#404040", width=3)
    draw.line((256, 256, 356, 256), fill="#404040", width=3)
    a = np.asarray(picture)
    rows = {}
    for name, box in [
        ("clean", None),
        ("gap", (255, 169, 258, 173)),
        ("missing_hand", (254, 118, 259, 255)),
        ("extra_mark", (37, 40, 39, 47)),
        ("brightness", None),
    ]:
        b = a.copy()
        if box:
            x, y, r, t = box
            b[y:t, x:r] = 64 if name == "extra_mark" else 232
        if name == "brightness":
            b += 10
        rows[name] = measure(a, b)
    return rows


if __name__ == "__main__":
    print(json.dumps(exercise(), indent=2))
