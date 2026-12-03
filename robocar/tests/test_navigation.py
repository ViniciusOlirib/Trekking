import dataclasses
import math

import pytest

from robocar.bridge.backend import DriveCommand
from robocar.bridge.mock_esp32 import MockEsp32Backend
from robocar.navigation import CircuitNavigator, NavState, NoValidExitError
from robocar.odometry import Pose
from robocar.settings import CONFIG_DIR, Corner, load_navigation
from robocar.signs.detector import Route


@pytest.fixture
def navigation_config():
    return load_navigation(CONFIG_DIR / "navigation.json")


def navigator_heading_to(navigation_config, vehicle, target, start):
    """Navegador cujo único alvo é `target`, ancorado em `start` (x, y, yaw)."""
    config = dataclasses.replace(navigation_config, waypoints=(target,))
    navigator = CircuitNavigator(config, vehicle)
    navigator.start(Pose(*start))
    return navigator


LEFT_EXIT_XY = (-1.0, 1.1)
WEST_ARRIVAL = ((3.5, 4.0, math.pi), Corner("edge", -1.0, 4.0))
SOUTH_ARRIVAL = ((-1.0, 4.0, -math.pi / 2), Corner("interior", -1.0, 1.1))


@pytest.mark.parametrize("route, expected_xy", [
    (Route.STRAIGHT, (-6.0, 4.0)),
    (Route.LEFT, (-1.0, 1.1)),
    (Route.NO_LEFT, (-6.0, 4.0)),
    (Route.NO_RIGHT, (-6.0, 4.0)),
    (Route.NO_STRAIGHT, (-1.0, 1.1)),
])
def test_edge_corner_resolves_valid_exits_and_skips_missing_ones(navigation_config, vehicle, route, expected_xy):
    start, corner = WEST_ARRIVAL
    exit_corner = navigator_heading_to(navigation_config, vehicle, corner, start).set_sign(route)
    assert (exit_corner.x_m, exit_corner.y_m) == expected_xy


def test_edge_corner_right_turn_has_no_exit_in_the_grid(navigation_config, vehicle):
    start, corner = WEST_ARRIVAL
    navigator = navigator_heading_to(navigation_config, vehicle, corner, start)
    with pytest.raises(NoValidExitError):
        navigator.set_sign(Route.RIGHT)


@pytest.mark.parametrize("route, expected_xy", [
    (Route.STRAIGHT, (-1.0, -1.1)),
    (Route.LEFT, (1.0, 1.1)),
    (Route.RIGHT, (-6.0, 1.1)),
    (Route.NO_STRAIGHT, (-6.0, 1.1)),
    (Route.NO_LEFT, (-1.0, -1.1)),
    (Route.NO_RIGHT, (-1.0, -1.1)),
])
def test_interior_corner_resolves_all_six_routes(navigation_config, vehicle, route, expected_xy):
    start, corner = SOUTH_ARRIVAL
    exit_corner = navigator_heading_to(navigation_config, vehicle, corner, start).set_sign(route)
    assert (exit_corner.x_m, exit_corner.y_m) == expected_xy


def test_prohibition_priority_comes_from_config(navigation_config, vehicle):
    start, corner = SOUTH_ARRIVAL
    reordered = dataclasses.replace(navigation_config, waypoints=(corner,),
                                    prohibition_priority=(Route.LEFT, Route.RIGHT, Route.STRAIGHT))
    navigator = CircuitNavigator(reordered, vehicle)
    navigator.start(Pose(*start))
    exit_corner = navigator.set_sign(Route.NO_RIGHT)
    assert (exit_corner.x_m, exit_corner.y_m) == (1.0, 1.1)


def test_set_sign_replaces_the_next_target(navigation_config, vehicle):
    navigator = CircuitNavigator(navigation_config, vehicle)
    navigator.start(Pose(3.5, 4.0, math.pi))
    exit_corner = navigator.set_sign(Route.STRAIGHT)
    step = navigator.update(Pose(-1.0, 4.0, math.pi))
    assert step.state is NavState.DRIVING
    assert step.passed_corner == navigation_config.waypoints[0]
    assert step.target == exit_corner
    assert step.command.speed_m_s > 0


