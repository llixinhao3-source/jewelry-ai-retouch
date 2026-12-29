from pathlib import Path
from .adapter import predict


class ColorAdapter:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"image": ("IMAGE",)}}

    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "apply"
    CATEGORY = "image/color"

    def apply(self, image):
        return (predict(image, Path(__file__).with_name("adapter.safetensors")),)

    @classmethod
    def IS_CHANGED(cls, image):
        return str(Path(__file__).with_name("adapter.safetensors").stat().st_mtime_ns)


NODE_CLASS_MAPPINGS = {"PortfolioColorAdapter": ColorAdapter}
