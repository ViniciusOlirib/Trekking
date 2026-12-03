"""Navegador por esquinas da Mini-Cidade: guia o carro de esquina em esquina pela pose da odometria.

Sem estimativa própria de posição e sem I/O: recebe a `Pose`, devolve um `DriveCommand` físico.
Convenção de sinais em `robocar.kinematics`; geometria da arena, rota e ganhos em `config/navigation.json`.
O guiamento é Stanley sobre o segmento entre a esquina anterior e a atual, mais correção de rumo.
"""
import logging
import math
from dataclasses import dataclass
from enum import Enum

from .bridge.backend import DriveCommand
from .odometry import Pose, normalize_angle_rad
from .settings import Corner, NavigationConfig, VehicleConfig
from .signs.detector import Route

LOGGER = logging.getLogger(__name__)

STOP_COMMAND = DriveCommand(0.0, 0.0)
PROHIBITION_TO_MANEUVER = {Route.NO_STRAIGHT: Route.STRAIGHT, Route.NO_RIGHT: Route.RIGHT, Route.NO_LEFT: Route.LEFT}


class NavState(Enum):
    IDLE = "idle"
    DRIVING = "driving"
    CORNER_REACHED = "corner_reached"
    FINISHED = "finished"


class NoValidExitError(RuntimeError):
    """A placa não deixa nenhuma saída que exista no grid de ruas a partir da esquina atual."""


@dataclass(frozen=True)
class NavigationStep:
    """Resultado de um ciclo: estado, comando a enviar, esquina-alvo e distância até ela em m.

    `passed_corner` é a esquina que este ciclo acabou de deixar para trás (curva feita com placa aplicada).
    """
    state: NavState
    command: DriveCommand
    target: Corner
    distance_to_target_m: float
    passed_corner: Corner | None = None


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _cardinal_direction(dx_m: float, dy_m: float) -> tuple[int, int]:
    if abs(dx_m) >= abs(dy_m):
        return (1 if dx_m >= 0 else -1, 0)
    return (0, 1 if dy_m >= 0 else -1)


