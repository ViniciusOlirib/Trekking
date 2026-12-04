"""Backend do Gazebo Sim sobre ROS 2: `/cmd_vel` para o plugin Ackermann, juntas das rodas como encoders.

`GazeboBackend` só conhece o `GazeboTransport`; `RosGazeboTransport` é o único código do projeto que importa
`rclpy`, e só dentro de `__init__`. O plugin `AckermannSteering` do Gazebo Sim 8 lê `angular.z` como taxa de guinada
(`R = linear.x / angular.z`), então o comando `(v, δ)` vira `ω = v·tan(δ)/L`. O plugin mantém o último `Twist`
recebido: não há watchdog do lado do Gazebo, só o `stop()` do chamador.
"""
import math
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Protocol

from ..settings import BridgeConfig, GazeboConfig, VehicleConfig
from .backend import DriveCommand, LinkLostError, RobotStatus
from .protocol import StatusFlags, wrap_int32

SEQ_MODULUS = 256
NS_PER_S = 1e-9


@dataclass(frozen=True)
class JointSample:
    """Posições das juntas (rad) no instante simulado `stamp_s` do cabeçalho da mensagem."""
    stamp_s: float
    positions_rad: Mapping[str, float]


@dataclass(frozen=True)
class ImageSample:
    """Imagem crua de `sensor_msgs/Image`: `step` é o número de bytes por linha."""
    stamp_s: float
    width: int
    height: int
    encoding: str
    step: int
    data: bytes


class GazeboTransport(Protocol):
    """Fronteira com o Gazebo. Os tempos `_s` são simulados (`/clock`) e os `real_` são do relógio do sistema."""

    def publish_cmd(self, linear_m_s: float, angular_rad_s: float) -> None: ...

    def latest_joints(self) -> JointSample | None: ...

    def joints_received_real_s(self) -> float | None:
        """Instante monotônico real em que a última amostra de juntas chegou."""

    def latest_images(self) -> tuple[ImageSample | None, ImageSample | None]:
        """`(cor, profundidade)` mais recentes."""

    def wait_for_images(self, after_stamp_s: float, real_timeout_s: float, require_depth: bool) -> bool:
        """Espera uma imagem de cor com `stamp_s > after_stamp_s` (e a profundidade do mesmo `stamp_s`, se pedida)."""

    def now_s(self) -> float: ...

    def wait_until(self, deadline_s: float, real_timeout_s: float) -> bool:
        """Espera o tempo simulado chegar a `deadline_s`, em no máximo `real_timeout_s` reais. `False` se estourar."""

    def close(self) -> None: ...


