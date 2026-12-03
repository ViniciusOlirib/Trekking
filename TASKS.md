# TASKS.md: Cycle 3, Mission Manager (FSM), confirmação de placas e fail-safe

| | |
|---|---|
| Status | CLOSED |
| Milestone | M3: Mission Manager (PROJECT.md seção 7) |
| Planned | 2026-12-03 |
| Revision | 1 |
| Coder | Claude Code subagent, Claude Sonnet 5.5, thinking medium |
| Aide | Claude Code subagent, Claude Haiku 5.5, thinking low |

> Layout: o kit Polaris está na RAIZ do repositório, não em `polaris/`. Todo nome de arquivo do loop (`TASKS.md`, `AGENT.md`, `memory/`, `skills/`) é relativo à raiz. Todo caminho de código abaixo é relativo a `robocar/`, salvo indicação.

## 1. Brief

- **What:**
  - `MissionManager`: a máquina de estados da missão com seis estados: `WAIT_TRAFFIC_LIGHT`, `NAVIGATE_TO_WAYPOINT`, `DETECT_CORNER_SIGN`, `CORNER_WAIT_SIGN`, `FINISHED` e `FAILSAFE`.
  - Controle a 50 Hz em todo estado ativo. A percepção roda num período próprio, mais lento, e o relógio é injetado.
  - Leitura de placa só dentro da janela de aproximação da esquina. A placa é confirmada por votos e travada (latch) por esquina.
  - Curva fluida quando a placa já foi confirmada; parada segura com timeout quando não foi.
  - Fail-safe por link, por flags do ESP32, por câmera, por placa sem saída e por timeout. Todos chamam `stop()`, registram o motivo e não retomam.
  - `config/mission.json` com todos os limiares.
  - Log estruturado só em eventos, nunca por ciclo.
  - `MissionRunner`: agenda o laço de 50 Hz com `clock`/`sleep` injetados.
- **Why now:** é o M3. O núcleo de decisão precisa existir antes da missão offline ponta a ponta (C4) e do Gazebo (C5). Isso fecha o `L-002`.
- **Result:**
  - Um teste offline em malha fechada sobre o `MockEsp32Backend` (bytes reais do contrato 6.1) faz a missão inteira:
    1. espera o verde;
    2. lê placas sintéticas em 4 esquinas;
    3. faz as curvas sem parar;
    4. termina em `FINISHED` na largada.
  - Um teste para cada causa de `FAILSAFE`.
  - Firmware e pesos intocados.
- **Decisions requested:** None. Aprovado pelo humano em 2026-12-03 com as recomendações D12–D15 e 3 travas técnicas (5.10):
  - **D12:** percepção inline no C3, atrás de `Perception`; a versão com thread vai para o C4 com a mesma interface;
  - **D13:** emenda ao `PROJECT.md` seção 2, já aplicada pelo planner;
  - **D14:** fim por proximidade, com `min_corners_before_finish = 3` e `finish_radius_m = 0.35`;
  - **D15:** `sign_depth_range_m = [0.3, 3.0]`, e uma leitura sem profundidade vota normalmente.

## 2. Acceptance criteria

- **A1.** `cd robocar && .venv/bin/python -m pytest -q` passa sem câmera, sem `/dev/i2c*` e sem `/dev/tty*`. Os 187 testes do C2 continuam passando; só os dois testes de 5.3 mudam o que afirmam.
- **A2.** `cd robocar && .venv/bin/python -m ruff check src tests --no-cache`: zero problemas.
- **A3.** Toda transição da tabela 5.2 é coberta por pelo menos um teste. Nenhuma outra transição acontece.
- **A4.** Cadência:
  - em todo estado não terminal, cada `tick` envia exatamente um comando ao backend, e em `WAIT_TRAFFIC_LIGHT` e `CORNER_WAIT_SIGN` ele é `DriveCommand(0.0, 0.0)`;
  - 30 s simulados em `WAIT_TRAFFIC_LIGHT` sobre o mock não acendem `WATCHDOG_TRIPPED`;
  - com `perception_period_s = 0.1` e controle a 0,02 s, a percepção é chamada exatamente a cada 5 ticks.
- **A5.** Percepção por estado:
  - em `WAIT_TRAFFIC_LIGHT`, só o detector de semáforo roda e o de placas nunca é chamado;
  - fora da janela `[sign_window_min_m, sign_window_max_m]` e depois do latch, a percepção não é chamada.
- **A6.** Confirmação e latch:
  - `set_sign` é chamado exatamente uma vez por esquina, e só depois de `sign_confirm_count` votos da mesma `Route` dentro de `sign_vote_window_s`;
  - votos com score abaixo de `sign_min_confidence` ou profundidade fora da faixa não contam;
  - leituras depois do latch, inclusive de outra rota, são ignoradas até a próxima esquina.
- **A7.** Curva fluida e espera segura:
  - com placa confirmada antes da chegada, nenhum comando de velocidade zero é enviado entre a largada e `FINISHED`;
  - sem placa, o carro entra em `CORNER_WAIT_SIGN` com velocidade 0 e segue ao confirmar;
  - se `sign_wait_timeout_s` estourar, vai para `FAILSAFE`.
- **A8.** Cada causa de `FAILSAFE` da tabela 5.6:
  - chama `backend.stop()` no mesmo tick;
  - gera um único evento `FAILSAFE` com o motivo;
  - depois disso nunca mais chama `send()`, só `stop()` a cada tick, e não sai de `FAILSAFE`.
- **A9.** Malha fechada de missão (5.9), com relógio simulado sobre o `MockEsp32Backend`:
  - termina em `FINISHED` a até `finish_radius_m` de `start_finish`, com `corners_passed == 4`, em menos de 60 s simulados;
  - nenhum status com `WATCHDOG_TRIPPED`, e o último comando é `STOP_ESTOP`.
- **A10.** `load_mission` valida tipos, faixas e as regras entre campos de 5.5, e cada violação levanta `ConfigError` com o nome da chave.
- **A11.** Os registros `INFO` ou acima do logger `robocar.mission` durante a malha fechada são exatamente os eventos de `manager.events` (sem log por ciclo).
- **A12.** Os testes do `MissionRunner` usam `clock`/`sleep` falsos: nenhum `time.sleep` real.
- **A13.** Fronteiras:
  - `robocar.mission` não importa `bridge.esp32_i2c`, `bridge.mock_esp32`, `camera.realsense`, `smbus2`, `pyrealsense2` nem `rclpy`;
  - `traffic_light`, `signs`, `navigation` e `odometry` não importam `robocar.mission`.
- **A15.** Travas de 5.10:
  - existe um teste de `FINISHED` alcançado a partir de `DETECT_CORNER_SIGN`;
  - existe um teste em que um longo período em `OFF` seguido da entrada na janela não dispara `CAMERA_STALE`;
  - existe um teste de transição direta `DETECT_CORNER_SIGN → CORNER_WAIT_SIGN`;
  - `check_mission_compatibility` recusa `sign_window_min_m` menor ou igual à tolerância de chegada do navegador e `sign_min_confidence` abaixo do limiar do detector;
  - os configs reais (`mission.json`, `navigation.json`, `vision.json`) passam juntos por `check_mission_compatibility`.
- **A14.** Os hashes dos pesos conferem com o manifesto. `git -C firmware/trekking-firmware-ESP32 status --short` sai vazio, com HEAD `4d5b183`.

## 3. Context

- **Advances:** M3 inteiro.
- **Invariants at stake:**
  - **I3:** pesos e firmware intocados.
  - **I4:** os testes usam só `MockEsp32Backend` ou backends falsos definidos no próprio teste.
  - **I5:** todo limiar novo vive em `config/mission.json`; o período de controle continua em `bridge.json` (`command_rate_hz`).
