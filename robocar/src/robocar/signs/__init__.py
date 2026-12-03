"""Reconhecimento de placas, independente de ROS e da decisão de rota."""
from .detector import SignDetector, SignObservation, Detection, LABEL_TO_ROUTE

__all__ = ["SignDetector", "SignObservation", "Detection", "LABEL_TO_ROUTE"]
