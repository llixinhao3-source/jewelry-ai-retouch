"""Train a low-rank update on paired RGB patches."""
import argparse
import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from safetensors.torch import save_file, load_file
from torch import nn


class Adapter(nn.Module):
    def __init__(self, rank=2):
        super().__init__()
        self.register_buffer("base", torch.eye(3))
        self.down = nn.Linear(3, rank, bias=False)
        self.up = nn.Linear(rank, 3, bias=False)
        nn.init.zeros_(self.up.weight)

    def forward(self, rgb):
        return rgb @ self.base + self.up(self.down(rgb))


def predict(image, path):
    state = load_file(str(path))
    model = Adapter(state["down.weight"].shape[0])
    model.load_state_dict(state)
    with torch.no_grad():
        return model.to(image.device)(image.float()).clamp(0, 1)


def synthetic(seed):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[-48:48, -48:48]
    radius = np.hypot(x, y)
    shape = (radius < rng.uniform(30, 43)) & (radius > rng.uniform(12, 24))
    rgb = np.ones((96, 96, 3), dtype="float32")
    rgb[shape] = (0.7 + 0.18 * np.cos(radius[shape, None])) * rng.uniform(.5, 1, 3)
    return torch.from_numpy(rgb) * torch.tensor([.82, .94, .88]), torch.from_numpy(rgb)


def pairs(folder):
    inputs = sorted((folder / "input").glob("*.png"))
    if not inputs:
        raise ValueError(f"No PNG inputs in {folder}")
    for p in inputs:
        x, y = [torch.tensor(np.array(Image.open(file).convert("RGB"))) / 255
                for file in (p, folder / "target" / p.name)]
        if x.shape != y.shape:
            raise ValueError("Unaligned dimensions")
        yield x, y


def train(root=None, rank=2, steps=180):
    torch.manual_seed(42)
    data = list(pairs(root / "train")) if root else [synthetic(i) for i in range(6)]
    test = list(pairs(root / "test")) if root else [synthetic(i) for i in range(6, 9)]
    x, y = [torch.cat([v.reshape(-1, 3) for v in batch]) for batch in zip(*data)]
    model = Adapter(rank)
    optimizer = torch.optim.Adam(model.parameters(), lr=.025)
    for _ in range(steps):
        ids = torch.randint(len(x), (1024,))
        loss = (model(x[ids]) - y[ids]).square().mean()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    save_file(model.state_dict(), "adapter.safetensors")
    scores = []
    for i, (source, target) in enumerate(test):
        result = predict(source, "adapter.safetensors")
        scores.append([float((v - target).abs().mean()) for v in (source, result)])
        if i == 0:
            panel = torch.cat([source, result, target], dim=1)
            Image.fromarray((panel.numpy() * 255).round().astype('uint8')).save("comparison.png")
    return dict(dataset="paired" if root else "synthetic", seed=42, rank=rank,
                steps=steps, train=len(data), test=len(test), per_image=scores,
                mean_mae_before_after=np.mean(scores, axis=0).tolist())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path)
    p.add_argument("--rank", type=int, choices=[1, 2], default=2)
    p.add_argument("--steps", type=int, default=180)
    args = p.parse_args()
    print(json.dumps(train(args.data, args.rank, args.steps), indent=2))
