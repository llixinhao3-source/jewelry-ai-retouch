import json, sys, uuid
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from profiles import fixture
from diffusion import png
from quality import route
from verify_profiles import queue


def verify(folder, port):
    graph = json.loads(Path("quality-workflow.json").read_text())
    torch.set_num_threads(2)
    for kind in ("document", "component", "chart"):
        path = folder / (uuid.uuid4().hex + ".png")
        png(path, fixture(kind, 301)[0])
        try:
            source = np.array(Image.open(path).convert("RGB"))
            graph["1"]["inputs"]["image"] = path.name
            for enabled in (False, True):
                graph["2"]["inputs"]["enabled"] = enabled
                actual = queue(f"http://127.0.0.1:{port}", graph)
                out, action, reason = route(torch.tensor(source)[None] / 255, enabled)
                error = float(abs(actual.astype(float) - out[0].numpy() * 255).max())
                assert error <= 1.01
                changed = not np.array_equal(source, actual)
                assert changed == (enabled and kind != "chart")
                yield dict(
                    kind=kind,
                    enabled=enabled,
                    action=action,
                    reason=reason,
                    max_channel_error=error,
                )
        finally:
            path.unlink()


if __name__ == "__main__":
    print(json.dumps(list(verify(Path(sys.argv[1]), int(sys.argv[2]))), indent=2))
