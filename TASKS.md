# TASKS.md: Cycle 4, percepção em thread, `python -m robocar`, ponta a ponta offline e checklist de pista

| | |
|---|---|
| Status | CLOSED |
| Milestone | M4: missão offline ponta a ponta (PROJECT.md seção 7) |
| Planned | 2026-12-03 |
| Revision | 1 |
| Coder | Claude Code subagent, Claude Sonnet 5.5, thinking medium |
| Aide | Claude Code subagent, Claude Haiku 5.5, thinking low |

> Layout: o kit Polaris está na RAIZ do repositório, não em `polaris/`. Todo nome de arquivo do loop (`TASKS.md`, `AGENT.md`, `memory/`, `skills/`) é relativo à raiz. Todo caminho de código abaixo é relativo a `robocar/`, salvo indicação.

## 1. Brief

- **What:**
  - `ThreadedPerception`: a mesma interface `Perception` do C3, mas com câmera e inferência numa thread de trabalho. Sempre processa o quadro mais recente, não acumula fila, entrega ao próximo `step()` qualquer falha da thread e encerra com `join(timeout)`.
  - Entrypoint `python -m robocar`:
    - `--mode mock`: missão offline completa com roteiro de semáforo e placas;
    - `--mode esp32`: hardware real, com confirmação explícita;
    - `--check-config`: valida todos os JSONs sem acionar nada.
  - Desligamento seguro: `SIGINT`/`SIGTERM`, exceções e limite de tempo sempre passam por `stop()` (`STOP_ESTOP`), encerram a percepção e fecham o backend.
  - Suíte ponta a ponta offline: placa de proibição, espera na esquina com recuperação e com timeout, câmera perdida, interrupção e os pacotes I2C reais até o `STOP_ESTOP` final.
  - Checklist enxuto de bancada e pista.
  - A parte trivial do `L-011`: tirar as chaves legadas do `vision.json`.
- **Why now:** é o M4 (`L-003`). Na RPi5, uma inferência YOLO de 120 a 300 ms dentro do laço de 50 Hz atrasaria o controle e arriscaria o watchdog de 250 ms. Esta é a última etapa antes do teste em pista.
- **Result:**
  - `python -m robocar --mode mock` faz a missão inteira contra o ESP32 simulado e termina com código 0 e um resumo.
  - Um teste em tempo real prova que uma inferência de 120 a 300 ms não atrasa o controle nem dispara o watchdog.
  - Ctrl+C ou SIGTERM terminam com `STOP_ESTOP` enviado.
  - `--check-config --mode esp32` aponta exatamente o que falta para a pista: os três valores do `L-012`.
- **Limite conhecido:** o firmware ainda não implementa o contrato 6.1 (`L-004`). Por isso `--mode esp32` fica pronto, mas não pode mover o carro real enquanto o `L-004` não for feito. O checklist diz isso logo no primeiro item.
- **Decisions requested:** None. Aprovado pelo humano em 2026-12-03 com as recomendações D16–D20 e 3 travas de concorrência (5.10):
  - **D16:** confirmação `SIM` no `esp32`; `--yes` dispensa; sem terminal interativo, recusa.
  - **D17:** `vehicle_sim.json` no `mock` e no `conftest.py`.
  - **D18:** `--time real` como padrão e `--time sim` determinístico.
  - **D19:** emenda ao `PROJECT.md`, já aplicada pelo planner.
  - **D20:** `L-011` parcial.

## 2. Acceptance criteria

- **A1.** `cd robocar && PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider` passa sem câmera, sem `/dev/i2c*` e sem `/dev/tty*`. Os 291 testes do C3 continuam passando, com só os ajustes de 5.9. A suíte inteira roda em menos de 60 s.
- **A2.** `cd robocar && .venv/bin/python -m ruff check src tests --no-cache`: zero problemas.
- **A3.** Contrato da `ThreadedPerception` (5.2), coberto por testes:
  - a primeira chamada a `step` com a câmera ainda sem quadro devolve `None` e dispara o pedido, e as chamadas seguintes devolvem batimentos até o resultado ficar pronto (5.2);
  - nunca há mais de um pedido nem mais de um resultado pendente;
  - um resultado de modo diferente do pedido é descartado;
  - uma exceção fatal da thread é relançada em todo `step` seguinte;
  - `CameraTimeoutError` não mata a thread;
  - `close()` termina em até `perception_join_timeout_s`, é idempotente e fecha a câmera;
  - um processador travado não prende o `close()`.
- **A4.** Em tempo real, com latência simulada de 0,12 s e de 0,3 s, em cerca de 3 s cada:
  - o intervalo entre dois comandos consecutivos recebidos pelo mock fica sempre abaixo de 0,1 s;
  - a missão sai de `WAIT_TRAFFIC_LIGHT`;
  - nenhum status traz `WATCHDOG_TRIPPED`;
  - o fim é `FAILSAFE(ABORTED)` pelo limite de tempo, e não por watchdog.
- **A5.** `python -m robocar --mode mock --time sim` com o roteiro padrão termina com código 0, imprime a linha de resumo de 5.6 com `state=FINISHED` e `corners=4`, e deixa o ESP32 simulado em `STOP_ESTOP`.
- **A6.** Cenários ponta a ponta (`--time sim`, por `run_app` em processo):
  - **Proibição:** a prioridade `straight → right → left` aparece no `next_corner` dos eventos `SIGN_CONFIRMED`.
  - **`CORNER_WAIT_SIGN` com recuperação:** termina em `FINISHED`.
  - **`CORNER_WAIT_SIGN` com timeout:** `FAILSAFE(SIGN_TIMEOUT)`, código 1.
  - **Câmera indisponível no meio do percurso:** `FAILSAFE(CAMERA_UNAVAILABLE)`, código 1.
  - **Erro interno do processador:** código 4.

  Em todos os casos, todo pacote escrito no mock decodifica pelo contrato 6.1, e o último é o modo `STOP_ESTOP`.
- **A7.** Interrupção:
  - um `SIGINT` real em processo (`os.kill` disparado por um `threading.Timer`) e um `SIGTERM` real em subprocesso terminam com código 3;
  - o último pacote é `STOP_ESTOP`;
  - a thread de percepção termina;
  - os tratadores de sinal anteriores são restaurados.
- **A8.** `--check-config`:
  - `--mode mock` sai com código 0 e lista os arquivos validados;
  - `--mode esp32` com o `vehicle.json` real sai com código 2 e nomeia as 3 chaves do `L-012`;
  - um `--config-dir` temporário com `sign_min_confidence` abaixo do limiar do detector sai com código 2;
  - nada abre I2C nem câmera, e `torch` não é importado.
- **A9.** No modo `mock`, `pyrealsense2`, `smbus2` e `torch` não são importados. Isso é verificado em subprocesso, por `sys.modules`.
- **A10.** `RealSenseCamera.read()` devolve o quadro mais recente: depois do `wait_for_frames`, esvazia `poll_for_frames`. Testado com um `pyrealsense2` falso.
- **A11.** O `vision.json` não tem chaves legadas, `load_vision` recusa chave desconhecida e `VISION_UNUSED_KEYS` não existe mais (D20).
- **A12.** `robocar/docs/checklist-pista.md` existe, tem os itens de 5.8 e é citado no README.
- **A14.** Travas de 5.10:
  - **T1:** um resultado atrasado de uma geração anterior nunca é devolvido depois de `invalidate()` ou de uma troca de modo. Há teste com `SIGNS → OFF → SIGNS` e com `TRAFFIC_LIGHT → SIGNS`.
  - **T2:**
    - em tempo real, com inferência de 0,3 s e de 0,45 s, 2,5 s seguidos de percepção ativa não disparam `CAMERA_STALE`;
    - uma câmera que realmente para de entregar quadros (`camera_stall_at_s`) dispara `FAILSAFE(CAMERA_STALE)` em até `camera_stale_timeout_s + 0.2 s` depois da parada, com a mesma inferência lenta.
  - **T3:**
    - as duas threads são `daemon=True`;
    - com um processador travado, `close()` devolve `False` dentro de `join_timeout_s + 0.5 s`, loga um aviso e não chama `camera.close()`;
    - em subprocesso, um SIGTERM com o processador travado termina o processo com código 3 em menos de 6 s.
