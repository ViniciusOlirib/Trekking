# TASKS.md: Cycle 2, Contrato I2C, backends, odometria e interfaces padronizadas

| | |
|---|---|
| Status | CLOSED |
| Milestone | M2: contrato e backends (PROJECT.md seção 7) |
| Planned | 2026-12-03 |
| Revision | 3 |
| Coder | Claude Code subagent, Claude Sonnet 5.5, thinking medium |
| Aide | Claude Code subagent, Claude Haiku 5.5, thinking low |

## 1. Brief

- **What:**
  - codec binário do contrato `PROJECT.md` 6.1;
  - interfaces `RobotBackend` e `CameraSource`;
  - `Esp32I2cBackend` (I2C real) e `MockEsp32Backend`: o mesmo backend, mas falando com um ESP32 simulado byte a byte, com CRC, `seq`, flags, watchdog de 250 ms e ticks gerados pela cinemática Ackermann;
  - `RealSenseCamera`;
  - odometria por encoders;
  - semáforo, placas e navegador com interfaces tipadas e parâmetros em config;
  - malha do navegador fechada pela odometria.
- **Why now:** é o maior risco do projeto (o contrato com o hardware) e o pré-requisito da FSM (C3).
- **Result:**
  - um teste offline em malha fechada leva o carro da largada até a esquina 1 e, com uma placa "esquerda", para a esquina seguinte;
  - o carro faz isso só com os bytes reais do protocolo;
  - o firmware continua intocado.
- **Decisions requested:** None. Aprovado pelo humano em 2026-12-03 com D9–D11 recomendadas e 4 travas técnicas (T1–T4, seção 5.11).

## 2. Acceptance criteria

- **A1.** `cd robocar && .venv/bin/python -m pytest -q` passa sem câmera, sem `/dev/i2c*` e sem `/dev/tty*`. Os 17 testes do C1 continuam (adaptados só nos nomes renomeados, ver 5.6) e os novos de 5.10 entram.
- **A2.** `cd robocar && .venv/bin/python -m ruff check src tests`: zero problemas.
- **A3.** Codec: comando com exatamente 11 B e status com exatamente 13 B, little-endian. O CRC-8/SMBUS dá `0xF4` para `b"123456789"`. Pacotes com CRC errado, registrador errado, tamanho errado ou float não finito são rejeitados com exceção específica.
- **A4.** Mock: o watchdog não dispara com 0,24 s sem comando e dispara com 0,26 s (zera atuadores, `flags.bit1`, modo `STOP_ESTOP`). CRC inválido acende `bit3` e o comando é ignorado. Os ticks seguem `v/(2π·r)·ticks_per_rev` em linha reta, com wrap-around `int32`.
- **A5.** `Esp32I2cBackend` sobre barramento falso:
  - envia os bytes exatos esperados;
  - `stop()` envia modo 0;
  - o modo de bancada 1 converte `(v, δ)` em rad/s das rodas traseiras;
  - 3 CRCs ruins seguidos, ou `seq` parado por mais de `link_timeout_s`, levantam `LinkLostError`;
  - comando acima dos limites do veículo levanta `ValueError`.
- **A6.** Odometria: em linha reta, `Δx = r·Δθ`; em arco, a taxa de yaw é `v·tan δ / L`, com tolerância numérica declarada no teste. Atravessar `2³¹` ticks não gera salto.
- **A7.** Teste de malha fechada (A-Brief) passa a 50 Hz com relógio simulado.
- **A8.** Configs: `bridge.json`, `camera.json`, `traffic_light.json`, `navigation.json` e `vision.json` carregam. O `vehicle.json` real levanta `ConfigError` citando `max_speed_m_s`, `max_wheel_rad_s` e `encoder_ticks_per_rev`, enquanto o humano não os preenche.
- **A9.** `git -C firmware/trekking-firmware-ESP32 status --short` vazio em `4d5b183`. Hashes dos pesos iguais ao manifesto.

## 3. Context

- **Advances:** M2 inteiro.
- **Invariants at stake:**
  - **I1:** só `bridge/esp32_i2c.py` importa `smbus2`, e nada abre serial. Verificado em `test_layout.py`.
  - **I3:** firmware e pesos intocados.
  - **I4:** o `Esp32I2cBackend` com barramento real só é construído por `SmbusI2cBus`, que nenhum teste instancia; os testes usam barramento falso ou o mock.
  - **I5:** tudo em config, nenhum literal físico no código.
- **LATER items addressed:** L-001 (inteiro), L-007.
- **Memory to read:** `memory/contracts/firmware-vs-contrato-i2c.md`, `memory/build/torch-cpu-e-testes.md`.
- **Skills to read:** `skills/writing.md` (atualização do `robocar/README.md`).
- **Existing code to follow:**
  - `robocar/src/robocar/signs/detector.py`: dataclasses congeladas e validação na fronteira;
  - `robocar/tests/test_traffic_light.py`: quadros sintéticos;
  - `PROJECT.md` 6.1: fonte da verdade do contrato.

## 4. Scope

**Create:**

- `src/robocar/settings.py`: carga e validação tipada de todos os `config/*.json`.
- `src/robocar/kinematics.py`: Ackermann `(v, δ)` ↔ rad/s das rodas traseiras.
- `src/robocar/odometry.py`: ticks → `Pose`.
- `src/robocar/bridge/__init__.py`, `protocol.py` (codec), `backend.py` (interfaces e tipos), `esp32_i2c.py` (backend e `SmbusI2cBus`), `mock_esp32.py` (dispositivo simulado e `MockEsp32Backend`).
- `src/robocar/camera/__init__.py`, `source.py` (`Frame`, `CameraSource`, `FrameSequenceCamera`, `median_depth_m`), `realsense.py`.
- `src/robocar/traffic_light_cli.py`: interface de webcam extraída do `traffic_light.py`.
- `config/bridge.json`, `config/camera.json`, `config/traffic_light.json`.
- `requirements-dev.txt`: `pytest==9.2.0`, `ruff==0.17.6`.
- Testes: `tests/test_protocol.py`, `test_settings.py`, `test_kinematics.py`, `test_odometry.py`, `test_esp32_backend.py`, `test_mock_esp32.py`, `test_camera.py`, `test_navigation.py`, `test_closed_loop.py`.

**Modify:**

- `src/robocar/traffic_light.py`: núcleo tipado, config, relógio injetado e logging (5.6).
- `src/robocar/signs/detector.py`, `factory.py`, `cli.py`, `__init__.py`: `Route` e config tipada (5.7).
- `src/robocar/navigation.py`: pose externa, saída `DriveCommand`, placas por `Route` com prioridade em config (5.8).
- `config/navigation.json`: velocidades em m/s e prioridade (5.8, D10).
- `requirements.txt`: `numpy==2.5.5`, `opencv-python==5.1.0.95`, `smbus2==0.6.1` (L-007, D9).
- `pyproject.toml`: `[tool.ruff]` com `line-length = 110` e `target-version = "py312"`, regras padrão.
- `tests/test_traffic_light.py`, `tests/test_layout.py`: novos nomes e novas regras de import.
- `robocar/README.md`: instalação com `requirements-dev.txt`, lint e a mudança no CLI do semáforo.

**Excluded:**

