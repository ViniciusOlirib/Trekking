# TASKS.md: Cycle 1, Consolidação na pasta única `robocar/` (núcleo + sim Gazebo) + quarentena

| | |
|---|---|
| Status | CLOSED |
| Milestone | M1: projeto ativo consolidado em `robocar/` (PROJECT.md, rascunho em aprovação) |
| Planned | 2026-12-03 |
| Revision | 4 |
| Coder | Claude Code subagent, Claude Sonnet 5.5, thinking medium |
| Aide | Claude Code subagent, Claude Haiku 5.5, thinking low |

## 1. Brief

- **What:** juntar em `robocar/` tudo que é do plano ativo (firmware `trekking-firmware-ESP32`, placas + pesos, semáforo, navegador de esquinas, **arena Mini-Cidade e modelo Ackermann do carro no Gazebo**), mover o resto para `_para_revisar_excluir/` com `INVENTARIO.md`, sem apagar nada.
- **Why now:** hoje há três árvores, dois repositórios git aninhados, quatro protocolos legados e cópias divergentes. Os ciclos 2–5 precisam de uma base única e verificável offline.
- **Result:** `robocar/` importa, o pytest offline passa, os hashes dos pesos conferem, os pacotes `sim/` compilam com colcon e o mundo + URDF são processados pelo `gz`/`xacro`. `Trekking/` deixa de existir e a contagem de arquivos prova que nada foi perdido.
- **Revisão 2:** incorpora as respostas Q1–Q10 do humano. D1 e D2 estão resolvidas. O Gazebo sai da quarentena e passa para `robocar/sim/`. `PROJECT.md` foi redigido, com o contrato I2C na seção 6.1.
- **Decisions requested:** None. Aprovado pelo humano em 2026-12-03 com D3–D8 recomendadas e dois ajustes (revisão 3): `sim/` é **copiado** (o repo `Trekking_2026` fica íntegro) e o torch é instalado **CPU-only**.

## 2. Acceptance criteria

- **A1.** `test ! -e Trekking`; `robocar/` e `_para_revisar_excluir/` existem na raiz.
- **A2.** A contagem de arquivos e links (`find \( -type f -o -type l \)`) em `robocar/` + `_para_revisar_excluir/`, descontados os arquivos criados neste ciclo (listados no Report), é igual à contagem de `Trekking/` em S1 **+ N_cp**, onde N_cp é o número de arquivos criados por `cp` em 5.2 (3 arquivos + os arquivos de `sim/`), registrado no Report.
- **A3.** `sha256sum robocar/models/signs/*.pt` confere com `manifest.json`. O firmware tem `git status` vazio e HEAD `4d5b183`. O repositório `Trekking_2026` em quarentena mantém exatamente a mesma saída de `git status --short` de S1 (55 linhas).
- **A4.** `cd robocar && python3 -m pytest -q` passa sem câmera, sem serial e sem I2C.
- **A5.** Com o ROS 2 Jazzy carregado: `colcon build` de `robocar/sim` termina com 2 pacotes ok; `xacro` gera o URDF; `gz sdf -k` valida `trekking.sdf` e o URDF gerado.
- **A6.** Se D4 = sim: `TrainedSignRuntime` carrega os pesos do novo caminho em CPU e infere uma imagem sintética.
- **A7.** `INVENTARIO.md` lista cada item em quarentena com caminho original e motivo. `robocar/config/vehicle.json` existe com `wheel_radius_m = 0.0325` e os placeholders `TODO` de Q1.

## 3. Context

- **Advances:** M1.
- **Invariants at stake:** I1 (comunicação única), I2 (zero exclusão), I3 (pesos e firmware intactos), I4 (testes não movem motores). Protegidos por: só `mv -n`/`cp -n`, nunca `rm`; checagem de hash; contagem de arquivos; nenhum acesso a `/dev/tty*` ou `/dev/i2c*`; nenhum `ros2 launch` ou `gz sim` executado.
- **LATER items addressed:** None.
- **Memory to read:** None.
- **Skills to read:** `skills/writing.md`, `skills/diagrams.md` (para `robocar/README.md` e `INVENTARIO.md`).
- **Existing code to follow:** `Trekking/Detector_de_Placas_RoboCar_Master_0.2.1/robocar_master/signs/`.

**3.1 Raio-X do repositório**

Stack real:
- **Núcleo:** Python 3.12, OpenCV 4.6, NumPy, sem ROS.
- **Placas:** PyTorch + Ultralytics, ainda não instalados nesta máquina.
- **Simulação:** ROS 2 Jazzy + Gazebo Harmonic 8, instalados em `/opt/ros/jazzy`.
- **Firmware:** ESP-IDF via PlatformIO, toolchain não instalada.
- **Embarcado:** Raspberry Pi 5 + RealSense D435i.

Prefixos: `T26/` = `Trekking/trekking_sim_ws/src/Trekking_2026/`, `NE/` = `T26/NoteEmbarcado/trekking_ws/`, `DP/` = `Trekking/Detector_de_Placas_RoboCar_Master_0.2.1/`.