- **A13.** Os hashes dos pesos conferem com o manifesto. `git -C firmware/trekking-firmware-ESP32 status --short` sai vazio, com HEAD `4d5b183`. `grep -rn "time.sleep\|import time" src/robocar/mission` sai vazio.

## 3. Context

- **Advances:** M4 inteiro (`L-003`).
- **Invariants at stake:**
  - **I1:** só `bridge/esp32_i2c.py` usa `smbus2`, e nada abre serial.
  - **I3:** pesos e firmware intocados.
  - **I4:** os testes usam só o mock. O modo `esp32` nunca é construído em teste, salvo `--check-config`, que não abre hardware.
  - **I5:** valores novos em config.
- **LATER items addressed:**
  - `L-003` inteiro;
  - `L-011` em parte (D20);
  - `L-012` não, mas `--check-config` passa a apontá-lo.
- **Memory to read:**
  - `memory/mission/fsm-gotchas.md`;
  - `memory/navigation/parada-na-esquina.md`;
  - `memory/config/vehicle-json-null-e-fixture.md`, que muda com D17;
  - `memory/build/torch-cpu-e-testes.md`;
  - `memory/build/ruff-i001-e-cache.md`;
  - `memory/contracts/firmware-vs-contrato-i2c.md`.
- **Skills to read:** `skills/writing.md` (README e checklist).
- **Existing code to follow:**
  - `src/robocar/mission/perception.py`: `Perception`, `PerceptionSample`, `InlinePerception`;
  - `src/robocar/mission/manager.py`: `MissionManager`, `FailsafeReason`, `_enter_failsafe`, `TERMINAL_STATES`;
  - `src/robocar/mission/runner.py`: `MissionRunner`;
  - `src/robocar/bridge/mock_esp32.py`: `MockEsp32Device.advance`, `MockEsp32Backend`;
  - `src/robocar/bridge/esp32_i2c.py`: `Esp32I2cBackend`, `SmbusI2cBus`;
  - `src/robocar/camera/realsense.py`: `RealSenseCamera.read`;
  - `src/robocar/signs/factory.py`: `build_sign_detector`;
  - `src/robocar/settings.py`: `_Section`, os `load_*`, `check_mission_compatibility`;
  - `src/robocar/traffic_light_cli.py` e `src/robocar/signs/cli.py`: estilo de `argparse` e `main(argv) -> int`;
  - `tests/test_mission_closed_loop.py`: `SimClock` e a percepção roteirizada.

## 4. Scope

**Create:**

- `src/robocar/mission/threaded_perception.py`: `ThreadedPerception` (5.2).
- `src/robocar/offline.py`: `SimClock`, `SyntheticCamera`, `ScenarioProcessor` e `ScenarioConfig`/`load_scenario` (5.4).
- `src/robocar/app.py`: montagem dos modos, `check_config`, `run_app` com a limpeza garantida e `RunSummary` (5.5).
- `src/robocar/__main__.py`: CLI, sinais, confirmação, resumo e códigos de saída (5.6).
- `config/vehicle_sim.json` (D17) e `config/scenarios/mock_default.json` (5.4).
- `docs/checklist-pista.md` (5.8).
- Testes:
  - `tests/test_threaded_perception.py`;
  - `tests/test_offline.py`;
  - `tests/test_app.py` (`check_config` e cenários ponta a ponta em `--time sim`);
  - `tests/test_realtime.py` (A4 e o SIGINT em processo);
  - `tests/test_cli.py` (subprocessos: resumo, `--check-config`, SIGTERM, imports).

**Modify:**

- `src/robocar/mission/perception.py`: extrai `FrameProcessor`/`DetectorProcessor`; `InlinePerception` mantém a assinatura (5.3).
- `src/robocar/mission/manager.py`: `FailsafeReason.ABORTED` e `abort(now_s, detail)` (5.3).
- `src/robocar/mission/runner.py`: `run(should_stop=None)` (5.3).
- `src/robocar/mission/__init__.py`: reexporta os novos nomes.
- `src/robocar/bridge/mock_esp32.py`: `FreeRunningMockEsp32Backend` (5.3).
- `src/robocar/camera/realsense.py`: esvazia `poll_for_frames` (5.3).
- `src/robocar/signs/factory.py`: `resolve_detector_confidence` (5.3).
- `src/robocar/settings.py`: `perception_join_timeout_s` em `MissionConfig`, `ScenarioConfig` fica em `offline.py`, D20.
- `config/mission.json`: `"perception_join_timeout_s": 2.0`.
- `config/vision.json`: D20.
- Testes:
  - `tests/conftest.py`: D17;
  - `tests/test_settings.py`, `tests/test_layout.py`, `tests/test_camera.py`;
  - `tests/test_mission.py`, `tests/test_mission_failsafe.py`, `tests/test_mission_runner.py`: só acréscimos de 5.9.
- `README.md` (de `robocar/`): seção "Executar" com a CLI, o link do checklist, o comando de pytest alinhado e a explicação das duas chaves de confiança sem `sign_score`.

**Excluded:**

- Implementar o contrato no firmware (`L-004`) e qualquer teste com motor real.
- Medir a latência real na RPi5 e a precisão em pista (`L-009`).
- Gazebo (`L-005`).
- `largada_chegada`/`start_finish` (resto do `L-011`).
- `L-010` e `L-013`.
- Gravação de vídeo e telemetria em arquivo.

## 5. Design

### 5.1 Visão geral

```mermaid
flowchart LR
    cli(["python -m robocar"]) -->|"builds"| app["app: assembly"]
    app -->|"runs"| runner["MissionRunner 50 Hz"]
    runner -->|"tick"| manager["MissionManager"]
    manager -->|"step (non-blocking)"| tp["ThreadedPerception"]
    tp -->|"latest frame"| worker["worker: camera + processor"]
    manager -->|"commands"| backend["RobotBackend: mock or ESP32"]
    cli -->|"SIGINT/SIGTERM → stop_event"| runner
```

O controle nunca espera pela percepção. A thread de trabalho só processa sob pedido, um quadro por vez, sempre o mais recente. A limpeza de `run_app` vale para qualquer saída.

### 5.2 `ThreadedPerception` (`mission/threaded_perception.py`), já com as travas T1–T3

São duas threads `daemon=True` (T3). A **captura** lê a câmera sem parar e guarda só o quadro mais recente. A **inferência** processa sob pedido, sempre o último quadro capturado. Assim, saber se a câmera está viva não depende do tempo de inferência (T2).

```python
class ThreadedPerception:
    """`Perception` com captura e inferência em threads próprias. `step` nunca bloqueia."""
    def __init__(self, camera: CameraSource, processor: FrameProcessor, clock: Callable[[], float],
                 join_timeout_s: float, thread_name: str = "robocar-perception"): ...
    def start(self) -> None: ...                      # inicia as 2 threads daemon; 2ª chamada: RuntimeError
    def step(self, mode: PerceptionMode, now_s: float) -> PerceptionSample | None: ...
    def invalidate(self) -> None: ...                 # nova geração: descarta pedido e resultado pendentes (T1)
    def wait_idle(self, timeout_s: float) -> bool: ... # tempo sim: inferência ociosa e captura em dia com clock()
    def close(self) -> bool: ...                      # True se as threads terminaram dentro do timeout
    @property
    def alive(self) -> bool: ...
```

**Estado compartilhado:** fica sob um único `threading.Condition`:

- `_latest_frame: Frame | None` e `_capture_count: int`;
- `_generation: int` e `_active_mode: PerceptionMode | None`;
- `_request: tuple[int, PerceptionMode] | None` (geração, modo), com no máximo um pedido;
- `_busy: bool`;
- `_result: tuple[int, PerceptionMode, PerceptionSample] | None`, com no máximo um resultado;
- `_processed_capture: int` (contagem do último quadro processado);
- `_last_result_stamp_s` e `_last_heartbeat_count`;
- `_error: BaseException | None` e `_stopping: bool`.

