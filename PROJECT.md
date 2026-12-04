# PROJECT.md: RoboCar Trekking (Mini-Cidade)

> The project's contract: what is being built, why, and the constraints every change must respect.
> Frozen. Changed only by amendment (`POLARIS.md` section 9).
> Engineering rules live in `AGENT.md` and the development loop in `POLARIS.md`. Neither is repeated here.

> **Rascunho do planner (2026-12-03), aguardando aprovação do humano junto com o Cycle 1.**

## 1. Purpose

Carro autônomo Ackermann que larga no semáforo verde, navega de esquina em esquina na arena Mini-Cidade (13,0 m × 9,0 m), lê a placa direcional antes de cada esquina, decide a próxima esquina e termina ao voltar à largada. O mesmo núcleo de decisão roda no carro real (Raspberry Pi 5 + ESP32 por I2C + RealSense D435i), em testes offline com mock e na simulação Gazebo da arena.

## 2. Scope

**In scope:**

- Percepção: semáforo (sequência vermelho → amarelo → verde, HSV + confirmação temporal) e placas (YOLO + classificador, 6 classes).
- Mission Manager (FSM): `WAIT_TRAFFIC_LIGHT`, `NAVIGATE_TO_WAYPOINT`, `DETECT_CORNER_SIGN`, `CORNER_WAIT_SIGN`, `FINISHED`, `FAILSAFE`; o cálculo da próxima esquina é a ação da transição "placa confirmada".
- Navegação por esquinas no grafo da arena, com escolha de saída pela placa.
- Odometria Ackermann por encoders.
- Três backends atrás de `RobotBackend` / `CameraSource`: `Esp32I2cBackend` + `RealSenseCamera`, `MockEsp32Backend` + câmera sintética, `GazeboBackend`.
- Arena e modelo do carro no Gazebo Harmonic (ROS 2 Jazzy) como referência geométrica.
- Firmware `trekking-firmware-ESP32` mantido como referência do contrato.

**Out of scope:**

- Alterar o firmware sem aprovação explícita (`LATER.md` L-004).
- Faixas, LiDAR, desvio de obstáculos, perseguição de cones, ROS 1.
- Fusão com IMU (a interface de pose a permite no futuro).

## 3. Success criteria

- Teste offline ponta a ponta: com o mock, o carro larga só após o verde confirmado, percorre ≥ 3 esquinas escolhidas por placas sintéticas e para em `largada_chegada`; os bytes enviados ao mock obedecem ao contrato 6.1.
- Fail-safe: perda de link, CRC inválido repetido, câmera parada ou placa não confirmada levam a `FAILSAFE` com comando `STOP_ESTOP` em até um período de controle.
- No Gazebo, o mesmo núcleo percorre a arena em malha fechada pela odometria de rodas sobre as juntas do simulador.

## 4. Architecture

### 4.1 Overview

```text
CameraSource ──frame──► traffic_light ─┐
     │                                 ├─► MissionManager ──waypoint──► navigation ──(v m/s, δ rad)──► RobotBackend
     └──frame──► signs ────────────────┘        ▲                          ▲                              │
                                                │                          └──── pose ◄── odometry ◄──────┤ ticks / status
                                                └──────────── link/fault ◄────────────────────────────────┘
RobotBackend = Esp32I2cBackend (I2C 0x42) | MockEsp32Backend | GazeboBackend (ROS 2 /cmd_vel, /joint_states, /clock)
```

### 4.2 Responsibilities

- `traffic_light`, `signs`: imagem BGR → observação. Não conhecem pose, missão nem hardware.
- `navigation`: grafo da arena, escolha de saída por placa, guiamento até o waypoint. Não fala com hardware.
- `odometry`: ticks → pose Ackermann. Pura.
- `mission`: única dona da FSM, dos timeouts e da decisão de parar.
- `bridge` / backends: única camada que fala com hardware ou simulador. Traduz `(v, δ)` para o contrato do alvo.
- `sim/`: pacotes ROS 2 da arena e do robô. Não contém lógica de decisão.

### 4.3 Dependency boundaries