- **LATER items addressed:**
  - `L-002` inteiro.
  - `L-012` não: a config real do veículo continua recusada, e os testes usam a fixture.
- **Memory to read:**
  - `memory/navigation/parada-na-esquina.md`: este ciclo substitui a parada de um ciclo, conforme 5.3;
  - `memory/config/vehicle-json-null-e-fixture.md`;
  - `memory/build/torch-cpu-e-testes.md`;
  - `memory/build/ruff-i001-e-cache.md`.
- **Skills to read:** `skills/writing.md` (atualização do `robocar/README.md`).
- **Existing code to follow:**
  - `src/robocar/navigation.py`: `CircuitNavigator`, `NavigationStep`, `NoValidExitError`;
  - `src/robocar/bridge/backend.py`: `RobotBackend`, `RobotStatus`, `LinkLostError`, `DriveCommand`;
  - `src/robocar/bridge/protocol.py`: `StatusFlags`, `CrcMismatchError`;
  - `src/robocar/bridge/mock_esp32.py`: `MockEsp32Backend`, `device.advance`, `freeze_seq`, `corrupt_next_status`;
  - `src/robocar/camera/source.py`: `Frame`, `CameraSource`, `FrameSequenceCamera`, `CameraUnavailableError`, `CameraTimeoutError`, `median_depth_m`;
  - `src/robocar/traffic_light.py`: `TrafficLightDetector.update(bgr, now_s) -> StartLightState`;
  - `src/robocar/signs/detector.py`: `SignDetector.detect(image) -> SignObservation`, `Route`, `Detection`;
  - `src/robocar/odometry.py`: `WheelOdometry` (o primeiro `update` só fixa a base de ticks);
  - `src/robocar/settings.py`: `_Section` e os padrões de `load_*`;
  - `tests/test_closed_loop.py`: `SimClock` e o laço simulado;
  - `tests/conftest.py`: fixtures `vehicle` e `bridge`.

## 4. Scope

**Create:**

- `src/robocar/mission/__init__.py`: reexporta `MissionManager`, `MissionState`, `FailsafeReason`, `MissionEvent`, `EventKind`, `TickResult`, `MissionRunner`, `Perception`, `PerceptionMode`, `PerceptionSample` e `InlinePerception`.
- `src/robocar/mission/manager.py`: a FSM (5.2, 5.6, 5.7).
- `src/robocar/mission/sign_vote.py`: `SignVote` (5.4).
- `src/robocar/mission/perception.py`: interface e implementação inline (5.4).
- `src/robocar/mission/runner.py`: `MissionRunner` (5.8).
- `config/mission.json` (5.5).
- Testes:
  - `tests/test_sign_vote.py`;
  - `tests/test_perception.py`;
  - `tests/test_mission.py` (unidade da FSM);
  - `tests/test_mission_failsafe.py`;
  - `tests/test_mission_runner.py`;
  - `tests/test_mission_closed_loop.py`.

**Modify:**

- `src/robocar/navigation.py`: curva fluida, espera na esquina sem placa, propriedade `target`, regra de `FINISHED` (5.3).
- `src/robocar/settings.py`: `MissionConfig` e `load_mission` (5.5).
- `tests/test_navigation.py`:
  - ajustar só `test_reaching_a_corner_reports_it_then_drives_to_the_next` e `test_set_sign_replaces_the_next_target` (5.3);
  - acrescentar os testes novos de 5.3.
- `tests/test_settings.py`: casos de `load_mission`.
- `tests/test_layout.py`: fronteiras de A13 e `mission.json` na lista de configs.
- `README.md` (o de `robocar/`): seção curta "Missão", com estados, `mission.json` e como rodar os testes da missão.

**Excluded:**

- `ThreadedPerception` e o laço em tempo real no Raspberry Pi (D12): vão para o C4, `L-003`.
- `python -m robocar`, `--dry-run`/`--hardware`, Ctrl+C, construção dos objetos a partir dos configs e checklist de pista: C4, `L-003`.
- Câmera sintética com imagens desenhadas de placas: C4. No C3, a percepção da FSM é roteirizada nos testes.
- Fusão com IMU, `GazeboBackend` (`L-005`), divisão do `settings.py` (`L-010`), limpeza do `vision.json` (`L-011`), valores reais do veículo (`L-012`).
- Firmware, pesos, `sim/` e `_para_revisar_excluir/`.

## 5. Design

### 5.1 Visão geral

```mermaid
stateDiagram-v2
    [*] --> WAIT_TRAFFIC_LIGHT: start()
    WAIT_TRAFFIC_LIGHT --> NAVIGATE_TO_WAYPOINT: green confirmed
    NAVIGATE_TO_WAYPOINT --> DETECT_CORNER_SIGN: enters sign window
    DETECT_CORNER_SIGN --> NAVIGATE_TO_WAYPOINT: sign confirmed / leaves window
    NAVIGATE_TO_WAYPOINT --> CORNER_WAIT_SIGN: corner without sign
    CORNER_WAIT_SIGN --> NAVIGATE_TO_WAYPOINT: sign confirmed
    NAVIGATE_TO_WAYPOINT --> FINISHED: back at start line
    FINISHED --> [*]
    FAILSAFE --> [*]
```

Qualquer estado não terminal vai para `FAILSAFE` pelas causas de 5.6. Essas setas foram omitidas do diagrama para legibilidade. `FINISHED` e `FAILSAFE` são terminais e não há retomada.

Um ciclo de controle (`tick`, 20 ms), em ordem:

1. Em estado terminal: `backend.stop()` e retorna.
2. `backend.read_status()`. Com `CrcMismatchError` isolado, pula a odometria neste tick (os ticks do encoder são acumulados, nada se perde).
3. Verifica as flags críticas (5.6).
4. `odometry.update(enc_left_ticks, enc_right_ticks)`.
5. Se `tick_index % perception_every_ticks == 0` e o modo de percepção do estado não é `OFF`: `perception.step(mode, now_s)`.
6. Lógica do estado (5.2), que produz o comando.
7. `backend.send(command)`, ou `backend.stop()` se o tick terminou em `FINISHED` ou `FAILSAFE`.

### 5.2 Estados e transições

| De | Para | Condição | Ação na transição | `reason` |
|---|---|---|---|---|
| (start) | `WAIT_TRAFFIC_LIGHT` | `start(now_s)` | Lê o status, fixa a base da odometria em `start_finish`, verifica as flags. A percepção do semáforo usa o próprio `StartLightFsm`, cujo `reset` acontece na construção do detector (o `MissionManager` não o chama) | `mission_started` |
| `WAIT_TRAFFIC_LIGHT` | `NAVIGATE_TO_WAYPOINT` | Amostra com `light.start_authorized is True` | `navigator.start(pose)` | `green_confirmed` |
| `NAVIGATE_TO_WAYPOINT` | `DETECT_CORNER_SIGN` | `sign_window_min_m ≤ distance_to_target_m ≤ sign_window_max_m` e a esquina atual ainda sem latch | Nenhuma: os votos da esquina são mantidos | `sign_window_entered` |
| `DETECT_CORNER_SIGN` | `NAVIGATE_TO_WAYPOINT` | `SignVote` confirma a rota | `navigator.set_sign(route)`, latch da esquina, evento `SIGN_CONFIRMED` | `sign_confirmed` |
| `DETECT_CORNER_SIGN` | `NAVIGATE_TO_WAYPOINT` | Distância fora da janela, sem confirmação | Nenhuma (votos mantidos para `CORNER_WAIT_SIGN`) | `sign_window_left` |
| `NAVIGATE_TO_WAYPOINT` ou `DETECT_CORNER_SIGN` | `CORNER_WAIT_SIGN` | Passo do navegador em `CORNER_REACHED` (só ocorre sem placa, 5.3) | Inicia o timer de espera; comando `(0, 0)` | `corner_reached_without_sign` |
| `CORNER_WAIT_SIGN` | `NAVIGATE_TO_WAYPOINT` | `SignVote` confirma | `navigator.set_sign(route)`, latch, evento `SIGN_CONFIRMED`; o próximo `update` do navegador passa a esquina | `sign_confirmed` |
| `NAVIGATE_TO_WAYPOINT` ou `DETECT_CORNER_SIGN` | `FINISHED` | `corners_passed ≥ min_corners_before_finish` e `hypot(pose − start_finish) ≤ finish_radius_m`; ou passo do navegador em `FINISHED` com `corners_passed ≥ min_corners_before_finish` | `navigator.stop()`; `backend.stop()` | `finish_reached` |
| qualquer não terminal | `FAILSAFE` | Tabela 5.6 | 5.6 | valor de `FailsafeReason` |

