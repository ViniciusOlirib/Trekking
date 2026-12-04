# LATER.md: Backlog

Everything known that is not in the current cycle, in priority order. Maintained by the planner under `POLARIS.md` section 6.4. Resolved items are deleted, and `LOGS.md` records the resolution.

Types: `bug`, `debt`, `improvement`, `idea`. IDs are never reused.

Next ID: L-015

## Must

Required for correctness or for a milestone. Each is scheduled before the milestone in `Due` closes.

| ID | Type | Item | Why it matters | Due | Origin |
|---|---|---|---|---|---|
| L-005 | improvement | **Cycle 5: Gazebo.** `GazeboBackend` (rclpy, `/cmd_vel` Twist → AckermannSteering, `/odom`, câmera via `ros_gz_bridge`); sensor RGB-D da D435i no URDF; modelos de semáforo (com troca de cor temporizada) e das 6 placas posicionados na arena; launch único da missão no Gazebo. | Mesmo núcleo validado na arena de referência | M5 | Revisão 2 do Cycle 1 |
| L-006 | debt | URDF usa `wheel_radius = 0.033`; o real é 0,0325 (`vehicle.json`). Alinhar o URDF à config única quando o C5 tocar no URDF. | Odometria simulada diferente da real | M5 | Revisão 2 do Cycle 1 |

## Should

Clear value, no deadline. Ordered by value.

| ID | Type | Item | Why it matters | Origin |
|---|---|---|---|---|
| L-010 | debt | Dividir `settings.py` (520 linhas após o C3) e decidir sobre `ruff format` (42 linhas com mais de 110 caracteres); alinhar o comando de pytest do README a `PYTHONDONTWRITEBYTECODE=1 ... -p no:cacheprovider`; expor uma leitura pública de JSON para `offline.py`, que hoje usa `_open`/`_Section._fail`. | Tamanho e consistência (AGENT 4.4) | Cycle 2, 9.6 |
| L-014 | improvement | Distinguir no `RESULT` da CLI o motivo do `ABORTED` (`SIGINT`, `SIGTERM`, `max_duration`). Hoje ele só aparece no `detail` do evento no log. | Diagnóstico em pista | Cycle 4, 9.6 |
| L-013 | debt | Separar tipos e eventos de `mission/manager.py` (382 linhas), por exemplo em `mission/events.py`, sem mudar o comportamento. | Tamanho (AGENT 4.4) | Cycle 3, 9.3 |
| L-011 | debt | Resolver a duplicação `largada_chegada` (último waypoint de `navigation.json`) e `start_finish`. O navegador usa `waypoints[-1]` para decidir a esquina final (C3). As chaves legadas de `vision.json` já saíram no C4 (D20). | Fonte única (AGENT 1.5) | Cycle 2, 9.3/9.6 |
| L-009 | improvement | Medir a precisão do detector de placas e do semáforo com a D435i em condições de pista (hoje só há validação sintética). | Os limiares de score e de frames dependem disso | Fechamento do Cycle 1 |

## Could

Unproven value. Kept so the idea is not lost.

| ID | Type | Item | Why it matters | Origin |
|---|---|---|---|---|
| L-008 | debt | `gz sdf -k` avisa que `gz_frame_id` não é elemento SDF no sensor `realsense_imu` do URDF. Revisar quando o C5 mexer no URDF. | Ruído no log; possível frame errado na IMU simulada | Cycle 1, 9.6 |

## Open questions

For the human. Not blocking the current cycle.

| ID | Question | Context | Origin |
|---|---|---|---|
| L-012 | Quais são `max_speed_m_s`, `max_wheel_rad_s` e `encoder_ticks_per_rev` reais? (`robocar/config/vehicle.json`) | Sem esses valores, `load_vehicle` recusa o arquivo, e o backend real e a missão não sobem. Bloqueia o teste em pista (L-003), mas não os ciclos offline | Cycle 2, 9.7 |
| L-004 | Implementar o lado ESP32 do contrato `PROJECT.md` 6.1 (`I2cTargetNode` .cpp, modos 0–3, watchdog 250 ms, flags, `enc_*` como `int32` (D7), servo de direção para o modo 2 (D8), pinos e `max_rad_s` reais)? Só com aprovação explícita. | Hoje o firmware não recebe nem envia nada e não tem servo; sem isso, o teste em pista real é impossível. | Cycle 1 plan |