**Thread de captura:**

- Em laço até `_stopping`, faz `frame = camera.read()`. A cadência é da câmera: a RealSense bloqueia no `wait_for_frames`, e a `SyntheticCamera` espera conforme 5.4.
- Com sucesso, grava `_latest_frame = frame`, faz `_capture_count += 1` e `notify_all`.
- `CameraTimeoutError` continua o laço.
- Qualquer outra exceção vai para `_error` (se não estiver em `_stopping`), faz `notify_all` e encerra a thread.

**Thread de inferência:**

- Espera um `_request` e um quadro novo (`_capture_count > _processed_capture`), ou `_stopping`/`_error`.
- Então:
  1. consome o pedido `(gen, mode)`, toma `_latest_frame` e a contagem dele, e faz `_busy = True`;
  2. fora do lock, chama `processor.process(frame, mode)`;
  3. de volta ao lock, publica `_result = (gen, mode, sample)` **só se `gen == _generation`**. Caso contrário, descarta (T1);
  4. atualiza `_processed_capture`.
- Uma exceção do processador vai para `_error` e encerra a thread.
- No `finally` de cada pedido, `_busy = False` e `notify_all`.

**`step(mode, now_s)`:**

1. `OFF` levanta `ValueError`. Antes de `start` ou depois de `close`, levanta `CameraUnavailableError("percepção encerrada")`.
2. Com `_error` preenchido, relança o **mesmo objeto** de exceção, em toda chamada.
3. Se `mode is not _active_mode`, faz o mesmo que `invalidate()` e grava `_active_mode = mode`. É uma segunda barreira de T1.
4. **Resultado:** se `_result` existe, com `gen == _generation`, `mode` igual e `sample.stamp_s > _last_result_stamp_s`, devolva-o, limpando `_result` e atualizando `_last_result_stamp_s`. Um resultado de outra geração é descartado sem ser devolvido.
5. **Batimento:** sem resultado, se `_capture_count > _last_heartbeat_count`, devolva `PerceptionSample(_latest_frame.stamp_s, None, None, None)`. É a prova de que a câmera está viva. O `MissionManager` do C3 já trata `light is None` e `sign is None` como ausência de leitura, sem mudar. Grave `_last_heartbeat_count = _capture_count`. Um resultado devolvido também atualiza `_last_heartbeat_count`.
6. Se não há pedido nem processamento, poste `_request = (_generation, mode)` e `notify_all`. O pedido nunca entra na fila enquanto a inferência trabalha.
7. Sem resultado e sem batimento, devolva `None`.

**`invalidate()` (T1):** faz `_generation += 1`, `_request = None`, `_result = None` e `_active_mode = None`. Um processamento em curso termina, mas o resultado dele é descartado no passo 3 da thread de inferência.

**`wait_idle(timeout_s)`:** só para o tempo `sim`. Espera até `_request is None and not _busy` e até que `_latest_frame.stamp_s >= clock()`, ou seja, a captura alcançou o relógio. Também retorna se houver `_error` ou fim das threads. Devolve `False` no timeout.

**`close()` (T3):**

1. `_stopping = True` e `notify_all`.
2. `join` das duas threads com prazo total `join_timeout_s`, usando o relógio monotônico do sistema, não o `clock` injetado. Use `Thread.join(timeout)` com o tempo restante.
3. Se alguma thread continuar viva, loga `WARNING` com o nome da thread e devolve `False`, **sem** chamar `camera.close()`. Fechar a câmera ao mesmo tempo que um driver travado é pior que vazar.
4. Se todas terminaram, chama `camera.close()`, capturando e logando `ERROR` se falhar, e devolve `True`.
5. É idempotente: a segunda chamada devolve o resultado da primeira.

O `join` termina porque a captura volta do `read` em até `camera.frame_timeout_s`, que vale 0,25 s na RealSense e na `SyntheticCamera`. A inferência volta ao fim do `process`.

**Por que T2 funciona:** com a captura contínua, os batimentos chegam a cada quadro (cerca de 33 ms a 30 fps), e o `MissionManager` reinicia a referência de câmera parada a cada amostra não `None`. Assim, só uma câmera que realmente para de entregar quadros fica `camera_stale_timeout_s` sem amostras, qualquer que seja a latência da inferência.

### 5.3 Mudanças em módulos existentes

- **`mission/perception.py`:**
  - `Perception` ganha `invalidate() -> None` (T1). `InlinePerception.invalidate()` não faz nada, porque não guarda pedidos nem resultados;
  - a docstring de `PerceptionSample` passa a aceitar o batimento: `light`, `sign` e `sign_depth_m` vazios significam quadro novo ainda não processado;
  - nova `FrameProcessor(Protocol)`: `process(frame: Frame, mode: PerceptionMode) -> PerceptionSample`;
  - novo `DetectorProcessor(light_detector, sign_detector, camera_config)`, com exatamente a lógica atual de `InlinePerception` depois do `read`: semáforo ou placa mais profundidade mediana;
  - `InlinePerception` mantém o construtor e o comportamento, e passa a delegar a um `DetectorProcessor`. Os testes do C3 não mudam.
- **`mission/manager.py`:**
  - em `_transition`, quando o modo de percepção muda, inclusive para `OFF`, chamar `self._perception.invalidate()` (T1) junto com o reinício de `_stale_since_s`;
  - `FailsafeReason.ABORTED = "aborted"`;
  - `abort(now_s: float, detail: str) -> None`: num estado não terminal, chama `_enter_failsafe(ABORTED, now_s, detail)`. Em estado terminal, não faz nada. Antes de `start`, levanta `RuntimeError`.
- **`mission/runner.py`:**
  - `run(should_stop: Callable[[], str | None] | None = None) -> MissionState`;
  - depois de cada `tick`, se o estado não é terminal e `should_stop()` devolve um texto, chama `manager.abort(clock(), texto)` e encerra o laço;
  - o resto não muda.
- **`bridge/mock_esp32.py`:**
  - `class FreeRunningMockEsp32Backend(MockEsp32Backend)`;
  - em `read_status`, avança `device.advance(clock() - último_avanço)` quando a diferença é positiva, e então chama `super().read_status()`;
  - o primeiro `read_status` só registra o instante;
  - assim o modo `mock` e os testes ponta a ponta não precisam chamar `advance` à mão.
- **`camera/realsense.py`:**
  - depois de `wait_for_frames`, repete `newer = self._pipeline.poll_for_frames()` enquanto `newer` for verdadeiro, ficando com o último;
  - a docstring de `read` passa a dizer "quadro mais recente".
- **`signs/factory.py`:**
  - `resolve_detector_confidence(config: VisionConfig, project_dir: Path) -> float` devolve `sign_detector.confidence`, ou, se ele for `None`, o `confidence` lido do manifesto por `json`, sem importar `torch`;
  - `build_sign_detector` passa a usar essa função.
- **`settings.py`:**
  - `MissionConfig.perception_join_timeout_s` (`> 0`);
  - D20: remover `VISION_UNUSED_KEYS` e o parâmetro `ignored` de `_open`/`_Section`, se nada mais os usar.

### 5.4 Modo offline (`offline.py`)

**`SimClock`:**

- `now_s` começa em 0, e `__call__() -> float` o devolve;
- `advance(dt_s)` levanta `ValueError` para `dt_s` não finito ou negativo, e faz `notify_all` numa `Condition` interna;
- `wait_until(deadline_s: float, real_timeout_s: float) -> bool` espera, em tempo real, até `now_s >= deadline_s`, com limite de `real_timeout_s`. Devolve `False` se o limite estourar.

**`RealTimeWait`:** `wait_until(deadline_s, real_timeout_s) -> bool` sobre `time.monotonic`. Dorme `min(deadline − agora, real_timeout_s)` com `time.sleep` e devolve se o prazo foi atingido. Fica em `offline.py`, não em `mission/`.

