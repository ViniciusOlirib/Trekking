import ast
import importlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
CONFIGS = ("vision.json", "navigation.json", "vehicle.json", "vehicle_sim.json", "bridge.json", "camera.json",
           "traffic_light.json", "mission.json", "gazebo.json", "scenarios/mock_default.json",
           "scenarios/gazebo_default.json")
FORBIDDEN_TOKENS = ("serial", "ttyACM", '"T1 ')
CORE_FILES = ("kinematics.py", "odometry.py", "navigation.py", "traffic_light.py", "signs/*.py")
MISSION_FORBIDDEN_TOP_LEVEL = ("smbus2", "pyrealsense2", "rclpy")
MISSION_INDEPENDENT_FILES = ("traffic_light.py", "navigation.py", "odometry.py", "signs/*.py")
CONCRETE_BACKENDS = ("robocar.bridge.esp32_i2c", "robocar.bridge.mock_esp32", "robocar.camera.realsense")
MODULES = [
    "robocar.signs", "robocar.traffic_light", "robocar.traffic_light_cli", "robocar.navigation",
    "robocar.image_input", "robocar.settings", "robocar.kinematics", "robocar.odometry",
    "robocar.bridge.protocol", "robocar.bridge.backend", "robocar.bridge.esp32_i2c",
    "robocar.bridge.mock_esp32", "robocar.camera.source", "robocar.camera.realsense",
    "robocar.mission", "robocar.mission.manager", "robocar.mission.perception", "robocar.mission.runner",
    "robocar.mission.sign_vote", "robocar.mission.threaded_perception", "robocar.offline",
    "robocar.bridge.gazebo", "robocar.camera.gazebo", "robocar.gazebo_harness", "robocar.gazebo_truth",
    "robocar.app", "robocar.__main__",
]


def imported_names(path):
    """Todos os módulos importados em `path` (também dentro de funções), com imports relativos resolvidos."""
    package = path.relative_to(SRC).with_suffix("").parts[:-1]
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = list(package[:len(package) - node.level + 1]) if node.level else []
            resolved = ".".join(base + ([node.module] if node.module else []))
            names.add(resolved)
            names.update(f"{resolved}.{alias.name}" for alias in node.names)
    return names


def imported_names_of(node):
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    return [node.module or ""]


def core_paths():
    return [path for pattern in CORE_FILES for path in (SRC / "robocar").glob(pattern)]


@pytest.mark.parametrize("module", MODULES)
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
    "config/vehicle_sim.json",
    "config/scenarios/mock_default.json",
    "config/gazebo.json",
    "config/scenarios/gazebo_default.json",
    "requirements-gazebo.txt",
    "tools/run_gazebo_mission.sh",
    "sim/trekking_gazebo/worlds/trekking_mission.sdf",
    "sim/trekking_gazebo/models",
    "docs/checklist-pista.md",
])
def test_layout_path_exists(relative):
    assert (ROOT / relative).exists()


def test_readme_links_the_field_checklist():
    assert "docs/checklist-pista.md" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_source_has_no_legacy_serial_protocol():
    offenders = [
        f"{path.relative_to(ROOT)}: {token!r}"
        for path in (ROOT / "src").rglob("*.py")
        for token in FORBIDDEN_TOKENS
        if token in path.read_text(encoding="utf-8")
    ]
    assert offenders == []


def test_smbus2_is_imported_only_by_the_i2c_backend():
    importers = {path.relative_to(SRC / "robocar").as_posix() for path in (SRC / "robocar").rglob("*.py")
                 if any(name.split(".")[0] == "smbus2" for name in imported_names(path))}
    assert importers == {"bridge/esp32_i2c.py"}


def test_pyrealsense2_is_imported_only_by_the_realsense_camera():
    importers = {path.relative_to(SRC / "robocar").as_posix() for path in (SRC / "robocar").rglob("*.py")
                 if any(name.split(".")[0] == "pyrealsense2" for name in imported_names(path))}
    assert importers == {"camera/realsense.py"}


def test_rclpy_is_imported_only_by_the_gazebo_transport_and_only_inside_a_function():
    importers = {path.relative_to(SRC / "robocar").as_posix() for path in (SRC / "robocar").rglob("*.py")
                 if any(name.split(".")[0] == "rclpy" for name in imported_names(path))}
    assert importers == {"bridge/gazebo.py"}
    tree = ast.parse((SRC / "robocar/bridge/gazebo.py").read_text(encoding="utf-8"))
    assert not [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))
                and any(name.split(".")[0] == "rclpy" for name in imported_names_of(node))]


def test_the_gazebo_harness_does_not_import_ros():
    names = imported_names(SRC / "robocar/gazebo_harness.py")
    assert not [name for name in names if name.split(".")[0] in ("rclpy", "rosgraph_msgs", "sensor_msgs")]


def test_core_modules_do_not_import_concrete_backends():
    offenders = [f"{path.relative_to(SRC)}: {name}" for path in core_paths()
                 for name in imported_names(path) if name in CONCRETE_BACKENDS]
    assert core_paths() and offenders == []


def test_navigation_takes_only_the_command_type_from_the_bridge_backend():
    bridge_imports = {name for name in imported_names(SRC / "robocar/navigation.py")
                      if name.startswith("robocar.bridge")}
    assert bridge_imports == {"robocar.bridge.backend", "robocar.bridge.backend.DriveCommand"}


def test_mission_does_not_import_concrete_backends_or_hardware_libraries():
    mission_paths = list((SRC / "robocar/mission").glob("*.py"))
    offenders = [f"{path.relative_to(SRC)}: {name}" for path in mission_paths for name in imported_names(path)
                 if name in CONCRETE_BACKENDS or name.split(".")[0] in MISSION_FORBIDDEN_TOP_LEVEL]
    assert mission_paths and offenders == []


def test_detectors_navigation_and_odometry_do_not_import_the_mission():
    paths = [path for pattern in MISSION_INDEPENDENT_FILES for path in (SRC / "robocar").glob(pattern)]
    offenders = [f"{path.relative_to(SRC)}: {name}" for path in paths for name in imported_names(path)
                 if name.startswith("robocar.mission")]
    assert paths and offenders == []
