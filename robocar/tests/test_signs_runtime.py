from pathlib import Path

import numpy as np

from robocar.signs.detector import SignDetector
from robocar.signs.runtime import TrainedSignRuntime

MANIFEST = Path(__file__).resolve().parents[1] / "models/signs/manifest.json"
BLACK_FRAME_BGR = np.zeros((480, 640, 3), dtype=np.uint8)


def test_black_frame_yields_no_detection_on_cpu():
    runtime = TrainedSignRuntime(MANIFEST, device="cpu")
    observation = SignDetector(runtime).detect(BLACK_FRAME_BGR)
    assert observation.reason == "no_detection"
    assert observation.label is None