Regras complementares:

- **Esquina passada.** Quando um passo do navegador traz `passed_corner` diferente de `None` (5.3), faça três coisas:
  - `corners_passed += 1`;
  - `leg += 1`, o que zera o latch e os votos de `SignVote` (`reset()`);
  - emita o evento `CORNER_PASSED` com `corner`, `corners_passed`, `x_m` e `y_m`.

  Isso não é transição de estado.
- **Checagem do fim.** Acontece depois do passo do navegador, no mesmo tick. A checagem por proximidade só vale em `NAVIGATE_TO_WAYPOINT` e `DETECT_CORNER_SIGN`.
- **Fim antes da hora.** Navegador em `FINISHED` com `corners_passed < min_corners_before_finish` leva a `FAILSAFE(ROUTE_ENDED_EARLY)`.
- **Modo de percepção por estado:**
  - `WAIT_TRAFFIC_LIGHT` usa `TRAFFIC_LIGHT`;
  - `DETECT_CORNER_SIGN` e `CORNER_WAIT_SIGN` usam `SIGNS` (em `CORNER_WAIT_SIGN` sem filtro de distância, porque o carro está na esquina);
  - `NAVIGATE_TO_WAYPOINT`, `FINISHED` e `FAILSAFE` usam `OFF`, e `perception.step` não é chamado.
- **Ordem dentro do tick em `NAVIGATE_TO_WAYPOINT`/`DETECT_CORNER_SIGN`:**
  1. `step = navigator.update(pose)`;
  2. trata `passed_corner`;
  3. checa o fim;
  4. trata `CORNER_REACHED`;
  5. decide a janela com `step.distance_to_target_m`;
  6. se o modo for `SIGNS` e o tick for de percepção, vota e, se confirmar, `set_sign`;
  7. o comando enviado é `step.command`.

  O `set_sign` que acontece depois do `update` só tem efeito no próximo tick. Isso é aceitável: um tick dura 20 ms.
- **Janela re-armada.** Depois de passar a esquina, o estado volta a `NAVIGATE_TO_WAYPOINT` (se estava em `DETECT_CORNER_SIGN` sem latch, o que só acontece se a confirmação veio no mesmo tick). A janela da próxima esquina só abre quando a distância à nova esquina entrar na faixa.

### 5.3 Mudanças no `CircuitNavigator` (substitui a parada de um ciclo do C2)

- **Placa aplicada.** `CircuitNavigator` guarda `_sign_applied: bool` para a esquina-alvo atual:
  - `set_sign` marca `True`;
  - avançar para a esquina seguinte zera;
  - um segundo `set_sign` na mesma esquina levanta `RuntimeError("placa já aplicada a <nome>")`.
- **Novo campo do passo.** `NavigationStep` ganha `passed_corner: Corner | None = None`, sempre o último campo.
- **Propriedade `target`.** `target -> Corner` devolve a esquina-alvo atual (`self._route[self._index]`).
- **Chegada a uma esquina não final** (distância ≤ `corner_turn_radius_m`):
  - com `_sign_applied`: avança no mesmo `update` e guia já para a nova esquina. O passo sai em `DRIVING`, com o comando de guiamento para o novo alvo, `target` = novo alvo e `passed_corner` = a esquina alcançada. Sem comando de parada;
  - sem `_sign_applied`: passo em `CORNER_REACHED` com `STOP_COMMAND`. O navegador **fica** em `CORNER_REACHED` e devolve `CORNER_REACHED` com `STOP_COMMAND` a cada `update` até `set_sign`. Depois do `set_sign`, o `update` seguinte avança e guia, com `passed_corner` = a esquina.
- **Esquina final.** Só é final quando três coisas valem:
  - `not loop`;
  - `self._index == len(self._route) - 1`;
  - `self._route[self._index] == self._config.waypoints[-1]`, ou seja, ainda é o waypoint planejado, não uma saída escolhida por placa.

  Uma saída de placa no fim da lista é uma esquina comum: sem placa, `CORNER_REACHED` e espera.
- **Docstrings.** Atualize as docstrings da classe e de `update` para a nova semântica.
- **Testes do C2 alterados (e só estes):**
  - `test_reaching_a_corner_reports_it_then_drives_to_the_next` vira `test_corner_without_sign_holds_until_set_sign_then_drives_to_the_exit`. Ao alcançar a esquina, sai `CORNER_REACHED` com parada. Um segundo `update` continua em `CORNER_REACHED` com parada. Depois de `set_sign(Route.LEFT)`, o `update` seguinte sai em `DRIVING`, com `passed_corner == first` e `target` = saída à esquerda.
  - `test_set_sign_replaces_the_next_target`: com a placa já aplicada, o `update` na esquina sai em `DRIVING`, com `passed_corner == first`, `target == exit_corner` e velocidade do comando > 0.
- **Testes novos:**
  - um segundo `set_sign` na mesma esquina levanta `RuntimeError`;
  - uma saída de placa no fim da lista com `loop=false`, alcançada sem placa, sai em `CORNER_REACHED` e não em `FINISHED`;
  - `target` acompanha o avanço.
  - `test_final_corner_finishes_with_stop_command` continua como está.
  - `tests/test_closed_loop.py` continua como está e precisa seguir verde: ele chama `set_sign` depois do `CORNER_REACHED`.

### 5.4 Percepção e votação (`mission/perception.py`, `mission/sign_vote.py`)

```python
class PerceptionMode(Enum):
    OFF = "off"
    TRAFFIC_LIGHT = "traffic_light"
    SIGNS = "signs"

@dataclass(frozen=True)
class PerceptionSample:
    """Resultado de um quadro novo. `stamp_s` é o instante do quadro (relógio injetado na câmera)."""
    stamp_s: float
    light: StartLightState | None          # só no modo TRAFFIC_LIGHT
    sign: SignObservation | None           # só no modo SIGNS
    sign_depth_m: float | None             # mediana no miolo de sign.selected_box, ou None

class Perception(Protocol):
    def step(self, mode: PerceptionMode, now_s: float) -> PerceptionSample | None:
        """Processa o quadro mais recente no modo pedido. `None` = sem quadro novo.
        Levanta `CameraUnavailableError` se a câmera não existe ou foi fechada."""

class InlinePerception:
    def __init__(self, camera: CameraSource, light_detector: TrafficLightDetector,
                 sign_detector: SignDetector, camera_config: CameraConfig): ...
```

**`InlinePerception.step`:**

