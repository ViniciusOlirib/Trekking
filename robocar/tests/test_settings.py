import json
import shutil

import pytest

from robocar.bridge.protocol import DriveMode
from robocar.settings import (
    CONFIG_DIR,
    ConfigError,
    load_bridge,
    load_camera,
    load_navigation,
    load_traffic_light,
    load_vehicle,
    load_vision,
)
from robocar.signs.detector import Route


@pytest.mark.parametrize("loader, name", [
    (load_bridge, "bridge.json"),
    (load_camera, "camera.json"),
    (load_traffic_light, "traffic_light.json"),
    (load_navigation, "navigation.json"),
    (load_vision, "vision.json"),
])
def test_real_configs_load(loader, name):
    assert loader(CONFIG_DIR / name) is not None


def test_bridge_values_and_types():
    bridge = load_bridge(CONFIG_DIR / "bridge.json")
    assert bridge.i2c_address == 0x42
    assert bridge.drive_mode is DriveMode.ACKERMANN_V_STEER
    assert bridge.max_consecutive_crc_errors == 3


def test_navigation_priority_is_typed_routes():
    navigation = load_navigation(CONFIG_DIR / "navigation.json")
    assert navigation.prohibition_priority == (Route.STRAIGHT, Route.RIGHT, Route.LEFT)


def test_real_vehicle_config_names_all_pending_keys_with_todo_text():
    with pytest.raises(ConfigError) as error:
        load_vehicle(CONFIG_DIR / "vehicle.json")
    message = str(error.value)
    for key in ("max_speed_m_s", "max_wheel_rad_s", "encoder_ticks_per_rev"):
        assert key in message
    assert "todo" in message and "preencher" in message


def test_vehicle_config_loads_when_filled(tmp_path):
    data = json.loads((CONFIG_DIR / "vehicle.json").read_text(encoding="utf-8"))
    data["max_speed_m_s"]["value"] = 1.0
    data["max_wheel_rad_s"]["value"] = 40.0
    data["encoder_ticks_per_rev"]["value"] = 1000
    path = tmp_path / "vehicle.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    vehicle = load_vehicle(path)
    assert vehicle.encoder_ticks_per_rev == 1000
    assert vehicle.wheel_radius_m == 0.0325


def write_modified(tmp_path, name, change):
    data = json.loads((CONFIG_DIR / name).read_text(encoding="utf-8"))
    change(data)
    path = tmp_path / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_extra_key_is_rejected_naming_it(tmp_path):
    path = write_modified(tmp_path, "bridge.json", lambda data: data.update(surprise=1))
    with pytest.raises(ConfigError, match="surprise"):
        load_bridge(path)


def test_missing_key_is_rejected_naming_file_and_key(tmp_path):
    path = write_modified(tmp_path, "camera.json", lambda data: data.pop("fps"))
    with pytest.raises(ConfigError, match=r"camera\.json.*fps"):
        load_camera(path)


def test_wrong_type_is_rejected(tmp_path):
    path = write_modified(tmp_path, "bridge.json", lambda data: data.update(command_rate_hz="50"))
    with pytest.raises(ConfigError, match="command_rate_hz"):
        load_bridge(path)


def test_boolean_is_not_accepted_as_number(tmp_path):
    path = write_modified(tmp_path, "bridge.json", lambda data: data.update(link_timeout_s=True))
    with pytest.raises(ConfigError, match="link_timeout_s"):
        load_bridge(path)


def test_negative_value_is_rejected(tmp_path):
    path = write_modified(tmp_path, "bridge.json", lambda data: data.update(link_timeout_s=-0.1))
    with pytest.raises(ConfigError, match="link_timeout_s"):
        load_bridge(path)


@pytest.mark.parametrize("fraction", [0, 1.5, -0.2])
def test_depth_box_fraction_must_be_in_unit_interval(tmp_path, fraction):
    path = write_modified(tmp_path, "camera.json", lambda data: data.update(depth_box_center_fraction=fraction))
    with pytest.raises(ConfigError, match="depth_box_center_fraction"):
        load_camera(path)


def test_min_valid_depth_pixels_must_be_at_least_one(tmp_path):
    path = write_modified(tmp_path, "camera.json", lambda data: data.update(min_valid_depth_pixels=0))
    with pytest.raises(ConfigError, match="min_valid_depth_pixels"):
        load_camera(path)


def test_invalid_i2c_address_and_drive_mode_are_rejected(tmp_path):
    bad_address = write_modified(tmp_path, "bridge.json", lambda data: data.update(i2c_address="42"))
    with pytest.raises(ConfigError, match="i2c_address"):
        load_bridge(bad_address)
    bad_mode = write_modified(tmp_path, "bridge.json", lambda data: data.update(drive_mode="OPEN_LOOP_PWM"))
    with pytest.raises(ConfigError, match="drive_mode"):
        load_bridge(bad_mode)


def test_invalid_prohibition_priority_is_rejected(tmp_path):
    path = write_modified(tmp_path, "navigation.json",
                          lambda data: data.update(prohibition_priority=["straight", "right"]))
    with pytest.raises(ConfigError, match="prohibition_priority"):
        load_navigation(path)


def test_unknown_vision_key_is_rejected_but_legacy_keys_are_accepted(tmp_path):
    shutil.copy(CONFIG_DIR / "vision.json", tmp_path / "vision.json")
    assert load_vision(tmp_path / "vision.json").sign_detector.backend == "trained"
    path = write_modified(tmp_path, "vision.json", lambda data: data.update(surprise=1))
    with pytest.raises(ConfigError, match="surprise"):
        load_vision(path)


def test_missing_file_and_invalid_json_raise_config_error(tmp_path):
    with pytest.raises(ConfigError, match="não encontrado"):
        load_bridge(tmp_path / "absent.json")
    broken = tmp_path / "bridge.json"
    broken.write_text("{", encoding="utf-8")
    with pytest.raises(ConfigError, match="JSON"):
        load_bridge(broken)