- Mission Manager e FSM, janela de leitura da placa, fim de percurso: L-002 (C3).
- Laço de 50 Hz em tempo real, threads, `__main__`: C3/C4.
- `GazeboBackend`: L-005.
- Firmware: L-004.
- Validar `RealSenseCamera` com hardware: checklist de pista (L-003).

## 5. Design

**5.1 Mapa de módulos e dependências**

```mermaid
flowchart LR
  settings["settings.py<br/>configs tipadas"]
  kin["kinematics.py"]
  odo["odometry.py"]
  proto["bridge/protocol.py<br/>codec 11 B / 13 B"]
  be["bridge/backend.py<br/>RobotBackend, DriveCommand, RobotStatus"]
  esp["bridge/esp32_i2c.py<br/>Esp32I2cBackend, SmbusI2cBus"]
  mock["bridge/mock_esp32.py<br/>MockEsp32Device, MockEsp32Backend"]
  cam["camera/source.py<br/>CameraSource, Frame"]
  rs["camera/realsense.py"]
  tl["traffic_light.py"]
  sg["signs/"]
  nav["navigation.py"]
  esp --> proto & be & kin & settings
  mock --> proto & kin & esp
  odo --> kin & settings
  nav --> be & sg & settings
  rs --> cam
  tl --> settings
```

Regras checáveis no diff:
- `traffic_light`, `signs`, `navigation`, `odometry` e `kinematics` não importam `bridge.esp32_i2c`, `bridge.mock_esp32`, `camera.realsense`, `smbus2` nem `pyrealsense2`.
- `navigation` importa de `bridge.backend` só os tipos (`DriveCommand`).

**5.2 `settings.py`**

- Cada arquivo vira um `@dataclass(frozen=True)`: `VehicleConfig`, `BridgeConfig`, `CameraConfig`, `TrafficLightConfig`, `NavigationConfig`, `VisionConfig`.
- A carga é feita por `load_<nome>(path: Path) -> <Nome>Config`. `CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"`.
- Erros: `ConfigError(ValueError)` para chave ausente, chave desconhecida, tipo errado, valor fora de faixa ou placeholder `null`. A mensagem cita o arquivo, a chave e, se houver, o texto `todo`.
- `vehicle.json` mantém o formato `{"value", "todo"}`. `VehicleConfig` exige todos os campos não nulos: `wheel_radius_m`, `wheelbase_m`, `track_width_rear_m`, `track_width_front_m`, `max_steer_rad`, `max_speed_m_s`, `max_wheel_rad_s`, `encoder_ticks_per_rev: int`.
- Os testes usam um `VehicleConfig` de fixture (`tests/conftest.py`) com os valores do URDF, `max_speed_m_s=1.0`, `max_wheel_rad_s=40.0` e `encoder_ticks_per_rev=1000`. Esses valores são de teste e não entram em `config/`.

| Arquivo | Chaves (valor proposto) | Origem |
|---|---|---|
| `bridge.json` | `i2c_bus_path` (`"/dev/i2c-1"`), `i2c_address` (`"0x42"`), `command_rate_hz` (50), `link_timeout_s` (0.25), `max_consecutive_crc_errors` (3), `drive_mode` (`"ACKERMANN_V_STEER"`), `esp32_watchdog_timeout_s` (0.25, usado pelo mock) | PROJECT 6.1, D8 |
| `camera.json` | `width_px` (640), `height_px` (480), `fps` (30), `enable_depth` (true), `frame_timeout_s` (0.25), `depth_box_center_fraction` (0.5), `min_valid_depth_pixels` (20) (T4) | `vision.json` `image_size`, `robot.json` `camera_timeout` |
| `traffic_light.json` | `require_full_sequence` (true); `confirm_frames` `{red: 5, yellow: 1, green: 3}`; `transition_timeout_s` (30.0); `hsv_ranges` (faixas atuais); `morph_kernel_px` (5); `min_area_px2` (150); `min_circularity` (0.65); `aspect_ratio` `[0.70, 1.40]`; `tracking_tolerance_factor` (0.75); `tracking_min_tolerance_px` (8); `tracking_diameter_ratio` `[0.6, 1.6]`; `below_min_dx_px` (15); `below_diameter_ratio` `[0.4, 2.5]`; `below_spacing_diameters` `[0.6, 6.0]`; e o restante dos literais de `candidato_abaixo` com o mesmo critério | `detector_semaforo.py`, valores idênticos |
| `navigation.json` | ver 5.8 | |

**5.3 `bridge/protocol.py` (codec puro)**

```python
COMMAND_REGISTER = 0x10; STATUS_REGISTER = 0x01; COMMAND_SIZE_BYTES = 11; STATUS_SIZE_BYTES = 13
class DriveMode(IntEnum): STOP_ESTOP = 0; VELOCITY_DIFF_RAD_S = 1; ACKERMANN_V_STEER = 2; OPEN_LOOP_PWM = 3
class StatusFlags(IntFlag): MOTOR_ENABLED = 1; WATCHDOG_TRIPPED = 2; ESTOP_ACTIVE = 4; CRC_ERROR_LAST_RX = 8; ENCODER_FAULT = 16
@dataclass(frozen=True) class CommandPacket: mode: DriveMode; a: float; b: float
@dataclass(frozen=True) class StatusPacket: seq: int; flags: StatusFlags; enc_left_ticks: int; enc_right_ticks: int
class ProtocolError(ValueError); class CrcMismatchError(ProtocolError)
def crc8_smbus(data: bytes) -> int
def encode_command(packet: CommandPacket) -> bytes        # struct "<BBff" + crc
def decode_command(raw: bytes) -> CommandPacket           # usado pelo mock
def encode_status(packet: StatusPacket) -> bytes          # usado pelo mock; struct "<BBHii" + crc
def decode_status(raw: bytes) -> StatusPacket
```

- O CRC cobre todos os bytes anteriores a ele.
- `decode_*` valida tamanho, registrador e CRC. `encode_command` rejeita `a`/`b` não finitos.
- `decode_status` mascara bits reservados ≠ 0 com `ProtocolError`.

**5.4 `bridge/backend.py`, `esp32_i2c.py`, `mock_esp32.py`**

```python
@dataclass(frozen=True) class DriveCommand: speed_m_s: float; steer_rad: float
@dataclass(frozen=True) class RobotStatus: seq: int; flags: StatusFlags; enc_left_ticks: int; enc_right_ticks: int; stamp_s: float
class LinkLostError(RuntimeError)
class RobotBackend(Protocol):
    def send(self, command: DriveCommand) -> None: ...
    def stop(self) -> None: ...
    def read_status(self) -> RobotStatus: ...
    def close(self) -> None: ...
class I2cBus(Protocol):
    def write(self, address: int, data: bytes) -> None: ...
    def write_read(self, address: int, data: bytes, read_size: int) -> bytes: ...
    def close(self) -> None: ...
```

`Esp32I2cBackend(bus: I2cBus, bridge: BridgeConfig, vehicle: VehicleConfig, clock: Callable[[], float])`:
- **`send`:** valida `|speed| ≤ max_speed_m_s` e `|steer| ≤ max_steer_rad`; fora disso, `ValueError`.
  - Modo 2: `a = speed`, `b = steer`.
  - Modo 1: `a, b = kinematics.rear_wheel_speeds_rad_s(...)`, validados contra `max_wheel_rad_s`.
  - Em seguida, `bus.write(address, encode_command(...))`.
