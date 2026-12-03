"""
circuit_navigator.py
====================
Gerenciador de Alto Nível de Missão e Navegação por Esquinas para a
Pista RoboCar Race 2026 (Categorias Master e Junior — Mini-Cidade 13,0 m x 9,0 m).

Geometria Oficial da Pista (13,0 m x 9,0 m):
  - Origem (0.0, 0.0) no centro da Rotatória "Fatec" (Ø 1,40 m).
  - Limites externos: X em [-6.50, +6.50] m (13,0 m), Y em [-4.50, +4.50] m (9,0 m).
  - 4 Quarteirões de 4,0 m x 2,0 m centrados em (±3.50, ±2.50) m.
  - Eixos centrais das ruas verticais (X):   [-6.00, -1.00, +1.00, +6.00] m.
  - Eixos centrais das ruas horizontais (Y): [-4.00, -1.10, +1.10, +4.00] m.
  - Largada/Chegada em (3.50, 4.00) m apontando para Oeste (-X, yaw = pi).
  - Semáforo a 1,00 m da largada; placas de trânsito a 0,40 m antes de cada esquina.

Waypoints Padrão (1 Waypoint por Esquina - Rota Master Figuras 9, 10 e 11):
  1. esquina_1_norte_central (-1.00,  4.00) -> Placa 1: Vire à esquerda
  2. esquina_2_fatec_nw      (-1.00,  1.10) -> Placa 2: Vire à esquerda
  3. esquina_3_leste_norte   ( 6.00,  1.10) -> Placa 3: Vire à direita
  4. esquina_4_leste_sul     ( 6.00, -1.10) -> Placa 4: Vire à direita
  5. esquina_5_oeste_sul     (-6.00, -1.10) -> Placa 5: Vire à direita
  6. esquina_6_noroeste      (-6.00,  4.00) -> Placa 6: Vire à direita
  7. largada_chegada         ( 3.50,  4.00) -> Linha de Chegada
"""

import math
from enum import Enum
from typing import Dict, List, Optional, Tuple


TRACK_WIDTH_X = 13.0
TRACK_HEIGHT_Y = 9.0

STREET_X_COLS = [-6.00, -1.00, 1.00, 6.00]
STREET_Y_ROWS = [-4.00, -1.10, 1.10, 4.00]

CITY_CORNERS: Dict[str, Tuple[float, float]] = {
    "esquina_nw":                (-6.00,  4.00),
    "esquina_norte_central_oes": (-1.00,  4.00),
    "esquina_norte_central_les": ( 1.00,  4.00),
    "esquina_ne":                ( 6.00,  4.00),
    "esquina_oeste_central_nor": (-6.00,  1.10),
    "esquina_fatec_nw":          (-1.00,  1.10),
    "esquina_fatec_ne":          ( 1.00,  1.10),
    "esquina_leste_central_nor": ( 6.00,  1.10),
    "esquina_oeste_central_sul": (-6.00, -1.10),
    "esquina_fatec_sw":          (-1.00, -1.10),
    "esquina_fatec_se":          ( 1.00, -1.10),
    "esquina_leste_central_sul": ( 6.00, -1.10),
    "esquina_sw":                (-6.00, -4.00),
    "esquina_sul_central_oes":   (-1.00, -4.00),
    "esquina_sul_central_les":   ( 1.00, -4.00),
    "esquina_se":                ( 6.00, -4.00),
    "largada_chegada":           ( 3.50,  4.00),
}

DEFAULT_MASTER_WAYPOINTS: List[Dict[str, float]] = [
    {"name": "esquina_1_norte_central", "x": -1.00, "y":  4.00},
    {"name": "esquina_2_fatec_nw",      "x": -1.00, "y":  1.10},
    {"name": "esquina_3_leste_norte",   "x":  6.00, "y":  1.10},
    {"name": "esquina_4_leste_sul",     "x":  6.00, "y": -1.10},
    {"name": "esquina_5_oeste_sul",     "x": -6.00, "y": -1.10},
    {"name": "esquina_6_noroeste",      "x": -6.00, "y":  4.00},
    {"name": "largada_chegada",         "x":  3.50, "y":  4.00},
]


class MissionState(Enum):
    PARADO = 0
    AGUARDANDO_SEMAFORO = 1  # Aguardando sinal verde na largada (100 cm)
    NAVEGANDO_ESQUINA = 2    # Seguindo eixo central da rua rumo à próxima esquina
    CONTORNANDO_ESQUINA = 3  # Realizando curva de 90° ou ajuste visual na esquina
    DWELLING = 4             # Parada temporária opcional (se dwell_time_s > 0)
    CIRCUITO_CONCLUIDO = 5   # Chegada alcançada