**`SyntheticCamera(clock, waiter, frame_period_s, frame_timeout_s, width_px, height_px, unavailable_at_s, stall_at_s)`:**

- **`read()`:**
  1. Fechada, levanta `CameraUnavailableError`.
  2. Com `unavailable_at_s` não nulo e `clock() >= unavailable_at_s`, levanta `CameraUnavailableError("câmera sintética desconectada")`.
  3. Com `stall_at_s` não nulo e `clock() >= stall_at_s`, faz `waiter.wait_until(inf, frame_timeout_s)` e levanta `CameraTimeoutError`. É a câmera travada de T2.
  4. Espera `waiter.wait_until(último_stamp + frame_period_s, frame_timeout_s)`. Com `False`, levanta `CameraTimeoutError`.
  5. Devolve `Frame(np.zeros((h, w, 3), uint8), None, clock())`. O primeiro `read` não espera.
- **Parâmetros:** `frame_period_s = 1 / camera.fps`; `frame_timeout_s = camera.frame_timeout_s`. O `waiter` é o `SimClock` no tempo `sim` e o `RealTimeWait` no `real`.

**`ScenarioConfig` e `load_scenario(path)`:** dataclass congelado, carregado com `_Section` de `settings.py`. Importe `_open` de `settings`; a função é privada, mas é a mesma camada de config. Formato de `config/scenarios/mock_default.json`:

```json
{
  "green_at_s": 1.0,
  "inference_latency_s": 0.0,
  "camera_unavailable_at_s": null,
  "camera_stall_at_s": null,
  "max_duration_s": 120.0,
  "signs": [
    {"x_m": -1.0, "y_m": 4.0, "route": "left",  "score": 0.9, "depth_m": 1.5, "visible_within_m": null},
    {"x_m": -1.0, "y_m": 1.1, "route": "left",  "score": 0.9, "depth_m": 1.5, "visible_within_m": null},
    {"x_m": 1.0,  "y_m": 1.1, "route": "left",  "score": 0.9, "depth_m": 1.5, "visible_within_m": null},
    {"x_m": 1.0,  "y_m": 4.0, "route": "right", "score": 0.9, "depth_m": 1.5, "visible_within_m": null}
  ]
}
```

**Validação:**

- `green_at_s >= 0`, `inference_latency_s >= 0` e `max_duration_s > 0`;
- `route` é um dos 6 valores de `Route`;
- `0 <= score <= 1`;
- `depth_m` é `null` ou `> 0`;
- `visible_within_m` é `null` ou `> 0`;
- `camera_unavailable_at_s` e `camera_stall_at_s` são `null` ou `>= 0`;
- não há duas placas na mesma esquina.

**`ScenarioProcessor(scenario, start_s, target: Callable[[], Corner], pose: Callable[[], Pose], sleep: Callable[[float], None])`** implementa `FrameProcessor`:

- primeiro `sleep(inference_latency_s)`, se for `> 0`;
- `TRAFFIC_LIGHT`: `StartLightState(START_AUTHORIZED, True, None, 0)` se `frame.stamp_s - start_s >= green_at_s`, e `StartLightState(WAITING_RED, False, None, 0)` caso contrário;
- `SIGNS`: busca a placa da esquina `target()`, com coordenadas iguais dentro de 1e-6. Ela só aparece se `visible_within_m` for `null` ou se `hypot(pose − alvo) <= visible_within_m`;
  - se aparece: `SignObservation(Route(route), score, "accepted", (), (0.0, 0.0, 10.0, 10.0))` e `sign_depth_m = depth_m`;
  - se não: `SignObservation(None, 0.0, "no_detection")` e `None`.

`target`/`pose` são lidos de outra thread. Isso é aceitável só no harness offline, onde `Pose` e `Corner` são imutáveis e trocados por atribuição. Registre isso na docstring.

### 5.5 Montagem e execução (`app.py`)

```python
@dataclass(frozen=True)
class RunSummary:
    state: MissionState
    failsafe_reason: FailsafeReason | None
    elapsed_s: float
    corners_passed: int
    exit_code: int
    esp32_mode: str | None          # só no mock: DriveMode final do dispositivo simulado

class MissionApp:                   # tudo montado, nada rodando
    manager: MissionManager; runner: MissionRunner; backend: RobotBackend
    perception: ThreadedPerception; clock: Callable[[], float]; device: MockEsp32Device | None

def check_config(mode: str, config_dir: Path, project_dir: Path) -> list[str]: ...
def build_mock_app(config_dir: Path, scenario_path: Path, time_mode: str,
                   stop_event: threading.Event) -> MissionApp: ...
def build_esp32_app(config_dir: Path, project_dir: Path, stop_event: threading.Event) -> MissionApp: ...
def run_app(app: MissionApp, should_stop: Callable[[], str | None]) -> RunSummary: ...
```

**`check_config`:**

- carrega `bridge`, `camera`, `traffic_light`, `navigation`, `vision`, `mission` e o veículo do modo (`vehicle_sim.json` no `mock`, `vehicle.json` no `esp32`);
- no `mock`, também o roteiro padrão;
- constrói um `CircuitNavigator`, puro, para checar velocidades contra o veículo;
- chama `check_mission_compatibility(mission, navigation, resolve_detector_confidence(vision, project_dir))`;
- devolve uma linha por arquivo validado e propaga `ConfigError`/`ValueError`;
- não abre hardware e não importa `torch`.

**`build_mock_app`:**

- configs como em `check_config`, mais `FreeRunningMockEsp32Backend`;
- `WheelOdometry` na largada e `CircuitNavigator`;
- `SyntheticCamera` (tamanho, `fps` e `frame_timeout_s` do `camera.json`);
- `ScenarioProcessor(target=navigator.target, pose=odometry.pose)` via `lambda`, e `ThreadedPerception(camera, processor, clock, mission.perception_join_timeout_s)`;
- `MissionManager(..., control_period_s=backend.command_period_s)` e `MissionRunner`.

Os dois modos de tempo:

- `time_mode == "real"`: `clock = time.monotonic` e `sleep = stop_event.wait`. O `sleep` acorda na hora com o sinal.
- `time_mode == "sim"`:
  - `clock = SimClock()`;
  - `sleep(dt)`: chama `perception.wait_idle(mission.perception_join_timeout_s)`, levanta `RuntimeError` se der `False`, e então faz `clock.advance(dt)`;
  - em tempo `sim`, a `SyntheticCamera` usa o `SimClock` como `waiter`, então a captura avança junto com o relógio;
  - com `inference_latency_s > 0`, levanta `ConfigError`.

O `sleep` real do `ScenarioProcessor` é `time.sleep` no tempo `real` e não existe no `sim`.

**`build_esp32_app`:** carrega os configs com `vehicle.json`, então o `ConfigError` do `L-012` sai antes de qualquer abertura. Depois:

1. `detector = build_sign_detector(vision, project_dir)` e `check_mission_compatibility(..., detector.confidence)`;
2. `bus = SmbusI2cBus(bridge.i2c_bus_path)` e `Esp32I2cBackend(bus, bridge, vehicle, time.monotonic)`;
3. `RealSenseCamera(camera, time.monotonic)`, `DetectorProcessor(TrafficLightDetector(tl), detector, camera)` e `ThreadedPerception(..., time.monotonic, mission.perception_join_timeout_s)`.

`esp32_i2c` e `realsense` são importados dentro da função. Se algo falhar no meio da montagem, feche o que já foi aberto (backend e câmera) antes de propagar.

**`run_app`:**

```text
start = clock(); perception.start()
try:
    runner.run(should_stop)            # should_stop combina o pedido externo e max_duration_s (mock)
except Exception:
    LOGGER.exception(...); exit_code = 4      # não relança: o resumo e o código de saída saem normalmente
finally:
    1. backend.stop()        (try/except OSError, LinkLostError → log ERROR)
    2. perception.close()    (False → log ERROR)
    3. backend.close()       (try/except → log ERROR)
```