- **`stop`:** envia modo 0 com zeros.
- **`read_status`:** `write_read(address, bytes([0x01]), 13)` e depois `decode_status`.
  - CRC errado conta; ao chegar a `max_consecutive_crc_errors`, levanta `LinkLostError`. Um status válido zera o contador.
  - Se `seq` não mudou por mais de `link_timeout_s` (pelo `clock`), levanta `LinkLostError`.
  - Retorna `RobotStatus` com `stamp_s = clock()`. Flags de watchdog e e-stop são repassadas; quem decide é a FSM (C3).
- **`command_period_s`:** propriedade igual a `1 / command_rate_hz`. O backend não tem thread; o laço é do C3.

`SmbusI2cBus(path: str)`:
- importa `smbus2` dentro do `__init__`;
- abre o barramento pelo número extraído de `path`;
- `write` usa `i2c_rdwr(i2c_msg.write(...))`;
- `write_read` usa `i2c_rdwr(write, read)` (repeated start).

`MockEsp32Device(bridge, vehicle, clock)` implementa `I2cBus` em bytes:
- **Escrita em `0x10`:** decodifica. Com CRC ruim, liga `CRC_ERROR_LAST_RX` e ignora. Com CRC válido, guarda o comando e `last_valid_s`.
- **`advance(dt_s)`:** se `clock() - last_valid_s > esp32_watchdog_timeout_s`, passa a `STOP_ESTOP` com zeros e `WATCHDOG_TRIPPED` (limpo no próximo comando válido).
  - Senão, no modo 2, calcula as rodas por `kinematics` e soma `round(ω·dt·ticks_per_rev/2π)` com acumulador fracionário.
  - O wrap-around é em `int32`. Incrementa `seq` mod 256. `MOTOR_ENABLED` quando o modo é 1 ou 2.
- **`write_read(0x01)`:** devolve `encode_status(...)`.
- **Injeção de falhas para teste:** `corrupt_next_status()` e `freeze_seq()`.

`MockEsp32Backend(bridge, vehicle, clock) -> Esp32I2cBackend` cria um `MockEsp32Device` e devolve o backend real sobre ele, exposto em `.device`.

**5.5 `kinematics.py`, `odometry.py`, `camera/`**

- **`kinematics.py`:**
  - `rear_wheel_speeds_rad_s(speed_m_s, steer_rad, vehicle) -> tuple[float, float]` = `v/r · (1 ∓ (track_rear/2)·tan δ / L)`;
  - `body_motion_from_rear_wheels(left_rad, right_rad, vehicle) -> tuple[float, float]` = `(r(ωL+ωR)/2, r(ωR−ωL)/track_rear)`.
- **`odometry.py`:**
  - `Pose(x_m, y_m, yaw_rad)`;
  - `WheelOdometry(vehicle, initial_pose)`, com `update(enc_left_ticks, enc_right_ticks) -> Pose`:
    - a primeira chamada só registra;
    - delta com wrap: `((new − old + 2³¹) mod 2³²) − 2³¹`;
    - integração no ponto médio;
  - `reset(pose)`.
  - A interface aceita fusão futura com IMU por um novo método. Nada de IMU agora.
- **`camera/source.py`:**
  - `Frame(bgr: np.ndarray, depth_m: np.ndarray | None, stamp_s: float)`;
  - `CameraSource(Protocol)`: `read() -> Frame` e `close()`;
  - `CameraUnavailableError`, `CameraTimeoutError`;
  - `FrameSequenceCamera(frames)` para testes;
  - `median_depth_m(frame, box) -> float | None`: mediana dos pixels > 0 dentro da caixa; `None` sem profundidade.
- **`camera/realsense.py`:** `RealSenseCamera(config: CameraConfig, clock)`.
  - Importa `pyrealsense2` no `__init__`. Com `ImportError`, levanta `CameraUnavailableError` dizendo que o pacote não está instalado e que a máquina de desenvolvimento deve usar `FrameSequenceCamera`.
  - Configura cor BGR8 e profundidade Z16 alinhada à cor, convertendo para metros com `depth_scale`.
  - `wait_for_frames(timeout_ms)` estoura com `CameraTimeoutError`.
  - "Fallback gracioso" aqui significa erro claro e acionável, não troca silenciosa de câmera (AGENT 1.3).

**5.6 `traffic_light.py` (padronização sem mudar a lógica)**

- **Núcleo:**
  - `LampColor(Enum)` e `StartPhase(Enum)`: `WAITING_RED`, `WAITING_YELLOW`, `WAITING_GREEN`, `START_AUTHORIZED`;
  - `Region` (frozen: `center_px`, `diameter_px`, `bbox_px`, `area_px2`);
  - `detect_regions(hsv, color, config) -> list[Region]`;
  - os helpers de rastreio e "abaixo", com os literais vindos de `config`;
  - `StartLightFsm(config)`, com `reset(now_s)` e `update(detections, now_s) -> StartLightState(phase, start_authorized, selected_region)`;
  - `TrafficLightDetector(config)`, com `update(bgr, now_s) -> StartLightState` (faz HSV, detecta as 3 cores e chama a FSM).
- **Comportamento:**
  - Com `require_full_sequence = true`, é idêntico ao atual: os mesmos contadores, a mesma geometria e o mesmo timeout, agora com relógio injetado em vez de `time.monotonic()`.
  - Com `require_full_sequence = false`, `confirm_frames.green` quadros verdes consecutivos e estáveis em posição autorizam a partir de qualquer fase.
- `print` vira `logging.getLogger(__name__)`, com transições em INFO e diagnósticos em DEBUG, sem o limitador de 1 s.
- A UI de webcam (`main`, desenho e teclas R/Q) vai para `traffic_light_cli.py`, que usa a câmera via `cv2.VideoCapture` como hoje e lê `config/traffic_light.json`. Executa com `python -m robocar.traffic_light_cli`.

**5.7 `signs/`**

- `class Route(str, Enum)`: `RIGHT="right"`, `LEFT="left"`, `STRAIGHT="straight"`, `NO_RIGHT="no_right"`, `NO_LEFT="no_left"`, `NO_STRAIGHT="no_straight"`. Os valores de `LABEL_TO_ROUTE` passam a ser `Route`.
- `SignObservation`: o campo `label: Optional[str]` vira `route: Optional[Route]`. Os outros campos ficam (`score`, `reason`, `detections`, `selected_box`). `diagnostics()` continua serializável em JSON.
- `build_sign_detector(config: VisionConfig, project_dir: Path)`. O CLI carrega por `settings.load_vision`.
- A lógica de seleção e a inferência não mudam.

**5.8 `navigation.py`**

`CircuitNavigator(config: NavigationConfig, vehicle: VehicleConfig)`:
- `start(pose: Pose)`;
- `stop()`;
- `set_sign(route: Route) -> Corner` resolve já a próxima esquina a partir da esquina-alvo atual e da direção de chegada, com a mesma regra do grid de `_resolve_sign_next_corner`:
  - placas `RIGHT`, `LEFT` e `STRAIGHT` escolhem a saída única;
  - placas `NO_*` percorrem `prohibition_priority` (config, padrão `["straight", "right", "left"]`) pulando a direção proibida;
  - sem saída válida no grid, levanta `NoValidExitError` (a FSM do C3 decide);
