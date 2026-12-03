"""Construção explícita do detector aprovado a partir do pacote instalado."""
from pathlib import Path
from .detector import SignDetector


def build_sign_detector(settings, project_dir):
    from .runtime import TrainedSignRuntime
    config = settings["sign_detector"]
    if config["backend"] != "trained":
        raise ValueError("Esta ferramenta requer sign_detector.backend=trained")
    runtime = TrainedSignRuntime(Path(project_dir) / config["manifest"],
                                 device=config.get("device", "auto"))
    confidence = config.get("confidence", runtime.manifest["confidence"])
    return SignDetector(runtime, confidence=confidence, roi=settings["sign_roi"])
