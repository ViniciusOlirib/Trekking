import math

import pytest

from robocar.bridge.backend import DriveCommand, LinkLostError
from robocar.bridge.gazebo import GazeboBackend, JointSample
from robocar.bridge.protocol import INT32_HALF_SPAN, StatusFlags

LEFT = "junta_roda_traseira_esquerda"
RIGHT = "junta_roda_traseira_direita"


class FakeTransport:
    def __init__(self):
        self.commands = []
        self.joints = None
        self.joints_real_s = None
        self.now = 0.0
        self.closed = False

    def publish_cmd(self, linear_m_s, angular_rad_s):
        self.commands.append((linear_m_s, angular_rad_s))

    def latest_joints(self):
        return self.joints

    def joints_received_real_s(self):
        return self.joints_real_s

    def now_s(self):
        return self.now

    def close(self):
        self.commands.append("closed")
        self.closed = True

    def deliver(self, stamp_s, left_rad=0.0, right_rad=0.0, real_s=0.0, names=(LEFT, RIGHT)):
        self.joints = JointSample(stamp_s, dict(zip(names, (left_rad, right_rad), strict=False)))
        self.joints_real_s = real_s
        self.now = stamp_s


class RealClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


@pytest.fixture
def transport():
    return FakeTransport()


@pytest.fixture
def real_clock():
    return RealClock()


@pytest.fixture
def backend(transport, gazebo_config, bridge, vehicle, real_clock):
    return GazeboBackend(transport, gazebo_config, bridge, vehicle, real_clock)


def test_send_publishes_speed_and_yaw_rate_from_the_bicycle_model(backend, transport, vehicle):
    backend.send(DriveCommand(0.2, 0.3))
    linear, angular = transport.commands[0]
    assert linear == 0.2
    assert angular == pytest.approx(0.2 * math.tan(0.3) / vehicle.wheelbase_m)


def test_left_steer_is_positive_yaw_rate_and_right_steer_negative(backend, transport, vehicle):
    backend.send(DriveCommand(0.3, vehicle.max_steer_rad))
    backend.send(DriveCommand(0.3, -vehicle.max_steer_rad))
    assert transport.commands[0][1] > 0 > transport.commands[1][1]
    assert transport.commands[0][1] == pytest.approx(-transport.commands[1][1])


def test_zero_speed_publishes_zero_yaw_rate_even_with_steer(backend, transport):
    backend.send(DriveCommand(0.0, 0.4))
    assert transport.commands == [(0.0, 0.0)]


@pytest.mark.parametrize("command", [DriveCommand(1.01, 0.0), DriveCommand(0.5, 0.53), DriveCommand(math.nan, 0.0),
                                     DriveCommand(0.5, -math.inf)])
def test_send_rejects_commands_outside_the_vehicle_limits_without_publishing(backend, transport, command):
    with pytest.raises(ValueError):
        backend.send(command)
    assert transport.commands == []


def test_stop_publishes_zero_twist(backend, transport):
    backend.send(DriveCommand(0.3, 0.1))
    backend.stop()
    assert transport.commands[-1] == (0.0, 0.0)


def test_close_publishes_zero_before_closing_the_transport(backend, transport):
    backend.close()
    assert transport.commands == [(0.0, 0.0), "closed"]


def test_status_converts_rear_wheel_positions_to_ticks(backend, transport, vehicle):
    transport.deliver(1.0, left_rad=math.pi, right_rad=-math.pi / 2)
    status = backend.read_status()
    assert (status.enc_left_ticks, status.enc_right_ticks) == (vehicle.encoder_ticks_per_rev // 2,
                                                              -vehicle.encoder_ticks_per_rev // 4)
    assert status.stamp_s == 1.0


def test_status_wraps_ticks_to_int32(backend, transport, vehicle):
    big_rad = (INT32_HALF_SPAN + 10) * 2 * math.pi / vehicle.encoder_ticks_per_rev
    transport.deliver(1.0, left_rad=big_rad)
    assert backend.read_status().enc_left_ticks == -INT32_HALF_SPAN + 10


def test_seq_advances_only_with_a_new_sample_stamp(backend, transport):
    transport.deliver(1.0)
    first = backend.read_status().seq
    assert backend.read_status().seq == first
    transport.deliver(1.001)
    assert backend.read_status().seq == (first + 1) % 256


def test_seq_wraps_modulo_256(backend, transport):
    for index in range(1, 258):
        transport.deliver(index * 0.001)
        status = backend.read_status()
    assert status.seq == 257 % 256


def test_motor_enabled_flag_follows_the_last_command(backend, transport):
    transport.deliver(1.0)
    assert backend.read_status().flags == StatusFlags(0)
    backend.send(DriveCommand(0.3, 0.0))
    assert backend.read_status().flags == StatusFlags.MOTOR_ENABLED
    backend.stop()
    assert backend.read_status().flags == StatusFlags(0)


def test_no_joint_sample_raises_link_lost(backend):
    with pytest.raises(LinkLostError, match="nenhuma amostra"):
        backend.read_status()


def test_simulated_time_without_new_samples_raises_link_lost(backend, transport, bridge):
    transport.deliver(1.0)
    transport.now = 1.0 + bridge.link_timeout_s + 0.01
    with pytest.raises(LinkLostError, match="simulados"):
        backend.read_status()


def test_real_time_without_new_samples_raises_link_lost(backend, transport, real_clock, gazebo_config):
    transport.deliver(1.0, real_s=10.0)
    real_clock.now = 10.0 + gazebo_config.link_timeout_real_s + 0.01
    with pytest.raises(LinkLostError, match="reais"):
        backend.read_status()


def test_sample_within_both_limits_is_accepted(backend, transport, real_clock, bridge, gazebo_config):
    transport.deliver(1.0, real_s=10.0)
    transport.now = 1.0 + bridge.link_timeout_s
    real_clock.now = 10.0 + gazebo_config.link_timeout_real_s
    assert backend.read_status().seq == 1


def test_missing_joint_names_the_joint(backend, transport):
    transport.deliver(1.0, names=(LEFT, "outra"))
    with pytest.raises(LinkLostError, match=RIGHT):
        backend.read_status()