- `update(pose: Pose) -> NavigationStep(state: NavState, command: DriveCommand, target: Corner, distance_to_target_m: float)`;
- `NavState`: `IDLE`, `DRIVING`, `CORNER_REACHED`, `FINISHED`.

Guiamento idêntico ao atual (Stanley sobre o segmento + `kp_yaw`), com saída física:
- `steer_rad = max_steer_rad · clamp(kp_yaw · erro, −1, 1)`;
- `speed = corner_speed_m_s` se `|erro| > corner_heading_error_rad` ou `dist < corner_slowdown_radius_m`, senão `cruise_speed_m_s`.

Saem do navegador:
- o dead-reckoning interno (`_integrate_motion`, `est_*`, `update_odometry`);
- o ramo de cones (`visual_state`, `target_detected`);
- o `dwell_time_s` (D11);
- os `print`.

Literais que viram config: `k_crosstrack` (1.2), `kp_yaw` (1.6), `cross_track_lookahead_m` (0.25), `min_segment_length_m` (0.25), `heading_mode_distance_m` (0.20), `corner_heading_error_rad` (0.436 = 25°), além de `street_x_m`, `street_y_m` e `start_finish` (`PROJECT.md` 6.3).

`navigation.json`:
- `max_throttle` e `corner_throttle` saem;
- entram `cruise_speed_m_s: 0.45` e `corner_speed_m_s: 0.29` (D10);
- entra `prohibition_priority`.

**5.9 Decisões pedidas ao humano**

| ID | Pergunta | Opções | Recomendação |
|---|---|---|---|
| D9 | Biblioteca I2C na RPi5 | (a) `smbus2==0.6.1` (Python puro, MIT, faz repeated start com `i2c_rdwr`) · (b) `fcntl`/`ioctl` `I2C_RDWR` só com a biblioteca padrão, via `ctypes` | **(a)**: menos código de baixo nível a testar; o import fica isolado em `esp32_i2c.py` |
| D10 | Velocidades do navegador em m/s (antes eram throttle sem unidade) | (a) `cruise = 0.45`, `corner = 0.29`, derivadas de `throttle × speed_scale_mps = 1.8` do código antigo · (b) você informa outros valores | **(a)**; ambas ficam abaixo de `max_speed_m_s` quando ele for preenchido, e isso é validado na carga |
| D11 | Retirar do navegador o ramo de cones (`visual_state`) e o `dwell_time_s` (0 na config) | sim · manter | **sim**: o pipeline de cones está na quarentena e o `dwell` nunca é usado |

Decisões do planner (registradas, sem pedir aprovação):
- API pública em inglês (o código de placas já é);
- relógio injetado em todo o núcleo;
- sem threads neste ciclo;
- `MockEsp32Backend` reaproveita o backend real sobre um dispositivo simulado, para exercitar os bytes reais;
- `ruff` com as regras padrão.

**5.10 Plano de testes (todos offline e determinísticos)**

| Arquivo | O que prova |
|---|---|
| `test_protocol.py` | Valor de checagem do CRC (`0xF4`); 11 B e 13 B; layout comparado byte a byte com `struct.pack("<BBff")`/`("<BBHii")`; ida e volta; CRC, registrador e tamanho errados levantam erro; NaN/inf rejeitados; bits reservados rejeitados; `int32` nos extremos |
| `test_settings.py` | Configs reais carregam; `vehicle.json` real levanta `ConfigError` com as 3 chaves TODO; chave extra, tipo errado e valor negativo são rejeitados |
| `test_kinematics.py` | Ida e volta `(v, δ)` → rodas → `(v, ω)`; em reta as rodas são iguais; o sinal das rodas na curva à esquerda está correto |
| `test_odometry.py` | Reta, arco (`ω = v·tan δ/L`), wrap de 2³¹, primeira leitura sem salto |
| `test_mock_esp32.py` | Watchdog 0,24 s vs. 0,26 s; flags; CRC ruim ignorado com `bit3`; ticks esperados em 1 s a 0,5 m/s; `seq` mod 256; wrap |
| `test_esp32_backend.py` | Bytes exatos no barramento falso; modo 1; `stop()`; 3 CRCs ruins → `LinkLostError` (2 não); `seq` congelado > 0,25 s → `LinkLostError`; limites → `ValueError` |
| `test_camera.py` | `RealSenseCamera` sem `pyrealsense2` → `CameraUnavailableError` (import bloqueado via `monkeypatch` de `sys.modules`); `FrameSequenceCamera`; `median_depth_m` com e sem profundidade |
| `test_traffic_light.py` | Os 4 testes do C1 com os nomes novos; os valores de `traffic_light.json` são iguais às constantes antigas; o timeout de 30 s reinicia (relógio injetado); com `require_full_sequence = false`, o verde sozinho autoriza |
| `test_signs_runtime.py`, `test_sign_manifest.py` | Os mesmos do C1, agora com `route` |
| `test_navigation.py` | Resolução de placa nas 6 rotas, em esquina interna e de borda; prioridade de proibição; `NoValidExitError`; `steer` saturado em `max_steer_rad`; desaceleração na esquina |
| `test_closed_loop.py` | Laço de 50 Hz com relógio simulado: navegador → `MockEsp32Backend.send` → `device.advance(0.02)` → `read_status` → odometria → navegador. Da largada (3,5; 4,0; π), atinge `esquina_1` (−1,0; 4,0) em menos de 20 s simulados; com `set_sign(Route.LEFT)` na chegada, o próximo alvo é (−1,0; 1,1); a pose final fica a menos de `corner_turn_radius_m` do alvo; nenhum `LinkLostError` |
| `test_layout.py` | Mantém a regra I1; `smbus2` só em `bridge/esp32_i2c.py`; `pyrealsense2` só em `camera/realsense.py`; nenhum módulo do núcleo importa backends concretos |

**5.11 Travas técnicas do humano (revisão 2, obrigatórias)**

- **T1. Bytes no fio.**
  - Em `i2c_general.hpp`, o primeiro campo de `CommandPacket` e de `StatusPacket` é `uint8_t reg`. Portanto:
    - em `<BBff`, o primeiro `B` é `reg = 0x10` e o segundo é `mode`;
    - em `<BBHii`, o primeiro `B` é `reg = 0x01` e o segundo é `seq`.
  - O CRC cobre os bytes 0..9 do comando e 0..11 do status, com o `reg` incluído, conforme `PROJECT.md` 6.1. O coder confirma isso lendo o header antes de S3 e registra a confirmação em 9.1.
  - `SmbusI2cBus` usa **só** `i2c_rdwr` com mensagens cruas:
    - comando: **uma** mensagem de escrita com os **11 bytes** de `encode_command`, sendo o primeiro `0x10`;
    - status: uma escrita de `[0x01]` seguida de uma leitura de **13 bytes**, cujo primeiro byte deve ser `0x01`.
  - É proibido usar `write_i2c_block_data`, `read_i2c_block_data` e outros métodos SMBus que acrescentam um byte de comando, porque isso duplicaria ou deslocaria o `reg`.
  - O mesmo `encode_*`/`decode_*` é usado pelo backend e pelo `MockEsp32Device`, sem uma segunda implementação de CRC.
  - Novo teste em `test_esp32_backend.py`: injeta um módulo `smbus2` falso em `sys.modules`, que grava as mensagens `i2c_msg`, e verifica:
    - escrita com `len == 11` e `[0] == 0x10`;
    - a sequência escrita `[0x01]` + leitura de 13;
    - nenhuma chamada a métodos `*_block_data`.
