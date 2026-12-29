"""Exercise ComfyUI's node interface without starting a server."""
import importlib.util
import json
import sys
from pathlib import Path
import torch

spec = importlib.util.spec_from_file_location("color_node", Path("__init__.py"))
package = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = package
spec.loader.exec_module(package)
graph = json.loads(Path("workflow.json").read_text())
node = package.NODE_CLASS_MAPPINGS[graph["2"]["class_type"]]()
assert graph["2"]["inputs"]["image"] == ["1", 0]
assert graph["3"]["inputs"]["images"] == ["2", 0]
x, y = package.adapter.synthetic(7)
batch = x.unsqueeze(0)
result, = getattr(node, node.FUNCTION)(batch)
assert result.shape == batch.shape
assert torch.isfinite(result).all() and 0 <= result.min() <= result.max() <= 1
print("Graph links and BHWC adapter inference OK")
