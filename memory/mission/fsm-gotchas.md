# Máquina da missão: armadilhas não óbvias

**Escopo:** `robocar/src/robocar/mission/`, `robocar/config/mission.json`, `robocar/src/robocar/settings.py` (`check_mission_compatibility`), `robocar/tests/test_mission*.py`, `robocar/tests/test_sign_vote.py`, `robocar/tests/test_layout.py`.

- **Câmera parada só é checada em ticks de percepção** (`_perceive`), nunca em `OFF`. A referência `_stale_since_s` reinicia a cada mudança de modo em `_transition`. Uma longa permanência fora da janela não dispara `CAMERA_STALE` na entrada.
- **Cadência da percepção é contagem inteira de ticks:** `max(1, round(perception_period_s / control_period_s))`. Com 0,1 s e 0,02 s, são 5 ticks. Uma razão não inteira é arredondada em silêncio.
- **Log em dois loggers.** `robocar.mission` recebe só eventos (`TRANSITION`, `SIGN_CONFIRMED`, `CORNER_PASSED`, `FAILSAFE`). O teste de A11 exige que os registros INFO sejam exatamente os eventos. O runner loga em `robocar.mission.runner`. Não adicione INFO dentro de `tick`.
- **Fim checado em `NAVIGATE_TO_WAYPOINT` e em `DETECT_CORNER_SIGN`.** `start_finish` fica a exatamente 2,5 m de (1, 4) e (6, 4), igual a `sign_window_max_m`. Com a janela padrão, vindo do oeste, o fim sai de `NAVIGATE`. Com `sign_window_max_m` maior, sai de `DETECT`. Os dois caminhos estão testados.
- **`check_mission_compatibility` roda no construtor do `MissionManager`**, com `detector_confidence=None`. Uma configuração inválida falha na montagem, não no primeiro tick. A checagem do limiar real do detector (0,4 em `vision.json`) não roda no construtor; é tarefa da montagem no C4 (`L-003`).
- **Duas chaves de confiança, não confundir.** `mission.json` `sign_min_confidence` (0,6) decide o voto. `vision.json` `sign_detector.confidence` (0,4) é o filtro do detector. `vision.json` `sign_score` (0,8) é legada, está em `VISION_UNUSED_KEYS` e nenhum código a lê.
- **Placa aplicada só vale no próximo tick.** `set_sign` acontece depois do `update` do mesmo tick. No tick em que a placa é confirmada em `CORNER_WAIT_SIGN`, o comando ainda é `(0, 0)`.
- **Latch de placa é por perna.** `_sign_latched` e os votos zeram em `CORNER_PASSED`. Um segundo `set_sign` na mesma esquina levanta `RuntimeError` no navegador, então o latch do gerente é a primeira barreira.
- **Fail-safe é terminal.** Nos ticks seguintes só há `stop()`, e uma falha nele não propaga. Uma exceção inesperada entra em `FAILSAFE` como `UNEXPECTED_ERROR` e é relançada.
- **`test_layout.py` (A13) proíbe imports concretos na missão** (`smbus2`, `pyrealsense2`, `rclpy`). Os backends entram só pelas interfaces.