- `mode is OFF` levanta `ValueError`. A FSM nunca pede `OFF`.
- `frame = camera.read()`. `CameraTimeoutError` devolve `None`.
- Um quadro com `stamp_s` menor ou igual ao último processado devolve `None`.
- `TRAFFIC_LIGHT` devolve `light_detector.update(frame.bgr, frame.stamp_s)` e não chama o detector de placas.
- `SIGNS` faz `obs = sign_detector.detect(frame.bgr)` e calcula `sign_depth_m = median_depth_m(frame, obs.selected_box, camera_config.depth_box_center_fraction, camera_config.min_valid_depth_pixels)` quando `obs.selected_box` existe. Caso contrário, `None`.

**`SignVote`** (puro, sem I/O):

```python
class SignVote:
    def __init__(self, min_confidence: float, confirm_count: int, window_s: float,
                 depth_range_m: tuple[float, float]): ...
    def reset(self) -> None: ...
    def add(self, observation: SignObservation, depth_m: float | None, stamp_s: float) -> Route | None:
        """Registra uma leitura e devolve a rota confirmada, ou None."""
    @property
    def votes(self) -> tuple[tuple[float, Route], ...]: ...   # (stamp_s, route), para eventos e testes
```

- **Quando a leitura vota:** `observation.route is not None`, `observation.score >= min_confidence`, e `depth_m is None` ou `depth_range_m[0] <= depth_m <= depth_range_m[1]`. Leituras que não votam são descartadas e não contam contra.
- **Janela de tempo:** a cada `add`, descarte os votos com `stamp_s < stamp_s_atual − window_s`.
- **Confirmação:** a rota R é confirmada quando `count(R) >= confirm_count` e `count(R)` é estritamente maior que a contagem de cada outra rota na janela. Devolve R uma única vez. Depois disso, `add` devolve `None` até `reset()`. O latch fica no `MissionManager` (por `leg`), e `SignVote` só garante que não repete a confirmação.

### 5.5 `config/mission.json` e `MissionConfig`

```json
{
  "perception_period_s": 0.1,
  "camera_stale_timeout_s": 0.5,
  "sign_window_min_m": 0.8,
  "sign_window_max_m": 2.5,
  "sign_min_confidence": 0.6,
  "sign_confirm_count": 3,
  "sign_vote_window_s": 1.0,
  "sign_depth_range_m": [0.3, 3.0],
  "sign_wait_timeout_s": 5.0,
  "min_corners_before_finish": 3,
  "finish_radius_m": 0.35
}
```

`MissionConfig` é um dataclass congelado com esses mesmos nomes e tipos (`sign_depth_range_m: tuple[float, float]`, `sign_confirm_count` e `min_corners_before_finish` como `int`). `load_mission(path: Path = CONFIG_DIR / "mission.json") -> MissionConfig` segue o padrão de `load_camera` e acaba em `root.finish()`.

**Validação, com `ConfigError` citando a chave:**

- `perception_period_s`, `camera_stale_timeout_s`, `sign_vote_window_s`, `sign_wait_timeout_s` e `finish_radius_m` são `> 0`.
- `sign_window_min_m > 0` e `sign_window_min_m < sign_window_max_m`.
- `0 < sign_min_confidence <= 1`.
- `sign_confirm_count >= 1` e `min_corners_before_finish >= 1`.
- `sign_depth_range_m` é um par crescente `> 0` (`ordered_pair`).
- `camera_stale_timeout_s > perception_period_s`.
- `sign_vote_window_s >= (sign_confirm_count - 1) * perception_period_s`. Abaixo disso, a confirmação seria impossível.

O período de controle continua em `bridge.json` e não é duplicado.

### 5.6 Fail-safe

```python
class FailsafeReason(Enum):
    LINK_LOST = "link_lost"                  # LinkLostError de read_status/send/stop
    I2C_ERROR = "i2c_error"                  # OSError de read_status/send
    ESTOP_ACTIVE = "estop_active"            # flags.ESTOP_ACTIVE
    WATCHDOG_TRIPPED = "watchdog_tripped"    # flags.WATCHDOG_TRIPPED
    ENCODER_FAULT = "encoder_fault"          # flags.ENCODER_FAULT
    CAMERA_UNAVAILABLE = "camera_unavailable"  # CameraUnavailableError de perception.step
    CAMERA_STALE = "camera_stale"            # percepção ativa sem amostra nova por > camera_stale_timeout_s
    NO_VALID_EXIT = "no_valid_exit"          # NoValidExitError de navigator.set_sign
    SIGN_TIMEOUT = "sign_timeout"            # CORNER_WAIT_SIGN por > sign_wait_timeout_s
    ROUTE_ENDED_EARLY = "route_ended_early"  # navegador FINISHED antes de min_corners_before_finish
    UNEXPECTED_ERROR = "unexpected_error"    # qualquer outra exceção dentro de tick/start
```

**Entrada em `FAILSAFE`** (`_enter_failsafe(reason, now_s, detail)`):

1. Estado `FAILSAFE`, `failsafe_reason = reason`, `navigator.stop()`.
2. `backend.stop()`. Se o próprio `stop()` levantar `OSError` ou `LinkLostError`, registre `stop_failed=1` no evento e não propague: o watchdog de 250 ms do ESP32 é a rede de segurança.
3. Um evento `FAILSAFE` com `reason`, `detail` (`str` da exceção ou descrição curta), `state_from`, `x_m` e `y_m`, logado em `ERROR`.

Nos ticks seguintes, só `backend.stop()`, com a mesma regra de exceção. Esse segundo caso loga só no `DEBUG`.

**Regras:**

- **Flags.** São verificadas em todo `read_status` bem-sucedido, inclusive no `start`, na ordem `ESTOP_ACTIVE`, `WATCHDOG_TRIPPED`, `ENCODER_FAULT`; a primeira presente define o motivo. `MOTOR_ENABLED` e `CRC_ERROR_LAST_RX` não disparam fail-safe; o segundo só incrementa o contador `esp32_crc_errors`.
- **CRC isolado.** Um `CrcMismatchError` isolado incrementa `crc_errors` e loga em `DEBUG`. O `LinkLostError` que o backend levanta depois de N seguidos vira `LINK_LOST`.
- **Câmera parada.** A referência de câmera parada é o instante em que o modo de percepção mudou de `OFF`, ou de outro modo, para o modo atual, ou o `now_s` da última amostra não `None`, o que for mais recente. Isso só é checado nos ticks de percepção.
- **Exceção inesperada.** Em `UNEXPECTED_ERROR`, a exceção é **relançada** depois do fail-safe. Um bug não é engolido, mas o carro já recebeu `stop()`.

### 5.7 `MissionManager`, eventos e log

```python
class MissionState(Enum):
    WAIT_TRAFFIC_LIGHT = "wait_traffic_light"
    NAVIGATE_TO_WAYPOINT = "navigate_to_waypoint"
    DETECT_CORNER_SIGN = "detect_corner_sign"
    CORNER_WAIT_SIGN = "corner_wait_sign"
    FINISHED = "finished"
    FAILSAFE = "failsafe"

class EventKind(Enum):
    TRANSITION = "transition"
    SIGN_CONFIRMED = "sign_confirmed"
    CORNER_PASSED = "corner_passed"
    FAILSAFE = "failsafe"

@dataclass(frozen=True)
class MissionEvent:
    t_s: float
    kind: EventKind
    state: MissionState                                   # estado depois do evento
    fields: tuple[tuple[str, str | int | float], ...]     # ordem fixa de inserção

@dataclass(frozen=True)
class TickResult:
    state: MissionState
    command: DriveCommand | None    # None quando o tick enviou stop()
    pose: Pose

class MissionManager:
    def __init__(self, config: MissionConfig, backend: RobotBackend, odometry: WheelOdometry,
                 navigator: CircuitNavigator, perception: Perception,
                 start_finish: StartFinishConfig, control_period_s: float): ...
    state: MissionState                  # propriedades somente leitura
    failsafe_reason: FailsafeReason | None
    corners_passed: int
    events: tuple[MissionEvent, ...]
    crc_errors: int
    def start(self, now_s: float) -> None: ...
    def tick(self, now_s: float) -> TickResult: ...
```

