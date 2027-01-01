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
        return str(
            [
                Path(__file__).with_name(f + ".safetensors").stat().st_mtime_ns
                for f in ("base", "delta")
            ]
        )


NODE_CLASS_MAPPINGS["PortfolioResidualDiffusion"] = ResidualDiffusion


class CaptureProfile:
    @classmethod
    def INPUT_TYPES(cls):
        from .profiles import CONFIG

        return {
            "required": {
                "image": ("IMAGE",),
                "profile": (["original", *CONFIG["profiles"]],),
                "confirmed": ("BOOLEAN", {"default": False}),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "correct"
    CATEGORY = "image/color"

    def correct(self, image, profile, confirmed):
        from .profiles import apply

        return (apply(image, profile, confirmed),)

    @classmethod
    def IS_CHANGED(cls, image, profile, confirmed):
        if not confirmed or profile == "original":
            return "bypass"
        from .profiles import ROOT, CONFIG

        if profile not in CONFIG["profiles"]:
            raise ValueError("unknown profile")
        return str(
            [
                (ROOT / f).stat().st_mtime_ns
                for f in ("base.safetensors", f"profile-{profile}.safetensors")
            ]
        )


NODE_CLASS_MAPPINGS["PortfolioCaptureProfile"] = CaptureProfile


class AutoQuality:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"image": ("IMAGE",), "enabled": ("BOOLEAN", {"default": False})}}

    RETURN_TYPES = ("IMAGE", "STRING")
    FUNCTION = "correct"
    CATEGORY = "image/color"

    def correct(self, image, enabled):
        from .quality import route
        result, action, reason = route(image, enabled)
        return result, action + "/" + reason

    @classmethod
    def IS_CHANGED(cls, image, enabled):
        return float("nan") if enabled else "disabled"


NODE_CLASS_MAPPINGS["PortfolioAutoQuality"] = AutoQuality
