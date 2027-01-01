import json, sys
import cv2 as cv
from registration import register, load
from inspect_pair import compare


def run(photo, compensate=True):
    a = load(photo)
    h, w = a.shape[:2]
    cases = []
    for name, rotation, scale, dx, dy in [
        ("shift", 0, 1, 12, -8),
        ("rotate", 4, 1.03, 7, 4),
        ("outside", 25, 1, 0, 0),
    ]:
        mat = cv.getRotationMatrix2D((w / 2, h / 2), rotation, scale)
        mat[:, 2] += [dx, dy]
        for defect in (False, True):
            src = a.copy()
            if defect:
                src[h // 2 : h // 2 + 14, w // 2 : w // 2 + 14] = 0
            b = cv.warpAffine(src, mat, (w, h))
            report = register(a, b, compensate)
            found = any(
                x <= w // 2 + 7 < r and y <= h // 2 + 7 < t
                for x, y, r, t in (i["box"] for i in report["regions"])
            )
            cases.append(
                dict(
                    case=name,
                    defect=defect,
                    raw=compare(a, b)["state"],
                    located=found,
                    **report,
                )
            )
    return cases


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1], "--baseline" not in sys.argv), indent=2))