| Origem | O que é | Estado |
|---|---|---|
| `Trekking/trekking-firmware-ESP32/` (git, limpo, `4d5b183`) | ESP-IDF: `HBridge`, `Encoder` PCNT, `Motor`, testes; protótipo I2C só em header | Comunicação não implementada; GPIOs `0`, `max_rad_s = 0`; sem servo |
| `DP/` | YOLO + classificador, 6 classes, manifesto SHA-256, CLI | Funcional; precisão em pista não medida |
| `Trekking/detector_semaforo.py` | FSM de largada vermelho(5) → amarelo(1) → verde(3) | Funcional; constantes hardcoded; tudo num arquivo |
| `T26/circuit_navigator.py` | Esquinas da Mini-Cidade, Stanley, placa → próxima esquina no grid | Funcional; pose em malha aberta; saída throttle/steering sem unidade |
| `NE/src/trekking_gazebo/` | Mundo `trekking.sdf` = **arena Mini-Cidade 13×9 m** (asfalto, 4 quarteirões, rotatória) + launch com ponte `/cmd_vel`, `/odom`, IMU | **Ativo.** O mundo ainda não tem semáforo nem placas |
| `NE/src/robot_description/` | URDF Ackermann "Margarete": entre-eixos 0,148245 m, bitolas 0,168/0,1245 m, raio 0,033 m, esterço 0,5236 rad, IMU da RealSense, plugin `AckermannSteering`, `Chassi.stl` 48,7 MB | **Ativo.** Sem sensor de câmera RGB/profundidade |
| `NE/src/robot_gazebo/` | Mundo vazio, nós de visão de cones, `uart_comm.py`, `best.pt` de cones, launch que exige `config/sensors.xacro` (não existe) | Legado/quebrado |
| `NE/src/{robot_navigation,robot_interfaces,robot_control}/` | Navegador ROS duplicado, mensagens `UARTData`, pacote vazio com `COLCON_IGNORE` | Legado |
| `T26/{main,control,transport_serial,...}.py`, `T26/esp32`, `T26/Esp32`, `T26/Jetson`, `T26/margarete` | Cones + serial T1, firmwares UART antigos, ROS 1, cópias divergentes | Legado/duplicata |

**3.2 Contrato do firmware vs. contrato definido pelo humano**

O contrato completo está em `PROJECT.md` 6.1. Diferenças em relação ao código atual de `i2c_general.hpp`:

| Campo | Header atual | Contrato definido | Tratamento |
|---|---|---|---|
| Tamanhos, endereço, registradores, CRC-8 poly `0x07` | 11 B / 13 B, `0x42`, `0x10`/`0x01` | iguais | ✓ |
| `flags` | `uint16_t` | bitmask de 8 bits | manter `u16` para preservar os 13 B; bits 0–4 definidos, 5–15 reservados = 0 |
| `enc_left`/`enc_right` | `float` | `int32` ticks acumulados | **D7** |
| Esterço | o comando não tem campo de direção; firmware sem servo | Ackermann | **D8** |
| Watchdog 250 ms, 50 Hz, modos, flags | não existem no firmware | definidos | implementados no alto nível e no mock; firmware em L-004 |

## 4. Scope

**Create or modify:**

- `robocar/**`: árvore de 5.1, com origens conforme 5.2.
- `robocar/pyproject.toml`: metadados mínimos + `[tool.pytest.ini_options] pythonpath = ["src"]`, `testpaths = ["tests"]`.
- `robocar/requirements.txt`: `numpy`, `opencv-python`, `torch==2.7.1`, `ultralytics==8.4.215` (versões do `requirements-vision.txt`).
- `robocar/config/vision.json`, `navigation.json`, `vehicle.json` (5.5).
- `robocar/src/robocar/signs/cli.py`: só `project_root()` e leitura de config (5.5).
- `robocar/tests/`: `test_layout.py`, `test_sign_manifest.py`, `test_traffic_light.py`, `test_sim_assets.py`, `test_signs_runtime.py` (este só se D4 = sim).
- `robocar/README.md`.
- `_para_revisar_excluir/Trekking/**` + `_para_revisar_excluir/INVENTARIO.md`.
- `.gitignore` na raiz (D5).

**Excluded:**
- Codec I2C, backends e odometria: L-001 (C2).
- FSM: L-002 (C3).
- Integração offline e entrypoint: L-003 (C4).
- `GazeboBackend`, câmera no URDF e semáforo e placas na arena: L-005 (C5).
- Alinhar o raio da roda do URDF (0,033) ao `vehicle.json` (0,0325): L-006.
- Qualquer edição do firmware: L-004.
- Qualquer edição de lógica nos arquivos movidos.

## 5. Design

**5.1 Árvore da pasta única**

```text
robocar/
├── README.md
├── pyproject.toml
├── requirements.txt
├── firmware/
│   └── trekking-firmware-ESP32/        ← intacto, com .git
├── config/
│   ├── vision.json                     ← robot.json["vision"]
│   ├── navigation.json                 ← chaves do CircuitNavigator em config_webcam.json
│   └── vehicle.json                    ← novo: geometria Ackermann (Q1)
├── models/
│   └── signs/{manifest.json, robocar_6_placas.pt, robocar_classificador_6_placas.pt}
├── sim/                                ← pacotes ROS 2 (colcon), sem lógica de decisão
│   ├── trekking_gazebo/{CMakeLists.txt, package.xml, launch/spawn_robot.launch.py, worlds/trekking.sdf}
│   └── robot_description/{CMakeLists.txt, package.xml, urdf/robot.urdf.xacro, meshes/Chassi.stl}
├── src/
│   └── robocar/
│       ├── __init__.py
│       ├── image_input.py
│       ├── signs/{__init__,detector,factory,network,runtime,cli}.py + LICENSE
│       ├── traffic_light.py            ← detector_semaforo.py
│       └── navigation.py               ← circuit_navigator.py
└── tests/
```

Ciclos seguintes adicionam (só quando houver conteúdo):
- C2: `src/robocar/{bridge/, odometry.py, camera/}` e `config/bridge.json`.
- C3: `src/robocar/mission.py` e `config/mission.json`.
- C4: `src/robocar/__main__.py`.
- C5: `src/robocar/bridge/gazebo.py`.

