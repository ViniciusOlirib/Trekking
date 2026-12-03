# LATER.md: Backlog

Everything known that is not in the current cycle, in priority order. Maintained by the planner under `POLARIS.md` section 6.4. Resolved items are deleted, and `LOGS.md` records the resolution.

Types: `bug`, `debt`, `improvement`, `idea`. IDs are never reused.

Next ID: L-010

## Must

Required for correctness or for a milestone. Each is scheduled before the milestone in `Due` closes.

| ID | Type | Item | Why it matters | Due | Origin |
|---|---|---|---|---|---|
| L-001 | improvement | **Cycle 2: contrato + backends + interfaces.** `bridge/`: codec do contrato `PROJECT.md` 6.1 com vetores de teste (CRC-8/SMBUS, little-endian, `int32` ticks com wrap-around); interfaces `RobotBackend` (`send(v_m_s, steer_rad)`, `read_status()`) e `CameraSource`; `MockEsp32Backend` com watchdog de 250 ms e flags; `Esp32I2cBackend` (`/dev/i2c-1`, 0x42, 50 Hz) testado contra barramento falso, construído só com `--hardware`; modo padrão conforme D8; `odometry.py` Ackermann a partir de ticks (`vehicle.json`), com interface de pose aberta para IMU; `camera/realsense.py` (D435i, RGB + profundidade, import tardio). Padronizar o semáforo (contadores, `require_full_sequence`, HSV em `traffic_light.json`, logging), as placas (`SignObservation`) e o navegador (grafo da arena, prioridade `["straight","right","left"]`, saída `(v, δ)`, pose externa). | Única ponte válida com o hardware | M2 | Cycle 1 plan |
| L-002 | improvement | **Cycle 3: Mission Manager (FSM).** Estados `WAIT_TRAFFIC_LIGHT → NAVIGATE_TO_WAYPOINT → DETECT_CORNER_SIGN → COMPUTE_NEXT_WAYPOINT → … → FINISHED`, e `FAILSAFE` a partir de qualquer estado. Um detector por vez, conforme o estado. Janela de leitura de placa de 2,5 a 0,8 m até a esquina, por odometria + profundidade opcional na bounding box. Confirmação da placa em N frames. Fim ao voltar à largada após `min_corners_before_finish` esquinas. Fail-safe por link, CRC repetido, câmera, timeout da placa. Tudo em `mission.json`, com log das transições. | Comportamento ponta a ponta | M3 | Cycle 1 plan |
| L-003 | improvement | **Cycle 4: missão offline ponta a ponta.** Simulador cinemático Python + câmera sintética + mock, percurso de ≥ 3 esquinas, asserção dos bytes enviados, `python -m robocar --dry-run` (padrão) e `--hardware` explícito, checklist de pista (rodas suspensas primeiro). | Prova sem hardware | M4 | Cycle 1 plan |
| L-005 | improvement | **Cycle 5: Gazebo.** `GazeboBackend` (rclpy, `/cmd_vel` Twist → AckermannSteering, `/odom`, câmera via `ros_gz_bridge`); sensor RGB-D da D435i no URDF; modelos de semáforo (com troca de cor temporizada) e das 6 placas posicionados na arena; launch único da missão no Gazebo. | Mesmo núcleo validado na arena de referência | M5 | Revisão 2 do Cycle 1 |
| L-006 | debt | URDF usa `wheel_radius = 0.033`; o real é 0,0325 (`vehicle.json`). Alinhar o URDF à config única quando o C5 tocar no URDF. | Odometria simulada diferente da real | M5 | Revisão 2 do Cycle 1 |

## Should

Clear value, no deadline. Ordered by value.

| ID | Type | Item | Why it matters | Origin |
|---|---|---|---|---|
| L-009 | improvement | Medir a precisão do detector de placas e do semáforo com a D435i em condições de pista (hoje só há validação sintética). | Os limiares de score e de frames dependem disso | Fechamento do Cycle 1 |
| L-007 | debt | Fixar as versões de `numpy` e `opencv-python` em `robocar/requirements.txt` (o pip pegou numpy 2.5.5 e opencv 5.1.0.95). | Instalação reproduzível | Cycle 1, 9.6 |

## Could

Unproven value. Kept so the idea is not lost.

| ID | Type | Item | Why it matters | Origin |
|---|---|---|---|---|
| L-008 | debt | `gz sdf -k` avisa que `gz_frame_id` não é elemento SDF no sensor `realsense_imu` do URDF. Revisar quando o C5 mexer no URDF. | Ruído no log; possível frame errado na IMU simulada | Cycle 1, 9.6 |

## Open questions

For the human. Not blocking the current cycle.

| ID | Question | Context | Origin |
|---|---|---|---|
| L-004 | Implementar o lado ESP32 do contrato `PROJECT.md` 6.1 (`I2cTargetNode` .cpp, modos 0–3, watchdog 250 ms, flags, `enc_*` como `int32` (D7), servo de direção para o modo 2 (D8), pinos e `max_rad_s` reais)? Só com aprovação explícita. | Hoje o firmware não recebe nem envia nada e não tem servo; sem isso, o teste em pista real é impossível. | Cycle 1 plan |