**Construtor:**

- `control_period_s > 0` e `config.perception_period_s >= control_period_s`; caso contrário, `ValueError`.
- `perception_every_ticks = max(1, round(config.perception_period_s / control_period_s))`.
- `start` duas vezes levanta `RuntimeError`, e `tick` antes de `start` também.

**Campos por evento:**

- `TRANSITION`: `from`, `to`, `reason`, `leg`, `corners_passed`, `x_m`, `y_m`.
- `SIGN_CONFIRMED`: `corner`, `route`, `votes`, `best_score`, `depth_m` (`-1.0` se `None`), `next_corner`, `next_x_m`, `next_y_m`.
- `CORNER_PASSED`: `corner`, `corners_passed`, `x_m`, `y_m`.
- `FAILSAFE`: 5.6.

**Log:** `logging.getLogger("robocar.mission")`, uma linha por evento no formato `event=<kind> t_s=<t:.3f> state=<STATE> k1=v1 k2=v2 …`. Os floats saem com 3 casas, e o `FAILSAFE` sai em `ERROR`. Nenhum outro log `INFO` ou acima dentro de `tick`.

### 5.8 `MissionRunner` (`mission/runner.py`)

```python
class MissionRunner:
    def __init__(self, manager: MissionManager, period_s: float,
                 clock: Callable[[], float], sleep: Callable[[float], None]): ...
    overruns: int
    def run(self) -> MissionState:
        """start(clock()) e ticks a cada period_s até um estado terminal; devolve o estado final."""
```

`run` funciona assim:

1. Faz `deadline = clock()` e chama `manager.start(deadline)`.
2. Repete até `manager.state` ser terminal:
   1. `tick(clock())`;
   2. `deadline += period_s`;
   3. `delay = deadline - clock()`;
   4. se `delay > 0`, chama `sleep(delay)`;
   5. se não, faz `overruns += 1`. Se estiver atrasado mais de um período inteiro, ressincroniza com `deadline = clock()`.

O primeiro atraso loga um `WARNING` com o atraso em ms. Ao final, um `INFO` com `overruns`. As exceções de `tick` se propagam.

O runner não trata `KeyboardInterrupt` (C4) e não importa `time`: `clock` e `sleep` vêm de fora.

### 5.9 Plano de testes

Os backends falsos e a percepção roteirizada ficam em cada arquivo de teste, sem novo módulo compartilhado. Use as fixtures `vehicle` e `bridge` do `conftest.py` e `load_navigation`/`load_mission` dos configs reais. Ajuste valores por `dataclasses.replace` quando precisar.

- **`test_sign_vote.py`:**
  - `confirm_count - 1` votos não confirmam e o N-ésimo confirma;
  - score abaixo do mínimo não vota;
  - profundidade fora da faixa não vota, e `None` vota;
  - votos antigos expiram pela janela de tempo;
  - empate ou rota sem maioria estrita não confirma;
  - não repete a confirmação até `reset()`.
- **`test_perception.py`** (`FrameSequenceCamera`, detector de semáforo espião e `SignDetector` com runtime falso devolvendo `Detection`):
  - `TRAFFIC_LIGHT` não chama o runtime de placas;
  - `SIGNS` devolve a observação com profundidade mediana de um `depth_m` sintético e `None` sem `depth_m`;
  - `CameraTimeoutError` devolve `None`;
  - quadro com `stamp_s` repetido devolve `None`;
  - câmera fechada levanta `CameraUnavailableError`;
  - `OFF` levanta `ValueError`.
- **`test_mission.py`** (`MockEsp32Backend` + `SimClock` + `ScriptedPerception` que grava `(mode, now_s)` e devolve amostras de um roteiro):
  - em `WAIT`, só o modo `TRAFFIC_LIGHT`, com o comando `(0, 0)` a cada tick e o mock em modo 2 com velocidade zero;
  - 30 s de espera sem `WATCHDOG_TRIPPED`;
  - verde leva a `NAVIGATE` e `navigator.start`;
  - a percepção é chamada a cada 5 ticks, sem chamadas em `NAVIGATE` fora da janela;
  - a janela abre em `DETECT_CORNER_SIGN` e fecha por `sign_window_left`;
  - confirmação faz `set_sign` uma vez, o latch ignora rotas seguintes e a janela re-arma depois de `CORNER_PASSED`;
  - chegada sem placa leva a `CORNER_WAIT_SIGN` com `(0, 0)`, e a confirmação faz seguir com `CORNER_PASSED`;
  - fim por proximidade com N esquinas, e passar pela largada antes de N não termina;
  - a validação do construtor e do `start`/`tick` levanta os erros de 5.7;
  - os eventos têm os campos de 5.7;
  - `caplog` mostra uma linha por evento, sem spam.
- **`test_mission_failsafe.py`** (cada linha de 5.6):
  - `freeze_seq` leva a `LINK_LOST`;
  - 3× `corrupt_next_status` levam a `LINK_LOST`, e um CRC isolado não dispara, só incrementa `crc_errors`;
  - backend falso local (implementa `RobotBackend` com status roteirizado e grava as chamadas):
    - status com `ESTOP_ACTIVE`, `WATCHDOG_TRIPPED` e `ENCODER_FAULT` (inclusive no `start`) leva ao motivo de cada flag;
    - `OSError` em `read_status` leva a `I2C_ERROR`;
    - `stop()` que levanta não propaga;
  - percepção que levanta `CameraUnavailableError` leva a `CAMERA_UNAVAILABLE`;
  - percepção devolvendo `None` por 0,5 s leva a `CAMERA_STALE`;
  - placa `RIGHT` confirmada na aproximação da `esquina_1_norte_central` (−1, 4), vindo da largada rumo oeste, leva a `NO_VALID_EXIT`, porque à direita fica o norte, fora do grid;
  - espera na esquina além do timeout leva a `SIGN_TIMEOUT`;
  - navegador `FINISHED` antes de N leva a `ROUTE_ENDED_EARLY`;
  - percepção que levanta `ZeroDivisionError` leva a `UNEXPECTED_ERROR`, com `stop()` chamado e a exceção relançada.
  - Em todos os casos: um único evento `FAILSAFE`, nenhum `send` depois e `stop()` em cada tick seguinte.
- **`test_mission_runner.py`:**
  - com um gerente falso que fica terminal no tick K, mais relógio e sleep falsos: `sleep` recebe `period − trabalho`;
  - um tick lento conta 1 `overrun` e ressincroniza;
  - `run` devolve o estado terminal;
  - `start` é chamado uma vez.
- **`test_mission_closed_loop.py`:**
  - Laço: `manager.tick(now)`, `device.advance(period)`, `clock += period`, com o verde em t = 1,0 s.
  - A `ScriptedPerception` devolve, no modo `SIGNS`, `SignObservation(route, 0.9, "accepted", (), box)` com profundidade 1,5 m. A rota sai de um mapa `(x, y) do navigator.target → Route`:
    - (−1, 4) → LEFT;
    - (−1, 1,1) → LEFT;
    - (1, 1,1) → LEFT;
    - (1, 4) → RIGHT.
  - Esperado:
    - `FINISHED` perto de (3,5; 4,0) com `corners_passed == 4` em < 60 s simulados;
    - nenhum comando `DriveCommand` com velocidade 0 entre `green_confirmed` e `finish_reached`;
    - nenhum `WATCHDOG_TRIPPED` em nenhum status;
    - modo final do mock em `STOP_ESTOP`;
    - eventos na ordem esperada;
    - checagem do A11 via `caplog`.