def test_set_sign_requires_an_active_route(navigation_config, vehicle):
    navigator = CircuitNavigator(navigation_config, vehicle)
    with pytest.raises(RuntimeError, match="IDLE"):
        navigator.set_sign(Route.LEFT)


def test_target_on_the_left_gives_positive_steer_and_on_the_right_negative(navigation_config, vehicle):
    left_target = navigator_heading_to(navigation_config, vehicle, Corner("t", 5.0, 5.0), (0.0, 0.0, 0.0))
    right_target = navigator_heading_to(navigation_config, vehicle, Corner("t", 5.0, -5.0), (0.0, 0.0, 0.0))
    assert left_target.update(Pose(0.0, 0.0, 0.0)).command.steer_rad > 0
    assert right_target.update(Pose(0.0, 0.0, 0.0)).command.steer_rad < 0


def test_large_heading_error_saturates_steer_at_max(navigation_config, vehicle):
    navigator = navigator_heading_to(navigation_config, vehicle, Corner("t", 5.0, 5.0), (0.0, 0.0, 0.0))
    step = navigator.update(Pose(0.0, 0.0, -math.pi / 2))
    assert step.command.steer_rad == pytest.approx(vehicle.max_steer_rad)


def test_cruise_speed_when_far_and_aligned_and_corner_speed_near_or_misaligned(navigation_config, vehicle):
    far_target = Corner("far", 10.0, 0.0)
    cruise = navigator_heading_to(navigation_config, vehicle, far_target, (0.0, 0.0, 0.0)).update(Pose(0.0, 0.0, 0.0))
    assert cruise.command.speed_m_s == navigation_config.cruise_speed_m_s
    near_pose = Pose(10.0 - navigation_config.corner_slowdown_radius_m + 0.1, 0.0, 0.0)
    near = navigator_heading_to(navigation_config, vehicle, far_target, (0.0, 0.0, 0.0)).update(near_pose)
    assert near.command.speed_m_s == navigation_config.corner_speed_m_s
    misaligned = navigator_heading_to(navigation_config, vehicle, far_target, (0.0, 0.0, 0.0)).update(
        Pose(0.0, 0.0, math.pi / 2))
    assert misaligned.command.speed_m_s == navigation_config.corner_speed_m_s


def test_reverse_heading_with_large_cross_track_stays_within_limits_and_is_accepted_by_backend(
        navigation_config, vehicle, bridge):
    navigator = navigator_heading_to(navigation_config, vehicle, Corner("t", 5.0, 0.0), (0.0, 0.0, 0.0))
    step = navigator.update(Pose(0.0, 3.0, math.pi))
    assert 0 <= step.command.speed_m_s <= min(navigation_config.cruise_speed_m_s, vehicle.max_speed_m_s)
    assert abs(step.command.steer_rad) <= vehicle.max_steer_rad
    MockEsp32Backend(bridge, vehicle, lambda: 0.0).send(step.command)


def test_navigator_clamps_to_vehicle_speed_limit_even_when_gains_are_extreme(navigation_config, vehicle):
    slow_vehicle = dataclasses.replace(vehicle, max_speed_m_s=navigation_config.cruise_speed_m_s)
    config = dataclasses.replace(navigation_config, kp_yaw=1e6, k_crosstrack=1e6)
    navigator = navigator_heading_to(config, slow_vehicle, Corner("t", 5.0, 0.0), (0.0, 0.0, 0.0))
    command = navigator.update(Pose(0.0, 50.0, 3.0)).command
    assert command.speed_m_s <= slow_vehicle.max_speed_m_s
    assert abs(command.steer_rad) <= slow_vehicle.max_steer_rad