**5.2 Origem → destino (projeto ativo)**

| Origem | Destino | Operação |
|---|---|---|
| `Trekking/trekking-firmware-ESP32/` | `robocar/firmware/trekking-firmware-ESP32/` | `mv` |
| `DP/models/{manifest.json,*.pt}` | `robocar/models/signs/` | `mv` |
| `DP/robocar_master/{__init__,image_input}.py` | `robocar/src/robocar/` | `mv` |
| `DP/robocar_master/signs/*.py` | `robocar/src/robocar/signs/` | `mv` |
| `DP/LICENSE` (Apache-2.0, código de terceiro) | `robocar/src/robocar/signs/LICENSE` | `mv` |
| `DP/requirements-vision.txt` | `robocar/requirements.txt` | `mv` + edição |
| `DP/config/robot.json` | `robocar/config/vision.json` (só `vision`) | **`cp`** + edição; original em quarentena |
| `Trekking/detector_semaforo.py` | `robocar/src/robocar/traffic_light.py` | `mv`, sem edição (`main()` já está sob `__main__`) |
| `T26/circuit_navigator.py` | `robocar/src/robocar/navigation.py` | **`cp`** (original fica no git `Trekking_2026`) |
| `T26/config_webcam.json` | `robocar/config/navigation.json` | **`cp`** + edição |
| `NE/src/trekking_gazebo/{CMakeLists.txt,package.xml,launch/,worlds/trekking.sdf}` | `robocar/sim/trekking_gazebo/` | **`cp`** |
| `NE/src/robot_description/{CMakeLists.txt,package.xml,urdf/,meshes/}` | `robocar/sim/robot_description/` | **`cp`** |

Revisão 3: os arquivos de `NE/src/` estão staged no índice do repo `Trekking_2026`. Por isso `sim/` é **copiado** com `cp -a -n`, e o repo inteiro vai íntegro para a quarentena, com o mesmo `git status` de S1. O custo é duplicar o `Chassi.stl` (48,7 MB), aceito pelo humano.

`.gitignore` raiz (D5), conforme decisão do planner na revisão 3: ignorar `_para_revisar_excluir/`, `robocar/.venv/`, `robocar/.colcon/`, `__pycache__/`, `.pytest_cache/` e também `robocar/firmware/trekking-firmware-ESP32/`. O firmware continua versionado no próprio repositório e remote (`artur-scachetti/trekking-firmware-ESP32`). Ignorá-lo no git raiz evita o aviso de *embedded repository* e um gitlink sem `.gitmodules`. O `robocar/README.md` diz onde o firmware é versionado.

**5.3 Quarentena (`_para_revisar_excluir/`)**

Depois de 5.2, executar `mv -n Trekking _para_revisar_excluir/Trekking`. Isso preserva a estrutura relativa. Nada é apagado.

| Item (caminho original) | Motivo |
|---|---|
| `DP/LEIA-ME.md` | Instruções do ZIP original; substituído por `robocar/README.md` |
| `DP/robocar_master/vision.py` | Segundo detector de semáforo (frame único, `light_roi: null` → sempre `unknown`), faixa sem calibração, backend de template sem templates |
| `DP/config/robot.json` (original) | Seção `control` é de controlador Ackermann + LiDAR inexistente; `vision` copiada |
| `Trekking/generate_heightmap.py` | Gera `wavy_terrain.png`, textura não referenciada por `trekking.sdf`; caminho absoluto de outra máquina |
| `Trekking/install_ros.sh` | Instalador do ROS (o ROS já está instalado); o README de `robocar/` documenta o pré-requisito |
| `Trekking/trekking_sim_ws/{build,install,log}/` | Saída colcon antiga (21,7 MB) |
| `Trekking/trekking_sim_ws/src/{robot_description,robot_gazebo,robot_interfaces,robot_navigation,trekking_gazebo}` | Symlinks quebrados para `~/Downloads/...` |
| `Trekking/trekking_sim_ws/{main,main.c,pwm.c,pwm.h,inicialização}` | Teste ESP-IDF solto, arquivo vazio, `pwm.h` = cópia de `main.c`, notas do `uart_comm.py` |
| `T26/.git`, `.gitignore`, `.vscode/`, `__pycache__/`, `build/`, `install/`, `log/` | Metadados e saídas do repo `Grupo-SEMEAR-USP/Trekking_2026`, preservados |
| `T26/transport_serial.py`, `manual_usb.py` | **Comunicação legada** T1 ASCII + CRC16 via serial |
| `T26/{main,control,camera_webcam,camera_realsense,webcam_distance,testar_webcam}.py`, `webcam_calibration.json`, `config.json`, `requirements*.txt`, `instalar.ps1`, `README*.md`, `MANIFEST_SHA256.json` | Pipeline de cones acoplado ao T1; `models/best.pt` inexistente. `camera_realsense.py` é referência para o `RealSenseCamera` do C2, a reescrever, não a mover |
| `T26/circuit_navigator.py`, `config_webcam.json` (originais) | Ficam no repo de origem; cópias ativas em `robocar/` |
| `T26/esp32/TrekkingUSB/`, `T26/Esp32/**` | **Comunicação legada** (T1 Arduino, UART binária) e firmwares e testes antigos (207 MB com `build/`, `.pio/`) |
| `T26/Jetson/catkin_ws/` | ROS 1 + `uart_comm.py` legado |
| `NE/src/robot_gazebo/` | Mundo vazio `world.sdf`, nós de cones/LiDAR, `uart_comm.py` legado, `best.pt` e OpenVINO de cones (preservados), launch quebrado (`sensors.xacro` ausente) |
| `NE/src/robot_navigation/` | Navegador ROS duplicado (`waypoint_navigator.py`, `waypoints.yaml`, Nav2) |
| `NE/src/robot_interfaces/` | Mensagens `UARTData`/`VelocityData` do protocolo legado |
| `NE/src/robot_control/` | Pacote vazio com `COLCON_IGNORE` |
| `NE/src/trekking_gazebo/`, `NE/src/robot_description/` (originais) | Ficam no repo de origem, íntegros; cópias ativas em `robocar/sim/`. A textura `wavy_terrain.png` não é copiada: o mundo não a referencia |
| `NE/src/.vscode/`, `NE/{build,install,log}/` | Configuração de editor e saída colcon |
| `T26/margarete/`, `T26/Doc/`, `T26/teste_camera/` | Cópias divergentes, fluxograma do pipeline de cones, testes de câmera e IMU |

