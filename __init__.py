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


class ResidualDiffusion(ColorAdapter):
    def apply(self, image):
        from .diffusion import load, restore
        if image.shape[1] * image.shape[2] * image.shape[0] > 1024**2:
            raise ValueError("Demo accepts up to one megapixel total")
        return (restore(load(Path(__file__).parent), image),)

    @classmethod
    def IS_CHANGED(cls, image):
        return str([Path(__file__).with_name(f + ".safetensors").stat().st_mtime_ns
                    for f in ("base", "delta")])


NODE_CLASS_MAPPINGS["PortfolioResidualDiffusion"] = ResidualDiffusion
