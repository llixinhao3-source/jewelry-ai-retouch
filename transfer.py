from pathlib import Path
import json, torch
from business.patterns import samples
from diffusion import load, restore, errors


@torch.inference_mode()
def compare():
    torch.set_num_threads(2)
    model = load(Path("."))
    for task, i, target in samples():
        source = (
            target
            * torch.tensor([0.94, 1.0, 1.05])
            * torch.linspace(0.93, 1.03, 64)[None, :, None]
        ).clamp(0, 1)
        for condition, image in [("tinted", source), ("clean", target)]:
            output = restore(model, image[None])[0]
            yield dict(
                task=task,
                id=i,
                condition=condition,
                input=errors(image, target),
                output=errors(output, target),
            )


if __name__ == "__main__":
    print(json.dumps(list(compare()), indent=2))