O `INVENTARIO.md` reproduz esta tabela com o caminho final de cada item, as contagens de S1 e S5 e a lista de todos os arquivos copiados.

**5.4 Arquivos movidos sem edição de lógica**

`traffic_light.py`, `navigation.py`, `signs/*.py` (exceto `cli.py`), `sim/**` e `firmware/**` não têm nenhuma linha alterada neste ciclo. Tirar constantes do código, trocar `print` por logging e mudar a saída para `(v, δ)` ficam para C2 e C3.

**5.5 Configs e ajustes de caminho**

- `config/vision.json`: é `robot.json["vision"]` com os mesmos valores, exceto `sign_detector.manifest`, que passa a ser `"models/signs/manifest.json"`.
- `config/navigation.json`: só as chaves lidas por `CircuitNavigator` em `config_webcam.json`: `origin_x`, `origin_y`, `origin_yaw`, `goal_tolerance_m`, `corner_turn_radius_m`, `corner_slowdown_radius_m`, `dwell_time_s`, `loop`, `max_throttle`, `corner_throttle`, `waypoints`.
- `config/vehicle.json`: JSON não aceita comentários, então cada placeholder vira `{"value": ..., "todo": "..."}`. O valor sugerido vem do URDF medido.

  | Chave | Valor | TODO |
  |---|---|---|
  | `wheel_radius_m` | `0.0325` | definido pelo humano |
  | `wheelbase_m` | `0.148245` | confirmar no carro real (fonte: URDF) |
  | `track_width_rear_m` | `0.168` | confirmar (URDF) |
  | `track_width_front_m` | `0.1245` | confirmar (URDF) |
  | `max_steer_rad` | `0.5236` | confirmar (URDF `steer_limit`) |
  | `max_speed_m_s` | `null` | preencher |
  | `max_wheel_rad_s` | `null` | preencher |
  | `encoder_ticks_per_rev` | `null` | preencher |

  Este ciclo só valida a estrutura do `vehicle.json`. Quem o carrega e falha com erro claro quando há `null` é o C2.
- `signs/cli.py::project_root()`:
  - a raiz passa a ser `Path(__file__).resolve().parents[3]`, ou seja, `robocar/`;
  - a config lida é `config/vision.json`, já sem a chave `["vision"]`;
  - o fallback `ament_index_python` é removido;
  - sem config, levanta `FileNotFoundError` com o caminho.

**5.6 Decisões pedidas ao humano**

| ID | Pergunta | Opções | Recomendação |
|---|---|---|---|
| D1 | Ponte vs. firmware | — | **Resolvida:** ponte segue o contrato 6.1, firmware intacto (L-004) |
| D2 | Nome da pasta | — | **Resolvida:** `robocar/` |
| D3 | Repositórios git aninhados | (a) mover intactos (firmware vira repositório embutido no git raiz) · (b) converter o firmware em submodule | **(a)** |
| D4 | Instalar `torch` CPU + `ultralytics` em `robocar/.venv` (~1 GB) para validar a carga dos pesos | sim · não (só hash) | **sim** |
| D5 | `.gitignore` raiz | ignorar `_para_revisar_excluir/`, `robocar/.venv/`, `robocar/.colcon/`, `__pycache__/` · versionar tudo | **ignorar** |
| D6 | Instalar PlatformIO/ESP-IDF e compilar o firmware no C1 | sim · não | **não**: o firmware não é editado; a prova é `git status` + HEAD |
| D7 | `enc_*`: o header diz `float`, o contrato diz `int32` ticks (mesmo tamanho, 4 B) | (a) `int32`, e o header passa a ser pendência do firmware em L-004 · (b) `float` com contagem de ticks · (c) `float` com rad acumulados | **(a)**: ticks são inteiros e `float32` perde precisão acima de 2²⁴ ticks |
| D8 | O comando tem só dois floats e o firmware não tem servo. No modo `1 VELOCITY_DIFF_RAD_S` **não há como enviar o esterço**, então um carro Ackermann não consegue virar | (a) a ponte usa `2 ACKERMANN_V_STEER` como padrão e o modo 1 fica para bancada · (b) a ponte usa o modo 1 e o esterço fica pendente · (c) estender o pacote (mudaria os 11 B) | **(a)**, com o modo em `bridge.json`; exige implementar o modo 2 no firmware (L-004) |

**5.7 Respostas de domínio incorporadas (Q1–Q10, 2026-12-03)**

Registradas em `PROJECT.md` (seções 2, 4, 6) e no roadmap em `LATER.md`:
- **Q1:** Ackermann, raio 0,0325 m, placeholders em `vehicle.json`.
- **Q2/Q3:** contrato 6.1.
- **Q4:** sequência completa, contadores e `require_full_sequence` em config (C2).
- **Q5:** fim ao voltar à largada após `min_corners_before_finish` esquinas (C3).
- **Q6/Q7:** grafo da arena com prioridade `["straight","right","left"]` (C2/C3).
- **Q8:** D435i compartilhada, janela de leitura de 2,5 a 0,8 m, detector escolhido conforme o estado (C3).
- **Q9:** encoders, com a interface pronta para IMU (C2).
- **Q10:** Gazebo ativo, com três backends.