- **T2. Saturação antes da barreira.**
  - O `CircuitNavigator` satura `speed_m_s` em `[0, min(cruise_speed_m_s, vehicle.max_speed_m_s)]` e `steer_rad` em `[−max_steer_rad, +max_steer_rad]` antes de criar o `DriveCommand`.
  - O `ValueError` do backend continua como barreira final.
  - Teste em `test_navigation.py`: pose com erro de rumo de 180° e cross-track grande gera um comando dentro dos limites, e `MockEsp32Backend.send` desse comando não levanta erro.
- **T3. Convenção única REP-103.**
  - `+x` é para frente, `+y` para a esquerda, `+steer_rad` vira à esquerda e `+yaw` é anti-horário. Na arena, x aponta para leste e y para norte (`PROJECT.md` 6.3).
  - `kinematics` e `odometry` usam explicitamente `track_width_rear_m`, o eixo dos encoders:
    - `ω_L = v/r·(1 − track_rear·tan δ/(2L))`;
    - `ω_R = v/r·(1 + track_rear·tan δ/(2L))`;
    - `yaw_rate = r·(ω_R − ω_L)/track_rear`.
  - A convenção é documentada uma única vez, no docstring de `kinematics.py`. Os demais módulos a citam.
  - Testes:
    - com `δ > 0`, `ω_R > ω_L` e o yaw cresce;
    - o mock, com `δ > 0`, gera mais ticks na roda direita;
    - o navegador, com o alvo à esquerda do carro, produz `steer_rad > 0`.
- **T4. `median_depth_m` robusto.**
  - Assinatura: `median_depth_m(frame, box, center_fraction, min_valid_pixels) -> float | None`.
  - Amostra só o miolo centrado da caixa, com largura e altura multiplicadas por `center_fraction`.
  - Descarta pixels `<= 0` e não finitos.
  - Retorna `None` se restarem menos de `min_valid_pixels`.
  - Os valores vêm de `camera.json`: `depth_box_center_fraction: 0.5` e `min_valid_depth_pixels: 20`, validados em `(0, 1]` e `≥ 1`.
  - Testes:
    - bordas com fundo distante não alteram o resultado;
    - NaN e zeros são ignorados;
    - poucos pixels válidos retornam `None`.

O mapa de testes da seção 5.10 inclui estes testes. D10: as velocidades ficam só em `config/navigation.json`.

**5.12 Resolução do bloqueio (revisão 3, planner)**

O `ruff 0.17.6` inclui `I001` (ordem de imports) nas regras padrão, e o plano não previa isso para arquivos fora do escopo. O escopo foi estendido a `signs/network.py` e `signs/runtime.py` só para ordenar imports (S11). Não se acrescenta `ignore` nem `per-file-ignores`, porque isso enfraqueceria a checagem (AGENT 1.4).

## 6. Steps

- [x] **S1. Dependências, lint e configs novas**
  - Files: `requirements.txt`, `requirements-dev.txt`, `pyproject.toml`, `config/bridge.json`, `config/camera.json`, `config/traffic_light.json`
  - Do: 4 e 5.2. `.venv/bin/pip install -r requirements.txt -r requirements-dev.txt` (o torch CPU já está instalado).
  - Test: `.venv/bin/python -m pytest -q` continua com 29 testes; `.venv/bin/python -m ruff check src tests` roda.
  - Done when: as dependências estão instaladas e os 29 testes passam. Problemas de lint em arquivos ainda não tocados são registrados e corrigidos no passo que toca o arquivo; se sobrar algum em arquivo fora do escopo, BLOCKED.

- [x] **S2. `settings.py`**
  - Test: `test_settings.py`.
  - Done when: verde.

- [x] **S3. `bridge/protocol.py`**
  - Test: `test_protocol.py`.
  - Done when: verde.

- [x] **S4. `kinematics.py` + `odometry.py`**
  - Test: `test_kinematics.py`, `test_odometry.py`.
  - Done when: verde.

- [x] **S5. `bridge/backend.py` + `bridge/esp32_i2c.py`**
  - Test: `test_esp32_backend.py`, com barramento falso definido no teste.
  - Done when: verde.

- [x] **S6. `bridge/mock_esp32.py`**
  - Test: `test_mock_esp32.py`.
  - Done when: verde.

- [x] **S7. `camera/`**
  - Test: `test_camera.py`.
  - Done when: verde.

- [x] **S8. `traffic_light.py` + `traffic_light_cli.py`**
  - Do: 5.6.
  - Test: `test_traffic_light.py`. `python -m robocar.traffic_light_cli --help` sai com 0.
  - Done when: verde.

- [x] **S9. `signs/` com `Route` + `navigation.py`**
  - Do: 5.7 e 5.8; `config/navigation.json`.
  - Test: `test_signs_runtime.py`, `test_sign_manifest.py`, `test_navigation.py`.
  - Done when: verde, e o exemplo do CLI de placas do README roda numa imagem preta.

- [x] **S10. Malha fechada, regras de layout e docs**
  - Files: `tests/test_closed_loop.py`, `tests/test_layout.py`, `robocar/README.md`
  - Do: 5.10; README conforme `skills/writing.md`.
  - Done when: a seção 7 inteira passa.

- [x] **S11. Resolução do bloqueio (revisão 3): lint em `signs/network.py` e `signs/runtime.py`**
  - Files: `src/robocar/signs/network.py`, `src/robocar/signs/runtime.py`. O escopo da seção 4 é estendido pelo planner a estes dois arquivos, só para esta correção.
  - Do: `.venv/bin/python -m ruff check --fix --no-cache src/robocar/signs/network.py src/robocar/signs/runtime.py`. A mudança permitida é apenas a ordenação de imports (`I001`). Nenhuma outra linha muda. O `import` tardio do torch e do ultralytics continua dentro do `try` em `runtime.py`.
  - Test: `git diff --no-index` não se aplica, porque os arquivos são versionados; usar `git diff -- src/robocar/signs/network.py src/robocar/signs/runtime.py`, que é leitura. O diff deve conter só linhas de import e linhas em branco. `test_signs_runtime.py` passa.
  - Done when: a seção 7 inteira passa, incluindo ruff com 0 problemas.

## 7. Verification

```bash
cd robocar && PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider    # todos verdes
cd robocar && .venv/bin/python -m ruff check src tests --no-cache                             # 0 problemas
cd robocar && sha256sum models/signs/*.pt                                                     # = manifest.json
git -C robocar/firmware/trekking-firmware-ESP32 status --short                                # vazio
git -C robocar/firmware/trekking-firmware-ESP32 rev-parse --short HEAD                        # 4d5b183
cd robocar && .venv/bin/python -m robocar.traffic_light_cli --help                            # sai com 0 (PYTHONPATH=src)
git status --short                                                                            # só arquivos do escopo da seção 4
```

## 8. Stop conditions

- Qualquer teste ou comando que abra `/dev/i2c*`, `/dev/tty*`, câmera, `ros2 launch` ou `gz sim`.
- Necessidade de editar o firmware, os pesos, `sim/` ou qualquer coisa em `_para_revisar_excluir/`.
- Um teste do C1 só passaria mudando o que ele afirma, e não apenas os nomes: isso indica que a lógica mudou.
- O teste de malha fechada exige mudar ganhos ou a geometria além dos valores de config herdados: registrar os números e parar.
- Apagar arquivo existente (a refatoração edita no lugar; `traffic_light_cli.py` é arquivo novo).