### 5.10 Travas do humano (aprovação de 2026-12-03)

- **T1. Fim também em `DETECT_CORNER_SIGN`.**
  - `start_finish` (3,5; 4,0) fica a exatamente 2,5 m (`== sign_window_max_m`) de (1, 4) e de (6, 4). Por isso o carro pode cruzar a chegada já dentro da janela.
  - A checagem de fim de 5.2 roda no mesmo ponto do tick em `NAVIGATE_TO_WAYPOINT` e em `DETECT_CORNER_SIGN`, sem diferença entre os dois.
  - Teste em `test_mission.py` (`test_finish_is_detected_inside_the_sign_window`): com `corners_passed ≥ N`, o carro chega à largada em `DETECT_CORNER_SIGN` e a missão termina em `FINISHED`, com `reason=finish_reached` e `from=DETECT_CORNER_SIGN`. Use `dataclasses.replace(mission, sign_window_max_m=3.0)` para que a janela da próxima esquina, (6, 4), já esteja aberta na largada.
  - A malha fechada (5.9) registra no Report de qual estado saiu o `finish_reached`.
- **T2. Câmera parada só com a percepção ativa.**
  - Regra de 5.6, explícita: a checagem de `CAMERA_STALE` só roda em ticks de percepção cujo modo não é `OFF`.
  - A referência `stale_since_s` é reiniciada para `now_s` sempre que o modo muda, inclusive de `OFF` para `SIGNS` e de `SIGNS` para `OFF`. Ela também é atualizada a cada amostra não `None`.
  - Em `OFF`, a câmera não é lida e nada é checado.
  - Testes em `test_mission_failsafe.py`:
    - (a) `test_long_off_period_then_entering_window_does_not_trip_camera_stale`: mais de 2 s em `NAVIGATE_TO_WAYPOINT` fora da janela, depois a entrada na janela, com a percepção devolvendo `None` nos primeiros ticks. Não pode haver `FAILSAFE` antes de `camera_stale_timeout_s` contado a partir da entrada.
    - (b) Com a percepção devolvendo `None` desde a entrada, o `CAMERA_STALE` acontece no primeiro tick de percepção com `now_s − entrada > 0.5`, e não antes.
- **T3. Janela mínima × chegada, e confiança alinhada.**
  - Nova função em `settings.py`:

    ```python
    def check_mission_compatibility(mission: MissionConfig, navigation: NavigationConfig,
                                    detector_confidence: float | None = None) -> None:
        """Levanta `ConfigError` se os configs da missão, da navegação e do detector se contradizem."""
    ```

    - Ela exige `mission.sign_window_min_m > max(navigation.corner_turn_radius_m, navigation.goal_tolerance_m)`. Os valores de hoje são 0,8 > 0,28, o que é válido.
    - Ela exige `detector_confidence is None or mission.sign_min_confidence >= detector_confidence`. Com o detector filtrando em 0,4, um mínimo de missão abaixo disso seria ignorado em silêncio. Os valores de hoje são 0,6 ≥ 0,4, o que é válido.
    - As mensagens citam `mission.json` e a chave.
  - O construtor do `MissionManager` chama `check_mission_compatibility(config, navigator.config)`. Para isso, `CircuitNavigator` ganha a propriedade somente leitura `config -> NavigationConfig`, que entra em S2.
  - O limiar real do detector (`vision.json` `sign_detector.confidence`, ou o `confidence` do manifesto quando for `null`) é checado pela montagem dos objetos no C4 (`L-003`). No C3, um teste carrega `mission.json`, `navigation.json` e `vision.json` reais e chama a função com `vision.sign_detector.confidence` (0,4).
  - **A chave `sign_score` (0,8) do `vision.json` é legada:** está em `VISION_UNUSED_KEYS` e nenhum código a lê (`grep` em `src/` confirma), então não há conflito em uso. Ela sai no `L-011`. O README da missão diz qual chave vale: `mission.json` `sign_min_confidence` para votar e `vision.json` `sign_detector.confidence` para o detector.
  - Mesmo com a validação, a transição direta `DETECT_CORNER_SIGN → CORNER_WAIT_SIGN` de 5.2 continua suportada e ganha um teste próprio em `test_mission.py` (`test_reaching_the_corner_inside_the_window_goes_straight_to_corner_wait_sign`).
    - O teste usa configs reais e um backend falso local com ticks de encoder roteirizados.
    - Com o carro em `DETECT_CORNER_SIGN` a cerca de 1,0 m da esquina e sem confirmação, o próximo status salta os ticks equivalentes a avançar em linha reta até ficar a menos de `corner_turn_radius_m`.
    - No mesmo tick, a missão vai de `DETECT_CORNER_SIGN` direto para `CORNER_WAIT_SIGN`, com `from=DETECT_CORNER_SIGN`. Isso vale porque o tratamento de `CORNER_REACHED` vem antes da decisão da janela (5.2).

## 6. Steps

- [x] **S1. `mission.json` e `load_mission`**
  - Files: `config/mission.json`, `src/robocar/settings.py`, `tests/test_settings.py`, `tests/test_layout.py` (inclui `mission.json` na lista de configs)
  - Do: 5.5 e a função `check_mission_compatibility` de 5.10 T3 (com testes de cada regra e dos configs reais juntos).
  - Test: `.venv/bin/python -m pytest -q tests/test_settings.py tests/test_layout.py`.
  - Done when: verde, inclusive um caso de `ConfigError` por regra de 5.5.

- [x] **S2. Navegador: curva fluida, espera e esquina final**
  - Files: `src/robocar/navigation.py`, `tests/test_navigation.py`
  - Do: 5.3, mais a propriedade `config` (5.10 T3).
  - Test: `.venv/bin/python -m pytest -q tests/test_navigation.py tests/test_closed_loop.py`.
  - Done when: verde, com só os dois testes nomeados em 5.3 alterados.

- [x] **S3. `SignVote`**
  - Files: `src/robocar/mission/__init__.py`, `src/robocar/mission/sign_vote.py`, `tests/test_sign_vote.py`
  - Do: 5.4.
  - Test: `tests/test_sign_vote.py`.
  - Done when: verde.

- [x] **S4. Percepção**
  - Files: `src/robocar/mission/perception.py`, `tests/test_perception.py`
  - Do: 5.4.
  - Test: `tests/test_perception.py`.
  - Done when: verde.

- [x] **S5. `MissionManager`: estados normais**
  - Files: `src/robocar/mission/manager.py`, `tests/test_mission.py`
  - Do: 5.1, 5.2, 5.7 e 5.10 (T1, T3).
  - Test: `tests/test_mission.py`.
  - Done when: verde.

- [x] **S6. Fail-safe**
  - Files: `src/robocar/mission/manager.py`, `tests/test_mission_failsafe.py`
  - Do: 5.6 e 5.10 T2.
  - Test: `tests/test_mission_failsafe.py` e `tests/test_mission.py`.
  - Done when: verde.

- [x] **S7. `MissionRunner`**
  - Files: `src/robocar/mission/runner.py`, `tests/test_mission_runner.py`
  - Do: 5.8.
  - Test: `tests/test_mission_runner.py`.
  - Done when: verde.

- [x] **S8. Malha fechada da missão**
  - Files: `tests/test_mission_closed_loop.py`
  - Do: 5.9.
  - Test: `tests/test_mission_closed_loop.py`.
  - Done when: verde, com o tempo simulado e as esquinas registrados no Report.

