# MEMORY.md: Agent Memory Catalog

Index of `polaris/memory/`. Agents read this catalog first, then open only the notes whose scope matches the current task.

Maintained by the aide (under planner direction) at cycle close. The `polaris/memory/` directory starts empty and is created on first write; notes may be organized into nested subdirectories (for example, `memory/subsystems/`, `memory/conventions/`, `memory/gotchas/`).

**Rules:**
- **High bar:** Record only what is non-obvious, cross-cutting, or costly to rediscover from code (subsystem contracts and boundaries, subtle invariants, gotchas, external API quirks, non-obvious test/build setup). Never duplicate code or mirror obvious file trees.
- **Scoped freshness:** Every entry lists the code paths or topic it covers. At cycle close, check only the notes whose scope overlaps the cycle's changed files; update or delete any note that is stale.

| Note | Scope (paths / topic) | Summary | Last verified |
|---|---|---|---|
| `memory/layout/kit-na-raiz-e-robocar.md` | `.gitignore`, `robocar/`, `_para_revisar_excluir/`, arquivos do loop na raiz | Kit na raiz sem subpasta `polaris/`; `robocar/` é a pasta única; firmware com git próprio, ignorado pela raiz | 2026-12-03 |
| `memory/build/torch-cpu-e-testes.md` | `robocar/requirements.txt`, `robocar/requirements-dev.txt`, `robocar/README.md`, `robocar/tests/`, `robocar/.venv/` | torch e torchvision do índice CPU juntos; testes só no `.venv`, sem cache de bytecode | 2026-12-03 |
| `memory/build/ruff-i001-e-cache.md` | `robocar/pyproject.toml`, `robocar/requirements-dev.txt`, `robocar/src/`, `robocar/tests/` | ruff 0.17.6 cobra ordem de imports (I001) nas regras padrão; rodar com `--no-cache`; sem ignores | 2026-12-03 |
| `memory/config/vehicle-json-null-e-fixture.md` | `robocar/config/vehicle.json`, `robocar/config/vehicle_sim.json`, `robocar/src/robocar/settings.py`, `robocar/src/robocar/app.py`, `robocar/tests/conftest.py` | `vehicle.json` recusado enquanto três campos são `null`; modo `mock` e testes usam `vehicle_sim.json`; `esp32` carrega o real, estrito | 2026-12-03 |
| `memory/navigation/parada-na-esquina.md` | `robocar/src/robocar/navigation.py`, `robocar/config/navigation.json`, `robocar/tests/test_navigation.py`, `robocar/tests/test_closed_loop.py`, `robocar/tests/test_mission*.py` | Com placa aplicada, a curva é fluida (`passed_corner` no mesmo `update`); sem placa, espera em `CORNER_REACHED` até `set_sign`; fim só na última esquina planejada | 2026-12-03 |
| `memory/mission/fsm-gotchas.md` | `robocar/src/robocar/mission/`, `robocar/src/robocar/app.py`, `robocar/config/mission.json`, `robocar/src/robocar/settings.py`, `robocar/tests/test_mission*.py`, `robocar/tests/test_sign_vote.py`, `robocar/tests/test_layout.py` | Armadilhas da FSM: batimento reinicia câmera parada, invalidação a cada troca de modo, cadência inteira, log em dois loggers, fim em dois estados, `ABORTED` só por `abort()`, chaves de confiança | 2026-12-03 |
| `memory/runtime/threaded-perception-e-cli.md` | `robocar/src/robocar/mission/threaded_perception.py`, `robocar/src/robocar/app.py`, `robocar/src/robocar/__main__.py`, `robocar/src/robocar/offline.py`, `robocar/src/robocar/bridge/mock_esp32.py`, `robocar/tests/test_threaded_perception.py`, `robocar/tests/test_realtime.py`, `robocar/tests/test_cli.py`, `robocar/tests/test_app.py` | Percepção em thread e modo offline: resultado só com quadro mais novo, tempo `sim` em passos, `close()` sem fechar câmera viva, sinais restaurados, `esp32` só em processo com peças falsas | 2026-12-03 |
| `memory/contracts/firmware-vs-contrato-i2c.md` | `robocar/src/robocar/bridge/`, `robocar/firmware/.../i2c_general.hpp`, `PROJECT.md` 6.1, `LATER.md` L-004 | Codec único em `bridge/protocol.py`; registrador dentro do CRC; SMBus só com `i2c_rdwr`; três divergências do firmware | 2026-12-03 |
| `memory/quarentena/sim-copias-e-trekking-2026.md` | `robocar/sim/**`, `navigation.py`, `robocar/config/navigation.json`, `_para_revisar_excluir/Trekking/.../Trekking_2026/` | `sim/` segue como cópia; `navigation.py` foi reescrito; originais e as 55 linhas de `git status` da quarentena devem ficar intactos | 2026-12-03 |