def normalize_angle(angle: float) -> float:
    """Normaliza ângulo para o intervalo [-pi, pi]."""
    return math.atan2(math.sin(angle), math.cos(angle))


def quantize_cardinal_direction(dx: float, dy: float) -> Tuple[int, int]:
    if abs(dx) >= abs(dy):
        return (1 if dx >= 0.0 else -1, 0)
    return (0, 1 if dy >= 0.0 else -1)


class CircuitNavigator:
    def __init__(self, config: dict):
        self.config = config

        # Waypoints por esquina da Mini-Cidade (13,0 m x 9,0 m)
        self.waypoints: List[Dict[str, float]] = list(
            config.get("waypoints", DEFAULT_MASTER_WAYPOINTS)
        )

        self.dwell_time_s = float(config.get("dwell_time_s", 0.0))
        self.loop = bool(config.get("loop", False))
        self.goal_tolerance_m = float(config.get("goal_tolerance_m", 0.18))
        self.corner_turn_radius_m = float(config.get("corner_turn_radius_m", 0.28))
        self.slowdown_radius_m = float(config.get("corner_slowdown_radius_m", 0.80))
        self.k_crosstrack = float(config.get("k_crosstrack", 1.2))
        self.kp_yaw = float(config.get("kp_yaw", 1.6))

        # Cinemática Ackermann da Margarete para integração estimada
        self.wheel_base_m = float(config.get("wheel_base_m", 0.148245))
        self.max_steer_rad = float(config.get("max_steering_angle_rad", 0.5236))
        self.speed_scale_mps = float(config.get("speed_scale_mps", 1.8))

        self.current_idx = 0
        self.state = MissionState.PARADO
        self.dwell_start: Optional[float] = None
        self.last_step_t: Optional[float] = None
        self.history: List[str] = []
        self.pending_sign: Optional[str] = None

        # Pose inicial na Largada/Chegada (3.50, 4.00) apontando para Oeste (-X -> pi)
        self.origin_x = float(config.get("origin_x", 3.50))
        self.origin_y = float(config.get("origin_y", 4.00))
        self.origin_yaw = float(config.get("origin_yaw", math.pi))

        self.est_x = self.origin_x
        self.est_y = self.origin_y
        self.est_yaw = self.origin_yaw

        # Início do segmento de rua atual (ancorado na esquina anterior)
        self.start_x = self.origin_x
        self.start_y = self.origin_y

    @property
    def current_waypoint(self) -> Dict[str, float]:
        if self.current_idx < len(self.waypoints):
            return self.waypoints[self.current_idx]
        return self.waypoints[-1]

    @property
    def current_base_name(self) -> str:
        return self.current_waypoint.get("name", f"esquina_{self.current_idx + 1}")

    def is_final_waypoint(self) -> bool:
        return (self.current_idx == len(self.waypoints) - 1) and (not self.loop)

    def distance_to_current_waypoint(self) -> float:
        wp = self.current_waypoint
        return math.hypot(wp["x"] - self.est_x, wp["y"] - self.est_y)

    def start(self):
        """Inicia ou reinicia o percurso na primeira esquina."""
        self.state = MissionState.NAVEGANDO_ESQUINA
        self.dwell_start = None
        self.last_step_t = None
        self.start_x = self.est_x
        self.start_y = self.est_y
        print(
            f"[MINICIDADE 13x9m] Largada autorizada! Rumo à Esquina "
            f"{self.current_idx + 1}/{len(self.waypoints)}: {self.current_base_name}"
        )

    def stop(self):
        """Para imediatamente a missão."""
        self.state = MissionState.PARADO
        self.dwell_start = None
        self.last_step_t = None

    def apply_traffic_sign(self, sign_cmd: str):
        """Registra uma placa de trânsito (Frente, Esquerda, Direita) para a esquina atual."""
        self.pending_sign = sign_cmd.strip().upper()
        print(f"[PLACA] Sinalização '{self.pending_sign}' registrada para a esquina {self.current_base_name}!")

    def _resolve_sign_next_corner(self, corner_x: float, corner_y: float) -> Optional[Dict[str, float]]:
        if not self.pending_sign:
            return None
        in_dx = corner_x - self.start_x
        in_dy = corner_y - self.start_y
        dir_x, dir_y = quantize_cardinal_direction(in_dx, in_dy)

        cmd = self.pending_sign
        self.pending_sign = None

        fwd = (dir_x, dir_y)
        left = (-dir_y, dir_x)
        right = (dir_y, -dir_x)

        if cmd in ("SIGA_EM_FRENTE", "FRENTE", "FORWARD"):
            candidates = [fwd]
        elif cmd in ("VIRE_ESQUERDA", "ESQUERDA", "LEFT"):
            candidates = [left]
        elif cmd in ("VIRE_DIREITA", "DIREITA", "RIGHT"):
            candidates = [right]
        elif cmd in ("PROIBIDO_ESQUERDA", "NO_LEFT"):
            candidates = [fwd, right]
        elif cmd in ("PROIBIDO_DIREITA", "NO_RIGHT"):
            candidates = [fwd, left]
        elif cmd in ("PROIBIDO_FRENTE", "NO_FORWARD"):
            candidates = [right, left]
        else:
            return None

        ix = min(range(len(STREET_X_COLS)), key=lambda i: abs(STREET_X_COLS[i] - corner_x))
        iy = min(range(len(STREET_Y_COLS := STREET_Y_ROWS)), key=lambda i: abs(STREET_Y_COLS[i] - corner_y))

        for vx, vy in candidates:
            nix, niy = ix + vx, iy + vy
            if 0 <= nix < len(STREET_X_COLS) and 0 <= niy < len(STREET_Y_ROWS):
                nx, ny = STREET_X_COLS[nix], STREET_Y_ROWS[niy]
                c_name = f"esquina_({nx:.1f},{ny:.1f})"
                for name, (cx, cy) in CITY_CORNERS.items():
                    if math.hypot(cx - nx, cy - ny) < 0.05 and name != "largada_chegada":
                        c_name = name
                        break
                return {"name": c_name, "x": nx, "y": ny}
        return None

    def advance_to_next_base(self):
        """Contorna a esquina atual e avança o ponteiro para a próxima esquina."""
        wp = self.current_waypoint
        esquina_nome = self.current_base_name
        self.history.append(esquina_nome)
        print(f"[MINICIDADE] Esquina {self.current_idx + 1} ({esquina_nome}) contornada!")

        # Se houve comando de placa antes da esquina, atualiza a próxima esquina no grafo
        next_from_sign = self._resolve_sign_next_corner(wp["x"], wp["y"])
        if next_from_sign is not None:
            if self.current_idx + 1 < len(self.waypoints):
                self.waypoints[self.current_idx + 1] = next_from_sign
            else:
                self.waypoints.append(next_from_sign)
            print(
                f"[PLACA -> ROTA] Próxima esquina atualizada para: "
                f"{next_from_sign['name']} ({next_from_sign['x']:.2f}, {next_from_sign['y']:.2f})"
            )

        # Ancora o início da nova reta exatamente na esquina contornada
        self.start_x = float(wp["x"])
        self.start_y = float(wp["y"])

        self.current_idx += 1
        if self.current_idx >= len(self.waypoints):
            if self.loop:
                self.current_idx = 0
                self.state = MissionState.NAVEGANDO_ESQUINA
                print(f"[MINICIDADE] Nova volta iniciada -> Esquina 1 ({self.current_base_name}).")
            else:
                self.state = MissionState.CIRCUITO_CONCLUIDO
                print("[MINICIDADE] CHEGADA ALCANÇADA! VOLTA CONCLUÍDA COM SUCESSO!")
        else:
            self.state = MissionState.NAVEGANDO_ESQUINA
            nxt = self.current_waypoint
            print(
                f"[MINICIDADE] Próxima esquina {self.current_idx + 1}/{len(self.waypoints)}: "
                f"{self.current_base_name} em ({nxt['x']:.2f}, {nxt['y']:.2f})."
            )

    def update_odometry(self, delta_dist: float, current_yaw: Optional[float] = None):
        """Atualiza a estimativa de posição (x, y, yaw) na pista de 13m x 9m."""
        if current_yaw is not None:
            self.est_yaw = normalize_angle(current_yaw)
        self.est_x += delta_dist * math.cos(self.est_yaw)
        self.est_y += delta_dist * math.sin(self.est_yaw)

    def _integrate_motion(self, throttle: float, steering: float, dt: float):
        """Integra cinemática bicicleta Ackermann quando encoders externos não são fornecidos."""
        if dt <= 0.0 or dt > 0.5 or throttle <= 0.001:
            return
        v_est = throttle * self.speed_scale_mps
        delta = steering * self.max_steer_rad
        omega = (v_est / self.wheel_base_m) * math.tan(delta)
        self.est_yaw = normalize_angle(self.est_yaw + omega * dt)
        self.est_x += v_est * math.cos(self.est_yaw) * dt
        self.est_y += v_est * math.sin(self.est_yaw) * dt

    def compute_waypoint_guidance(self) -> Tuple[float, float]:
        """
        Calcula throttle e steering usando Stanley Cross-Track no eixo da rua +
        redução automática de velocidade para curvas de 90° nas esquinas.
        """
        wp = self.current_waypoint
        gx, gy = float(wp["x"]), float(wp["y"])
        dx = gx - self.est_x
        dy = gy - self.est_y
        dist = math.hypot(dx, dy)

        seg_dx = gx - self.start_x
        seg_dy = gy - self.start_y
        seg_len = math.hypot(seg_dx, seg_dy)

        if seg_len > 0.25 and dist > 0.20:
            theta_path = math.atan2(seg_dy, seg_dx)
            rx = self.est_x - self.start_x
            ry = self.est_y - self.start_y
            e_lat = -rx * math.sin(theta_path) + ry * math.cos(theta_path)
            cross_corr = math.atan2(-self.k_crosstrack * e_lat, 0.25)
            target_heading = normalize_angle(theta_path + cross_corr)
        else:
            target_heading = math.atan2(dy, dx)

        heading_error = normalize_angle(target_heading - self.est_yaw)
        steering = max(-1.0, min(1.0, heading_error * self.kp_yaw))

        max_th = float(self.config.get("max_throttle", 0.18))
        corner_th = float(self.config.get("corner_throttle", max_th * 0.65))

        if abs(heading_error) > math.radians(25.0) or dist < self.slowdown_radius_m:
            throttle = corner_th
        else:
            throttle = max_th

        return throttle, steering

    def step(
        self,
        visual_state: str,
        visual_throttle: float,
        visual_steering: float,
        now: float,
        target_detected: bool,
    ) -> Tuple[str, float, float]:
        """Executa um ciclo da máquina de estados de navegação por esquinas."""
        dt = (now - self.last_step_t) if self.last_step_t is not None else 0.0
        self.last_step_t = now

        if self.state == MissionState.PARADO:
            return "PARADO", 0.0, 0.0

        if self.state == MissionState.CIRCUITO_CONCLUIDO:
            return "CIRCUITO_CONCLUIDO", 0.0, 0.0

        # 1. Estado DWELLING opcional (se dwell_time_s > 0)
        if self.state == MissionState.DWELLING:
            if self.dwell_start is None:
                self.dwell_start = now
            tempo_decorrido = now - self.dwell_start
            if tempo_decorrido >= self.dwell_time_s:
                self.advance_to_next_base()
                self.dwell_start = None
                return "ESQUINA_CONCLUIDA", 0.0, 0.0
            tempo_restante = self.dwell_time_s - tempo_decorrido
            return f"DWELLING ({tempo_restante:.1f}s)", 0.0, 0.0

        # 2. Verifica distância até a esquina ativa
        dist = self.distance_to_current_waypoint()
        active_tol = self.goal_tolerance_m if self.is_final_waypoint() else self.corner_turn_radius_m

        if dist <= active_tol or visual_state == "CONCLUIDO":
            if self.dwell_time_s > 0.0:
                self.state = MissionState.DWELLING
                self.dwell_start = now
                return f"DWELLING ({self.dwell_time_s:.1f}s)", 0.0, 0.0
            self.advance_to_next_base()
            if self.state == MissionState.CIRCUITO_CONCLUIDO:
                return "CIRCUITO_CONCLUIDO", 0.0, 0.0

        # 3. Se uma referência visual na esquina foi detectada e confirmada
        if target_detected and visual_state == "APROXIMANDO":
            self.state = MissionState.CONTORNANDO_ESQUINA
            self._integrate_motion(visual_throttle, visual_steering, dt)
            return f"ESQUINA_{self.current_idx + 1}_VISUAL", visual_throttle, visual_steering

        # 4. Navegação guiada por waypoints de esquina (Stanley + PID na pista 13m x 9m)
        self.state = MissionState.NAVEGANDO_ESQUINA
        wp_throttle, wp_steering = self.compute_waypoint_guidance()
        self._integrate_motion(wp_throttle, wp_steering, dt)
        return f"RUMO_ESQUINA_{self.current_idx + 1} ({dist:.2f}m)", wp_throttle, wp_steering