- [x] **S9. Fronteiras, README e verificação completa**
  - Files: `tests/test_layout.py`, `README.md` (de `robocar/`)
  - Do: A13 em `test_layout.py`, no estilo dos testes de import existentes. Seção "Missão" no README seguindo `skills/writing.md`.
  - Test: seção 7 inteira.
  - Done when: todos os comandos da seção 7 conferem.

## 7. Verification

```bash
cd robocar && PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider    # todos verdes (≥ 187 + novos)
cd robocar && .venv/bin/python -m ruff check src tests --no-cache                             # 0 problemas
cd robocar && sha256sum models/signs/*.pt                                                     # = manifest.json
git -C robocar/firmware/trekking-firmware-ESP32 status --short                                # vazio
git -C robocar/firmware/trekking-firmware-ESP32 rev-parse --short HEAD                        # 4d5b183
cd robocar && grep -rn "time.sleep\|import time" src/robocar/mission                          # vazio
git status --short                                                                            # só arquivos da seção 4
```

## 8. Stop conditions

- Qualquer teste ou comando que abra `/dev/i2c*`, `/dev/tty*`, câmera, `ros2 launch` ou `gz sim`.
- Necessidade de editar o firmware, os pesos, `sim/`, `_para_revisar_excluir/`, `POLARIS.md`, `AGENT.md` ou `PROJECT.md`.
- Um teste do C1/C2, fora dos dois nomeados em 5.3, só passaria mudando o que afirma.
- A malha fechada da missão exige mudar ganhos ou a geometria de `navigation.json`, ou os valores de `mission.json` de 5.5: registre os números e pare.
- Necessidade de thread, processo ou `time.sleep` real no código da missão.
- Apagar qualquer arquivo existente.

---

## 9. Report

<Written by the coder. Facts only. An empty subsection is written as `None`.>

### 9.1 Implemented

- **S1.** `config/mission.json` (valores de 5.5), `MissionConfig`, `load_mission` com as regras de 5.5 (cada violação cita a chave) e `check_mission_compatibility` (T3) em `settings.py`. Testes em `test_settings.py` (um caso por regra, as duas regras de compatibilidade e os três configs reais juntos); `mission.json` entra em `CONFIGS` de `test_layout.py`.
- **S2.** `CircuitNavigator`: `_sign_applied`, `NavigationStep.passed_corner` (último campo), propriedades `target` e `config`, curva fluida com placa aplicada, espera em `CORNER_REACHED` sem placa (repetida até `set_sign`), segundo `set_sign` na mesma esquina levanta `RuntimeError`, esquina final só se `loop` é falso, é o último índice e é `waypoints[-1]`. Só os dois testes nomeados em 5.3 mudaram o que afirmam; quatro testes novos; `test_closed_loop.py` intacto e verde.
- **S3.** `mission/sign_vote.py`: `SignVote` (5.4), 9 testes.
- **S4.** `mission/perception.py`: `PerceptionMode`, `PerceptionSample`, `Perception`, `InlinePerception` (5.4), 9 testes.
- **S5.** `mission/manager.py`: `MissionManager` com os 6 estados, eventos, log só de eventos (`robocar.mission`) e as travas T1 e T3. 17 testes em `test_mission.py`.
- **S6.** Fail-safe no mesmo `manager.py`: as 11 causas de 5.6, `_enter_failsafe` (estado, `navigator.stop()`, `backend.stop()` tolerante a falha, um evento `FAILSAFE`), só `stop()` depois, T2 (referência `_stale_since_s` reiniciada a cada mudança de modo). 23 testes em `test_mission_failsafe.py`.
- **S7.** `mission/runner.py`: `MissionRunner` (5.8) e `mission/__init__.py` com os reexports. 7 testes em `test_mission_runner.py`, sem `time.sleep` real.
- **S8.** `tests/test_mission_closed_loop.py` (5 testes sobre o `MockEsp32Backend`). Resultado da missão completa:
  - `FINISHED` em t = 36,78 s simulados, pose (3,157; 4,000), a 0,343 m de `start_finish` (raio 0,35), `corners_passed == 4`.
  - Esquinas passadas: `esquina_1_norte_central` t=11,02 s; `corner_x1_y2` (-1; 1,1) t=18,38 s; `corner_x2_y2` (1; 1,1) t=23,74 s; `corner_x2_y3` (1; 4) t=31,10 s.
  - Placas confirmadas (3 votos cada): LEFT, LEFT, LEFT, RIGHT, todas dentro da janela, em t = 5,70; 13,00; 18,60; 25,80 s.
  - O `finish_reached` saiu de `NAVIGATE_TO_WAYPOINT` (T1): vindo do oeste, o carro chega ao raio de 0,35 m (x = 3,15) antes de a janela de (6, 4) abrir (x = 3,5). Com `sign_window_max_m = 3.0` a janela abre em x = 3,0 e o fim sai de `DETECT_CORNER_SIGN` (teste `test_finish_is_detected_inside_the_sign_window`).
  - Nenhum comando de velocidade zero entre `green_confirmed` e `finish_reached`; nenhum `WATCHDOG_TRIPPED`; modo final do mock `STOP_ESTOP`; os registros INFO do logger `robocar.mission` são exatamente os eventos.
- **S9.** `test_layout.py`: A13 (mission sem backends concretos, `smbus2`, `pyrealsense2`, `rclpy`; detectores, navegação e odometria sem importar a missão) e os módulos novos em `MODULES`. `robocar/README.md`: seção "Missão" e comando de lint com `--no-cache` (corrige a pendência da memória `ruff-i001-e-cache`).

### 9.2 Verification results

| Check | Command | Result |
|---|---|---|
| Testes | `cd robocar && PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider` | 291 passed (187 do C2 + 104 novos) |
| Lint | `cd robocar && .venv/bin/python -m ruff check src tests --no-cache` | All checks passed |
| Pesos | `cd robocar && sha256sum models/signs/*.pt` | `70e896c4...007b` e `abce0240...f333`, iguais ao `manifest.json` |
| Firmware | `git -C robocar/firmware/trekking-firmware-ESP32 status --short` | vazio |
| Firmware HEAD | `git -C robocar/firmware/trekking-firmware-ESP32 rev-parse --short HEAD` | `4d5b183` |
| Sem tempo real | `cd robocar && grep -rn "time.sleep\|import time" src/robocar/mission` | vazio |
| Escopo | `git status --short` | só arquivos da seção 4 (mais `LATER.md`, `PROJECT.md`, `TASKS.md` já modificados pelo planner) |

### 9.3 Deviations from the plan

- `SignVote` ganhou a propriedade `best_score` (maior score entre os votos da rota confirmada), necessária para o campo `best_score` do evento `SIGN_CONFIRMED` sem o gerente duplicar o filtro de voto. Acréscimo à interface de 5.4; nada removido.
- `MissionRunner` levanta `ValueError` se `period_s <= 0` (validação de fronteira não listada em 5.8, com teste). O runner loga em `robocar.mission.runner` (`logging.getLogger(__name__)`), não em `robocar.mission`, para não misturar com os eventos de A11.
- `MissionManager` expõe também `esp32_crc_errors` (contador de `CRC_ERROR_LAST_RX`, citado em 5.6).
- `start()` emite o evento `TRANSITION` `mission_started` com `from=none`, antes de ler o status; uma falha de flags no `start` gera `FAILSAFE` logo depois.
- No tick em que o verde é confirmado, o gerente já envia o comando de navegação (não um `(0, 0)` extra), para a regra "sem velocidade zero depois do verde" valer desde o primeiro ciclo.
- No tick em que uma placa é confirmada em `CORNER_WAIT_SIGN`, o comando enviado ainda é `(0, 0)`; o navegador passa a esquina no tick seguinte (20 ms).
- `manager.py` tem 382 linhas (acima do sinal de 300 de AGENT 4.4): FSM, enums, eventos e fail-safe ficaram num arquivo, como a seção 4 lista.