Cada passo do `finally` roda mesmo que o anterior falhe.

`exit_code` depende do estado final:

| Situação | `exit_code` |
|---|---|
| `FINISHED` | 0 |
| `FAILSAFE` com motivo `ABORTED` | 3 |
| Outro `FAILSAFE` | 1 |
| Exceção | 4 |

O `max_duration_s` do roteiro (mock) vira `should_stop` → `"max_duration"`.

### 5.6 CLI (`__main__.py`)

```text
python -m robocar [--mode {mock,esp32}] [--check-config] [--time {real,sim}]
                  [--scenario PATH] [--max-duration-s S] [--config-dir DIR]
                  [--yes] [--log-level {DEBUG,INFO,WARNING,ERROR}]
```

**Argumentos:**

| Argumento | Padrão | Regras |
|---|---|---|
| `--mode` | `mock` | |
| `--time` | `real` | `sim` só com `mock`; caso contrário, erro de uso (código 2) |
| `--scenario` | `config/scenarios/mock_default.json` | Só com `mock` |
| `--max-duration-s` | | Sobrepõe o do roteiro; vale nos dois modos; `> 0` |
| `--config-dir` | `CONFIG_DIR` | Também define onde procurar `vehicle*.json` e `scenarios/` |
| `--yes` | | Dispensa a confirmação D16; só tem efeito no `esp32` |
| `--log-level` | `INFO` | Via `logging.basicConfig`, formato `%(asctime)s %(levelname)s %(name)s %(message)s` |

**Fluxo de `main(argv=None) -> int`:**

1. `argparse`.
2. `--check-config`:
   - imprime as linhas de `check_config` e `CONFIG OK` e devolve 0;
   - com `ConfigError`/`ValueError`, imprime `CONFIG ERROR: <mensagem>` no stderr e devolve 2.
3. `esp32` sem `--yes`:
   - se `sys.stdin.isatty()`, pergunta e só segue com a resposta exata `SIM`;
   - caso contrário, recusa e devolve 2.
4. Cria `stop_event` e instala tratadores de `SIGINT` e `SIGTERM` que gravam o nome do sinal e fazem `stop_event.set()`. Os tratadores anteriores são guardados e restaurados num `finally`. A instalação só acontece na thread principal.
5. Monta o app. Uma falha de config devolve 2.
6. `summary = run_app(app, should_stop)`, em que `should_stop` devolve o nome do sinal se `stop_event` estiver ativo, ou `"max_duration"`, ou `None`.
7. Imprime uma linha no stdout:

   ```text
   RESULT state=<STATE> reason=<motivo|-> elapsed_s=<.2f> corners=<n> exit=<código> [esp32_mode=<MODO>]
   ```

8. Devolve `summary.exit_code`.

`if __name__ == "__main__": sys.exit(main())`.

### 5.7 Testes

- **`test_threaded_perception.py`** (threads reais, sincronizadas com `threading.Event`, sem asserções de tempo além de timeouts generosos de 2 s):
  - A3 inteiro;
  - **T1:** com o processador bloqueado num `Event` processando `SIGNS`:
    - chame `invalidate()` e solte o processador. O próximo `step(SIGNS)` não devolve aquele resultado, apenas um batimento ou `None`, e só uma amostra processada depois do novo pedido aparece;
    - o mesmo com troca `TRAFFIC_LIGHT → SIGNS` sem `invalidate` explícito;
  - **batimento:** com o processador bloqueado, a câmera produzindo quadros novos faz `step` devolver amostras com `light`/`sign` `None` e `stamp_s` crescente;
  - **T3:**
    - `threading.enumerate()` mostra as duas threads com `daemon is True`;
    - com o processador travado, `close()` devolve `False` em menos de `join_timeout_s + 0.5` s (use `join_timeout_s = 0.3`), `caplog` tem `WARNING`, e o espião de `camera.close` não foi chamado. Solte o processador no fim do teste;
  - "último quadro": com o processador bloqueado num `Event` e a câmera de teste incrementando o `stamp` a cada `read`, a câmera só é lida uma vez por pedido. Liberado o processador, chamadas repetidas a `step` não devolvem dois resultados seguidos sem um novo pedido.
- **`test_offline.py`:**
  - `SimClock`;
  - `SyntheticCamera`, incluindo a desconexão;
  - `load_scenario`, com um `ConfigError` por regra;
  - `ScenarioProcessor`: verde no tempo, placa só da esquina-alvo, `visible_within_m` e latência chamando o `sleep` injetado.
- **`test_app.py`** (`--time sim` por `build_mock_app` + `run_app`, com roteiros em `tmp_path`):
  - roteiro padrão até `FINISHED`, código 0, `corners_passed == 4`;
  - `NO_STRAIGHT` em (−1, 4) vindo do leste: `right` está fora do grid, então `next_corner` = (−1, 1,1);
  - `NO_LEFT` em (−1, 1,1) vindo do norte: `straight` primeiro, então (−1, −1,1). Termina por `max_duration_s` com código 3;
  - `visible_within_m: 0.4` na esquina 1: o evento `corner_reached_without_sign` aparece e depois vem `FINISHED`;
  - esquina 1 sem placa: `SIGN_TIMEOUT`, código 1;
  - `camera_unavailable_at_s: 5.0`: `CAMERA_UNAVAILABLE`, código 1;
  - processador que levanta `ZeroDivisionError` (`ScenarioProcessor` com `monkeypatch`): código 4, `stop` enviado e thread encerrada;
  - `check_config` nos três casos de A8;
  - em todos os casos ponta a ponta, grave os bytes com `monkeypatch` em `app.device.write`, decodifique todos com `decode_command` e confira que o último tem modo `STOP_ESTOP`.
- **`test_realtime.py`** (tempo real, cerca de 3 s por caso):
  - **T2, sem alarme falso:** latência 0,3 e 0,45, `green_at_s = 1000` (a missão fica em `WAIT_TRAFFIC_LIGHT` com a percepção ativa) e `max_duration_s = 2.5`. O fim é `FAILSAFE(ABORTED)` e nunca `CAMERA_STALE`, e houve pelo menos 4 amostras com `light` não `None`;
  - **T2, câmera travada:** latência 0,3, `green_at_s = 1000` e `camera_stall_at_s = 1.0`. O fim é `FAILSAFE(CAMERA_STALE)`, e o instante do evento fica entre `1.0 + camera_stale_timeout_s − 0.05` e `1.0 + camera_stale_timeout_s + 0.2 + frame_timeout_s`;
  - A4, parametrizado em latência 0,12 e 0,3, com `green_at_s = 0.3` e `max_duration_s = 2.5`. Registre os instantes de cada `write` no mock;
  - SIGINT em processo: `threading.Timer(1.0, os.kill, (os.getpid(), signal.SIGINT))` com `main(["--mode", "mock", "--max-duration-s", "10", "--config-dir", ...])`. Código 3, e o tratador do pytest restaurado depois (compare `signal.getsignal`).
- **`test_cli.py`** (subprocesso `[sys.executable, "-m", "robocar", ...]`, com `cwd=robocar`, `PYTHONPATH=src`):
  - `--mode mock --time sim`: código 0 e a linha `RESULT state=FINISHED ... corners=4 exit=0 esp32_mode=STOP_ESTOP`;
  - `--check-config` nos modos `mock` e `esp32`: códigos 0 e 2;
  - `--time sim --mode esp32`: código 2;
  - `esp32` sem `--yes` e com stdin não interativo: código 2;
  - SIGTERM depois de cerca de 1,5 s em `--mode mock --time real`: código 3 e `reason=aborted` no `RESULT`;
  - **T3 em subprocesso:** roteiro em `tmp_path` com `inference_latency_s = 30` e SIGTERM depois de 1,5 s. O processo termina com código 3 em menos de 6 s, e o stderr tem o aviso de thread que não terminou;
  - imports (A9): `-c` que roda `main(["--mode","mock","--time","sim"])` e imprime se `torch`, `smbus2` ou `pyrealsense2` estão em `sys.modules`.
