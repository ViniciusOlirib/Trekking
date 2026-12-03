import builtins
import sys

import numpy as np
import pytest

from robocar.camera.realsense import RealSenseCamera
from robocar.camera.source import (
    CameraTimeoutError,
    CameraUnavailableError,
    Frame,
    FrameSequenceCamera,
    median_depth_m,
)

FRAME_SIZE_HW = (60, 80)
CENTER_FRACTION = 0.5
MIN_VALID_PIXELS = 20
BOX = (20.0, 10.0, 60.0, 50.0)
NEAR_DEPTH_M = 1.5
FAR_DEPTH_M = 4.0


def blank_frame(depth=None, stamp_s=0.0):
    return Frame(np.zeros((*FRAME_SIZE_HW, 3), dtype=np.uint8), depth, stamp_s)


def depth_with_near_core():
    depth = np.full(FRAME_SIZE_HW, FAR_DEPTH_M, dtype=np.float32)
    depth[20:40, 30:50] = NEAR_DEPTH_M
    return depth


def test_realsense_without_package_raises_actionable_error(monkeypatch, camera_config):
    monkeypatch.delitem(sys.modules, "pyrealsense2", raising=False)
    real_import = builtins.__import__

    def blocked_import(name, *args, **kwargs):
        if name == "pyrealsense2":
            raise ImportError("blocked")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", blocked_import)
    with pytest.raises(CameraUnavailableError, match="FrameSequenceCamera"):
        RealSenseCamera(camera_config, clock=lambda: 0.0)


def test_sequence_camera_replays_frames_then_times_out():
    first, second = blank_frame(stamp_s=1.0), blank_frame(stamp_s=2.0)
    camera = FrameSequenceCamera([first, second])
    assert camera.read() is first
    assert camera.read() is second
    with pytest.raises(CameraTimeoutError):
        camera.read()


def test_sequence_camera_read_after_close_is_unavailable():
    camera = FrameSequenceCamera([blank_frame()])
    camera.close()
    with pytest.raises(CameraUnavailableError):
        camera.read()


def test_frame_rejects_depth_with_wrong_shape_and_bad_image():
    with pytest.raises(ValueError, match="depth_m"):
        blank_frame(depth=np.zeros((5, 5), dtype=np.float32))
    with pytest.raises(ValueError):
        Frame(np.zeros((4, 4), dtype=np.uint8), None, 0.0)


def test_median_depth_is_none_without_depth():
    assert median_depth_m(blank_frame(), BOX, CENTER_FRACTION, MIN_VALID_PIXELS) is None


def test_median_depth_ignores_far_background_at_box_borders():
    frame = blank_frame(depth_with_near_core())
    assert median_depth_m(frame, BOX, CENTER_FRACTION, MIN_VALID_PIXELS) == pytest.approx(NEAR_DEPTH_M)


def test_median_depth_ignores_nan_zero_and_infinite_pixels():
    depth = depth_with_near_core()
    depth[25:28, 35:45] = np.nan
    depth[30:33, 35:45] = 0.0
    depth[35:37, 35:45] = np.inf
    frame = blank_frame(depth)
    assert median_depth_m(frame, BOX, CENTER_FRACTION, MIN_VALID_PIXELS) == pytest.approx(NEAR_DEPTH_M)


def test_median_depth_is_none_with_too_few_valid_pixels():
    depth = np.zeros(FRAME_SIZE_HW, dtype=np.float32)
    depth[25:29, 35:39] = NEAR_DEPTH_M
    assert median_depth_m(blank_frame(depth), BOX, CENTER_FRACTION, MIN_VALID_PIXELS) is None


def test_median_depth_clips_box_to_image():
    frame = blank_frame(np.full(FRAME_SIZE_HW, NEAR_DEPTH_M, dtype=np.float32))
    assert median_depth_m(frame, (-50.0, -50.0, 200.0, 200.0), 1.0, MIN_VALID_PIXELS) == pytest.approx(NEAR_DEPTH_M)