class CircuitNavigator:
    """Percorre `config.waypoints` na ordem. Uma placa (`set_sign`) troca a esquina seguinte.

    Fluxo: `start(pose)`, depois `update(pose)` a cada ciclo. Ao chegar a uma esquina com a placa já aplicada
    (`set_sign`), o passo segue em `DRIVING` rumo à próxima, sem parar. Sem placa, o passo vem com
    `CORNER_REACHED` e comando de parada, e se repete até `set_sign`. A última esquina planejada, sem `loop`,
    termina em `FINISHED`.
    """

    def __init__(self, config: NavigationConfig, vehicle: VehicleConfig):
        if config.cruise_speed_m_s > vehicle.max_speed_m_s:
            raise ValueError(f"cruise_speed_m_s={config.cruise_speed_m_s} excede "
                             f"max_speed_m_s={vehicle.max_speed_m_s}")
        if config.corner_speed_m_s > config.cruise_speed_m_s:
            raise ValueError(f"corner_speed_m_s={config.corner_speed_m_s} excede "
                             f"cruise_speed_m_s={config.cruise_speed_m_s}")
        self._config = config
        self._max_steer_rad = vehicle.max_steer_rad
        self._max_speed_m_s = min(config.cruise_speed_m_s, vehicle.max_speed_m_s)
        self._state = NavState.IDLE
        self._route = list(config.waypoints)
        self._index = 0
        self._sign_applied = False
        self._segment_start_m = (config.start_finish.x_m, config.start_finish.y_m)

    @property
    def state(self) -> NavState:
        return self._state

    @property
    def target(self) -> Corner:
        return self._route[self._index]

    @property
    def config(self) -> NavigationConfig:
        return self._config

    def start(self, pose: Pose) -> None:
        """Começa a rota pela primeira esquina, ancorando o primeiro segmento em `pose`."""
        self._route = list(self._config.waypoints)
        self._index = 0
        self._sign_applied = False
        self._segment_start_m = (pose.x_m, pose.y_m)
        self._state = NavState.DRIVING
        LOGGER.info("Rota iniciada rumo a %s", self._route[0].name)

    def stop(self) -> None:
        self._state = NavState.IDLE

    def set_sign(self, route: Route) -> Corner:
        """Aplica a placa à esquina-alvo atual e devolve a esquina seguinte resolvida no grid.

        A saída sai da direção de chegada à esquina-alvo. Placas `NO_*` tentam as manobras na ordem de
        `prohibition_priority`, sem a proibida. Levanta `RuntimeError` fora de `DRIVING` e
        `CORNER_REACHED`, `RuntimeError` se a esquina-alvo já recebeu uma placa, e `NoValidExitError` se a
        placa não deixar saída no grid.
        """
        if self._state not in (NavState.DRIVING, NavState.CORNER_REACHED):
            raise RuntimeError(f"set_sign exige DRIVING ou CORNER_REACHED, estado atual: {self._state.name}")
        corner = self._route[self._index]
        if self._sign_applied:
            raise RuntimeError(f"placa já aplicada a {corner.name}")
        arrival = _cardinal_direction(corner.x_m - self._segment_start_m[0], corner.y_m - self._segment_start_m[1])
        exit_corner = self._resolve_exit(corner, arrival, route)
        if self._index + 1 < len(self._route):
            self._route[self._index + 1] = exit_corner
        else:
            self._route.append(exit_corner)
        self._sign_applied = True
        LOGGER.info("Placa %s em %s: próxima esquina %s (%.2f, %.2f)", route.value, corner.name,
                    exit_corner.name, exit_corner.x_m, exit_corner.y_m)
        return exit_corner

    def update(self, pose: Pose) -> NavigationStep:
        """Um ciclo de navegação com a pose atual.

        Comando de parada em `IDLE`, `FINISHED` e em `CORNER_REACHED` (esquina sem placa, repetido até
        `set_sign`). Com a placa aplicada, chegar à esquina ou sair de `CORNER_REACHED` avança para a
        esquina seguinte no mesmo ciclo e informa a esquina deixada em `passed_corner`.
        """
        passed: Corner | None = None
        if self._state is NavState.CORNER_REACHED:
            if not self._sign_applied:
                return self._stopped_step(pose)
            passed = self._advance()
        if self._state in (NavState.IDLE, NavState.FINISHED):
            return self._stopped_step(pose)
        target = self._route[self._index]
        distance_m = math.hypot(target.x_m - pose.x_m, target.y_m - pose.y_m)
        is_final = (not self._config.loop and self._index == len(self._route) - 1
                    and target == self._config.waypoints[-1])
        tolerance_m = self._config.goal_tolerance_m if is_final else self._config.corner_turn_radius_m
        if distance_m <= tolerance_m:
            if is_final or not self._sign_applied:
                self._state = NavState.FINISHED if is_final else NavState.CORNER_REACHED
                LOGGER.info("Esquina %s alcançada (%s)", target.name, self._state.name)
                return NavigationStep(self._state, STOP_COMMAND, target, distance_m, passed)
            passed = self._advance()
            target = self._route[self._index]
            distance_m = math.hypot(target.x_m - pose.x_m, target.y_m - pose.y_m)
        self._state = NavState.DRIVING
        return NavigationStep(self._state, self._guide(pose, target, distance_m), target, distance_m, passed)

    def _stopped_step(self, pose: Pose) -> NavigationStep:
        target = self._route[self._index]
        return NavigationStep(self._state, STOP_COMMAND, target, math.hypot(target.x_m - pose.x_m, target.y_m - pose.y_m))

    def _advance(self) -> Corner:
        reached = self._route[self._index]
        self._segment_start_m = (reached.x_m, reached.y_m)
        self._index = (self._index + 1) % len(self._route)
        self._sign_applied = False
        self._state = NavState.DRIVING
        LOGGER.info("Esquina %s deixada para trás", reached.name)
        return reached

    def _guide(self, pose: Pose, target: Corner, distance_m: float) -> DriveCommand:
        config = self._config
        segment_dx = target.x_m - self._segment_start_m[0]
        segment_dy = target.y_m - self._segment_start_m[1]
        if math.hypot(segment_dx, segment_dy) > config.min_segment_length_m and distance_m > config.heading_mode_distance_m:
            path_yaw_rad = math.atan2(segment_dy, segment_dx)
            offset_x = pose.x_m - self._segment_start_m[0]
            offset_y = pose.y_m - self._segment_start_m[1]
            cross_track_m = -offset_x * math.sin(path_yaw_rad) + offset_y * math.cos(path_yaw_rad)
            correction_rad = math.atan2(-config.k_crosstrack * cross_track_m, config.cross_track_lookahead_m)
            target_heading_rad = normalize_angle_rad(path_yaw_rad + correction_rad)
        else:
            target_heading_rad = math.atan2(target.y_m - pose.y_m, target.x_m - pose.x_m)
        heading_error_rad = normalize_angle_rad(target_heading_rad - pose.yaw_rad)
        steer_rad = self._max_steer_rad * _clamp(config.kp_yaw * heading_error_rad, -1.0, 1.0)
        slow = abs(heading_error_rad) > config.corner_heading_error_rad or distance_m < config.corner_slowdown_radius_m
        speed_m_s = config.corner_speed_m_s if slow else config.cruise_speed_m_s
        return DriveCommand(_clamp(speed_m_s, 0.0, self._max_speed_m_s),
                            _clamp(steer_rad, -self._max_steer_rad, self._max_steer_rad))

    def _resolve_exit(self, corner: Corner, arrival: tuple[int, int], route: Route) -> Corner:
        forward = arrival
        left = (-arrival[1], arrival[0])
        right = (arrival[1], -arrival[0])
        direction_of = {Route.STRAIGHT: forward, Route.LEFT: left, Route.RIGHT: right}
        if route in PROHIBITION_TO_MANEUVER:
            forbidden = PROHIBITION_TO_MANEUVER[route]
            maneuvers = [maneuver for maneuver in self._config.prohibition_priority if maneuver is not forbidden]
        else:
            maneuvers = [route]
        streets_x, streets_y = self._config.street_x_m, self._config.street_y_m
        index_x = min(range(len(streets_x)), key=lambda i: abs(streets_x[i] - corner.x_m))
        index_y = min(range(len(streets_y)), key=lambda i: abs(streets_y[i] - corner.y_m))
        for maneuver in maneuvers:
            step_x, step_y = direction_of[maneuver]
            next_x, next_y = index_x + step_x, index_y + step_y
            if 0 <= next_x < len(streets_x) and 0 <= next_y < len(streets_y):
                return Corner(f"corner_x{next_x}_y{next_y}", streets_x[next_x], streets_y[next_y])
        raise NoValidExitError(f"Placa {route.value} em {corner.name} não deixa saída no grid")