- **`test_camera.py`:** `pyrealsense2` falso via `monkeypatch.setitem(sys.modules, ...)`, com `pipeline`, `config`, `stream`, `format` e `enable_depth=False`. `poll_for_frames` devolve dois framesets e depois um falsy, e o `read` devolve o último.

### 5.8 Checklist de pista (`docs/checklist-pista.md`)

Seções curtas em lista de verificação, seguindo `skills/writing.md`:

1. **Pré-requisitos:**
   - o firmware implementa o contrato 6.1 (`L-004`); sem isso, parar aqui;
   - `vehicle.json` preenchido (`L-012`), com `python -m robocar --mode esp32 --check-config` dando `CONFIG OK`;
   - `pyrealsense2` instalado na RPi5;
   - bateria carregada.
2. **Bancada, com as rodas fora do chão:**
   - `i2cdetect -y 1` mostra `42`;
   - o cabo e a fonte da RealSense D435i estão OK, e `rs-enumerate-devices` mostra a câmera;
   - a primeira execução usa `--mode esp32 --max-duration-s 5` e confirma `STOP_ESTOP` no fim;
   - Ctrl+C no meio para as rodas na hora;
   - teste do watchdog: com o carro andando na bancada, desconectar o SDA ou matar o processo com `kill -9` para as rodas em até 250 ms;
   - o e-stop físico leva a `FAILSAFE(estop_active)`.
3. **Pista:**
   - largada em (3,5; 4,0) apontando para oeste;
   - semáforo visível;
   - primeiro uma volta com `--max-duration-s` curto;
   - conferir no log os eventos `sign_confirmed` e a distância de leitura;
   - registrar a latência real da percepção (`L-009`).
4. **Depois:** anotar ajustes de `mission.json` e `navigation.json`, sem tocar no código.

### 5.9 Ajustes em testes existentes (só estes)

- `tests/conftest.py`: a fixture `vehicle` passa a carregar `config/vehicle_sim.json` com `load_vehicle`. Os valores não mudam.
- `tests/test_settings.py`:
  - casos de `perception_join_timeout_s`;
  - D20: a chave desconhecida no `vision.json` agora é recusada, e um teste antigo que afirmava "chave legada aceita" muda para "recusada";
  - `vehicle_sim.json` carrega.
- `tests/test_layout.py`:
  - `vehicle_sim.json`, `scenarios/mock_default.json` e `docs/checklist-pista.md` passam a constar no layout;
  - `app.py` e `__main__.py` podem importar backends concretos, mas `smbus2` e `pyrealsense2` só dentro de função (o teste de import tardio existente continua valendo).
- As percepções roteirizadas de `tests/test_mission.py`, `test_mission_failsafe.py` e `test_mission_closed_loop.py` ganham um `invalidate()` sem efeito, porque o protocolo mudou. Nenhuma asserção muda.
- Um teste novo em `test_mission.py` confere que o manager chama `invalidate()` a cada troca de modo de percepção.
- `tests/test_mission.py`, `test_mission_failsafe.py` e `test_mission_runner.py` recebem só testes novos:
  - `abort` em estado ativo, terminal e antes de `start`;
  - `run(should_stop)`.

### 5.10 Travas do humano (aprovação de 2026-12-03)

- **T1. Geração nos resultados.** Ver 5.2: a geração vai em cada pedido e em cada resultado. `invalidate()` é chamado pelo `MissionManager` a cada troca de modo, e o `step` também invalida quando o modo pedido muda. Um resultado de geração antiga nunca é devolvido.
- **T2. Câmera parada × inferência lenta.**
  - Ver 5.2: a captura fica numa thread própria e os batimentos chegam a cada quadro, então a referência de câmera parada do `MissionManager` (C3, inalterada) mede a câmera, não a inferência.
  - A detecção real continua: sem quadros, não há batimentos, e a falha vem em `camera_stale_timeout_s`.
  - A regra de 5.5 que recusava `inference_latency_s > 0` no `sim` continua. Não existe validação de latência contra `camera_stale_timeout_s`: ela não é mais necessária.
- **T3. Encerramento com thread travada.** Ver 5.2: as threads são `daemon=True`, o `close()` tem prazo total e não chama `camera.close()` com thread viva, só registra um `WARNING`. `run_app` segue para `backend.close()`, e o processo sai com o código certo.

## 6. Steps

- [x] **S1. Configs e D20**
  - Files: `config/vehicle_sim.json`, `config/mission.json`, `config/vision.json`, `src/robocar/settings.py`, `tests/conftest.py`, `tests/test_settings.py`, `tests/test_layout.py`
  - Do: D17, D20, `perception_join_timeout_s`.
  - Test: `tests/test_settings.py tests/test_layout.py` e depois a suíte inteira, que não pode mudar com a nova fixture.
  - Done when: verde.

- [x] **S2. Processador, abort e runner**
  - Files: `src/robocar/mission/perception.py`, `manager.py`, `runner.py`, `__init__.py`, `tests/test_mission*.py`
  - Do: 5.3 (`mission/*`), incluindo `invalidate` (T1).
  - Test: `tests/test_perception.py tests/test_mission.py tests/test_mission_failsafe.py tests/test_mission_runner.py`.
  - Done when: verde, com os testes do C3 inalterados.

- [x] **S3. `ThreadedPerception`**
  - Files: `src/robocar/mission/threaded_perception.py`, `tests/test_threaded_perception.py`
  - Do: 5.2 e 5.10.
  - Test: o arquivo, 20 vezes seguidas sem falha intermitente: `for i in $(seq 20); do .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_threaded_perception.py || break; done`.
  - Done when: 20/20 verdes.

- [x] **S4. Mock livre, RealSense e detector**
  - Files: `src/robocar/bridge/mock_esp32.py`, `src/robocar/camera/realsense.py`, `src/robocar/signs/factory.py`, `tests/test_mock_esp32.py`, `tests/test_camera.py`
  - Do: 5.3.
  - Test: esses arquivos.
  - Done when: verde.

- [x] **S5. Offline**
  - Files: `src/robocar/offline.py`, `config/scenarios/mock_default.json`, `tests/test_offline.py`
  - Do: 5.4.
  - Test: `tests/test_offline.py`.
  - Done when: verde.

- [x] **S6. App**
  - Files: `src/robocar/app.py`, `tests/test_app.py`
  - Do: 5.5.
  - Test: `tests/test_app.py`.
  - Done when: verde.

- [x] **S7. CLI e tempo real**
  - Files: `src/robocar/__main__.py`, `tests/test_cli.py`, `tests/test_realtime.py`
  - Do: 5.6.
  - Test: os dois arquivos, 5 vezes seguidas sem falha intermitente.
  - Done when: 5/5 verdes.

- [x] **S8. Docs**
  - Files: `docs/checklist-pista.md`, `README.md` (de `robocar/`)
  - Do: 5.8 e a seção "Executar", seguindo `skills/writing.md`.
  - Test: A12.
  - Done when: os dois arquivos estão prontos.

- [x] **S9. Verificação completa**
  - Do: seção 7 inteira. Registre no Report o tempo total da suíte e o `RESULT` do modo `mock`.
  - Done when: tudo confere.

## 7. Verification

```bash
cd robocar && PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider    # todos verdes, < 60 s
cd robocar && .venv/bin/python -m ruff check src tests --no-cache                             # 0 problemas
cd robocar && PYTHONPATH=src .venv/bin/python -m robocar --mode mock --time sim               # RESULT state=FINISHED ... exit=0
cd robocar && PYTHONPATH=src .venv/bin/python -m robocar --mode mock --check-config           # CONFIG OK, código 0
cd robocar && PYTHONPATH=src .venv/bin/python -m robocar --mode esp32 --check-config          # código 2, cita as 3 chaves do L-012
cd robocar && sha256sum models/signs/*.pt                                                     # = manifest.json
git -C robocar/firmware/trekking-firmware-ESP32 status --short                                # vazio
git -C robocar/firmware/trekking-firmware-ESP32 rev-parse --short HEAD                        # 4d5b183
cd robocar && grep -rn "time.sleep\|import time" src/robocar/mission                          # vazio
git status --short                                                                            # só arquivos da seção 4
```