def test_constructor_rejects_cruise_speed_above_vehicle_limit(navigation_config, vehicle):
    with pytest.raises(ValueError, match="max_speed_m_s"):
        CircuitNavigator(navigation_config, dataclasses.replace(vehicle, max_speed_m_s=0.3))


def test_idle_before_start_and_after_stop_returns_stop_command(navigation_config, vehicle):
    navigator = CircuitNavigator(navigation_config, vehicle)
    pose = Pose(3.5, 4.0, math.pi)
    assert navigator.update(pose).state is NavState.IDLE
    assert navigator.update(pose).command == DriveCommand(0.0, 0.0)
    navigator.start(pose)
    assert navigator.update(pose).state is NavState.DRIVING
    navigator.stop()
    assert navigator.update(pose).state is NavState.IDLE


def test_corner_without_sign_holds_until_set_sign_then_drives_to_the_exit(navigation_config, vehicle):
    navigator = CircuitNavigator(navigation_config, vehicle)
    navigator.start(Pose(3.5, 4.0, math.pi))
    first = navigation_config.waypoints[0]
    pose = Pose(first.x_m + 0.1, first.y_m, math.pi)
    reached = navigator.update(pose)
    assert reached.state is NavState.CORNER_REACHED and reached.target == first
    assert reached.command == DriveCommand(0.0, 0.0)
    assert reached.passed_corner is None
    held = navigator.update(pose)
    assert held.state is NavState.CORNER_REACHED and held.command == DriveCommand(0.0, 0.0)
    exit_corner = navigator.set_sign(Route.LEFT)
    following = navigator.update(pose)
    assert following.state is NavState.DRIVING
    assert following.passed_corner == first
    assert following.target == exit_corner and (exit_corner.x_m, exit_corner.y_m) == LEFT_EXIT_XY
    assert following.command.speed_m_s > 0


def test_a_second_sign_at_the_same_corner_is_rejected_until_the_corner_is_passed(navigation_config, vehicle):
    navigator = CircuitNavigator(navigation_config, vehicle)
    navigator.start(Pose(3.5, 4.0, math.pi))
    navigator.set_sign(Route.LEFT)
    with pytest.raises(RuntimeError, match="já aplicada"):
        navigator.set_sign(Route.RIGHT)
    navigator.update(Pose(-1.0, 4.0, math.pi))
    navigator.set_sign(Route.STRAIGHT)


def test_target_follows_the_route_as_corners_are_passed(navigation_config, vehicle):
    navigator = CircuitNavigator(navigation_config, vehicle)
    navigator.start(Pose(3.5, 4.0, math.pi))
    assert navigator.target == navigation_config.waypoints[0]
    exit_corner = navigator.set_sign(Route.LEFT)
    navigator.update(Pose(-1.0, 4.0, math.pi))
    assert navigator.target == exit_corner


def test_sign_exit_at_the_end_of_the_route_is_an_ordinary_corner_not_the_finish(navigation_config, vehicle):
    last = navigation_config.waypoints[-1]
    navigator = navigator_heading_to(navigation_config, vehicle, last, (0.0, 4.0, 0.0))
    exit_corner = navigator.set_sign(Route.RIGHT)
    assert exit_corner != last
    step = navigator.update(Pose(last.x_m, last.y_m, 0.0))
    assert step.state is NavState.DRIVING and step.passed_corner == last
    at_exit = navigator.update(Pose(exit_corner.x_m, exit_corner.y_m, 0.0))
    assert at_exit.state is NavState.CORNER_REACHED
    assert at_exit.command == DriveCommand(0.0, 0.0)


def test_final_corner_finishes_with_stop_command(navigation_config, vehicle):
    last = navigation_config.waypoints[-1]
    navigator = navigator_heading_to(navigation_config, vehicle, last, (0.0, 4.0, 0.0))
    step = navigator.update(Pose(last.x_m, last.y_m, 0.0))
    assert step.state is NavState.FINISHED
    assert step.command == DriveCommand(0.0, 0.0)
    assert navigator.update(Pose(0.0, 0.0, 0.0)).state is NavState.FINISHED
