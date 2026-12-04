"""Verdade de campo da missão no Gazebo: pose real do carro contra a largada, a odometria e o meio-fio.

Não importa `rclpy`. A pose real vem de `tools/gz_pose_trace.py` (CSV `t_s,x_m,y_m,yaw_rad` do `base_link`, no
tempo simulado) e a odometria, dos eventos do log da missão (mesmo tempo simulado). Os obstáculos são lidos das
colisões `col_*` do mundo. Frame da arena: x para leste, y para norte, yaw anti-horário.
`python -m robocar.gazebo_truth` imprime as linhas `DIAG ground_truth ...` e sai com código 5 se algum limite falhar.
"""
import argparse
import bisect
import math
import re
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .gazebo_harness import DEFAULT_SCENARIO_PATH, GroundTruthLimits, load_gazebo_scenario
from .settings import CONFIG_DIR, load_navigation, load_vehicle

Point = tuple[float, float]

EXIT_LIMIT_EXCEEDED = 5
OBSTACLE_MODEL = "minicidade_asfalto"
OBSTACLE_PREFIX = "col_"
ARENA_CARPET = "carpete_asfalto"
# Caixa do `Chassi.stl` no frame do `base_link` (limites da malha com o `origin` do visual do URDF, arredondados para fora).
CHASSIS_X_M = (-0.131, 0.177)
CHASSIS_HALF_WIDTH_M = 0.1004
# `wheel_width_rear` e `wheel_width_front` do URDF; `tests/test_urdf_geometry.py` confere os dois.
WHEEL_WIDTH_REAR_M = 0.0301
WHEEL_WIDTH_FRONT_M = 0.0260
ODOMETRY_EVENT = re.compile(
    r"event=(?P<kind>corner_passed|transition) t_s=(?P<t>[-0-9.]+) .*?(?: corner=(?P<corner>\S+)| to=(?P<to>\S+)) .*?"
    r" x_m=(?P<x>[-0-9.]+) y_m=(?P<y>[-0-9.]+)")


@dataclass(frozen=True)
class PoseSample:
    """Pose do `base_link` no tempo simulado `t_s`."""
    t_s: float
    x_m: float
    y_m: float
    yaw_rad: float


@dataclass(frozen=True)
class Box:
    """Retângulo alinhado aos eixos."""
    x_min_m: float
    x_max_m: float
    y_min_m: float
    y_max_m: float

    @property
    def corners(self) -> tuple[Point, ...]:
        return ((self.x_min_m, self.y_min_m), (self.x_max_m, self.y_min_m),
                (self.x_max_m, self.y_max_m), (self.x_min_m, self.y_max_m))


@dataclass(frozen=True)
class Disc:
    x_m: float
    y_m: float
    radius_m: float


@dataclass(frozen=True)
class Arena:
    """Borda da arena e obstáculos de colisão do mundo."""
    bounds: Box
    boxes: tuple[Box, ...]
    discs: tuple[Disc, ...]


@dataclass(frozen=True)
class OdometryEvent:
    """Pose da odometria (eixo traseiro) registrada pela missão em `t_s`."""
    label: str
    t_s: float
    x_m: float
    y_m: float


@dataclass(frozen=True)
class GroundTruthResult:
    final_distance_m: float
    odometry_errors_m: tuple[tuple[str, float], ...]
    min_clearance_m: float
    failures: tuple[str, ...]


def read_pose_trace(path: Path) -> list[PoseSample]:
    samples = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        try:
            samples.append(PoseSample(*(float(field) for field in line.split(","))))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{path.name}:{number}: linha inválida {line!r}") from exc
    if not samples:
        raise ValueError(f"{path.name}: gravação de pose vazia")
    return samples


def read_odometry_events(log_text: str) -> list[OdometryEvent]:
    """Esquinas deixadas (`corner_passed`) e chegada (transição para `FINISHED`) do log da missão."""
    events = []
    for line in log_text.splitlines():
        match = ODOMETRY_EVENT.search(line)
        if match is None:
            continue
        label = match["corner"] if match["kind"] == "corner_passed" else match["to"]
        if match["kind"] == "transition" and label != "FINISHED":
            continue
        events.append(OdometryEvent(label, float(match["t"]), float(match["x"]), float(match["y"])))
    return events