## 8. Stop conditions

- Qualquer teste ou comando que abra `/dev/i2c*`, `/dev/tty*`, câmera real, `ros2 launch` ou `gz sim`, ou que rode `--mode esp32` sem `--check-config`.
- Necessidade de editar o firmware, os pesos, `sim/`, `_para_revisar_excluir/`, `POLARIS.md`, `AGENT.md` ou `PROJECT.md`.
- Um teste do C1–C3 só passaria mudando o que afirma, fora dos ajustes de 5.9.
- Um teste com thread que falha de forma intermitente e não estabiliza sem `sleep` arbitrário ou relaxar a asserção de A4: registre os números e pare.
- A missão roteirizada não termina com os valores atuais de `mission.json`/`navigation.json`.
- Apagar qualquer arquivo existente. D20 edita o conteúdo do `vision.json`, não apaga o arquivo.

---

## 9. Report

### 9.1 Implemented

- **S1:** `config/vehicle_sim.json` (D17, usado pela fixture `vehicle` do `conftest.py`). `perception_join_timeout_s` (2.0) em `mission.json` e `MissionConfig`. D20: `vision.json` só com `sign_roi` e `sign_detector`; `VISION_UNUSED_KEYS` e o parâmetro `ignored` de `_open`/`_Section` removidos; chaves legadas agora são recusadas.
- **S2:** `FrameProcessor` e `DetectorProcessor` extraídos em `mission/perception.py` (`InlinePerception` delega a ele); `Perception.invalidate()`. `MissionManager` chama `invalidate()` a cada troca de modo de percepção, e ganhou `FailsafeReason.ABORTED` e `abort(now_s, detail)`. `MissionRunner.run(should_stop)`.
- **S3:** `mission/threaded_perception.py`: captura contínua e inferência sob pedido em duas threads `daemon`, estado sob uma `Condition`, geração em pedidos e resultados (T1), batimentos por quadro novo (T2), `close()` com prazo total e sem `camera.close()` com thread viva (T3), `wait_idle`.
- **S4:** `FreeRunningMockEsp32Backend`; `RealSenseCamera.read` esvazia `poll_for_frames`; `resolve_detector_confidence` em `signs/factory.py` (lê o manifesto por `json`, sem `torch`).
- **S5:** `offline.py`: `SimClock`, `RealTimeWait`, `SyntheticCamera`, `ScenarioConfig`/`load_scenario`, `ScenarioProcessor`; `config/scenarios/mock_default.json`.
- **S6:** `app.py`: `check_config`, `build_mock_app` (tempos `real` e `sim`), `build_esp32_app` (com `ExitStack` para fechar o que abriu), `run_app` com limpeza garantida, `RunSummary` e códigos de saída 0 a 4.
- **S7:** `__main__.py` com `argparse`, confirmação `SIM`, tratadores de `SIGINT`/`SIGTERM` restaurados no `finally`, linha `RESULT` e `--check-config`. Testes: `test_cli.py` (subprocessos), `test_realtime.py`.
- **S8:** `docs/checklist-pista.md` e a seção "Executar" do `README.md` (comando de pytest alinhado, explicação das duas chaves de confiança sem `sign_score`, link do checklist).
- **S9:** verificação completa da seção 7 (9.2).

### 9.2 Verification results

| Check | Command | Result |
|---|---|---|
| Suíte inteira | `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider` | 403 passed em 31,4 s (tempo de parede 32,4 s); os 291 testes do C3 continuam passando |
| Lint | `.venv/bin/python -m ruff check src tests --no-cache` | All checks passed |
| S3, 20 repetições | `tests/test_threaded_perception.py` em laço | 20/20 verdes (e 60/60 depois do ajuste de um teste, ver 9.4) |
| S7, 5 repetições | `tests/test_cli.py tests/test_realtime.py` em laço | 5/5 verdes (23 testes, cerca de 21 s cada) |
| Missão mock | `PYTHONPATH=src .venv/bin/python -m robocar --mode mock --time sim` | `RESULT state=FINISHED reason=- elapsed_s=36.90 corners=4 exit=0 esp32_mode=STOP_ESTOP`, código 0 |
| Config mock | `... --mode mock --check-config` | 8 arquivos `OK`, `CONFIG OK`, código 0 |
| Config esp32 | `... --mode esp32 --check-config` | código 2, cita `max_speed_m_s`, `max_wheel_rad_s` e `encoder_ticks_per_rev` |
| Pesos | `sha256sum models/signs/*.pt` | iguais ao `manifest.json` (`70e896c4...`, `abce0240...`) |
| Firmware | `git -C robocar/firmware/trekking-firmware-ESP32 status --short` e `rev-parse --short HEAD` | vazio e `4d5b183` |
| Sem `time` na missão | `grep -rn "time.sleep\|import time" src/robocar/mission` | vazio |
| Arquivos | `git status --short` | só arquivos da seção 4, mais `PROJECT.md`, que o planner já alterou |
| Margem de T2 | stall em tempo real, 6 execuções | `CAMERA_STALE` em 1,70 a 1,80 s; limites do teste: 1,45 a 1,95 s |

### 9.3 Deviations from the plan

- **Resultado só depois de um quadro mais novo (`ThreadedPerception`, 5.2 passo 4).** O desenho original devolvia o resultado assim que ficava pronto. Com a câmera parada (`camera_stall_at_s`), a inferência em andamento e mais um pedido sobre o último quadro devolviam resultados até cerca de 1,6 s, e o `CAMERA_STALE` saía em 2,10 s, fora do limite de A14 T2 (1,95 s). Agora o resultado guardado só é devolvido quando existe um quadro capturado depois do dele. Sem quadro novo, o resultado fica pendente e nenhum pedido novo é feito. Com câmera viva o atraso é de um quadro (cerca de 33 ms). Não muda interface nem formato.
- **`RealTimeWait(clock)`** recebe o relógio. No tempo `real`, o relógio do app é `time.monotonic()` menos o instante da montagem, para que `camera_unavailable_at_s`, `camera_stall_at_s`, `green_at_s` e `max_duration_s` sejam relativos à montagem (com `time.monotonic()` puro, o tempo de funcionamento do computador os tornaria absolutos).
- **Tempo `sim`:**
  - a `SyntheticCamera` usa período de metade do período de controle (um quadro por passo do relógio), em vez de `1/fps`, para que `wait_idle` (`stamp >= clock()`) seja sempre atingível;
  - `sleep` espera `wait_idle` antes e depois de avançar o relógio, para cada tick começar com um quadro do instante atual (determinismo);
  - `camera_stall_at_s` também levanta `ConfigError` no `sim`, junto com `inference_latency_s > 0`.
- **`build_mock_app` e `build_esp32_app`** ganharam o parâmetro opcional `max_duration_s` (sobreposição de `--max-duration-s`), e `MissionApp` o campo `max_duration_s`. `run_app` compõe o limite com `should_stop`.
- **Testes de CLI do modo `esp32` em processo, não em subprocesso**, para obedecer à regra de nunca rodar `python -m robocar --mode esp32` sem `--check-config`: `--time sim --mode esp32` e `--scenario` com `esp32` usam `main([...])` com `SystemExit` 2; a recusa sem `--yes` e a confirmação `SIM` usam `main` com `build_esp32_app`/`_run` trocados por fakes que falham se chamados.
- **Teste T3 em subprocesso** usa um driver `-c` que anuncia `PROCESSING` (stdout) quando a inferência entra no processador travado e só então envia o `SIGTERM`, em vez de esperar o log `mission_started` (que deixaria uma corrida de poucos ms). O roteiro tem `inference_latency_s = 30`, como no plano.
- **"Câmera lida uma vez por pedido" (5.7)** não se aplica ao desenho de duas threads (a captura lê sem parar). O teste equivalente confere que o processador recebe o quadro mais recente (`stamp` do terceiro de três quadros) e que há no máximo uma inferência e um resultado pendentes.
- **Cenário `NO_LEFT` em (−1; 1,1) (5.7):** o carro segue em frente para (−1; −1,1), onde o roteiro padrão não tem placa. Sem o limite de tempo, termina em `SIGN_TIMEOUT` aos 29 s. O teste usa `max_duration_s = 20` e confere código 3, como o plano pede.
- **Teste de `build_esp32_app` (I4):** só o caminho que levanta `ConfigError` antes de abrir hardware, com cópia temporária do `vehicle.json` com valor nulo. A montagem real não foi exercitada.