## 6. Steps

- [x] **S1. Linha de base**
  - Files: nenhum
  - Do: registrar no Report:
    - `find Trekking \( -type f -o -type l \) | wc -l`;
    - `sha256sum` dos dois `.pt`;
    - HEAD e `status --short` do firmware;
    - `git -C T26 status --short | wc -l`.
  - Done when: os valores estão no Report 9.1.

- [x] **S2. Criar `robocar/` e mover o projeto ativo**
  - Files: 5.2
  - Do: criar a árvore de 5.1 e executar 5.2 com `mv -n` (sem sobrescrever) ou `cp -a -n`. Nunca `rm`. Registrar N_cp.
  - Done when: todos os destinos existem e as origens movidas com `mv` sumiram.

- [x] **S3. Configs e caminhos**
  - Files: `robocar/config/*.json`, `robocar/requirements.txt`, `robocar/src/robocar/signs/cli.py`, `robocar/pyproject.toml`
  - Do: 5.5.
  - Test: `cd robocar && PYTHONPATH=src python3 -c "import robocar.signs, robocar.traffic_light, robocar.navigation"`
  - Done when: o comando sai com código 0.

- [x] **S4. Quarentena**
  - Files: `_para_revisar_excluir/Trekking/**`, `_para_revisar_excluir/INVENTARIO.md`
  - Do: `mv -n Trekking _para_revisar_excluir/Trekking`; escrever o `INVENTARIO.md` conforme 5.3.
  - Done when: `test ! -e Trekking` passa e o inventário cobre todos os itens de 5.3.

- [x] **S5. Testes offline**
  - Files: `robocar/tests/*.py`
  - Do:
    - `test_layout.py`: os módulos importam; os três JSON de `config/` carregam; os caminhos citados existem; nenhum `.py` em `src/` contém `serial`, `ttyACM` ou `"T1 "` (I1).
    - `test_sign_manifest.py`: o SHA-256 dos pesos confere com o manifesto; as classes do manifesto são iguais a `list(LABEL_TO_ROUTE)`.
    - `test_traffic_light.py`: com quadros NumPy sintéticos (círculos HSV vermelho, depois amarelo abaixo, depois verde abaixo), `ControleLargada` autoriza só após `FRAMES_VERDE` quadros verdes; verde isolado, sem a sequência, não autoriza.
    - `test_sim_assets.py`: `trekking.sdf` é XML válido e tem o modelo `minicidade_asfalto` com tamanho `13.0 9.0`; o `.xacro` é XML válido e tem as 4 juntas de roda e as 2 de direção; `Chassi.stl` existe.
    - `test_signs_runtime.py`, só se D4 = sim: `TrainedSignRuntime(..., device="cpu")` carrega e `detect()` numa imagem preta 640×480 retorna `reason == "no_detection"`.
  - Ambiente (D4): `python3 -m venv robocar/.venv`; `robocar/.venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu`; depois `robocar/.venv/bin/pip install -r robocar/requirements.txt` (o torch já instalado satisfaz o pin). Se `torch==2.7.1` não existir no índice CPU, usar a versão CPU disponível mais próxima e registrar em 9.3. Os testes rodam com `robocar/.venv/bin/python -m pytest -q`. Se o pip do venv não tiver `pytest`, instalar `pytest` no venv.
  - Done when: `cd robocar && .venv/bin/python -m pytest -q` passa.

- [x] **S6. Build da simulação (sem executar o Gazebo)**
  - Files: nenhum versionado (a saída vai para `robocar/.colcon/`)
  - Do, em `robocar/`, dentro de `bash -c 'source /opt/ros/jazzy/setup.bash && …'`:
    - o comando "Simulação compila" de `PROJECT.md` seção 8;
    - `xacro sim/robot_description/urdf/robot.urdf.xacro > .colcon/robot.urdf`;
    - `gz sdf -k sim/trekking_gazebo/worlds/trekking.sdf`;
    - `gz sdf -k .colcon/robot.urdf`.
  - Done when: 2 pacotes com build ok, e os dois `gz sdf -k` imprimem `Valid.` Se a resolução de `package://` falhar fora do ambiente instalado, rodar com `source .colcon/install/setup.bash` e registrar isso.

- [x] **S7. Docs e `.gitignore`**
  - Files: `robocar/README.md`, `.gitignore`
  - Do:
    - README seguindo `skills/writing.md`: o que é, pré-requisitos (Python 3.12, ROS 2 Jazzy para `sim/`), instalação, `pytest`, build do `sim/` e o exemplo `python -m robocar.signs.cli --source <img> --device cpu --full-frame`;
    - `.gitignore` conforme D5.
  - Done when: o README existe e o exemplo foi executado com imagem sintética (D4 = sim), ou o Report explica o motivo de não ter sido.

