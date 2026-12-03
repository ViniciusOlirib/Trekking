"""Reconhecimento de placas, independente de ROS e da decisão de rota."""
from .detector import LABEL_TO_ROUTE, Detection, Route, SignDetector, SignObservation

__all__ = ["LABEL_TO_ROUTE", "Detection", "Route", "SignDetector", "SignObservation"]
