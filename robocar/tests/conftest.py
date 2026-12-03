import pytest

from robocar.settings import (
    CONFIG_DIR,
    BridgeConfig,
    CameraConfig,
    VehicleConfig,
    load_bridge,
    load_camera,
)

URDF_VEHICLE = VehicleConfig(
    wheel_radius_m=0.0325,
    wheelbase_m=0.148245,
    track_width_rear_m=0.168,
    track_width_front_m=0.1245,
    max_steer_rad=0.5236,
    max_speed_m_s=1.0,
    max_wheel_rad_s=40.0,
    encoder_ticks_per_rev=1000,
)


@pytest.fixture
def vehicle() -> VehicleConfig:
    """Valores do URDF mais limites de teste; não entram em `config/`."""
    return URDF_VEHICLE


@pytest.fixture
def bridge() -> BridgeConfig:
    return load_bridge(CONFIG_DIR / "bridge.json")


@pytest.fixture
def camera_config() -> CameraConfig:
    return load_camera(CONFIG_DIR / "camera.json")