---

## 9. Report

<Written by the coder. Facts only. An empty subsection is written as `None`.>

### 9.1 Implemented

**T1 confirmado antes do S3.** `robocar/firmware/trekking-firmware-ESP32/include/components/i2c_general.hpp` foi lido: `CommandPacket` é `packed {uint8_t reg; uint8_t mode; float target_left; float target_right; uint8_t crc8;}` (11 B) e `StatusPacket` é `packed {uint8_t reg; uint8_t seq; uint16_t flags; float enc_left; float enc_right; uint8_t crc8;}` (13 B; o header ainda declara `enc_*` como `float`, L-004). O primeiro campo de ambos é `reg`, então `<BBff` = `reg=0x10, mode, a, b` e `<BBHii` = `reg=0x01, seq, flags, enc_l, enc_r`. O `crc8` do header é o CRC-8/SMBUS (poly `0x07`, init `0`). O CRC cobre os bytes 0..9 e 0..11, com `reg` incluído. Implementado assim, com o mesmo `encode_*`/`decode_*` no backend e no `MockEsp32Device`. `SmbusI2cBus` usa só `i2c_rdwr`: uma mensagem de escrita de 11 B (primeiro byte `0x10`), ou escrita de `[0x01]` + leitura de 13 B. Nenhum método `*_block_data`.

- **S1.** `requirements.txt` (`numpy==2.5.5`, `opencv-python==5.1.0.95`, `smbus2==0.6.1`, mais os pins existentes), `requirements-dev.txt` (`pytest==9.2.0`, `ruff==0.17.6`), `[tool.ruff]` no `pyproject.toml`, `config/bridge.json`, `camera.json`, `traffic_light.json`. `pip install -r requirements.txt -r requirements-dev.txt` instalou só `smbus2` e `ruff` (o resto já estava no `.venv`; torch não foi reinstalado). 29 testes passaram e o ruff rodou, com 37 problemas pré-existentes, todos de estilo (I001, UP006, UP035, UP045, RUF022).
- **S2.** `settings.py`: `ConfigError`, leitor estrito `_Section` (ausente, desconhecida, tipo, faixa, `null`), dataclasses congeladas `VehicleConfig`, `BridgeConfig`, `CameraConfig`, `TrafficLightConfig`, `NavigationConfig`, `VisionConfig` e os `load_*`. `load_vehicle` junta todas as chaves nulas, com o texto `todo` de cada uma, em um único `ConfigError`. `tests/conftest.py` traz o `VehicleConfig` de teste (valores do URDF, `max_speed_m_s=1.0`, `max_wheel_rad_s=40.0`, `encoder_ticks_per_rev=1000`).
- **S3.** `bridge/protocol.py`: `DriveMode`, `StatusFlags`, `CommandPacket`, `StatusPacket`, `ProtocolError`, `CrcMismatchError`, `crc8_smbus`, codecs, mais `wrap_int32` (única implementação do wrap, usada pelo mock e pela odometria).
- **S4.** `kinematics.py` (convenção REP-103 documentada uma vez no docstring; `WheelSpeeds` e `BodyMotion` são `NamedTuple`) e `odometry.py` (`Pose`, `normalize_angle_rad`, `wrapped_tick_delta`, `WheelOdometry` com ponto médio, primeira leitura só registra, `reset`).
- **S5.** `bridge/backend.py` (`DriveCommand`, `RobotStatus`, `LinkLostError`, `RobotBackend`, `I2cBus`) e `bridge/esp32_i2c.py` (`Esp32I2cBackend`, `SmbusI2cBus`). Com CRC ruim abaixo do limite, `read_status` repassa `CrcMismatchError`; no 3º seguido levanta `LinkLostError`.
- **S6.** `bridge/mock_esp32.py`: `MockEsp32Device` (I2cBus em bytes; watchdog; ticks por cinemática com acumulador fracionário e wrap `int32`; `seq` mod 256; `corrupt_next_status`, `freeze_seq`) e `MockEsp32Backend(Esp32I2cBackend)` com `.device`.
- **S7.** `camera/source.py` (`Frame`, `CameraSource`, `FrameSequenceCamera`, `median_depth_m` com `center_fraction` e `min_valid_pixels`, T4) e `camera/realsense.py`.
- **S8.** `traffic_light.py` reescrito no lugar: `LampColor`, `StartPhase`, `Region`, `detect_regions`, `detect_lamps`, `find_nearby_region`, `find_region_below`, `StartLightFsm`, `StartLightState`, `TrafficLightDetector`; relógio injetado, logging, literais em config, modo `require_full_sequence=false`. `traffic_light_cli.py` novo com a UI de webcam. Verificação extra, fora do repositório: o `detect_regions` novo foi comparado com o `detectar_regioes` original (lido de `git show HEAD`) em 40 quadros aleatórios × 3 cores, com 63 regiões idênticas em centro, diâmetro, bbox e área.
- **S9.** `Route` (str Enum) em `signs/detector.py`; `SignObservation.route`; `build_sign_detector(VisionConfig, Path)`; `signs/cli.py` via `settings.load_vision`; `navigation.py` reescrito (`CircuitNavigator`, `NavState`, `NavigationStep`, `NoValidExitError`; Stanley idêntico; saturação T2; sem dead-reckoning, cones, `dwell` nem `print`); `config/navigation.json` novo (5.8).
- **S11.** (revisão 3) `ruff check --fix --no-cache` rodado só em `src/robocar/signs/network.py` e `src/robocar/signs/runtime.py` (3 `I001` corrigidos). `git diff` de leitura confirma que só mudaram imports e linhas em branco: `network.py` ganhou 1 linha em branco após os imports; `runtime.py` separou os blocos stdlib / terceiros / locais (`from .detector import LABEL_TO_ROUTE, Detection` depois de `..image_input`), e ganhou uma linha em branco antes de `from .network import SignClassifier` dentro do `try`. O import tardio de `torch`/`ultralytics`/`SignClassifier` continua dentro do `try`. Nenhuma outra linha mudou. `ignore` e `per-file-ignores` não foram usados.
- **S10.** `tests/test_closed_loop.py`, regras de import em `tests/test_layout.py` (AST: `smbus2` só em `esp32_i2c.py`, `pyrealsense2` só em `realsense.py`, núcleo sem backends concretos, `navigation` só importa `DriveCommand` do backend) e `robocar/README.md` conforme `skills/writing.md`.

Malha fechada (A7), 50 Hz, relógio simulado, sem alterar ganhos nem geometria: largada (3,5; 4,0; π) até `esquina_1_norte_central` em 10,02 s simulados, pose odométrica (−0,724; 4,000; 3,142), distância 0,276 m (< `corner_turn_radius_m` 0,28). Com `set_sign(Route.LEFT)` o alvo seguinte é (−1,0; 1,1) e é alcançado em 7,36 s, pose (−1,000; 1,375; −1,571), distância 0,275 m. Nenhum `LinkLostError`; flags finais `MOTOR_ENABLED`.

### 9.2 Verification results