class GazeboBackend:
    """`RobotBackend` sobre um `GazeboTransport`. `real_clock` é monotônico e alimenta só a guarda de Gazebo parado."""

    def __init__(self, transport: GazeboTransport, gazebo: GazeboConfig, bridge: BridgeConfig,
                 vehicle: VehicleConfig, real_clock: Callable[[], float]):
        self._transport = transport
        self._gazebo = gazebo
        self._bridge = bridge
        self._vehicle = vehicle
        self._real_clock = real_clock
        self._ticks_per_rad = vehicle.encoder_ticks_per_rev / (2 * math.pi)
        self._last_stamp_s: float | None = None
        self._seq = 0
        self._moving = False

    @property
    def command_period_s(self) -> float:
        return 1 / self._bridge.command_rate_hz

    def send(self, command: DriveCommand) -> None:
        """Publica `linear = v` e `angular = v·tan(δ)/L` (`+` à esquerda). Levanta `ValueError` fora dos limites."""
        if not abs(command.speed_m_s) <= self._vehicle.max_speed_m_s:
            raise ValueError(f"speed_m_s={command.speed_m_s} excede max_speed_m_s={self._vehicle.max_speed_m_s}")
        if not abs(command.steer_rad) <= self._vehicle.max_steer_rad:
            raise ValueError(f"steer_rad={command.steer_rad} excede max_steer_rad={self._vehicle.max_steer_rad}")
        yaw_rate_rad_s = command.speed_m_s * math.tan(command.steer_rad) / self._vehicle.wheelbase_m
        self._moving = command.speed_m_s != 0
        self._transport.publish_cmd(command.speed_m_s, yaw_rate_rad_s)

    def stop(self) -> None:
        self._moving = False
        self._transport.publish_cmd(0.0, 0.0)

    def read_status(self) -> RobotStatus:
        """Ticks `int32` das rodas traseiras a partir das juntas.

        Levanta `LinkLostError` sem amostra de juntas, com amostra parada por mais de `link_timeout_real_s`
        reais ou `link_timeout_s` simulados (Gazebo parado ou sem `/joint_states`), ou com junta ausente.
        """
        joints = self._transport.latest_joints()
        received_real_s = self._transport.joints_received_real_s()
        if joints is None or received_real_s is None:
            raise LinkLostError("nenhuma amostra de juntas recebida do Gazebo")
        silence_real_s = self._real_clock() - received_real_s
        if silence_real_s > self._gazebo.link_timeout_real_s:
            raise LinkLostError(f"sem juntas há {silence_real_s:.2f} s reais "
                                f"(link_timeout_real_s={self._gazebo.link_timeout_real_s})")
        now_s = self._transport.now_s()
        if now_s - joints.stamp_s > self._bridge.link_timeout_s:
            raise LinkLostError(f"juntas {now_s - joints.stamp_s:.3f} s simulados atrasadas "
                                f"(link_timeout_s={self._bridge.link_timeout_s})")
        left_ticks = self._ticks(joints, self._gazebo.left_rear_joint)
        right_ticks = self._ticks(joints, self._gazebo.right_rear_joint)
        if joints.stamp_s != self._last_stamp_s:
            self._last_stamp_s = joints.stamp_s
            self._seq = (self._seq + 1) % SEQ_MODULUS
        flags = StatusFlags.MOTOR_ENABLED if self._moving else StatusFlags(0)
        return RobotStatus(self._seq, flags, left_ticks, right_ticks, now_s)

    def _ticks(self, joints: JointSample, joint_name: str) -> int:
        if joint_name not in joints.positions_rad:
            raise LinkLostError(f"junta {joint_name!r} ausente em /joint_states")
        return wrap_int32(round(joints.positions_rad[joint_name] * self._ticks_per_rad))

    def close(self) -> None:
        """Publica `(0, 0)` e encerra o transporte."""
        self._transport.publish_cmd(0.0, 0.0)
        self._transport.close()


