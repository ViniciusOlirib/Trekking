import pytest

from robocar.settings import (
    CONFIG_DIR,
    BridgeConfig,
    CameraConfig,
    GazeboConfig,
    VehicleConfig,
    load_bridge,
    load_camera,
    load_gazebo,
    load_vehicle,
)


@pytest.fixture
def vehicle() -> VehicleConfig:
    """Valores do URDF mais limites de simulação, de `config/vehicle_sim.json`."""
    return load_vehicle(CONFIG_DIR / "vehicle_sim.json")


@pytest.fixture
def bridge() -> BridgeConfig:
    return load_bridge(CONFIG_DIR / "bridge.json")


@pytest.fixture
def camera_config() -> CameraConfig:
    return load_camera(CONFIG_DIR / "camera.json")


@pytest.fixture
def gazebo_config() -> GazeboConfig:
    return load_gazebo(CONFIG_DIR / "gazebo.json")
