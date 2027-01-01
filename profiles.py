"""Explicit opt-in correction for three synthetic capture profiles."""

import json
from pathlib import Path

import torch
from safetensors.torch import load_file, save_file

if __package__:
    from . import diffusion as d
else:
    import diffusion as d

ROOT = Path(__file__).parent
CONFIG = json.loads((ROOT / "business/profiles.json").read_text())


def fixture(kind, seed):
    g = torch.Generator().manual_seed(seed)

    def draw(a, b):
        return torch.randint(a, b, (), generator=g).item()

    y, x = torch.meshgrid(torch.arange(64), torch.arange(64), indexing="ij")
    base = torch.full((64, 64, 3), draw(86, 98) / 100)
    if kind == "document":
        base[
            (x > draw(3, 12))
            & (x < draw(47, 62))
            & (y > 6)
            & (y < 57)
            & ((y + draw(0, 7)) % draw(6, 11) < 2)
        ] = draw(6, 24) / 100
    elif kind == "component":
        base[(x > 6) & (x < 57) & (y > draw(6, 15)) & (y < draw(48, 59))] = (
            draw(25, 58) / 100
        )
        for cx in (draw(15, 23), draw(40, 50)):
            base[(x - cx) ** 2 + (y - 32) ** 2 < draw(4, 9) ** 2] = base[0, 0].clone()
    elif kind == "chart":
        base = (
            torch.rand(4, 4, 3, generator=g)
            .repeat_interleave(16, 0)
            .repeat_interleave(16, 1)
        )
    else:
        raise ValueError("unknown profile")
    light = torch.linspace(0.93, 1.03, 64)[None, :, None]
    return (base * torch.tensor([0.94, 1.0, 1.05]) * light).clamp(0, 1), base


def read(kind):
    if kind not in CONFIG["profiles"]:
        raise ValueError("unknown profile")
    model = d.Denoiser()
    state = load_file(str(ROOT / "base.safetensors"))
    state.update(load_file(str(ROOT / f"profile-{kind}.safetensors")))
    model.load_state_dict(state)
    return model.eval()


def apply(image, profile="original", confirmed=False):
    if profile == "original" or not confirmed:
        return image
    if image.ndim != 4 or image.shape[-1] != 3 or image.numel() > 3 * 1024**2:
        raise ValueError("Expected RGB, at most one megapixel per batch")
    return d.restore(read(profile), image)


def experiment():
    if set(CONFIG["train"]) & set(CONFIG["test"]):
        raise ValueError("train/test overlap")
    torch.set_num_threads(2)
    previous = d.load(ROOT)
    rows = []
    for kind in CONFIG["profiles"]:
        torch.manual_seed(CONFIG["seed"])
        model = d.Denoiser()
        frozen = load_file(str(ROOT / "base.safetensors"))
        model.load_state_dict(frozen)
        d.fit(model, [fixture(kind, i) for i in CONFIG["train"]], CONFIG["steps"], True)
        delta = {
            k: v
            for k, v in model.state_dict().items()
            if k.startswith(("up.", "down."))
        }
        assert all(
            torch.equal(v, frozen[k])
            for k, v in model.state_dict().items()
            if k not in delta
        )
        save_file(delta, str(ROOT / f"profile-{kind}.safetensors"))
        for i in CONFIG["test"]:
            src, target = fixture(kind, i)
            new = apply(src[None], kind, True)[0]
            clean = apply(target[None], kind, True)[0]
            old = d.restore(previous, src[None])[0]
            rows.append(
                {
                    "profile": kind,
                    "id": i,
                    "input": d.errors(src, target),
                    "original_adapter": d.errors(old, target),
                    "specialized": d.errors(new, target),
                    "wrongly_enabled_on_clean": d.errors(clean, target),
                }
            )
    return rows


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2))