- [x] **S8. Rework (revisão 4): instalação reproduzível em CPU**
  - Files: `robocar/requirements.txt`, `robocar/README.md`
  - Do: em `requirements.txt`, fixar `torchvision==0.22.1`, ao lado de `torch==2.7.1`. Na seção "Instalação" do README, trocar a primeira linha de pip por `.venv/bin/pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu`, mantendo a seguinte (`-r requirements.txt pytest`). Na seção "Testes" e onde mais aparecer, o comando continua sendo `.venv/bin/python -m pytest -q`. Na nota de GPU, citar `torch` e `torchvision`.
  - Test: criar um venv descartável no scratchpad, fora do repositório (`python3 -m venv /tmp/claude-1000/s/006548664777/scratchpad/venv_check`), executar ali os dois comandos de instalação do README (o cache do pip reaproveita os downloads) e rodar `PYTHONDONTWRITEBYTECODE=1 /tmp/claude-1000/s/006548664777/scratchpad/venv_check/bin/python -m pytest -q -p no:cacheprovider` a partir de `robocar/`.
  - Done when: 29 testes passam no venv descartável e `robocar/.venv` também passa.

## 7. Verification

```bash
test ! -e Trekking && test -d robocar && test -d _para_revisar_excluir
cd robocar && .venv/bin/python -m pytest -q
cd robocar && sha256sum models/signs/*.pt          # = manifest.json
git -C robocar/firmware/trekking-firmware-ESP32 status --short            # vazio
git -C robocar/firmware/trekking-firmware-ESP32 rev-parse --short HEAD    # 4d5b183
cd robocar && bash -c 'source /opt/ros/jazzy/setup.bash && colcon --log-base .colcon/log build --base-paths sim --build-base .colcon/build --install-base .colcon/install && gz sdf -k sim/trekking_gazebo/worlds/trekking.sdf'
find robocar _para_revisar_excluir \( -type f -o -type l \) -not -path '*/.colcon/*' -not -path '*/.venv/*' | wc -l   # = S1 + N_cp + arquivos novos do ciclo
git -C _para_revisar_excluir/Trekking/trekking_sim_ws/src/Trekking_2026 status --short | wc -l   # 55, idêntico a S1
```

## 8. Stop conditions

- Qualquer operação que apague ou sobrescreva arquivo (`rm`, `git clean`, `mv` sem `-n` sobre destino existente).
- Hash de peso diferente do manifesto depois do `mv`.
- Qualquer teste ou comando que abra câmera, `/dev/tty*` ou `/dev/i2c*`, ou que rode `ros2 launch` ou `gz sim`.
- Necessidade de editar arquivo do firmware ou de alterar a lógica de algum arquivo movido.
- Comando que exige rede (pip, apt) quando D4 = não.

---

## 9. Report

### 9.1 Implemented

**S1, linha de base.**
- `find Trekking \( -type f -o -type l \) | wc -l` = **6204**.
- `sha256sum` dos pesos: `robocar_6_placas.pt` = `70e896c4b9b2b77837a25383e48cf1c5db95ece2e3302ed672a40bacd86d007b`; `robocar_classificador_6_placas.pt` = `abce02408c6fdc7f863940781198b1ef3eecfdb956c9cc1142dc4df2af2ff333`.
- Firmware: HEAD `4d5b183`, `git status --short` vazio (0 linhas).
- `git -C T26 status --short | wc -l` = **55**; a saída completa foi guardada e é idêntica após a quarentena (`diff` sem diferenças).

**S2.** Árvore de 5.1 criada com `mkdir -p`; 5.2 executado só com `mv -n` e `cp -a -n`. **N_cp = 11**: 3 (`vision.json`, `navigation.py`, `navigation.json`) + 8 de `sim/` (4 em `trekking_gazebo/`: `CMakeLists.txt`, `package.xml`, `launch/spawn_robot.launch.py`, `worlds/trekking.sdf`; 4 em `robot_description/`: `CMakeLists.txt`, `package.xml`, `urdf/robot.urdf.xacro`, `meshes/Chassi.stl`). O firmware foi movido com o `.git` (49 arquivos), HEAD `4d5b183`, status vazio.

**S3.** `config/vision.json` = `robot.json["vision"]` com `sign_detector.manifest = "models/signs/manifest.json"`. `config/navigation.json` com as 11 chaves de 5.5. `config/vehicle.json` com as 8 chaves `{value, todo}` de 5.5. `requirements.txt` com `numpy`, `opencv-python`, `torch==2.7.1`, `ultralytics==8.4.215`. `pyproject.toml` com metadados mínimos e a seção pytest. `signs/cli.py`: `project_root()` devolve `Path(__file__).resolve().parents[3]`, sem fallback `ament_index_python`; `main()` lê `config/vision.json` e levanta `FileNotFoundError` com o caminho quando falta.

**S4.** `mv -n Trekking _para_revisar_excluir/Trekking`; `_para_revisar_excluir/INVENTARIO.md` cobre todos os itens de 5.3, os movidos, os 11 copiados e as contagens.

**S5.** `.venv` criado; torch 2.7.1+cpu do índice CPU (a versão pedida existe, sem desvio de versão); `requirements.txt`; `pytest` 9.2.0 (instalado, pois faltava). Cinco arquivos de teste em `robocar/tests/` (29 testes).

**S6.** `colcon build` (2 pacotes), `xacro` e os dois `gz sdf -k` (ver 9.2).

**S7.** `robocar/README.md` (segue `skills/writing.md`: o quê, pré-requisitos, instalação, testes, build do `sim/`, exemplo, licença; sem árvore de diretórios nem tabelas de configuração) e `.gitignore` raiz conforme D5. O exemplo do README foi executado com imagem preta sintética 640x480.

**S8 (revisão 4).** `robocar/requirements.txt` agora fixa `torchvision==0.22.1` ao lado de `torch==2.7.1`. No `robocar/README.md`, a primeira linha de pip da seção "Instalação" virou `.venv/bin/pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu` (a segunda, `-r requirements.txt pytest`, ficou igual), e a nota de GPU cita `torch` e `torchvision`. O comando de testes do README segue `.venv/bin/python -m pytest -q`. Venv descartável em `/tmp/claude-1000/s/006548664777/scratchpad/venv_check` (fora do repositório): os dois comandos de instalação do README rodaram sem erro (`torch 2.7.1+cpu`, `torchvision 0.22.1+cpu`) e `pytest` passou com 29 testes.

