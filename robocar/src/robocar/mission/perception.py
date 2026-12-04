"""Percepção da missão: lê o quadro mais recente e roda só o detector que o estado pede."""
from dataclasses import dataclass
from enum import Enum
from typing import Protocol

from ..camera.source import CameraSource, CameraTimeoutError, Frame, median_depth_m
from ..settings import CameraConfig
from ..signs.detector import SignDetector, SignObservation
from ..traffic_light import StartLightState, TrafficLightDetector


class PerceptionMode(Enum):
    OFF = "off"
    TRAFFIC_LIGHT = "traffic_light"
    SIGNS = "signs"


@dataclass(frozen=True)
class PerceptionSample:
    """Resultado de um quadro novo. `stamp_s` é o instante do quadro (relógio injetado na câmera).

    `light`, `sign` e `sign_depth_m` vazios significam um quadro novo ainda não processado (batimento da câmera).
    """
    stamp_s: float
    light: StartLightState | None
    sign: SignObservation | None
    sign_depth_m: float | None


class Perception(Protocol):
    def step(self, mode: PerceptionMode, now_s: float) -> PerceptionSample | None:
        """Processa o quadro mais recente no modo pedido. `None` = sem quadro novo.

        `light` só vem em `TRAFFIC_LIGHT` e `sign` e `sign_depth_m` só em `SIGNS`.
        Levanta `CameraUnavailableError` se a câmera não existe ou foi fechada.
        """

    def invalidate(self) -> None:
        """Descarta pedidos e resultados pendentes: nenhum resultado anterior a esta chamada é devolvido."""


class FrameProcessor(Protocol):
    def process(self, frame: Frame, mode: PerceptionMode) -> PerceptionSample:
        """Roda só o detector que `mode` pede (`TRAFFIC_LIGHT` ou `SIGNS`) sobre o quadro."""


class DetectorProcessor:
    """`FrameProcessor` sobre os detectores reais de semáforo e de placas."""

    def __init__(self, light_detector: TrafficLightDetector, sign_detector: SignDetector,
                 camera_config: CameraConfig):
        self._light_detector = light_detector
        self._sign_detector = sign_detector
        self._camera_config = camera_config

    def process(self, frame: Frame, mode: PerceptionMode) -> PerceptionSample:
        """Levanta `ValueError` em `OFF`."""
        if mode is PerceptionMode.OFF:
            raise ValueError("DetectorProcessor.process não aceita o modo OFF")
        if mode is PerceptionMode.TRAFFIC_LIGHT:
            return PerceptionSample(frame.stamp_s, self._light_detector.update(frame.bgr, frame.stamp_s), None, None)
        observation = self._sign_detector.detect(frame.bgr)
        depth_m = None
        if observation.selected_box is not None:
            depth_m = median_depth_m(frame, observation.selected_box, self._camera_config.depth_box_center_fraction,
                                     self._camera_config.min_valid_depth_pixels)
        return PerceptionSample(frame.stamp_s, None, observation, depth_m)


class InlinePerception:
    """`Perception` que lê a câmera e infere no próprio chamador (sem thread)."""

    def __init__(self, camera: CameraSource, light_detector: TrafficLightDetector,
                 sign_detector: SignDetector, camera_config: CameraConfig):
        self._camera = camera
        self._processor = DetectorProcessor(light_detector, sign_detector, camera_config)
        self._last_stamp_s: float | None = None

    def step(self, mode: PerceptionMode, now_s: float) -> PerceptionSample | None:
        """Levanta `ValueError` em `OFF`. Quadro repetido ou atrasado (`stamp_s` já visto) devolve `None`."""
        if mode is PerceptionMode.OFF:
            raise ValueError("InlinePerception.step não aceita o modo OFF")
        try:
            frame = self._camera.read()
        except CameraTimeoutError:
            return None
        if self._last_stamp_s is not None and frame.stamp_s <= self._last_stamp_s:
            return None
        self._last_stamp_s = frame.stamp_s
        return self._processor.process(frame, mode)

    def invalidate(self) -> None:
        """Não guarda pedidos nem resultados: nada a descartar."""
