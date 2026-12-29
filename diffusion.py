"""Conditional residual diffusion. Train a denoiser then adapt its output layer."""
import json
import argparse
from pathlib import Path

import torch
from torch import nn
from safetensors.torch import save_file, load_file
from PIL import Image

if __package__:
    from .adapter import synthetic, pairs
else:
    from adapter import synthetic, pairs


class Denoiser(nn.Module):
    def __init__(self):
        super().__init__()
        self.body = nn.Sequential(nn.Conv2d(7, 24, 3, padding=1), nn.SiLU(),
                                  nn.Conv2d(24, 24, 3, padding=1), nn.SiLU())
        self.head = nn.Conv2d(24, 3, 1)
        self.down = nn.Conv2d(24, 2, 1, bias=False)
        self.up = nn.Conv2d(2, 3, 1, bias=False)
        nn.init.zeros_(self.up.weight)

    def forward(self, noisy, source, a):
        h = self.body(torch.cat([noisy, source, a.expand_as(source[:, :1])], 1))
        return self.head(h) + self.up(self.down(h))


def fit(model, data, steps, adapt):
    for name, param in model.named_parameters():
        param.requires_grad_(name.startswith(("up.", "down.")) == adapt)
    optimizer = torch.optim.Adam(filter(lambda p: p.requires_grad, model.parameters()),
                                 lr=.012 if adapt else .003)
    for step in range(steps):
        crops = []
        for _ in range(6):
            x, y = data[torch.randint(len(data), ()).item()]
            i, j = [torch.randint(n-31, ()).item() for n in x.shape[:2]]
            crops.append(torch.cat([x, y], -1)[i:i+32, j:j+32])
        source, target = torch.stack(crops).permute(0,3,1,2).chunk(2, 1)
        a = torch.randint(1, 17, (6,1,1,1)) / 17
        clean = (target-source)*5
        noisy = a.sqrt()*clean + (1-a).sqrt()*torch.randn_like(clean)
        loss = (model(noisy, source, a)-clean).square().mean()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()


@torch.inference_mode()
def restore(model, image):
    src = image.cpu().float().permute(0,3,1,2)
    z = torch.randn(src.shape, generator=torch.Generator().manual_seed(42))
    for t in range(1, 17):
        a = torch.tensor(t/17)
        clean = model(z, src, a)
        noise = (z-a.sqrt()*clean)/(1-a).sqrt()
        b = torch.tensor((t+1)/17)
        z = b.sqrt()*clean + (1-b).sqrt()*noise
    return (src + z/5).clamp(0,1).permute(0,2,3,1).to(image.device)


def load(root):
    model = Denoiser()
    state = load_file(str(root / "base.safetensors"))
    state.update(load_file(str(root / "delta.safetensors")))
    model.load_state_dict(state)
    return model.eval()


def sample(idx):
    x, y = synthetic(idx)
    light = torch.linspace(.93, 1.03, x.size(1))[None,:,None]
    return (x*light).clamp(0,1), y


def errors(output, target):
    mae = (output-target).abs().mean(-1)
    edge = torch.diff(target, dim=1).abs().amax(-1) > .05
    return [mae.mean().item(), mae[:,1:][edge].mean().item() if edge.any() else None]


def png(path, x):
    Image.fromarray((x*255).round().byte().numpy()).save(path)


def train(data):
    torch.manual_seed(42)
    torch.set_num_threads(2)
    cfg = json.loads(Path("business/studio.json").read_text())
    if data:
        train_set, test = [list(pairs(data / split)) for split in ("train","test")]
    else:
        assert not set(cfg["train_ids"]) & set(cfg["test_ids"])
        train_set, test = [[sample(i) for i in cfg[key]] for key in ("train_ids","test_ids")]
    model = Denoiser()
    pretrain = [(y*.93, y) for _,y in map(synthetic, range(20, 32))]
    fit(model, pretrain, 300, False)
    save_file(model.state_dict(), "base.safetensors")
    base = [restore(model, x[None])[0] for x,_ in test]
    fit(model, train_set, 180, True)
    delta = {k:v for k,v in model.state_dict().items() if k.startswith(("up.","down."))}
    save_file(delta, "delta.safetensors")
    adapted = load(Path("."))
    scores = []
    for idx, (x,y) in enumerate(test):
        out = restore(adapted, x[None])[0]
        scores.append({k: errors(v,y) for k,v in zip(("input","base","adapted"), (x,base[idx],out))})
        png(f"panel-{idx}.png", torch.cat([x,base[idx],out,y],1))
        if idx == 0:
            png("sample.png", x)
    print(json.dumps(dict(seed=42, synthetic=data is None, train=len(train_set),
                          trainable=sum(v.numel() for v in delta.values()), scores=scores), indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path)
    train(p.parse_args().data)
