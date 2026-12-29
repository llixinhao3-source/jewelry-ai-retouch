"""Original procedural, non-training fixtures. No external images."""

import torch


def samples():
    y, x = torch.meshgrid(torch.arange(64), torch.arange(64), indexing="ij")
    for offset in range(4):
        paper = torch.full((64, 64, 3), 0.95)
        paper[
            (x > 6) & (x < 54 + offset) & (y > 7) & (y < 57) & ((y + offset) % 7 < 2)
        ] = 0.12
        yield "document", offset, paper
        plate = torch.full_like(paper, 0.9)
        plate[(x > 8) & (x < 56) & (y > 12) & (y < 52)] = 0.42
        for cx in (17 + offset, 47 - offset):
            plate[(x - cx) ** 2 + (y - 32) ** 2 < 36] = 0.9
        yield "component", offset, plate
        yield (
            "chart",
            offset,
            torch.rand(4, 4, 3, generator=torch.Generator().manual_seed(offset))
            .repeat_interleave(16, 0)
            .repeat_interleave(16, 1),
        )