- `traffic_light`, `signs`, `navigation`, `odometry` não importam `mission`, `bridge` nem `rclpy`.
- Só `bridge/gazebo.py` importa `rclpy`; só `bridge/esp32_i2c.py` abre `/dev/i2c-*`; só `camera/realsense.py` importa `pyrealsense2`. Sempre por import tardio.
- `mission` depende de interfaces (`RobotBackend`, `CameraSource`), nunca de um backend concreto.

## 5. Invariants

### I1. Fonte única da comunicação

O único protocolo com o hardware é o contrato 6.1, derivado de `firmware/trekking-firmware-ESP32/include/components/i2c_general.hpp`. Nenhum código serial/UART/T1 entra em `robocar/`. Verificado por `tests/test_layout.py` (busca por `serial`, `ttyACM`, `T1 `).

### I2. Zero exclusão

Nenhum arquivo do repositório é apagado; o que sai do plano vai para `_para_revisar_excluir/` com entrada em `INVENTARIO.md`.

### I3. Ativos intactos

Pesos (`models/**`) conferem com o SHA-256 do manifesto; o firmware não muda sem aprovação (`git status` limpo).

### I4. Testes nunca movem motores

Testes automatizados usam só `MockEsp32Backend` ou o simulador. `Esp32I2cBackend` só é construído por `python -m robocar --mode esp32`, com a confirmação do operador (`SIM` ou `--yes`).

### I5. Sem números mágicos

Limiares, timeouts, geometria e parâmetros do contrato vivem em `robocar/config/*.json` com unidade no nome da chave.

## 6. Contracts

### 6.1 Contrato I2C ESP32 ↔ Raspberry Pi 5

Tamanhos e campos de `i2c_general.hpp`; semântica definida pelo humano em 2026-12-03. Little-endian, structs `packed`.

| Item | Valor |
|---|---|
| Barramento / endereço | `/dev/i2c-1`, ESP32 target em `0x42` |
| Taxa de controle | 50 Hz (20 ms) |
| Watchdog no ESP32 | sem comando válido por > 250 ms → atuadores a zero, `STOP_ESTOP`, `flags.bit1` |
| Comando, registrador `0x10`, 11 B | `u8 reg=0x10`, `u8 mode`, `f32 a`, `f32 b`, `u8 crc8` (CRC sobre bytes 0..9) |
| Status, registrador `0x01`, 13 B | `u8 reg=0x01`, `u8 seq`, `u16 flags`, `i32 enc_left_ticks`, `i32 enc_right_ticks`, `u8 crc8` (CRC sobre bytes 0..11) |
| Leitura de status | mestre escreve `0x01` e lê 13 bytes (repeated start) |
| `mode` | `0 STOP_ESTOP` (a, b ignorados), `1 VELOCITY_DIFF_RAD_S` (a, b = rad/s das rodas traseiras esq./dir.), `2 ACKERMANN_V_STEER` (a = `linear_m_s`, b = `steer_rad`), `3 OPEN_LOOP_PWM` (bancada) |
| `flags` | bit0 `MOTOR_ENABLED`, bit1 `WATCHDOG_TRIPPED`, bit2 `ESTOP_ACTIVE`, bit3 `CRC_ERROR_LAST_RX`, bit4 `ENCODER_FAULT`; bits 5..15 reservados = 0 |
| `seq` | incrementa a cada novo status (mod 256); status com `seq` repetido além de `link_timeout_s` = link parado |
| Encoders | ticks acumulados `int32`; wrap-around tratado no alto nível |
| Modo padrão da ponte | `2 ACKERMANN_V_STEER` (configurável); `1` só em bancada (D8) |
| CRC-8 | CRC-8/SMBUS: poly `0x07`, init `0x00`, sem reflexão, xorout `0x00` |

Pendências para o firmware (L-004): o header declara `enc_*` como `float` e não implementa nada disso.

### 6.2 Observações de percepção

- Placa: `SignObservation(label: right|left|straight|no_right|no_left|no_straight|None, score ∈ [0,1], reason)`.
- Semáforo: estado da FSM de largada + `largada_autorizada: bool`.

### 6.3 Convenções de domínio