| Check | Command | Result |
|---|---|---|
| Testes (A1) | `cd robocar && PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider` | **187 passed** em 3,68 s (29 no início). Por arquivo: camera 9, closed_loop 2, esp32_backend 24, kinematics 7, layout 34, mock_esp32 18, navigation 24, odometry 7, protocol 19, settings 22, sign_manifest 4, signs_runtime 2, sim_assets 3, traffic_light 12 |
| Lint (A2) | `cd robocar && .venv/bin/python -m ruff check src tests --no-cache` | **All checks passed!**, 0 problemas, exit 0 (após S11) |
| Pesos | `cd robocar && sha256sum models/signs/*.pt` | `70e896c4…d007b` (`robocar_6_placas.pt`) e `abce0240…f333` (`robocar_classificador_6_placas.pt`), iguais ao `manifest.json` (também coberto por `test_sign_manifest.py`) |
| Firmware limpo (A9) | `git -C robocar/firmware/trekking-firmware-ESP32 status --short` | vazio |
| S11 (diff de leitura) | `git diff -- src/robocar/signs/network.py src/robocar/signs/runtime.py` | só linhas de import e linhas em branco (ver 9.1 S11) |
| Firmware HEAD | `git -C robocar/firmware/trekking-firmware-ESP32 rev-parse --short HEAD` | `4d5b183` |
| CLI do semáforo | `cd robocar && PYTHONPATH=src .venv/bin/python -m robocar.traffic_light_cli --help` | saída de ajuda, exit 0 |
| CLI de placas (S9) | `PYTHONPATH=src .venv/bin/python -m robocar.signs.cli --source <imagem preta 640x480> --device cpu --full-frame` | `{"route": null, "score": 0.0, "reason": "no_detection", ...}`, exit 0 |
| Escopo do diff | `git status --short` | só arquivos da seção 4 (mais `signs/network.py` e `signs/runtime.py`, estendidos pela revisão 3): modificados `TASKS.md` e os previstos em "Modify" (mais `config/navigation.json`); novos `bridge/`, `camera/`, `settings.py`, `kinematics.py`, `odometry.py`, `traffic_light_cli.py`, 3 configs, `requirements-dev.txt` e os testes novos. Nenhum `__pycache__`, `.pytest_cache` ou `.ruff_cache` novo dentro do repositório |
| A3 a A8 | cobertos por `test_protocol`, `test_mock_esp32`, `test_esp32_backend`, `test_odometry`, `test_closed_loop`, `test_settings` | verdes (CRC `0xF4`, 11 B e 13 B, watchdog 0,24 s vs. 0,26 s, `LinkLostError` com 3 CRCs e com `seq` parado, `ValueError` nos limites, wrap `int32`, `vehicle.json` real levanta `ConfigError` com as 3 chaves e o texto `todo`) |

### 9.3 Deviations from the plan

- **Ordem de escrita.** O teste do S2 depende de `DriveMode` (S3), de `Route` (S9) e do novo `navigation.json` (S9). Por isso o `protocol.py`, o `Route` em `signs/detector.py` e o `config/navigation.json` foram escritos antes de rodar o S2. O conteúdo e o teste de cada passo ficaram nos próprios passos, e as caixas foram marcadas na ordem.
- **`config/navigation.json`.**
  - `waypoints[].x/y` viraram `x_m/y_m`.
  - `origin_x/origin_y/origin_yaw` viraram `start_finish{x_m, y_m, yaw_rad}`.
  - Saíram `dwell_time_s`, `max_throttle` e `corner_throttle` (D10, D11).
  - Entraram `street_x_m`, `street_y_m`, `prohibition_priority`, `cruise_speed_m_s`, `corner_speed_m_s` e os ganhos de 5.8.
- **Nomes das esquinas.** A tabela `CITY_CORNERS` foi removida (o grid já está em `street_x_m`/`street_y_m`). Esquinas resolvidas por placa se chamam `corner_x{i}_y{j}` (índices do grid), e não mais `esquina_fatec_nw` etc.
- **`StartLightState`** ganhou o campo `confirmed_frames` (além de `phase`, `start_authorized`, `selected_region`), para a UI manter o contador "Confirmacao n/N".
- **Tipos de configuração.** `Corner`, `HsvRange`, `ColorTriplet[T]` e `StartFinishConfig` ficam em `settings.py`, para evitar import circular com `navigation` e `traffic_light`. `settings.py` importa `DriveMode` e `Route`.
- **`vision.json`.** As chaves legadas que nenhum código usa ficam numa lista explícita `VISION_UNUSED_KEYS`, aceitas e ignoradas, porque o plano não permite editar o arquivo. Chave fora da lista é rejeitada.
- **`kinematics`** devolve `WheelSpeeds` e `BodyMotion` (`NamedTuple`, compatíveis com `tuple[float, float]`). `wrap_int32` mora em `protocol.py`, e `odometry.py` importa de lá (o grafo 5.1 não mostrava essa aresta).
- **Mock.**
  - `MockEsp32Device` aceita `initial_enc_ticks` (usado no teste de wrap).
  - Modo 3 (`OPEN_LOOP_PWM`) não move nada.
  - `ESTOP_ACTIVE` e `ENCODER_FAULT` nunca acendem (o contrato não diz quando).
  - Endereço errado levanta `OSError(ENXIO)`, e escrita malformada que não seja CRC levanta `ProtocolError`.
- **Navegador.** Ao alcançar uma esquina, o passo vem com `CORNER_REACHED` e comando de parada por um ciclo; o código antigo avançava e seguia no mesmo ciclo. Na última esquina sem `loop` o estado vai direto a `FINISHED`. `set_sign` fora de `DRIVING`/`CORNER_REACHED` levanta `RuntimeError`. O construtor levanta `ValueError` se `cruise_speed_m_s > max_speed_m_s` ou `corner_speed_m_s > cruise_speed_m_s` (D10), e a saturação T2 continua no comando.
- **CLIs.**
  - `traffic_light_cli`: `--area-minima` virou `--min-area-px2`, a resolução vem de `camera.json`, e erros retornam exit 1.
  - `signs.cli`: arquivo de visão ausente agora levanta `ConfigError` (antes `FileNotFoundError`).
- **I4 vs. T1.** `test_esp32_backend.py` instancia `SmbusI2cBus`, como exige T1, sempre com um módulo `smbus2` falso injetado em `sys.modules` (`monkeypatch`). O `smbus2` real nunca é aberto.
- **`ruff --fix`** nos arquivos de `signs/` que o plano manda tocar (`detector.py`, `factory.py`, `cli.py`, `__init__.py`) trocou `Optional/Tuple/Sequence` por tipos nativos e reordenou imports. Em `detector.py` o campo `label` virou `route`.
- **`traffic_light`.** Removi os `max(x, 1)` contra divisão por zero (o diâmetro é sempre ≥ 1 pela bbox), e a comparação com o original mostrou resultado idêntico. `TrafficLightDetector` ganhou `reset` e `last_lamps` (a CLI desenha as candidatas).

### 9.4 Problems encountered and fixed

