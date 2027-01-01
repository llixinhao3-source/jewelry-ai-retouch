"""Conservative router for the synthetic capture lab. No target image during routing."""

import json
import hashlib
from pathlib import Path
import torch

if __package__:
    from . import profiles as p
else:
    import profiles as p

POLICY = json.loads((p.ROOT / "business/quality.json").read_text())


def edges(x):
    return x.mean(-1).diff(dim=0).abs() > 0.12


def decide(x):
    if tuple(x.shape) != (64, 64, 3):
        return "review", "size"
    if not x.isfinite().all() or x.min() < 0 or x.max() > 1:
        raise ValueError("invalid RGB")
    if x.std() < 0.01 or x.mean(-1).max() - x.mean(-1).min() < POLICY["min_contrast"]:
        return "review", "contrast"
    if x.std(dim=-1).max() < POLICY["clean_cast"]:
        return "keep", "neutral"
    border = x[:5]
    if border.std(dim=0).max() > POLICY["max_border_variation"]:
        return "review", "border"
    cast = (border[..., 2] - border[..., 0]).mean()
    lo, hi = POLICY["cast_range"]
    if (
        not lo <= cast <= hi
        or not (border[..., 0] < border[..., 1]).all()
        or not (border[..., 1] < border[..., 2]).all()
    ):
        return "review", "unknown_cast"
    density = edges(x).float().mean()
    if density >= POLICY["min_document_edges"]:
        return "document", "lines"
    lo, hi = POLICY["component_edges"]
    if lo <= density <= hi:
        return "component", "outline"
    return "review", "ambiguous"


def route(batch, enabled=False):
    if not enabled:
        return batch, "keep", "disabled"
    if batch.ndim != 4 or batch.shape[0] != 1:
        return batch, "review", "batch"
    x = batch[0].cpu().float()
    action, reason = decide(x)
    if action in ("review", "keep"):
        return batch, action, reason
    result = p.apply(batch, action, True)
    y = result[0].cpu().float()
    if (
        not y.isfinite().all()
        or (y - x).abs().max() > POLICY["max_pixel_change"]
        or edges(y)[edges(x)].float().mean() < POLICY["min_edge_retention"]
    ):
        return batch, "review", "output_drift"
    if (y[:5, :, 2] - y[:5, :, 0]).abs().mean() >= (
        x[:5, :, 2] - x[:5, :, 0]
    ).abs().mean():
        return batch, "review", "cast_remains"
    return result, action, reason


def collect(batch, folder):
    """Local, opt-in queue. Never feed evaluation images to training."""
    _, action, reason = route(batch, True)
    if action != "review" or tuple(batch.shape) != (1, 64, 64, 3):
        return None
    data = batch.detach().cpu().float().contiguous().numpy().tobytes()
    key = hashlib.sha256(data).hexdigest()
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    record = folder / (key + ".json")
    if not record.exists():
        (folder / (key + ".rgb32")).write_bytes(data)
        record.write_text(json.dumps(dict(id=key, reason=reason, status="pending")))
    return key


def experiment():
    torch.set_num_threads(2)
    rows = []
    for seed in range(301, 313):
        assert seed not in p.CONFIG["train"] + p.CONFIG["test"]
        for kind in p.CONFIG["profiles"]:
            src, clean = p.fixture(kind, seed)
            for mode, x in (("cast", src), ("clean", clean), ("dark", src * 0.08)):
                out, action, reason = route(x[None], True)

                def mae(img):
                    return round((img - clean).abs().mean().item(), 6)

                rows.append(
                    dict(
                        seed=seed,
                        kind=kind,
                        mode=mode,
                        action=action,
                        reason=reason,
                        before=mae(x),
                        after=mae(out[0]),
                    )
                )
    Path("quality-results.json").write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__":
    experiment()