### 9.4 Problems encountered and fixed

- `CAMERA_STALE` tardio com a câmera parada (T2): causa e correção em 9.3.
- Ruff `BLE001` nos `except Exception` das threads: cada um agora registra com `LOGGER.exception` antes de guardar o erro, sem `noqa` nem `ignore`.
- Teste intermitente (cerca de 1 em 10 execuções) em `test_threaded_perception.py`: o teste liberava quadros enquanto a thread de inferência ainda não tinha consumido o pedido, e ela pegava o quadro 2, o mais recente, como deve. Corrigido esperando `processor.wait_calls(1)` antes de liberar o processador; depois, 60/60.
- `tests/conftest.py` perdeu a constante `URDF_VEHICLE`, que ninguém mais usava, e o `ruff` pediu a ordenação de imports (`--fix`, só linhas de import).

### 9.5 Blocked or unresolved

None.

### 9.6 Observations

- `build_esp32_app` e o fluxo real do `--mode esp32` (I2C, RealSense, detector treinado, `SmbusI2cBus`) não foram exercitados, por regra. Só o `--check-config` e as recusas rodaram.
- `offline.py` usa `_open` e `_Section._fail` de `settings.py`, que são privados (previsto no plano para `_open`; `_fail` é extra). Dividir `settings.py` (`L-010`) deve expor uma API pública de leitura de JSON.
- `MissionManager._enter_failsafe` não chama `perception.invalidate()` (o modo vai a `OFF` direto). Sem consequência, porque `run_app` fecha a percepção em seguida.
- Quando o limite de tempo acaba, o `RESULT` mostra `reason=aborted`, igual ao Ctrl+C. O motivo (`max_duration` ou `SIGINT`) fica só no campo `detail` do evento `failsafe`, no log.
- A suíte passou de 4,6 s para 31 s, quase tudo em `test_realtime.py` e `test_cli.py` (cerca de 21 s), por serem em tempo real.
- Um `RealSenseCamera.read` que devolve o quadro mais novo descarta quadros intermediários da fila do driver, o que é o pedido (A10).

### 9.7 Proposed next steps

- `L-004` (firmware) e `L-012` (três medidas do `vehicle.json`): pré-requisitos do checklist de pista; sem eles, `--mode esp32` não pode ser testado no carro.
- Depois deles, rodar o checklist em bancada com as rodas fora do chão e registrar a latência real da percepção (`L-009`).
- M5 (Gazebo, `L-005`): `GazeboBackend` atrás da mesma interface `RobotBackend`; o `build_*_app` de `app.py` já separa a montagem por modo.
- `L-010` e `L-013`: `settings.py` passou de 520 para cerca de 515 linhas, `manager.py` tem cerca de 390.

---

## 10. Review

**Verdict:** ACCEPTED (revisão 1)

| Criterion | Met | Evidence |
|---|---|---|
| A1 | sim | 403 passed em 31,97 s (rerodado pelo planner; limite de 60 s); nenhum acesso a câmera, I2C ou serial |
| A2 | sim | `ruff check src tests --no-cache`: All checks passed (rerodado) |
| A3 | sim | `test_threaded_perception.py` 20/20 (rerodado pelo planner); código de `threaded_perception.py` lido |
| A4 | sim | `test_realtime.py` (0,12 s e 0,3 s), 5/5 junto com `test_cli.py` (rerodado) |
| A5 | sim | `RESULT state=FINISHED reason=- elapsed_s=36.90 corners=4 exit=0 esp32_mode=STOP_ESTOP` (rerodado) |
| A6 | sim | `test_app.py`: proibição, espera com recuperação e com timeout, câmera perdida, erro interno; pacotes decodificados até `STOP_ESTOP` |
| A7 | sim | SIGINT em processo e SIGTERM em subprocesso com código 3; tratadores restaurados (`__main__.py`, `finally`) |
| A8 | sim | `--check-config`: `mock` dá `CONFIG OK`; `esp32` sai com código 2 e cita as 3 chaves do `L-012` (rerodado) |
| A9 | sim | Teste de subprocesso em `test_cli.py` sobre `sys.modules` |
| A10 | sim | `realsense.py` esvazia `poll_for_frames`; teste com `pyrealsense2` falso |
| A11 | sim | `vision.json` só com `sign_roi`/`sign_detector`; `VISION_UNUSED_KEYS` removido; carregador estrito |
| A12 | sim | `docs/checklist-pista.md` com `L-004` como primeiro item; citado no README |
| A13 | sim | Hashes e firmware (`4d5b183`, status vazio) conferem; `grep` em `mission/` vazio |
| A14 | sim | **T1:** geração em pedido e resultado, `invalidate()` em `_transition`. **T2:** captura contínua com batimentos; os testes de 0,3 s e 0,45 s não dão `CAMERA_STALE`, e a câmera travada dá entre 1,70 e 1,80 s. **T3:** threads `daemon`; `close()` com prazo e sem `camera.close()` com thread viva; teste em subprocesso com código 3 |

**Findings:**
- **`from time import monotonic` em `threaded_perception.py`.** Passa no `grep` de A13 e é o que 5.2 pede para o prazo do `join`, porque o relógio injetado pode ser simulado. Aceito: o tempo da lógica da missão continua injetado.
- **Resultado retido até um quadro mais novo (9.3).** Melhora T2: um resultado sobre um quadro velho não prova que a câmera está viva, e com a câmera ativa o custo é cerca de 33 ms. Aceito.
- **Limpeza em `run_app`.** `stop()`, `close()` da percepção e `close()` do backend ficam cada um no seu `try`, e uma exceção vira código 4 sem propagar. Isso confere com 5.5.
- **`build_esp32_app` real não foi exercitado.** É correto pela regra do humano. O checklist e o `L-004` cobrem o primeiro uso.

| Report item | Disposition |
|---|---|
| 9.3 resultado só depois de um quadro mais novo | aceito |
| 9.3 relógio real relativo à montagem; `RealTimeWait(clock)` | aceito |
| 9.3 tempo `sim` com um quadro por passo e `wait_idle` duplo; `camera_stall_at_s` recusado no `sim` | aceito (determinismo) |
| 9.3 `max_duration_s` em `build_*_app`/`MissionApp` | aceito |
| 9.3 testes do `esp32` em processo, com fakes | aceito (regra do humano) |
| 9.3 sincronização `PROCESSING` no teste T3 | aceito |
| 9.3 teste "quadro mais recente" no lugar de "uma leitura por pedido" | aceito (consequência da captura contínua de T2) |
| 9.3 cenário `NO_LEFT` com `max_duration_s = 20` | aceito |
| 9.4 correções | aceito |
| 9.6 `build_esp32_app` sem exercício real | já em `L-004` e no checklist |
| 9.6 `offline.py` usa privados de `settings.py` | LATER L-010 (API pública de leitura no desmembramento) |
| 9.6 `_enter_failsafe` sem `invalidate()` | aceito (sem consequência; `run_app` fecha a percepção) |
| 9.6 `RESULT` com `reason=aborted` para sinal e limite de tempo | LATER L-014 |
| 9.6 suíte em 31 s, por causa dos testes em tempo real | aceito (dentro de A1) |
| 9.7 `L-004`, `L-012`, `L-009`, `L-005`, `L-010`, `L-013` | já no LATER |