- Teste de wrap do `MockEsp32Device` esperava o sinal errado para a roda direita (começava perto de −2³¹ e só avançava). Era erro do teste, e foi reescrito para checar a contagem pós-wrap.
- Teste de `seq` congelado fazia a segunda leitura já estourar o timeout. Foi reordenado (uma leitura, congela, avança o relógio, lê).
- Teste de wrap da odometria tinha expectativa errada de metade da distância. Corrigido para `x = r·Δθ` das duas rodas.
- `B008` no `test_esp32_backend.py` (`StatusFlags(0)` como default): trocado por constante `NO_FLAGS`.
- `ruff --fix` reordenou imports da `traffic_light_cli.py` (`I001`).

### 9.5 Blocked or unresolved

None. O bloqueio da revisão 2 (3 `I001` em `signs/network.py` e `signs/runtime.py`, fora do escopo) foi resolvido pela revisão 3 (seção 5.12, passo S11): o escopo foi estendido pelo planner e o `ruff check --fix` só ordenou imports. `ruff check src tests --no-cache` fecha com 0 problemas e o S10 foi marcado.

### 9.6 Observations

- `settings.py` tem 460 linhas (sinal de AGENT 4.4): o leitor estrito `_Section` e os dataclasses poderiam ficar em módulos separados.
- Há 42 linhas com mais de 110 caracteres em `src/` e `tests/`. O `[tool.ruff] line-length = 110` só vale para `ruff format`, e o `E501` não está nas regras padrão. O `ruff format` não foi rodado, porque reformataria código não tocado.
- `vision.json` ainda tem 13 chaves legadas que nenhum código usa. `image_size` repete `width_px`/`height_px` de `camera.json`, e `largada_chegada` em `waypoints` repete `start_finish` em `navigation.json`.
- `RealSenseCamera` só teve o caminho de erro (sem `pyrealsense2`) testado. A API do pacote (`pipeline`, `align`, `wait_for_frames`, `depth_scale`) foi escrita sem poder verificar, porque o pacote não está instalado e é proibido abrir câmera. Ela não está em `requirements.txt`, e a disponibilidade do wheel na RPi 5 (ARM) deve ser confirmada no checklist de pista (L-003).
- O exemplo da webcam no README (`traffic_light_cli --camera-index 0`) não foi executado, pois câmera é proibida. O `--help` retorna 0, e o exemplo de placas foi executado numa imagem preta.
- O contrato não define quando acendem `ESTOP_ACTIVE` e `ENCODER_FAULT`, nem o que o modo 3 faz, então o mock não os simula. A FSM do C3 precisa tratar essas flags como vindas só do firmware real.
- Firmware (L-004): o header continua com `enc_*` `float` e sem implementar protocolo, watchdog nem modo 2. O backend segue `PROJECT.md` 6.1 e não o header.
- O guiamento em esquina fica a ~0,276 m do alvo no instante em que é declarada a chegada (tolerância 0,28 m), de modo que o carro vira em arco com raio mínimo ~0,26 m (limite de esterço). O comando de parada de um ciclo em `CORNER_REACHED` não é um comportamento desejado em pista: a FSM do C3 deve decidir se para ou segue.
- `traffic_light_cli`, `signs.cli` e `RealSenseCamera` usam `cv2.VideoCapture`/`pyrealsense2`, e portanto não têm teste automatizado de ponta a ponta (câmera proibida em teste).

### 9.7 Proposed next steps

- C3 (M3): Mission Manager e FSM sobre `RobotBackend`, `StartLightFsm`, `CircuitNavigator` e `LinkLostError`, com janela de leitura de placa (L-002) e tratamento das flags de watchdog e e-stop.
- Preencher `max_speed_m_s`, `max_wheel_rad_s` e `encoder_ticks_per_rev` em `config/vehicle.json`, pois sem isso `load_vehicle` recusa o arquivo e o backend não sobe com o carro.
- L-004: implementar no firmware o contrato 6.1 (`i2c_general.hpp`, modo 2, watchdog 250 ms, `enc_*` `int32`). O `MockEsp32Device` serve de especificação executável.
- Checklist de pista (L-003): validar `RealSenseCamera` com o hardware e os HSV do semáforo com a câmera real.

---

## 10. Review

**Verdict:** ACCEPTED (revisão 3; o bloqueio de lint foi resolvido pelo S11)

| Criterion | Met | Evidence |
|---|---|---|
| A1 | sim | 187 passed (rerodado pelo planner); nenhum acesso a câmera, I2C ou serial |
| A2 | sim | `ruff check src tests --no-cache`: All checks passed (rerodado) |
| A3 | sim | `test_protocol.py`: CRC `0xF4`, 11 B e 13 B, layout comparado com `struct`; código de `protocol.py` lido pelo planner |
| A4 | sim | `test_mock_esp32.py` (0,24 s vs. 0,26 s, `bit3`, ticks, wrap) |
| A5 | sim | `test_esp32_backend.py`; `esp32_i2c.py` lido: só `i2c_rdwr`, 11 B começando em `0x10`, escrita `[0x01]` + leitura de 13 (T1) |
| A6 | sim | `test_odometry.py`; `kinematics.py` usa `track_width_rear_m` e documenta REP-103 (T3) |
| A7 | sim | Malha fechada: esquina 1 em 10,02 s; após `LEFT`, (−1,0; 1,1) em 7,36 s; sem `LinkLostError` |
| A8 | sim | `test_settings.py`; o `vehicle.json` real recusa as 3 chaves TODO |
| A9 | sim | Firmware com `status` vazio; hashes OK (rerodado) |

**Findings:**
- T2: `navigation.py` satura velocidade e esterço antes de criar o `DriveCommand` (linhas 148–152), e a barreira do backend continua.
- T4: `median_depth_m` amostra o miolo, descarta pixels ≤0 e não finitos e exige um mínimo de pixels.
- Os desvios de 9.3 são todos internos ou de nomes de config, sem mudança de contrato.
- A remoção de `max(x, 1)` no semáforo foi conferida pelo coder contra o original, com resultado idêntico em 63 regiões.

| Report item | Disposition |
|---|---|
| 9.3 ordem de escrita, tipos em `settings.py`, `NamedTuple`, `wrap_int32` em `protocol.py` | aceito |
| 9.3 reestruturação de `navigation.json` e nomes `corner_x{i}_y{j}` | aceito |
| 9.3 `CORNER_REACHED` com parada de um ciclo | próximo ciclo: a FSM (C3) decide se para ou segue (L-002) |
| 9.3 `confirmed_frames`, `reset`/`last_lamps`, mudanças nas CLIs | aceito |
| 9.3 `VISION_UNUSED_KEYS` | LATER L-011 (limpar `vision.json`) |
| 9.3 `SmbusI2cBus` instanciado com `smbus2` falso | aceito (I4 preservado) |
| 9.3 mock sem `ESTOP_ACTIVE`/`ENCODER_FAULT`/modo 3 | aceito; a FSM (C3) trata essas flags como vindas do firmware |
| 9.6 `settings.py` com 460 linhas | LATER L-010 |
| 9.6 linhas com mais de 110 caracteres sem `ruff format` | LATER L-010 |
| 9.6 `vision.json` legado e duplicações | LATER L-011 |
| 9.6 `RealSenseCamera` sem hardware; wheel para ARM | já em L-003 (checklist de pista) |
| 9.6 exemplo de webcam não executado | aceito (câmera proibida); L-003 |
| 9.6 firmware divergente | já em L-004 |
| 9.6 chegada a 0,276 m e raio mínimo | próximo ciclo (L-002) |
| 9.7 preencher `vehicle.json` | escalado ao humano no fechamento |