**Arquivos criados neste ciclo** (além dos N_cp = 11 copiados):
- `robocar/config/vehicle.json`
- `robocar/pyproject.toml`
- `robocar/README.md`
- `robocar/tests/test_layout.py`
- `robocar/tests/test_sign_manifest.py`
- `robocar/tests/test_traffic_light.py`
- `robocar/tests/test_sim_assets.py`
- `robocar/tests/test_signs_runtime.py`
- `_para_revisar_excluir/INVENTARIO.md`
- `.gitignore` (raiz; fora das contagens de A2)
- Fora do versionamento e das contagens: `robocar/.venv/`, `robocar/.colcon/` (inclui `robot.urdf`).

Arquivos editados (já existentes por mv/cp, edição autorizada): `robocar/requirements.txt`, `robocar/config/vision.json`, `robocar/config/navigation.json`, `robocar/src/robocar/signs/cli.py`.

### 9.2 Verification results

| Check | Command | Result |
|---|---|---|
| A1 | `test ! -e Trekking && test -d robocar && test -d _para_revisar_excluir` | passa (`A1ok`) |
| S3 import | `cd robocar && PYTHONPATH=src python3 -c "import robocar.signs, robocar.traffic_light, robocar.navigation"` | rc=0 |
| A4 / S5 | `cd robocar && .venv/bin/python -m pytest -q -p no:cacheprovider` | `29 passed in 2.70s` (revisão 4, rerodado) |
| S8 venv descartável | `cd robocar && PYTHONDONTWRITEBYTECODE=1 /tmp/claude-1000/s/006548664777/scratchpad/venv_check/bin/python -m pytest -q -p no:cacheprovider` após os dois pip do README | `29 passed in 2.92s`; `torch 2.7.1+cpu`, `torchvision 0.22.1+cpu` |
| A4, python do sistema | `cd robocar && python3 -m pytest -q -p no:cacheprovider` | `1 failed, 28 passed`: `test_signs_runtime.py` falha com `RuntimeError: Dependências de IA ausentes` (o `python3` do sistema não tem torch/ultralytics; ver 9.3) |
| A3 pesos | `cd robocar && sha256sum models/signs/*.pt` | `70e896c4...007b` e `abce0240...f333`, iguais ao manifesto (também coberto por `test_sign_manifest.py`) |
| A3 firmware | `git -C robocar/firmware/trekking-firmware-ESP32 status --short` / `rev-parse --short HEAD` | vazio (0 linhas) / `4d5b183` |
| A3 Trekking_2026 | `git -C _para_revisar_excluir/Trekking/trekking_sim_ws/src/Trekking_2026 status --short \| wc -l` | `55`; `diff` com a saída de S1: idêntico |
| A5 colcon | `cd robocar && bash -c 'source /opt/ros/jazzy/setup.bash && colcon --log-base .colcon/log build --base-paths sim --build-base .colcon/build --install-base .colcon/install && gz sdf -k sim/trekking_gazebo/worlds/trekking.sdf'` | `Summary: 2 packages finished`; `Valid.` (sem `source .colcon/install/setup.bash`) |
| A5 xacro | `xacro sim/robot_description/urdf/robot.urdf.xacro > .colcon/robot.urdf` | rc=0, 11813 bytes |
| A5 URDF | `gz sdf -k .colcon/robot.urdf` | `Valid.`, rc=0; 2 avisos `gz_frame_id` não definido em SDF (sensor `realsense_imu`), copiado como filho |
| A2 contagem | `find robocar _para_revisar_excluir \( -type f -o -type l \) -not -path '*/.colcon/*' -not -path '*/.venv/*' \| wc -l` | `6224` = 6204 + 11 + 9 |
| A6 | `test_signs_runtime.py` (`TrainedSignRuntime(..., device="cpu")` + `detect()` em imagem preta 640x480) | passa: `reason == "no_detection"` |
| A7 | `test_layout.py` | passa: `wheel_radius_m.value == 0.0325`, placeholders `null` com `todo` |
| S7 exemplo | `PYTHONPATH=src .venv/bin/python -m robocar.signs.cli --source <png preto 640x480> --device cpu --full-frame` | rc=0, saída `{"label": null, "score": 0.0, "reason": "no_detection", ..., "frame": 0, "processing_ms": 67.4}` |
| Git raiz | `git status --short` | ` M LATER.md`, ` M PROJECT.md`, ` M TASKS.md`, `?? .gitignore`, `?? robocar/`; nenhum git alterou estado |

Versões no `.venv`: `torch 2.7.1+cpu`, `torchvision 0.22.1+cpu`, `ultralytics 8.4.215`, `numpy 2.5.5`, `opencv-python 5.1.0.95`, `pytest 9.2.0`.

### 9.3 Deviations from the plan