### 9.4 Problems encountered and fixed

- `test_sign_exit_at_the_end_of_the_route...`: `Route.LEFT` na largada não tem saída no grid (norte fora do grid). Causa: escolha de rota errada no teste. Corrigido para `Route.RIGHT` (saída para (1; 1,1)).
- Um teste de empate do `SignVote` era inalcançável (a rota recém-votada sempre passa a maioria estrita). Removido; o caso de votos divididos que depois confirmam ficou coberto.
- Asserções que contavam chamadas de percepção incluíam o tick do verde e o tick de entrada na janela, que pertencem ao estado anterior. Ajustadas para excluir esses ticks.
- Os testes de `test_mission_failsafe.py` com verde em t = 0 saíam de `WAIT_TRAFFIC_LIGHT` antes da asserção; esses testes agora usam `green_at_s = inf`.
- `caplog.records` não inclui o que foi logado na fixture; o teste de A11 usa `caplog.get_records("setup")`.

### 9.5 Blocked or unresolved

None.

### 9.6 Observations

- A janela de placas de 2,5 m coincide com a distância da largada a (1, 4) e (6, 4). Vindo do oeste, o fim sai de `NAVIGATE_TO_WAYPOINT`; só uma janela maior o leva a `DETECT_CORNER_SIGN`. Os dois caminhos estão testados.
- Na malha fechada, o raio de chegada de 0,28 m e a curva fluida deixam o carro passar a 0,276 m de cada esquina (mesmo valor da memória `parada-na-esquina`). A nota `memory/navigation/parada-na-esquina.md` está desatualizada: a parada de um ciclo foi substituída por esta mudança (cabe ao planner/aide atualizar).
- `InlinePerception` roda a inferência no próprio ciclo de controle; o custo real na Raspberry Pi só aparece no C4 (`ThreadedPerception`, `L-003`).
- O `README.md` de `robocar/` ainda mostra o `pytest` sem `PYTHONDONTWRITEBYTECODE`; não alterado.
- `vision.json` ainda tem a chave legada `sign_score` (0,8), ignorada (`L-011`).

### 9.7 Proposed next steps

- C4 (`L-003`): `python -m robocar` com `--dry-run`/`--hardware`, Ctrl+C, montagem dos objetos a partir dos configs, `ThreadedPerception` com a mesma interface, câmera sintética com placas desenhadas e a checagem `check_mission_compatibility` com o limiar real do detector.
- C5: `GazeboBackend` (`L-005`) sobre o mesmo `MissionManager`.

---

## 10. Review

**Verdict:** ACCEPTED (revisão 1)

| Criterion | Met | Evidence |
|---|---|---|
| A1 | sim | 291 passed (rerodado pelo planner: 187 do C2 + 104 novos); nenhum acesso a câmera, I2C ou serial |
| A2 | sim | `ruff check src tests --no-cache`: All checks passed (rerodado) |
| A3 | sim | `test_mission.py`/`test_mission_failsafe.py` cobrem as linhas de 5.2; `manager.py` lido: só as transições da tabela |
| A4 | sim | Um `send` ou `stop` por tick (`tick` em `manager.py`); 30 s de espera sem `WATCHDOG_TRIPPED`; percepção a cada 5 ticks |
| A5 | sim | `PERCEPTION_MODE` liga `OFF` em `NAVIGATE_TO_WAYPOINT`; `_perceive` só é chamado em `WAIT`/`DETECT`/`CORNER_WAIT` |
| A6 | sim | `test_sign_vote.py` (8 testes); latch por `_sign_latched` + `SignVote` que não repete; `set_sign` duplo levanta no navegador |
| A7 | sim | Malha fechada sem comando de velocidade zero entre o verde e o fim; testes de `CORNER_WAIT_SIGN` e `SIGN_TIMEOUT` |
| A8 | sim | `test_mission_failsafe.py` (18 testes), uma causa por teste; `_enter_failsafe` chama `stop()` e emite um evento |
| A9 | sim | `FINISHED` em 36,78 s simulados, a 0,343 m da largada, com 4 esquinas, sem `WATCHDOG_TRIPPED`, mock final em `STOP_ESTOP` |
| A10 | sim | `test_settings.py`: um `ConfigError` por regra de 5.5 |
| A11 | sim | O teste de `caplog` iguala os registros `robocar.mission` ≥ INFO aos eventos; o runner loga em `robocar.mission.runner` |
| A12 | sim | `grep` vazio para `time.sleep`/`import time` em `mission/`; o runner usa `clock`/`sleep` falsos |
| A13 | sim | `test_layout.py`, com as fronteiras novas |
| A14 | sim | Hashes conferem; firmware com `status` vazio em `4d5b183` (rerodado) |
| A15 | sim | Os testes `test_finish_is_detected_inside_the_sign_window`, `test_long_off_period_then_entering_window_does_not_trip_camera_stale` e `test_reaching_the_corner_inside_the_window_goes_straight_to_corner_wait_sign` existem e passam; `check_mission_compatibility` foi testada com os configs reais |

**Findings:**
- **T1:** `_reached_finish` roda dentro de `_navigate`, que atende `NAVIGATE_TO_WAYPOINT` e `DETECT_CORNER_SIGN` do mesmo jeito.
- **T2:** `stale_since_s` reinicia em toda mudança de modo (`_transition`), e a checagem só ocorre em `_perceive`, que nunca roda em `OFF`.
- **T3:** o construtor do `MissionManager` chama `check_mission_compatibility(config, navigator.config)`. `sign_score` continua legado e não é lido.
- **Navegador:** a esquina final só vale para o waypoint planejado (`target == waypoints[-1]`). Os dois testes alterados do C2 são exatamente os de 5.3, e `test_closed_loop.py` não mudou.
- **Exceções:**
  - um `ValueError` vindo do backend ou do detector vira `UNEXPECTED_ERROR` e é relançado, conforme o plano;
  - um `stop()` que falha ao entrar em `FINISHED` vira `FAILSAFE(LINK_LOST)`. Isso é aceitável: o motivo fica registrado, e o watchdog do ESP32 garante a parada.

| Report item | Disposition |
|---|---|
| 9.3 `best_score` em `SignVote`, `esp32_crc_errors`, `mission_started` com `from=none` | aceito |
| 9.3 runner valida `period_s` e loga em `robocar.mission.runner` | aceito |
| 9.3 comando de navegação já no tick do verde | aceito (coerente com A7) |
| 9.3 `(0, 0)` no tick da confirmação em `CORNER_WAIT_SIGN` | aceito (5.2 previa o efeito no tick seguinte) |
| 9.3 `manager.py` com 382 linhas | LATER L-013 |
| 9.4 correções em testes | aceito; nenhuma muda o que o plano afirma |
| 9.6 fim sai de `NAVIGATE` com a janela padrão | aceito; os dois caminhos estão testados (T1) |
| 9.6 `memory/navigation/parada-na-esquina.md` desatualizada | aide atualiza no fechamento |
| 9.6 custo real da inferência na RPi | já em L-003 (`ThreadedPerception`) |
| 9.6 README sem `PYTHONDONTWRITEBYTECODE` no pytest geral | LATER L-010 (consistência de comandos junto com o `ruff format`) |
| 9.6 `sign_score` legado | já em L-011 |
| 9.7 C4 e C5 | já em L-003 e L-005 |