- Frame da arena: origem no centro da rotatória, x para leste, y para norte, metros, yaw em rad anti-horário. Largada em (3,50; 4,00), yaw = π.
- Grafo: ruas verticais x ∈ {−6,00; −1,00; 1,00; 6,00}, horizontais y ∈ {−4,00; −1,10; 1,10; 4,00}.
- Prioridade em placa de proibição: `["straight", "right", "left"]` (config).
- Fim: voltar à zona de `largada_chegada` após `min_corners_before_finish` esquinas.

## 7. Roadmap

Primeiro, consolidar e garantir a verificação offline. Depois o contrato com o hardware (o risco maior). Só então a lógica de missão, a integração e, por último, a simulação Gazebo, que depende de todo o resto.

| ID | Milestone | Acceptance |
|---|---|---|
| M1 | Projeto ativo consolidado em `robocar/` | Cycle 1: pytest verde, hashes OK, pacotes `sim/` compilam com colcon, `Trekking/` em quarentena sem perda |
| M2 | Contrato e backends | Cycle 2: codec 6.1 com vetores de teste, `MockEsp32Backend` com watchdog, `Esp32I2cBackend` testado contra barramento falso, odometria Ackermann, interfaces de percepção padronizadas |
| M3 | Mission Manager | Cycle 3: FSM completa com fail-safes, todos os limiares em config, log de transições |
| M4 | Missão offline ponta a ponta | Cycle 4: percurso multi-esquina com mock + câmera sintética, `python -m robocar --mode mock`, checklist de pista |
| M5 | Missão no Gazebo | Cycle 5: `GazeboBackend`, câmera RGB-D no URDF, semáforo e placas na arena, mesmo núcleo percorre a arena |

## 8. Stack and commands

Python 3.12, NumPy, OpenCV; PyTorch + Ultralytics (placas); ROS 2 Jazzy + Gazebo Harmonic 8 (só `sim/` e `GazeboBackend`); ESP-IDF via PlatformIO (firmware). Todos os comandos rodam em `robocar/`.

| Check | Command |
|---|---|
| Format and lint | `python3 -m ruff check src tests` (a partir do Cycle 2) |
| Type check | None até o Cycle 2 |
| Tests | `.venv/bin/python -m pytest -q` (venv da seção Instalação do `README.md`) |
| Simulação compila | `bash -c 'source /opt/ros/jazzy/setup.bash && colcon --log-base .colcon/log build --base-paths sim --build-base .colcon/build --install-base .colcon/install'` |

## 9. Project definition of done

- Nenhum teste abre câmera, `/dev/tty*` ou `/dev/i2c*`.
- Hashes dos pesos conferem com o manifesto.
- `git -C firmware/trekking-firmware-ESP32 status --short` vazio, salvo aprovação explícita.

## 10. Amendments

| Date | Change | Reason |
|---|---|---|
| 2026-12-03 | 6.1: modo padrão da ponte = 2 | O modo 1 não transmite esterço; decisão D8 aprovada pelo humano |
| 2026-12-03 | Seção 8: testes rodam no `.venv` | O teste de carga real dos pesos exige torch, que só existe no `.venv` (Cycle 1, observação 9.6) |
| 2026-12-03 | Seção 2: `CORNER_WAIT_SIGN` vira estado e `COMPUTE_NEXT_WAYPOINT` vira ação da transição "placa confirmada" | Curva fluida com placa confirmada na aproximação e espera segura sem placa; decisão D13 aprovada pelo humano (Cycle 3) |
| 2026-12-03 | I4 e seção 7 (M4): `--hardware`/`--dry-run` viram `--mode esp32`/`--mode mock` | CLI única com seleção de modo e confirmação do operador; decisão D19 aprovada pelo humano (Cycle 4) |
| 2026-12-03 | Seção 3 e 4.1: `GazeboBackend` usa `/cmd_vel`, `/joint_states` e `/clock`; a malha fechada no Gazebo usa a odometria de rodas sobre as juntas | O mesmo `WheelOdometry` roda no ESP32 e no Gazebo; `/odom` fica como diagnóstico; decisão D27 aprovada pelo humano (Cycle 5) |
