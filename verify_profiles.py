"""Test the published opt-in API graph with local generated fixtures."""

import argparse
import io
import json
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
import torch
from PIL import Image

from diffusion import png
from profiles import CONFIG, apply, fixture


def queue(host, graph):
    req = Request(
        host + "/prompt",
        json.dumps({"prompt": graph}).encode(),
        {"Content-Type": "application/json"},
    )
    job = json.load(urlopen(req, timeout=10))["prompt_id"]
    for _ in range(120):
        history = json.load(urlopen(host + "/history/" + job, timeout=10))
        if job in history:
            result = history[job]
            assert result["status"]["status_str"] == "success"
            meta = result["outputs"]["3"]["images"][0]
            data = urlopen(host + "/view?" + urlencode(meta), timeout=10).read()
            return np.array(Image.open(io.BytesIO(data)).convert("RGB"))
        time.sleep(0.25)
    raise TimeoutError("ComfyUI did not finish")


def run(folder, port):
    torch.set_num_threads(2)
    graph = json.loads(Path("profile-workflow.json").read_text())
    for kind in CONFIG["profiles"]:
        name = f"profile-{kind}.png"
        path = folder / name
        if path.exists():
            raise FileExistsError(path)
        png(path, fixture(kind, CONFIG["test"][0])[0])
        source = np.array(Image.open(path).convert("RGB"))
        graph["1"]["inputs"]["image"] = name
        for enabled in (False, True):
            graph["2"]["inputs"].update(profile=kind, confirmed=enabled)
            actual = queue(f"http://127.0.0.1:{port}", graph)
            expected = (
                apply(torch.tensor(source)[None] / 255, kind, enabled)[0].numpy() * 255
            )
            error = float(abs(actual.astype(float) - expected).max())
            assert error <= 1.01
            if not enabled:
                assert np.array_equal(source, actual)
            yield {"profile": kind, "enabled": enabled, "max_channel_error": error}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("input", type=Path)
    p.add_argument("port", type=int)
    args = p.parse_args()
    print(json.dumps(list(run(args.input, args.port)), indent=2))