class RosGazeboTransport:
    """`GazeboTransport` sobre `rclpy`: um nó, um executor numa thread daemon e o último valor de cada tópico.

    Levanta `ImportError` se o ROS 2 não foi carregado (`source /opt/ros/jazzy/setup.bash`). Não instala
    tratadores de sinal: `SIGINT` e `SIGTERM` continuam da CLI.
    """

    def __init__(self, gazebo: GazeboConfig):
        import rclpy
        from geometry_msgs.msg import Twist
        from rclpy.executors import SingleThreadedExecutor
        from rclpy.qos import qos_profile_sensor_data
        from rclpy.signals import SignalHandlerOptions
        from rosgraph_msgs.msg import Clock
        from sensor_msgs.msg import Image, JointState

        self._gazebo = gazebo
        self._rclpy = rclpy
        self._twist_type = Twist
        self._cond = threading.Condition()
        self._now_s = 0.0
        self._clock_seen = False
        self._joints: JointSample | None = None
        self._joints_real_s: float | None = None
        self._color: ImageSample | None = None
        self._depth: ImageSample | None = None
        self._closed = False
        rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
        try:
            self._node = rclpy.create_node("robocar_mission")
            self._publisher = self._node.create_publisher(Twist, gazebo.cmd_vel_topic, 10)
            self._node.create_subscription(Clock, gazebo.clock_topic, self._on_clock, 10)
            self._node.create_subscription(JointState, gazebo.joint_states_topic, self._on_joints, 10)
            self._node.create_subscription(Image, gazebo.color_topic, self._on_color, qos_profile_sensor_data)
            self._node.create_subscription(Image, gazebo.depth_topic, self._on_depth, qos_profile_sensor_data)
            self._executor = SingleThreadedExecutor()
            self._executor.add_node(self._node)
        except Exception:
            rclpy.shutdown()
            raise
        self._thread = threading.Thread(target=self._executor.spin, name="ros-executor", daemon=True)
        self._thread.start()

    def wait_ready(self, timeout_real_s: float) -> None:
        """Espera o primeiro `/clock`, o primeiro `JointState` e a primeira imagem de cor.

        Levanta `LinkLostError` se o Gazebo não responder no prazo.
        """
        with self._cond:
            ready = self._cond.wait_for(
                lambda: self._clock_seen and self._joints is not None and self._color is not None, timeout_real_s)
        if not ready:
            raise LinkLostError(f"Gazebo não respondeu em {timeout_real_s} s (/clock, juntas e câmera)")

    def publish_cmd(self, linear_m_s: float, angular_rad_s: float) -> None:
        message = self._twist_type()
        message.linear.x = linear_m_s
        message.angular.z = angular_rad_s
        self._publisher.publish(message)

    def latest_joints(self) -> JointSample | None:
        with self._cond:
            return self._joints

    def joints_received_real_s(self) -> float | None:
        with self._cond:
            return self._joints_real_s

    def latest_images(self) -> tuple[ImageSample | None, ImageSample | None]:
        with self._cond:
            return self._color, self._depth

    def wait_for_images(self, after_stamp_s: float, real_timeout_s: float, require_depth: bool) -> bool:
        def ready() -> bool:
            color, depth = self._color, self._depth
            if color is None or color.stamp_s <= after_stamp_s:
                return False
            return not require_depth or (depth is not None and depth.stamp_s == color.stamp_s)

        with self._cond:
            return self._cond.wait_for(ready, real_timeout_s)

    def now_s(self) -> float:
        with self._cond:
            return self._now_s

    def wait_until(self, deadline_s: float, real_timeout_s: float) -> bool:
        with self._cond:
            return self._cond.wait_for(lambda: self._now_s >= deadline_s, real_timeout_s)

    def close(self) -> None:
        """Publica `Twist` zero, espera `flush_real_s` para a mensagem sair e encerra o ROS 2. Idempotente."""
        if self._closed:
            return
        self._closed = True
        self.publish_cmd(0.0, 0.0)
        time.sleep(self._gazebo.flush_real_s)
        self._executor.shutdown()
        self._thread.join()
        self._node.destroy_node()
        self._rclpy.shutdown()

    def _on_clock(self, message) -> None:
        with self._cond:
            self._now_s = message.clock.sec + message.clock.nanosec * NS_PER_S
            self._clock_seen = True
            self._cond.notify_all()

    def _on_joints(self, message) -> None:
        sample = JointSample(_stamp_s(message), dict(zip(message.name, message.position, strict=True)))
        with self._cond:
            self._joints = sample
            self._joints_real_s = time.monotonic()
            self._cond.notify_all()

    def _on_color(self, message) -> None:
        sample = _image_sample(message)
        with self._cond:
            self._color = sample
            self._cond.notify_all()

    def _on_depth(self, message) -> None:
        sample = _image_sample(message)
        with self._cond:
            self._depth = sample
            self._cond.notify_all()


def _stamp_s(message) -> float:
    return message.header.stamp.sec + message.header.stamp.nanosec * NS_PER_S


def _image_sample(message) -> ImageSample:
    return ImageSample(_stamp_s(message), message.width, message.height, message.encoding, message.step,
                       bytes(message.data))