def load_arena(world_sdf: Path) -> Arena:
    """Borda do carpete e colisões `col_*` (caixas e cilindros) do modelo `minicidade_asfalto`."""
    root = ET.parse(world_sdf).getroot()
    model = next((node for node in root.iter("model") if node.get("name") == OBSTACLE_MODEL), None)
    if model is None:
        raise ValueError(f"{world_sdf.name}: modelo {OBSTACLE_MODEL!r} não encontrado")
    carpet = next(node for node in model.iter("visual") if node.get("name") == ARENA_CARPET)
    width_m, depth_m = (float(value) for value in carpet.find("geometry/box/size").text.split()[:2])
    bounds = Box(-width_m / 2, width_m / 2, -depth_m / 2, depth_m / 2)
    boxes, discs = [], []
    for collision in model.iter("collision"):
        if not collision.get("name", "").startswith(OBSTACLE_PREFIX):
            continue
        x_m, y_m, _, roll, pitch, yaw = (float(value) for value in collision.find("pose").text.split())
        if (roll, pitch, yaw) != (0.0, 0.0, 0.0):
            raise ValueError(f"{world_sdf.name}: colisão {collision.get('name')} girada; só caixas alinhadas são suportadas")
        shape = collision.find("geometry")[0]
        if shape.tag == "box":
            size_x, size_y, _ = (float(value) for value in shape.find("size").text.split())
            boxes.append(Box(x_m - size_x / 2, x_m + size_x / 2, y_m - size_y / 2, y_m + size_y / 2))
        elif shape.tag == "cylinder":
            discs.append(Disc(x_m, y_m, float(shape.find("radius").text)))
        else:
            raise ValueError(f"{world_sdf.name}: colisão {collision.get('name')} com forma {shape.tag!r} não suportada")
    return Arena(bounds, tuple(boxes), tuple(discs))


def rear_axle_xy(sample: PoseSample, wheelbase_m: float) -> Point:
    """O `base_link` fica `wheelbase/2` à frente do eixo traseiro, origem da odometria."""
    return (sample.x_m - wheelbase_m / 2 * math.cos(sample.yaw_rad),
            sample.y_m - wheelbase_m / 2 * math.sin(sample.yaw_rad))


def interpolated_rear_axle_xy(trace: Sequence[PoseSample], t_s: float, wheelbase_m: float) -> Point:
    """Eixo traseiro real em `t_s`, por interpolação linear; fora da gravação levanta `ValueError`."""
    if not trace[0].t_s <= t_s <= trace[-1].t_s:
        raise ValueError(f"t_s={t_s} fora da gravação de pose [{trace[0].t_s}, {trace[-1].t_s}]")
    index = max(1, bisect.bisect_left([sample.t_s for sample in trace], t_s))
    before, after = trace[index - 1], trace[min(index, len(trace) - 1)]
    span_s = after.t_s - before.t_s
    weight = 0.0 if span_s <= 0 else (t_s - before.t_s) / span_s
    x_before, y_before = rear_axle_xy(before, wheelbase_m)
    x_after, y_after = rear_axle_xy(after, wheelbase_m)
    return x_before + weight * (x_after - x_before), y_before + weight * (y_after - y_before)


def footprint(sample: PoseSample, wheelbase_m: float, track_rear_m: float, track_front_m: float,
              wheel_radius_m: float) -> tuple[Point, ...]:
    """Retângulo orientado que cobre o chassi e as quatro rodas, no mundo."""
    half = wheelbase_m / 2
    rear_edge = track_rear_m / 2 + WHEEL_WIDTH_REAR_M / 2
    front_edge = track_front_m / 2 + WHEEL_WIDTH_FRONT_M / 2
    x_min = min(CHASSIS_X_M[0], -half - wheel_radius_m)
    x_max = max(CHASSIS_X_M[1], half + wheel_radius_m)
    y_half = max(CHASSIS_HALF_WIDTH_M, rear_edge, front_edge)
    cos_yaw, sin_yaw = math.cos(sample.yaw_rad), math.sin(sample.yaw_rad)
    return tuple((sample.x_m + cos_yaw * x - sin_yaw * y, sample.y_m + sin_yaw * x + cos_yaw * y)
                 for x, y in ((x_min, -y_half), (x_max, -y_half), (x_max, y_half), (x_min, y_half)))


def _segment_distance(point: Point, start: Point, end: Point) -> float:
    dx, dy = end[0] - start[0], end[1] - start[1]
    length_sq = dx * dx + dy * dy
    weight = 0.0 if length_sq == 0 else max(0.0, min(1.0, ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / length_sq))
    return math.hypot(point[0] - start[0] - weight * dx, point[1] - start[1] - weight * dy)


def _edges(polygon: Sequence[Point]) -> list[tuple[Point, Point]]:
    return [(polygon[i], polygon[(i + 1) % len(polygon)]) for i in range(len(polygon))]


def polygon_gap_m(first: Sequence[Point], second: Sequence[Point]) -> float:
    """Distância entre dois polígonos convexos; negativa (profundidade de interpenetração) se eles se sobrepõem."""
    separation_m = -math.inf
    for start, end in _edges(first) + _edges(second):
        length = math.hypot(end[0] - start[0], end[1] - start[1])
        normal = ((end[1] - start[1]) / length, -(end[0] - start[0]) / length)
        projections = [[normal[0] * x + normal[1] * y for x, y in polygon] for polygon in (first, second)]
        separation_m = max(separation_m, min(projections[1]) - max(projections[0]), min(projections[0]) - max(projections[1]))
    if separation_m <= 0:
        return separation_m
    return min(_segment_distance(point, *edge) for polygon, other in ((first, second), (second, first))
               for point in polygon for edge in _edges(other))


