"""Construção explícita do detector aprovado a partir do pacote instalado."""
from pathlib import Path

from ..settings import VisionConfig
from .detector import SignDetector


def build_sign_detector(config: VisionConfig, project_dir: Path) -> SignDetector:
    """Monta o detector com o runtime treinado. Levanta `ValueError` se `sign_detector.backend` não for `trained`."""
    from .runtime import TrainedSignRuntime
    detector_config = config.sign_detector
    if detector_config.backend != "trained":
        raise ValueError("Esta ferramenta requer sign_detector.backend=trained")
    runtime = TrainedSignRuntime(Path(project_dir) / detector_config.manifest, device=detector_config.device)
    confidence = detector_config.confidence
    if confidence is None:
        confidence = runtime.manifest["confidence"]
    return SignDetector(runtime, confidence=confidence, roi=config.sign_roi)
