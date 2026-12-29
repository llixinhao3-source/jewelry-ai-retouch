"""Queue both API graphs against a running local ComfyUI instance."""
import io
import json
import sys
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen, Request

from PIL import Image
import numpy as np
import torch
import adapter
import diffusion

host = "http://127.0.0.1:" + str(int(sys.argv[1]))
src = torch.tensor(np.array(Image.open("sample.png").convert("RGB")))[None] / 255
report = []
for filename in ["workflow.json", "diffusion-workflow.json"]:
    payload = {"prompt":json.loads(Path(filename).read_text())}
    req = Request(host+"/prompt", json.dumps(payload).encode(), {"Content-Type":"application/json"})
    job = json.load(urlopen(req, timeout=10))["prompt_id"]
    for _ in range(120):
        history = json.load(urlopen(host+"/history/"+job, timeout=10))
        if job in history:
            break
        time.sleep(.5)
    run = history[job]
    assert run["status"]["status_str"] == "success"
    image = run["outputs"]["3"]["images"][0]
    data = urlopen(host+"/view?"+urlencode(image), timeout=10).read()
    pixels = np.array(Image.open(io.BytesIO(data)).convert("RGB"))
    ref = (adapter.predict(src,"adapter.safetensors") if filename=="workflow.json"
           else diffusion.restore(diffusion.load(Path(".")),src))
    error = abs(pixels.astype(float)-ref[0].numpy()*255).max()
    assert error <= 1.01
    report.append(dict(graph=filename, status="success", shape=list(pixels.shape),
                       max_pixel_error=float(error)))
print(json.dumps(report, indent=2))