- **`python3` do sistema vs. venv.** A seção 7 e A4 dizem `python3 -m pytest -q`, mas D4 = sim cria o teste de runtime, que exige torch; o `python3` do sistema não o tem. O "Done when" de S5 usa `.venv/bin/python` e passa. O `python3` do sistema roda 28 de 29 testes. Nenhum teste foi pulado ou afrouxado.
- **`torchvision` CPU.** O `pip install -r requirements.txt` puxou `torchvision 0.22.1` do PyPI (build com CUDA), incompatível com o torch CPU (`operator torchvision::nms does not exist`). Corrigido com `pip install --force-reinstall --no-deps torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu`, mesmo índice aprovado. Desvio menor: só o ambiente `.venv`, nenhum arquivo do projeto.
- **S8:** nenhum desvio. A revisão 4 torna o desvio de `torchvision` CPU descrito acima parte do plano (pin + índice CPU no README).
- **Sem bytecode e sem cache.** Para que `__pycache__` e `.pytest_cache` não virassem arquivos extras que eu não poderia apagar, os comandos rodaram com `PYTHONDONTWRITEBYTECODE=1` e `-p no:cacheprovider`. Resultados idênticos.
- **`requirements.txt`**: os comentários do original (sobre `cv_bridge` e ROS) saíram junto com a edição, e `numpy` e `opencv-python` entraram sem versão, como em 4; `requirements-vision.txt` não os listava.
- **Efeito fora do repositório:** o primeiro `import ultralytics` criou `~/.config/Ultralytics/settings.json`.

### 9.4 Problems encountered and fixed

- `test_black_frame_yields_no_detection_on_cpu` falhou com `RuntimeError: operator torchvision::nms does not exist`. Causa: `torchvision` CUDA do PyPI com `torch` CPU. Correção: reinstalar `torchvision==0.22.1+cpu` (ver 9.3). 29 testes passam.

### 9.5 Blocked or unresolved

None.

### 9.6 Observations

- O `python3 -m pytest -q` puro do `PROJECT.md` seção 8 e da seção 7 falha no teste de runtime fora do `.venv`; o planner decide se atualiza o comando para `.venv/bin/python -m pytest -q`.
- `requirements.txt` fixa `torch` e `torchvision` (S8), mas não `numpy` nem `opencv-python`; o `pip` pegou `numpy 2.5.5` e `opencv-python 5.1.0.95`. O README instala `torch` e `torchvision` do índice CPU primeiro.
- O pip do venv descartável criou `ultralytics-platform`, `polars` e outras dependências transitivas; só no venv fora do repositório.
- O URDF gerado tem `camera_joint`, `camera_imu_joint` e o sensor `realsense_imu` (só IMU); a nota 3.1 diz "sem câmera RGB/profundidade", consistente. `gz sdf -k` avisa de `gz_frame_id` no sensor IMU, sem efeito na validade.
- O raio da roda do URDF segue 0,033 contra 0,0325 do `vehicle.json` (L-006, fora do escopo).
- Os testes de semáforo imprimem `[INFO]`/`[DEBUG]` do `ControleLargada` (`print` no arquivo movido, fora do escopo por 5.4).
- `.gitignore` ignora o firmware; o `git status` raiz mostra apenas `robocar/` novo e `.gitignore`.
- O `_para_revisar_excluir/Trekking/.../Trekking_2026` tem `__pycache__` e `build/` dentro; contados em A2 como estavam.

### 9.7 Proposed next steps

- C2 (L-001): codec I2C, backends, odometria e carregador de `vehicle.json` que falha com `null`; o `vehicle.json` já tem a estrutura.
- `torchvision` agora está pinado (S8). `numpy` e `opencv-python` seguem sem pin; decidir se pinar.
- Atualizar o comando de testes em `PROJECT.md` seção 8 para o `.venv`.

---

## 10. Review

**Verdict:** ACCEPTED (revisão 4, após rework S8)

| Criterion | Met | Evidence |
|---|---|---|
| A1 | sim | `test ! -e Trekking`; `robocar/` e `_para_revisar_excluir/` existem |
| A2 | sim | 6224 = 6204 (S1) + 11 (N_cp) + 9 arquivos novos; recontado pelo planner |
| A3 | sim | SHA-256 dos dois `.pt` = manifesto; firmware com `status` vazio em `4d5b183`; `Trekking_2026` com 55 linhas, igual a S1 |
| A4 | sim | `.venv/bin/python -m pytest -q`: 29 passed (rerodado pelo planner) |
| A5 | sim | colcon com 2 pacotes ok; `gz sdf -k` `Valid.` no mundo e no URDF (rerodado pelo planner) |
| A6 | sim | `test_signs_runtime.py` carrega os pesos em CPU e retorna `no_detection` |
| A7 | sim | `INVENTARIO.md` cobre 5.3; `vehicle.json` com 0,0325 e os TODO |

**Findings:**
- Na revisão 3, o comando de instalação do README reproduzia um `torchvision` CUDA incompatível com o torch CPU. Foi corrigido no rework S8 e validado num venv limpo.
- `navigation.py` e `sim/**` são idênticos às origens (`cmp` e `diff -rq`). Em `signs/`, só `cli.py` mudou, conforme 5.5.
- O layout dos arquivos do loop foi mantido. Nenhum `rm` e nenhum git com mudança de estado.

| Report item | Disposition |
|---|---|
| 9.3 `python3` do sistema vs. venv | aceito; `PROJECT.md` seção 8 corrigida (emenda 2026-12-03) |
| 9.3 torchvision CPU | aceito; tornado reproduzível no S8 |
| 9.3 sem bytecode/cache | aceito |
| 9.3 `requirements.txt` sem comentários ROS | aceito (ROS fora do núcleo) |
| 9.3 `~/.config/Ultralytics/settings.json` | aceito; efeito normal da biblioteca, fora do repo |
| 9.6 numpy/opencv sem versão | LATER L-007 |
| 9.6 aviso `gz_frame_id` no URDF | LATER L-008 |
| 9.6 raio 0,033 no URDF | já em L-006 |
| 9.6 `print` no `ControleLargada` | próximo ciclo (L-001: logging) |
| 9.6 venv descartável com pacotes extras | aceito; fora do repo |
