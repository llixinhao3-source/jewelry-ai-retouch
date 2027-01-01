"""Estimate a constrained similarity transform and flag changes in shared pixels."""

import argparse, json, hashlib
from pathlib import Path
import numpy as np
from inspect_pair import load

P = json.loads((Path(__file__).parent / "business/registration.json").read_text())


def register(a, b, compensate=True):
    import cv2 as cv

    cv.setNumThreads(1)
    if (
        a.shape != b.shape
        or a.dtype != np.uint8
        or b.dtype != np.uint8
        or a.ndim != 3
        or a.shape[2] != 3
        or not a.size
    ):
        raise ValueError("expected equal-size RGB inputs")
    h, w = a.shape[:2]

    def stop(reason):
        return dict(state="manual_review", reason=reason, regions=[])

    sift = cv.SIFT_create(nfeatures=3000)
    x, y = [cv.cvtColor(i, cv.COLOR_RGB2GRAY) for i in (a, b)]
    k1, d1 = sift.detectAndCompute(x, None)
    k2, d2 = sift.detectAndCompute(y, None)
    if min(len(k1), len(k2)) < P["min_inliers"]:
        return stop("few_features")
    matcher = cv.BFMatcher()

    def matches(u, v):
        return {
            m.queryIdx: m.trainIdx
            for m, n in matcher.knnMatch(u, v, k=2)
            if m.distance < P["ratio"] * n.distance
        }

    back = matches(d1, d2)
    good = [
        (k2[i].pt, k1[j].pt) for i, j in matches(d2, d1).items() if back.get(j) == i
    ]
    if len(good) < P["min_inliers"]:
        return stop("few_matches")
    src, dst = map(np.float32, zip(*good))
    mat, mask = cv.estimateAffinePartial2D(
        src, dst, method=cv.RANSAC, ransacReprojThreshold=2.0
    )
    if (
        mat is None
        or mask.sum() < P["min_inliers"]
        or mask.mean() < P["min_inlier_fraction"]
    ):
        return stop("weak_consensus")
    keep = mask.ravel().astype(bool)
    if min(np.ptp(dst[keep], axis=0) / [w, h]) < P["min_span"]:
        return stop("clustered")
    error = float(
        np.median(
            np.linalg.norm(src[keep] @ mat[:, :2].T + mat[:, 2] - dst[keep], axis=1)
        )
    )
    scale = float(np.linalg.norm(mat[0, :2]))
    angle = float(np.degrees(np.arctan2(mat[1, 0], mat[0, 0])))
    if (
        abs(scale - 1) > P["max_scale_error"]
        or abs(angle) > P["max_angle"]
        or error > P["max_residual"]
    ):
        return stop("transform_limit")
    visible = cv.warpAffine(
        np.full((h, w), 255, np.uint8), mat, (w, h), flags=cv.INTER_NEAREST
    )
    visible = cv.erode(visible, np.ones((5, 5), np.uint8))
    coverage = float(visible.mean() / 255)
    if coverage < P["min_coverage"]:
        return stop("small_overlap")
    aligned = cv.warpAffine(b, mat, (w, h))
    # Allow one pixel of interpolation uncertainty on each channel.
    kernel = np.ones((3, 3), np.uint8)

    def outside(left, right):
        return cv.max(
            cv.subtract(left, cv.dilate(right, kernel)),
            cv.subtract(cv.erode(right, kernel), left),
        )

    # Apply the estimated round trip to the reference too, so that sharp
    # highlights experience comparable interpolation on the two sides.
    if compensate:
        predicted = cv.warpAffine(a, cv.invertAffineTransform(mat), (w, h))
        a = cv.warpAffine(predicted, mat, (w, h))
    delta = cv.max(outside(a, aligned), outside(aligned, a)).max(axis=2)
    candidate = ((delta >= P["pixel_delta"]) & (visible > 0)).astype(np.uint8)
    stats = cv.connectedComponentsWithStats(candidate, connectivity=8)[2][1:]
    regions = [
        dict(box=[int(u), int(v), int(u + rw), int(v + rh)], area=int(n))
        for u, v, rw, rh, n in stats
        if n >= P["min_defect_area"]
    ]
    regions.sort(key=lambda r: -r["area"])
    return dict(
        state="local_review" if regions else "no_alert_in_overlap",
        inliers=int(mask.sum()),
        matches=len(good),
        residual=round(error, 4),
        coverage=round(coverage, 4),
        matrix=mat.round(5).tolist(),
        scale=round(scale, 4),
        degrees=round(angle, 3),
        count=len(regions),
        regions=regions[:20],
    )


def check(ref, photo):
    a, b = load(ref), load(photo)
    return dict(
        reference=hashlib.sha256(Path(ref).read_bytes()).hexdigest(),
        candidate=hashlib.sha256(Path(photo).read_bytes()).hexdigest(),
        **register(a, b),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("reference", type=Path)
    p.add_argument("candidate", type=Path)
    args = p.parse_args()
    print(json.dumps(check(args.reference, args.candidate), indent=2))
