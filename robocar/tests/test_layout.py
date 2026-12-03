import importlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ("vision.json", "navigation.json", "vehicle.json")
FORBIDDEN_TOKENS = ("serial", "ttyACM", '"T1 ')


@pytest.mark.parametrize("module", ["robocar.signs", "robocar.traffic_light", "robocar.navigation", "robocar.image_input"])
def test_module_imports(module):
    importlib.import_module(module)


@pytest.mark.parametrize("name", CONFIGS)
def test_config_loads_as_json_object(name):
    assert isinstance(json.loads((ROOT / "config" / name).read_text(encoding="utf-8")), dict)


def test_vision_manifest_path_exists():
    vision = json.loads((ROOT / "config/vision.json").read_text(encoding="utf-8"))
    assert (ROOT / vision["sign_detector"]["manifest"]).is_file()


def test_vehicle_config_has_defined_wheel_radius_and_todo_placeholders():
    vehicle = json.loads((ROOT / "config/vehicle.json").read_text(encoding="utf-8"))
    assert vehicle["wheel_radius_m"]["value"] == 0.0325
    for key in ("max_speed_m_s", "max_wheel_rad_s", "encoder_ticks_per_rev"):
        assert vehicle[key]["value"] is None
        assert vehicle[key]["todo"]
    for entry in vehicle.values():
        assert set(entry) == {"value", "todo"}


@pytest.mark.parametrize("relative", [
    "firmware/trekking-firmware-ESP32",
    "models/signs/manifest.json",
    "sim/trekking_gazebo/worlds/trekking.sdf",
    "sim/trekking_gazebo/launch/spawn_robot.launch.py",
    "sim/robot_description/urdf/robot.urdf.xacro",
    "sim/robot_description/meshes/Chassi.stl",
    "src/robocar/signs/LICENSE",
])
def test_layout_path_exists(relative):
    assert (ROOT / relative).exists()


def test_source_has_no_legacy_serial_protocol():
    offenders = [
        f"{path.relative_to(ROOT)}: {token!r}"
        for path in (ROOT / "src").rglob("*.py")
        for token in FORBIDDEN_TOKENS
        if token in path.read_text(encoding="utf-8")
    ]
    assert offenders == []
