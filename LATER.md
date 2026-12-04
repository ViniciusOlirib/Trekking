# LATER.md: Backlog

Everything known that is not in the current cycle, in priority order. Maintained by the planner under `POLARIS.md` section 6.4. Resolved items are deleted, and `LOGS.md` records the resolution.

Types: `bug`, `debt`, `improvement`, `idea`. IDs are never reused.

Next ID: L-017

## Must

Required for correctness or for a milestone. Each is scheduled before the milestone in `Due` closes.

| ID | Type | Item | Why it matters | Due | Origin |
|---|---|---|---|---|---|

## Should

Clear value, no deadline. Ordered by value.

| ID | Type | Item | Why it matters | Origin |
|---|---|---|---|---|
| L-010 | debt | Dividir `settings.py` (520 linhas após o C3) e decidir sobre `ruff format` (42 linhas com mais de 110 caracteres); alinhar o comando de pytest do README a `PYTHONDONTWRITEBYTECODE=1 ... -p no:cacheprovider`; expor uma leitura pública de JSON para `offline.py`, que hoje usa `_open`/`_Section._fail`. | Tamanho e consistência (AGENT 4.4) | Cycle 2, 9.6 |
| L-014 | improvement | Distinguir no `RESULT` da CLI o motivo do `ABORTED` (`SIGINT`, `SIGTERM`, `max_duration`). Hoje ele só aparece no `detail` do evento no log. | Diagnóstico em pista | Cycle 4, 9.6 |
| L-013 | debt | Separar tipos e eventos de `mission/manager.py` (382 linhas), por exemplo em `mission/events.py`, sem mudar o comportamento. | Tamanho (AGENT 4.4) | Cycle 3, 9.3 |
| L-011 | debt | Resolver a duplicação `largada_chegada` (último waypoint de `navigation.json`) e `start_finish`. O navegador usa `waypoints[-1]` para decidir a esquina final (C3). As chaves legadas de `vision.json` já saíram no C4 (D20). | Fonte única (AGENT 1.5) | Cycle 2, 9.3/9.6 |
| L-015 | improvement | O detector YOLO não lê as 3 placas azuis geradas (vire à esquerda, vire à direita, siga em frente), com score abaixo de 0,1 nas 3 escalas; as proibições passam. `--signs detector` no Gazebo termina em `sign_timeout`. Usar as imagens oficiais das placas da prova (D21) nas texturas e, se ainda falhar, retreinar. Os testes estão `xfail` em `tests/test_sign_textures.py`. | Validação da leitura real de placas no Gazebo (D22) | Cycle 5, 9.5 |
| L-016 | improvement | Fundir a IMU (D435i, `/camera/imu/data`) à odometria de rodas para o rumo. A odometria lê só as rodas traseiras e não vê escorregamento lateral nas curvas: no Gazebo, a revisão 1 do Cycle 5 acumulou cerca de 0,25 rad em 3 curvas. | Pose confiável em pista e no Gazebo | Cycle 5, 9.6 |
| L-009 | improvement | Medir a precisão do detector de placas e do semáforo com a D435i em condições de pista (hoje só há validação sintética). | Os limiares de score e de frames dependem disso | Fechamento do Cycle 1 |

## Could

Unproven value. Kept so the idea is not lost.

| ID | Type | Item | Why it matters | Origin |
|---|---|---|---|---|

## Open questions

For the human. Not blocking the current cycle.

| ID | Question | Context | Origin |
|---|---|---|---|
| L-012 | Quais são `max_speed_m_s`, `max_wheel_rad_s` e `encoder_ticks_per_rev` reais? (`robocar/config/vehicle.json`) | Sem esses valores, `load_vehicle` recusa o arquivo, e o backend real e a missão não sobem. Bloqueia o teste em pista (L-003), mas não os ciclos offline | Cycle 2, 9.7 |
| L-004 | Implementar o lado ESP32 do contrato `PROJECT.md` 6.1 (`I2cTargetNode` .cpp, modos 0–3, watchdog 250 ms, flags, `enc_*` como `int32` (D7), servo de direção para o modo 2 (D8), pinos e `max_rad_s` reais)? Só com aprovação explícita. | Hoje o firmware não recebe nem envia nada e não tem servo; sem isso, o teste em pista real é impossível. | Cycle 1 plan |