def _disc_gap_m(polygon: Sequence[Point], disc: Disc) -> float:
    center = (disc.x_m, disc.y_m)
    edge_distance_m = min(_segment_distance(center, *edge) for edge in _edges(polygon))
    crosses = [(end[0] - start[0]) * (center[1] - start[1]) - (end[1] - start[1]) * (center[0] - start[0])
               for start, end in _edges(polygon)]
    inside = all(value >= 0 for value in crosses) or all(value <= 0 for value in crosses)
    return (-edge_distance_m if inside else edge_distance_m) - disc.radius_m


def clearance_m(polygon: Sequence[Point], arena: Arena) -> float:
    """Menor folga do `polygon` aos obstáculos e à borda da arena (negativa se encosta ou sai)."""
    bounds = arena.bounds
    gaps = [min(bounds.x_max_m - x, x - bounds.x_min_m, bounds.y_max_m - y, y - bounds.y_min_m) for x, y in polygon]
    gaps += [polygon_gap_m(polygon, box.corners) for box in arena.boxes]
    gaps += [_disc_gap_m(polygon, disc) for disc in arena.discs]
    return min(gaps)


def evaluate_ground_truth(trace: Sequence[PoseSample], events: Sequence[OdometryEvent], arena: Arena,
                          start_finish: Point, limits: GroundTruthLimits, wheelbase_m: float,
                          track_rear_m: float, track_front_m: float, wheel_radius_m: float) -> GroundTruthResult:
    final_x, final_y = rear_axle_xy(trace[-1], wheelbase_m)
    final_distance_m = math.hypot(final_x - start_finish[0], final_y - start_finish[1])
    errors = []
    for event in events:
        truth_x, truth_y = interpolated_rear_axle_xy(trace, event.t_s, wheelbase_m)
        errors.append((event.label, math.hypot(truth_x - event.x_m, truth_y - event.y_m)))
    min_clearance_m = min(clearance_m(footprint(sample, wheelbase_m, track_rear_m, track_front_m, wheel_radius_m), arena)
                          for sample in trace)
    failures = []
    if final_distance_m > limits.final_distance_m:
        failures.append(f"final_distance_m={final_distance_m:.3f} > {limits.final_distance_m}")
    failures += [f"odometry_error[{label}]={error:.3f} > {limits.odometry_error_m}"
                 for label, error in errors if error >= limits.odometry_error_m]
    if min_clearance_m <= limits.min_curb_clearance_m:
        failures.append(f"min_clearance_m={min_clearance_m:.3f} <= {limits.min_curb_clearance_m}")
    return GroundTruthResult(final_distance_m, tuple(errors), min_clearance_m, tuple(failures))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m robocar.gazebo_truth",
                                     description="Confere a pose real do Gazebo contra a largada, a odometria e o meio-fio.")
    parser.add_argument("--trace", type=Path, required=True, help="CSV de tools/gz_pose_trace.py")
    parser.add_argument("--log", type=Path, required=True, help="log da missão com os eventos")
    parser.add_argument("--world", type=Path, required=True, help="mundo SDF com as colisões da arena")
    parser.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_PATH)
    args = parser.parse_args(argv)
    vehicle = load_vehicle(CONFIG_DIR / "vehicle_sim.json")
    start = load_navigation(CONFIG_DIR / "navigation.json").start_finish
    limits = load_gazebo_scenario(args.scenario).ground_truth
    result = evaluate_ground_truth(
        read_pose_trace(args.trace), read_odometry_events(args.log.read_text(encoding="utf-8")),
        load_arena(args.world), (start.x_m, start.y_m), limits, vehicle.wheelbase_m, vehicle.track_width_rear_m,
        vehicle.track_width_front_m, vehicle.wheel_radius_m)
    print(f"DIAG ground_truth final_distance_m={result.final_distance_m:.3f} limit={limits.final_distance_m}")
    for label, error in result.odometry_errors_m:
        print(f"DIAG ground_truth odometry_error_m={error:.3f} at={label} limit={limits.odometry_error_m}")
    print(f"DIAG ground_truth min_curb_clearance_m={result.min_clearance_m:.3f} limit={limits.min_curb_clearance_m}")
    for failure in result.failures:
        print(f"DIAG ground_truth FAIL {failure}")
    print(f"DIAG ground_truth {'FAIL' if result.failures else 'OK'}")
    return EXIT_LIMIT_EXCEEDED if result.failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
