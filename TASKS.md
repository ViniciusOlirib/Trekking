# TASKS.md: Cycle 5, Gazebo: URDF, arena com semáforo e placas, `--mode gazebo`

| | |
|---|---|
| Status | CLOSED |
| Milestone | M5: missão no Gazebo (PROJECT.md seção 7) |
| Planned | 2026-12-03 |
| Revision | 2 |
| Coder | Claude Code subagent, Claude Sonnet 5.5, thinking medium |
| Aide | Claude Code subagent, Claude Haiku 5.5, thinking low |

> Layout: o kit Polaris está na RAIZ do repositório, não em `polaris/`. Todo nome de arquivo do loop (`TASKS.md`, `AGENT.md`, `memory/`, `skills/`) é relativo à raiz. Todo caminho de código abaixo é relativo a `robocar/`, salvo indicação.

## 1. Brief

- **What:**
  - URDF: raio da roda 0,0325 m (`L-006`), aviso `gz_frame_id` resolvido (`L-008`) e câmera RGB-D com a geometria da D435i.
  - Mundo derivado `trekking_mission.sdf`, gerado por script a partir de um roteiro, com:
    - o sistema de sensores;
    - um semáforo de 3 lâmpadas empilhadas, acionado pela missão;
    - placas direcionais nas esquinas do percurso, com texturas geradas por script.
  - `GazeboBackend` (`RobotBackend`) e `GazeboCamera` (`CameraSource`) sobre ROS 2 Jazzy, atrás de um transporte injetável.
  - `python -m robocar --mode gazebo`, com exatamente o mesmo núcleo: `MissionManager`, `CircuitNavigator`, `WheelOdometry`, `ThreadedPerception`, `MissionRunner` e `run_app`.
  - Um roteiro reproduzível, `tools/run_gazebo_mission.sh`: compila, sobe o Gazebo sem interface gráfica, roda a missão, encerra tudo e imprime o `RESULT`.
- **Why now:** é o M5, o último marco do roadmap (`L-005`, `L-006`, `L-008`).
- **Result:**
  - No Gazebo Harmonic sem interface gráfica, o mesmo núcleo espera o verde lido pelo detector HSV real, percorre as 4 esquinas com curvas Ackermann e termina em `FINISHED` na largada.
  - Com placas roteirizadas, isso é obrigatório. Com o detector YOLO real nas texturas, o resultado é medido e registrado (D22).
  - Os 403 testes offline seguem rápidos e sem ROS 2.
- **Fatos verificados no planejamento:**
  - `.venv` (Python 3.12.3) + `source /opt/ros/jazzy/setup.bash` importa `rclpy`, `sensor_msgs`, `geometry_msgs` e `rosgraph_msgs` com numpy 2.5.5 e torch 2.7.1+cpu. Só faltou `PyYAML`, testado com 6.0.4 numa pasta temporária.
  - Gazebo Sim 8.15.0, com `ros_gz_bridge`, `ros_gz_sim` e `ros_gz_image` instalados.
  - A máquina tem 8 núcleos e 7 GB de RAM, e o renderizador por GPU ainda não foi verificado. Por isso a renderização sem interface gráfica é sondada no S1.
- **Observação:** `_para_revisar_excluir/` não está mais na raiz do repositório. Presumo que você o tenha movido. Este ciclo não depende dele, e a nota de memória da quarentena será atualizada no fechamento.
- **Decisions requested:**
  - **D21. Texturas das placas.**
    - Geradas por script, no estilo das placas de regulamentação do CTB: círculo azul com seta branca (vire à esquerda, vire à direita, siga em frente) e círculo branco com borda vermelha, seta preta e barra vermelha (as três proibições).
    - Antes de ir ao Gazebo, passam por uma barreira offline: o detector real (`TrainedSignRuntime`) precisa acertar a classe de cada textura em 3 escalas de perspectiva.
    - Se você tiver imagens ou fotos das placas oficiais da prova, elas substituem as geradas e passam pela mesma barreira.
    - *Recomendo:* texturas geradas mais a barreira, trocando pelas oficiais quando houver.
  - **D22. Critério de aceite do detector de placas no Gazebo.**
    - É obrigatório `FINISHED` com `sign_source: "scripted"`: placas roteirizadas, semáforo e navegação reais.
    - A execução com `sign_source: "detector"` (YOLO real nas texturas) é obrigatória de rodar e registrar: confirmações por esquina, falsos positivos, resultado.
    - Uma falha do detector vira item do LATER, sem bloquear o M5. Os pesos foram validados só em imagens sintéticas (manifesto) e não podem ser retreinados neste ciclo.
    - *Recomendo:* aprovar.
  - **D23. Odometria no Gazebo.**
    - As posições das juntas das rodas traseiras (`/joint_states`) viram ticks `int32` (`posição / 2π · encoder_ticks_per_rev`) e entram na mesma `WheelOdometry` usada com o ESP32.
    - O `/odom` do plugin Ackermann só é usado como diagnóstico no roteiro, para comparar a pose final.
    - *Recomendo:* aprovar. Assim o núcleo é literalmente o mesmo.
  - **D24. Relógio da missão no Gazebo.**
    - O relógio e o `sleep` do laço seguem o tempo simulado (`/clock`). Assim os timeouts valem em tempo de física mesmo com o fator de tempo real abaixo de 1, o que é provável sem GPU.
    - Uma guarda em tempo real detecta o Gazebo parado e dispara `LinkLostError` (5.3).
    - *Recomendo:* aprovar.
  - **D25. `.venv` × ROS 2.**
    - Um único `.venv`. O modo `gazebo` roda com `source /opt/ros/jazzy/setup.bash && .venv/bin/python -m robocar --mode gazebo`.
    - Um novo `requirements-gazebo.txt` (`PyYAML==6.0.4`) é instalado só onde houver ROS 2.
    - O `PYTHONPATH` do ROS entra antes do `site-packages` do venv, mas não contém `numpy`, `torch` nem `cv2`, e a sondagem confirmou as versões do venv. O `--check-config --mode gazebo` repete essa conferência em toda execução (5.5).
    - `cv_bridge` não é usado: a imagem é convertida com numpy, porque o `cv_bridge` do sistema foi compilado contra o numpy 1.26.
    - *Recomendo:* aprovar.
  - **D26. Mundo derivado.**
    - `trekking.sdf` fica intocado.
    - `worlds/trekking_mission.sdf` é gerado por `python -m robocar.gazebo_harness generate-world` a partir de `config/scenarios/gazebo_default.json` e versionado.
    - Um teste confere que o arquivo versionado é igual ao gerado.
    - *Recomendo:* aprovar.
  - **D27. Emenda ao `PROJECT.md`.**
    - Na seção 4.1, `GazeboBackend (ROS 2 /cmd_vel, /odom)` vira `(ROS 2 /cmd_vel, /joint_states, /clock)`.
    - No critério de sucesso da seção 3, "pela odometria do simulador" vira "pela odometria de rodas sobre as juntas do simulador".
    - *Recomendo:* aprovar. Eu aplico depois da sua aprovação.

- **Revisão 2 (aprovada pelo humano depois do Report da revisão 1):**
  - **Objetivo:** só a física da simulação. Na revisão 1, a missão `scripted` deu `FINISHED` pela odometria, mas a pose real do Gazebo terminou em (1,544; 3,581), contra o meio-fio e a 1,9 m da largada.
  - **O que já se sabe:**
    - Esterço medido nas juntas com δ = 0,3: interna 0,3416 e externa 0,2672 rad, exatamente o Ackermann ideal. A geometria do esterço está certa.
    - O raio real é cerca de 8,5% maior que o comandado: escorregamento lateral.
    - A `WheelOdometry` lê as rodas traseiras, que o plugin gira na velocidade comandada. Por isso ela não vê o escorregamento.
  - **Fazer:**
    - corrigir o atrito e o contato dos pneus e do piso, e a coerência entre o plugin e as juntas;
    - decidir se a velocidade de curva precisa mudar no Gazebo;
    - acrescentar um critério de verdade de campo (A16 a A19).
  - **Fora desta revisão:**
    - núcleo da missão (`src/robocar/mission/**`, `navigation.py`, `odometry.py`, `kinematics.py`), `vehicle.json`, `vehicle_sim.json` e firmware;
    - as placas azuis no YOLO e a fusão com a IMU, que vão para o LATER (`L-015`, `L-016`). Não redesenhe as texturas.

## 2. Acceptance criteria

- **A1.** `cd robocar && PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider` passa **sem** `source` do ROS, sem câmera, sem `/dev/i2c*`, sem `/dev/tty*` e sem Gazebo. Os 403 testes do C4 continuam passando, com só os ajustes de 5.10. Os testes opcionais de 5.9 ficam `skipped`, e a suíte roda em menos de 75 s.
- **A2.** `cd robocar && .venv/bin/python -m ruff check src tests --no-cache`: zero problemas.
- **A3.** `GazeboBackend` com transporte falso:
  - `send` publica `linear = v` e `angular = v·tan(δ)/L`;
  - rejeita comando fora dos limites com `ValueError`;
  - `stop` publica `(0, 0)`;
  - `read_status` converte as posições das juntas traseiras em ticks `int32` com wrap e faz `seq` avançar a cada amostra nova;
  - sem amostra por mais de `link_timeout_s` (tempo simulado) ou por mais de `link_timeout_real_s` (tempo real), levanta `LinkLostError`;
  - `close` publica `(0, 0)` antes de encerrar o transporte.
- **A4.** `GazeboCamera` com amostras falsas:
  - `rgb8` vira BGR;
  - `32FC1` vira metros, e `16UC1` vira milímetros × 0,001;
  - cor e profundidade são pareadas pelo `stamp`;
  - o timeout vira `CameraTimeoutError`;
  - um encoding desconhecido levanta `ValueError`;
  - depois de `close`, `CameraUnavailableError`.
- **A5.** `gazebo_harness`:
  - `load_gazebo_scenario` valida o roteiro;
  - o `TrafficLightSequencer` emite os comandos `gz service` esperados, nos instantes simulados certos;
  - o mundo gerado é idêntico ao versionado;
  - a projeção geométrica do centro de cada placa, a 2,5, 1,6 e 0,8 m da esquina, cai dentro de `sign_roi`;
  - as texturas são determinísticas (hash estável).
- **A6.** Barreira de texturas (D21): `TrainedSignRuntime` classifica corretamente as 6 texturas em 3 escalas. Roda no `.venv` com torch, sem ROS.
- **A7.** `colcon build` dos dois pacotes passa. `gz sdf -k` passa sem avisos no URDF expandido (`xacro` → SDF) e em `trekking_mission.sdf`.
- **A8.** `--check-config --mode gazebo`, com ROS carregado, sai com código 0 e imprime as versões de `numpy`, `torch` e `rclpy` e o caminho de `numpy`, que precisa estar dentro de `.venv`. Sem ROS, sai com código 2 e a mensagem "rode `source /opt/ros/jazzy/setup.bash`".
- **A9.** `tools/run_gazebo_mission.sh --signs scripted` termina com `RESULT state=FINISHED ... corners=4 exit=0`. O Report registra:
  - o fator de tempo real;
  - o tempo simulado;
  - o instante de `green_confirmed` (depois do verde do sequenciador);
  - a pose final pela odometria e pelo Gazebo;
  - o último comando publicado: `Twist` zero.
- **A10.** `tools/run_gazebo_mission.sh --signs detector` é executado e o Report registra o `RESULT` e os eventos `SIGN_CONFIRMED` por esquina (D22).
- **A11.** Desligamento seguro no Gazebo: SIGINT durante a missão termina com código 3, e a velocidade do modelo cai a cerca de zero (`|v| < 0.02 m/s` pelo `/odom` em até 1 s simulado). Medido pelo roteiro e registrado no Report.
- **A12.** Fronteiras:
  - `rclpy` só é importado em `bridge/gazebo.py`, dentro de função;
  - `gazebo_harness.py` não importa `rclpy`;
  - os modos `mock` e `esp32` não importam `rclpy` (verificado em subprocesso por `sys.modules`).
- **A13.** Os hashes dos pesos conferem com o manifesto. `git -C firmware/trekking-firmware-ESP32 status --short` sai vazio, com HEAD `4d5b183`. `config/vehicle.json` não foi alterado. `grep -rn "time.sleep\|import time" src/robocar/mission` sai vazio.

- **A14.** (Pedido do humano na aprovação.) A semântica de `cmd_vel.angular.z` no plugin `AckermannSteering` do Gazebo Sim 8 está confirmada e registrada no Report:
  - a fonte é o código ou o header instalado, ou o `gz-sim` 8.15 publicado;
  - o plugin precisa interpretar o valor como taxa de guinada (`ω = v·tan(δ)/L`), e não como ângulo de esterço;
  - uma medição no Gazebo confirma: `Twist(v=0.2, ω=0.2·tan(0.3)/0.148245)` por alguns segundos dá raio medido pelo `/odom` igual a `L/tan(0.3)`, com 10% de tolerância, e o sentido é anti-horário (esquerda positiva, REP-103).

  Se o plugin usar ângulo direto ou tiver outra convenção, ajuste só a conversão em `GazeboBackend.send` e registre em 9.3.
- **A15.** (Pedido do humano na aprovação.) Uma imagem de cor da câmera simulada, com o carro parado na largada, está salva e revisada: o `Chassi.stl` e as rodas não obstruem o campo de visão frontal.
  - Critério: nenhuma linha da metade superior da imagem tem pixels do próprio carro, e a faixa inferior ocupada pelo carro é no máximo 10% da altura da imagem.
  - Salve em `robocar/.colcon/log/camera_check.png`, fora do controle de versão, e registre o resultado em 9.2.
  - Se houver obstrução, aumente `cam_x` ou `cam_z` dentro do que a D435i real permite e registre em 9.3; não altere o `Chassi.stl`.

**Revisão 2:**

- **A16. Geometria do plugin.** `wheel_base`, `wheel_separation` e `kingpin_width` do `AckermannSteering` batem com as posições das juntas das rodas no URDF expandido.
  - Prova: um teste offline lê o URDF expandido por `xacro` (ou o `.xacro`, com as propriedades resolvidas) e compara as origens das juntas com os parâmetros do plugin, com tolerância de 1e-6.
  - O teste roda sem ROS. Se precisar de `xacro`, faça `skip` quando ele não estiver disponível e resolva as propriedades em Python.
  - O mesmo teste confere esses valores contra `vehicle_sim.json` (`wheelbase_m`, `track_width_rear_m`, `track_width_front_m`, `wheel_radius_m`).
- **A17. Curva em regime.** Com `Twist(v = corner_speed_m_s, ω = v·tan(0,3)/L)` e com `v = cruise_speed_m_s`, o raio pela pose real do Gazebo (ajuste de círculo no eixo traseiro) fica a menos de 3% de `L/tan(0,3)`.
  - Registre os parâmetros finais de atrito e contato e o raio antes e depois.
  - A massa total do modelo fica coerente com cerca de 3,1 kg (hoje cerca de 3,27 kg) e é registrada; ajuste só se a diferença importar para o contato.
- **A18. Verdade de campo da missão.** `tools/run_gazebo_mission.sh --signs scripted`:
  - termina em `RESULT state=FINISHED ... corners=4 exit=0`;
  - a pose real do Gazebo (`gz_pose_trace`, eixo traseiro) termina a no máximo 0,40 m de `start_finish`;
  - a distância entre a pose real e a odometria fica abaixo de 0,30 m em cada esquina deixada e na chegada;
  - o carro não encosta no meio-fio: a menor folga entre o retângulo do chassi (comprimento e largura do URDF, mais as rodas) e os retângulos dos quarteirões, canteiros e bordas da arena do mundo, ao longo de toda a gravação, é maior que 0,02 m.

  O roteiro calcula e imprime isso como linhas `DIAG ground_truth ...` e sai com código diferente de 0 se algum limite falhar. Para essa checagem, a lógica geométrica fica num módulo Python testado offline (por exemplo em `gazebo_harness.py`).
- **A19. Repetibilidade.** A18 passa em 3 execuções seguidas. Registre o fator de tempo real de cada uma.
- **A20.** Continuam valendo:
  - a suíte offline sem ROS (A1), com os testes novos;
  - `ruff` (A2);
  - `gz sdf -k` (A7);
  - A11 (SIGINT), reexecutado uma vez;
  - a missão `mock` com `FINISHED`;
  - A13 (pesos, firmware, `vehicle.json`).

## 3. Context

- **Advances:** M5 inteiro (`L-005`, `L-006`, `L-008`).
- **Invariants at stake:**
  - **I1:** sem serial.
  - **I3:** pesos e firmware intocados.
  - **I4:** os testes usam só o mock ou o transporte falso; o Gazebo só nos testes opcionais e no roteiro.
  - **I5:** tópicos, juntas, tempos e posições em config.
- **LATER items addressed:**
  - `L-005`, `L-006` e `L-008` inteiros;
  - `L-010`, `L-013` e `L-014` não entram (direção do humano).
- **Memory to read:**
  - `memory/runtime/threaded-perception-e-cli.md`;
  - `memory/mission/fsm-gotchas.md`;
  - `memory/config/vehicle-json-null-e-fixture.md`;
  - `memory/quarentena/sim-copias-e-trekking-2026.md` (contexto de `sim/`; a pasta da quarentena não está mais na raiz);
  - `memory/build/torch-cpu-e-testes.md`;
  - `memory/build/ruff-i001-e-cache.md`.
- **Skills to read:** `skills/writing.md` (README e o comentário do roteiro).
- **Existing code to follow:**
  - `src/robocar/app.py`: `build_mock_app`, `build_esp32_app`, `check_config`, `run_app`, `MissionApp`;
  - `src/robocar/__main__.py`: `MODES`, `--time`, sinais;
  - `src/robocar/bridge/esp32_i2c.py`: validação de limites em `send`;
  - `src/robocar/bridge/backend.py`: `RobotBackend`, `RobotStatus`, `LinkLostError`;
  - `src/robocar/camera/source.py`: `Frame`, `CameraSource`;
  - `src/robocar/offline.py`: `SimClock`/`TimeWaiter`, `ScenarioProcessor`, `load_scenario`;
  - `src/robocar/mission/perception.py`: `DetectorProcessor`;
  - `src/robocar/signs/runtime.py` e `src/robocar/signs/factory.py`;
  - `src/robocar/kinematics.py`: convenção REP-103;
  - `src/robocar/settings.py`: os `load_*`;
  - `sim/robot_description/urdf/robot.urdf.xacro`, `sim/trekking_gazebo/launch/spawn_robot.launch.py`, `sim/trekking_gazebo/worlds/trekking.sdf` e `sim/trekking_gazebo/CMakeLists.txt`.

## 4. Scope

**Create:**

- `src/robocar/bridge/gazebo.py`: `JointSample`, `ImageSample`, `GazeboTransport` (Protocol), `GazeboBackend` e `RosGazeboTransport`, com import tardio de `rclpy` (5.3).
- `src/robocar/camera/gazebo.py`: `GazeboCamera` (5.4).
- `src/robocar/gazebo_harness.py`:
  - `GazeboScenario` e `load_gazebo_scenario`;
  - `TrafficLightSequencer`;
  - `ScriptedSignDetector`;
  - `generate_world`;
  - `make_sign_textures`;
  - `project_to_image`;
  - CLI `generate-world` / `make-textures` (5.6).
- `config/gazebo.json` (5.5) e `config/scenarios/gazebo_default.json` (5.6).
- `requirements-gazebo.txt` com `PyYAML==6.0.4` (D25).
- `sim/trekking_gazebo/worlds/trekking_mission.sdf`, gerado (D26).
- `sim/trekking_gazebo/models/placa_<classe>/` (6 modelos: `model.config`, `model.sdf` e textura PNG gerada) e `sim/trekking_gazebo/models/semaforo_largada/`.
- `tools/run_gazebo_mission.sh` (5.8).
- Testes:
  - `tests/test_gazebo_backend.py`;
  - `tests/test_gazebo_camera.py`;
  - `tests/test_gazebo_harness.py`;
  - `tests/test_sign_textures.py` (A6);
  - `tests/test_gazebo_integration.py` (opcional, 5.9).

**Modify:**

- `sim/robot_description/urdf/robot.urdf.xacro`: 5.2.
- `sim/trekking_gazebo/launch/spawn_robot.launch.py`: 5.2.
- `sim/trekking_gazebo/CMakeLists.txt`: instala `models/`.
- `src/robocar/app.py`: `build_gazebo_app` e `check_config("gazebo")` (5.5).
- `src/robocar/__main__.py`: `--mode gazebo`, com `--scenario` também no gazebo e `--time` recusado no gazebo.
- `src/robocar/settings.py`: `GazeboConfig` e `load_gazebo` (5.5).
- `tests/test_layout.py` e `tests/test_cli.py`: 5.10.
- `README.md` (de `robocar/`): seção "Gazebo" (instalação com ROS, `requirements-gazebo.txt`, roteiro, limites).

**Excluded:**

- Firmware (`L-004`) e `vehicle.json` (`L-012`).
- `L-010`, `L-013` e `L-014`.
- Retreinar ou ajustar os pesos (D22).
- IMU na missão.
- Watchdog do lado do Gazebo: o plugin Ackermann mantém o último `Twist`, e isso é documentado.
- Visualização (RViz e GUI) além de abrir o Gazebo com interface opcional no roteiro (`--gui`).
- `trekking.sdf` original (D26).

## 5. Design

### 5.1 Visão geral

```mermaid
flowchart LR
    cli(["python -m robocar --mode gazebo"]) -->|"builds"| core["same core: manager, navigator, odometry, ThreadedPerception"]
    core -->|"Twist v, v·tanδ/L"| transport["RosGazeboTransport (rclpy)"]
    transport -->|"/cmd_vel"| gz[("Gazebo: Ackermann plugin")]
    gz -->|"/joint_states → ticks"| transport
    gz -->|"/clock"| transport
    gz -->|"RGB-D images"| transport
    harness["gazebo_harness: light sequencer"] -->|"gz service set_pose"| gz
```

O roteiro (`tools/run_gazebo_mission.sh`) sobe `ros2 launch trekking_gazebo spawn_robot.launch.py headless:=true world:=…/trekking_mission.sdf` e depois roda a CLI. A CLI não sobe o Gazebo. O sequenciador do semáforo é disparado pelo app no início da missão, porque a FSM do semáforo exige ver o vermelho primeiro.

### 5.2 URDF, mundo e launch

**URDF (`robot.urdf.xacro`):**

- `wheel_radius` = `0.0325` (`L-006`). Atualize o comentário de 33 mm para 32,5 mm. O plugin Ackermann usa o mesmo `${wheel_radius}`.
- `L-008`: remova `<gz_frame_id>` do sensor IMU (a missão não usa a IMU). Registre no Report o `frame_id` que o `/camera/imu/data` passa a publicar.
- **Câmera RGB-D:** `<gazebo reference="camera_link"><sensor name="realsense_rgbd" type="rgbd_camera">`:
  - `update_rate` 30;
  - `<topic>/Margarete/camera</topic>`;
  - `horizontal_fov` 1.2043 rad (69°, cor da D435i);
  - `image` 640×480 `R8G8B8`;
  - `clip` 0,1–10 m;
  - `depth_camera` com clip 0,2–10 m;
  - `always_on`.

  O sensor olha ao longo de +x do `camera_link`: a pose atual já aponta para frente (`rpy 0 0 0`) a 0,127 m acima do eixo, o que dá cerca de 0,16 m do chão.
- **`JointStatePublisher`:** adicione `<update_rate>50</update_rate>` se o `gz sdf -k` aceitar. Caso contrário, registre a taxa medida.

**Launch (`spawn_robot.launch.py`):**

- **Novos argumentos:**
  - `headless` (padrão `false`): quando `true`, `gz_args` vira `-r -s --headless-rendering -v2 <world>`;
  - `world` (padrão continua `trekking.sdf`).
- **`GZ_SIM_RESOURCE_PATH`:** também `share/trekking_gazebo/models`.
- **Ponte:** acrescente
  - `/Margarete/camera/image@sensor_msgs/msg/Image[gz.msgs.Image` → remap `/camera/color/image_raw`;
  - `/Margarete/camera/depth_image@sensor_msgs/msg/Image[gz.msgs.Image` → remap `/camera/depth/image_raw`;
  - remap de `/Margarete/joint_states` para `/joint_states`.

  As pontes existentes ficam.

**Mundo derivado (`trekking_mission.sdf`, D26):** é gerado e contém:

- tudo de `trekking.sdf`;
- os plugins `gz-sim-sensors-system` (`render_engine` `ogre2`) e `gz-sim-imu-system`;
- `<include>` do modelo `semaforo_largada`, em `(2.0, 4.40)`, virado para leste, de frente para o carro na largada. Tem um poste e 3 lâmpadas apagadas de 0,06 m de diâmetro (cinza escuro), empilhadas verticalmente a 0,25/0,34/0,43 m (verde, amarelo, vermelho, de baixo para cima), sem colisão;
- 3 modelos "lâmpada acesa" (esfera emissiva de 0,062 m: vermelha (1,0,0), amarela (1,0,85,0), verde (0,1,0)), começando em `z = -1` (enterrados). O sequenciador os move para a frente da lâmpada correspondente;
- para cada placa do roteiro, um `<include>` de `placa_<classe>`: face quadrada de 0,20 m com a textura, centro a 0,30 m do chão, poste, sem colisão. A pose é calculada por `sign_pose(corner, approach_heading)` (5.6).

**Modelos:** `sim/trekking_gazebo/models/` com `model.config` e `model.sdf` de cada um. A textura entra por `<pbr><metal><albedo_map>materials/textures/<classe>.png</albedo_map>`, com caminho relativo ao modelo. A `CMakeLists.txt` instala `models`.

### 5.3 `GazeboBackend` e transporte (`bridge/gazebo.py`)

```python
@dataclass(frozen=True)
class JointSample:
    stamp_s: float                      # tempo simulado do header
    positions_rad: Mapping[str, float]  # nome da junta → posição

@dataclass(frozen=True)
class ImageSample:
    stamp_s: float; width: int; height: int; encoding: str; step: int; data: bytes

class GazeboTransport(Protocol):
    def publish_cmd(self, linear_m_s: float, angular_rad_s: float) -> None: ...
    def latest_joints(self) -> JointSample | None: ...
    def joints_received_real_s(self) -> float | None: ...   # instante monotônico real da última amostra
    def latest_images(self) -> tuple[ImageSample | None, ImageSample | None]: ...   # (cor, profundidade)
    def wait_for_images(self, after_stamp_s: float, real_timeout_s: float) -> bool: ...
    def now_s(self) -> float: ...                            # tempo simulado (/clock)
    def wait_until(self, deadline_s: float, real_timeout_s: float) -> bool: ...  # TimeWaiter
    def close(self) -> None: ...

class GazeboBackend:   # implementa RobotBackend
    def __init__(self, transport: GazeboTransport, gazebo: GazeboConfig, bridge: BridgeConfig,
                 vehicle: VehicleConfig, real_clock: Callable[[], float]): ...
```

- **`send(cmd)`:**
  - valida como o `Esp32I2cBackend` (`ValueError` para `|v| > max_speed_m_s` ou `|δ| > max_steer_rad`);
  - publica `linear = v` e `angular = v·tan(δ)/wheelbase_m`, positivo à esquerda (REP-103, `kinematics.py`). É o que o plugin `AckermannSteering` converte em esterço;
  - com `v = 0`, `angular = 0`.
- **`stop()`:** `publish_cmd(0.0, 0.0)`.
- **`read_status()`:**
  1. `js = transport.latest_joints()`. Com `None`, ou com `real_clock() - joints_received_real_s() > gazebo.link_timeout_real_s`, levanta `LinkLostError`. É a guarda contra Gazebo parado (D24).
  2. Com `transport.now_s() - js.stamp_s > bridge.link_timeout_s`, levanta `LinkLostError`.
  3. Juntas ausentes no `js` levantam `LinkLostError` com o nome da junta.
  4. `ticks = wrap_int32(round(pos / (2π) · vehicle.encoder_ticks_per_rev))`, para a esquerda e a direita (nomes em `gazebo.json`). O sinal positivo é para frente, e o S1 confirma.
  5. `seq` incrementa (mod 256) a cada `js.stamp_s` novo.
  6. `flags = MOTOR_ENABLED` se o último comando enviado tem `v ≠ 0`, e 0 caso contrário.
  7. Devolve `RobotStatus(seq, flags, left, right, transport.now_s())`.
- **`close()`:** `publish_cmd(0, 0)` e depois `transport.close()`.

**`RosGazeboTransport(gazebo: GazeboConfig)`:**

- **Inicialização:**
  - `import rclpy` e as mensagens **dentro** do `__init__`;
  - `rclpy.init(signal_handler_options=SignalHandlerOptions.NO)`, para não roubar o SIGINT/SIGTERM da CLI;
  - nó `robocar_mission` com `use_sim_time=True`;
  - publisher `Twist` em `cmd_vel_topic`;
  - assinaturas de `JointState`, `Clock` e das duas `Image`, com QoS de sensor (`qos_profile_sensor_data`) nas imagens.
- **Callbacks:** gravam a última amostra sob `threading.Condition` e notificam. O `/clock` atualiza `now_s`, e o `JointState` atualiza também `joints_received_real_s` (`time.monotonic`).
- **Execução:** `SingleThreadedExecutor` girando numa thread daemon.
- **`wait_until`:** espera na `Condition` até `now_s >= deadline_s`, com limite `real_timeout_s`.
- **`close()`:** publica `Twist` zero, espera `gazebo.flush_real_s` (0,2 s reais, com `time.sleep`; o arquivo fica fora de `mission/`), para o executor, faz `join` da thread, destrói o nó e chama `rclpy.shutdown()`. É idempotente.
- **Partida:** `wait_ready(timeout_real_s)` espera o primeiro `/clock`, o primeiro `JointState` e a primeira imagem de cor. Estourar o prazo levanta `LinkLostError("Gazebo não respondeu em …")`.

### 5.4 `GazeboCamera` (`camera/gazebo.py`)

```python
class GazeboCamera:   # implementa CameraSource
    def __init__(self, transport: GazeboTransport, camera: CameraConfig): ...
```

- **`read()`:**
  1. Fechada, levanta `CameraUnavailableError`.
  2. `wait_for_images(after_stamp_s=último, real_timeout_s=camera.frame_timeout_s)`. Com `False`, levanta `CameraTimeoutError`.
  3. Pega `(cor, prof)`. Com `camera.enable_depth`, exige `prof.stamp_s == cor.stamp_s`; caso contrário, devolve só se o par chegar dentro do prazo, ou levanta `CameraTimeoutError`.
  4. **Conversões (numpy, sem `cv_bridge`):**
     - `rgb8` → `frombuffer` → reshape respeitando `step` → `[..., ::-1]` → BGR contíguo `uint8`;
     - `bgr8` passa direto;
     - `32FC1` → `float32` em metros;
     - `16UC1` → × 0,001;
     - outro encoding levanta `ValueError`.
  5. `Frame(bgr, depth_m, cor.stamp_s)`.
- **`close()`:** marca a câmera como fechada. O transporte é fechado pelo backend.

### 5.5 Configuração, app e CLI

**`config/gazebo.json`** (`GazeboConfig`, `load_gazebo` em `settings.py`):

```json
{
  "cmd_vel_topic": "/cmd_vel",
  "joint_states_topic": "/joint_states",
  "clock_topic": "/clock",
  "color_topic": "/camera/color/image_raw",
  "depth_topic": "/camera/depth/image_raw",
  "left_rear_joint": "junta_roda_traseira_esquerda",
  "right_rear_joint": "junta_roda_traseira_direita",
  "world_name": "trekking_mission",
  "startup_timeout_real_s": 60.0,
  "link_timeout_real_s": 2.0,
  "flush_real_s": 0.2
}
```

**`build_gazebo_app(config_dir, project_dir, scenario_path, stop_event, max_duration_s=None)`:**

1. Carrega os configs com `vehicle_sim.json` (raio 0,0325, igual ao URDF depois do `L-006`), `gazebo.json` e o roteiro.
2. `transport = RosGazeboTransport(gazebo)` e `transport.wait_ready(startup_timeout_real_s)`.
3. Monta o backend (`GazeboBackend(transport, gazebo, bridge, vehicle, time.monotonic)`) e a câmera (`GazeboCamera(transport, camera)`).
4. O processador depende de `sign_source`:
   - `"detector"`: `DetectorProcessor(TrafficLightDetector, build_sign_detector(vision), camera)`;
   - `"scripted"`: `DetectorProcessor(TrafficLightDetector, ScriptedSignDetector(roteiro, navigator.target, odometry.pose), camera)`.
5. `clock = transport.now_s` e `sleep = lambda dt: transport.wait_until(clock() + dt, real_timeout_s=dt + link_timeout_real_s)`. O `stop_event` é checado pelo `should_stop`, e a espera dura no máximo um período mais a guarda.
6. Mesmo `MissionManager`, `CircuitNavigator`, `WheelOdometry`, `ThreadedPerception(camera, processor, clock, mission.perception_join_timeout_s)` e `MissionRunner(period = 1/bridge.command_rate_hz)`.
7. `MissionApp` ganha o campo opcional `on_start: Callable[[float], None] | None`. No gazebo, ele é `TrafficLightSequencer.start(now_s)`, chamado por `run_app` logo depois de `perception.start()`. O sequenciador roda numa thread daemon que espera os instantes simulados pelo `transport.wait_until` e chama `gz service` via `subprocess.run` (o executável `gz` vem do `PATH` do ROS). O `run_app` encerra o sequenciador na limpeza, antes do `backend.stop()`, e mantém o resto da ordem.
8. Uma falha no meio da montagem fecha o transporte antes de propagar.

**`check_config("gazebo", …)`:**

- carrega e valida todos os configs e o roteiro gazebo;
- tenta `import rclpy` dentro de `try`. Com `ImportError`, levanta `ConfigError("rclpy indisponível: rode source /opt/ros/jazzy/setup.bash e instale requirements-gazebo.txt")`, que vira código 2;
- devolve linhas com as versões e os caminhos de `numpy`, `torch` e `rclpy`;
- levanta `ConfigError` se `numpy.__file__` não estiver dentro de `sys.prefix` (o venv), para detectar sombra do ROS;
- não abre o nó.

**CLI:**

- `MODES = ("mock", "esp32", "gazebo")`;
- `--time` só vale com `mock`;
- `--scenario` vale para `mock` e `gazebo`, com padrão por modo (`scenarios/gazebo_default.json`);
- `--yes` é ignorado no gazebo, que não move nada real;
- o `RESULT` é igual, com `esp32_mode` ausente no gazebo.

### 5.6 Harness (`gazebo_harness.py`)

**`config/scenarios/gazebo_default.json`:**

```json
{
  "traffic_light": {"red_at_s": 2.0, "yellow_at_s": 7.0, "green_at_s": 8.0},
  "sign_source": "scripted",
  "max_duration_s": 240.0,
  "sign_setback_m": 0.30,
  "sign_lateral_m": 0.40,
  "signs": [
    {"x_m": -1.0, "y_m": 4.0, "approach": "west",  "route": "left"},
    {"x_m": -1.0, "y_m": 1.1, "approach": "south", "route": "left"},
    {"x_m": 1.0,  "y_m": 1.1, "approach": "east",  "route": "left"},
    {"x_m": 1.0,  "y_m": 4.0, "approach": "north", "route": "right"}
  ]
}
```

`approach` é o rumo do carro ao chegar à esquina.

**Validação:**

- `red_at_s < yellow_at_s < green_at_s`, todos `>= 0`;
- `sign_source` é `scripted` ou `detector`;
- `route` é uma `Route`;
- `approach` é `north`, `south`, `east` ou `west`;
- distâncias `> 0`;
- não há placa repetida para o mesmo par (esquina, `approach`).

**Funções:**

- **`sign_pose(sign, setback_m, lateral_m) -> (x, y, yaw)`:** posição = esquina − `approach`·`setback_m` + direita(`approach`)·`lateral_m`, com a face virada para o carro (yaw = rumo de `approach` + π).
- **`project_to_image(camera_xyz_yaw, point_xyz, hfov_rad, width_px, height_px) -> (u, v) | None`:** modelo pinhole com `fx = (w/2)/tan(hfov/2)` e câmera a 0,16 m do chão. Devolve `None` quando o ponto fica atrás da câmera.
- **`ScriptedSignDetector(scenario, target, pose)`:** `detect(bgr) -> SignObservation`. Devolve a placa do roteiro para o par (`target()`, rumo de chegada derivado da pose) com score 0,9 e caixa centrada `(w*0.75−20, h*0.3−20, w*0.75+20, h*0.3+20)` só quando a distância à esquina estiver em `[0.8, 2.5]` m. Caso contrário, `SignObservation(None, 0.0, "no_detection")`. A profundidade sai da câmera real do Gazebo no miolo dessa caixa, ou dá `None`.
- **`TrafficLightSequencer(scenario, gazebo, wait_until, run_command)`:**
  - nos instantes `start + red_at_s`, `yellow_at_s` e `green_at_s`, move a lâmpada acesa da cor para a posição dela e enterra a anterior, com `gz service -s /world/<world>/set_pose --reqtype gz.msgs.Pose --reptype gz.msgs.Boolean --timeout 2000 --req '<pose>'`;
  - `run_command` é injetado (`subprocess.run` em produção);
  - uma falha do comando loga `ERROR` e não derruba a missão, que fica esperando o verde até o `max_duration`;
  - `stop()` encerra a thread.
- **`make_sign_textures(out_dir)`:** gera os 6 PNG de 256×256 com OpenCV, de forma determinística, sem aleatoriedade, no estilo de D21.
- **`generate_world(base_sdf, scenario, out_path)`:** lê `trekking.sdf` como texto, insere os plugins e os `<include>` antes de `</world>`, e troca o nome do mundo para `trekking_mission`. A saída é determinística (ordem e 4 casas decimais).
- **CLI:** `python -m robocar.gazebo_harness {generate-world,make-textures}` grava em `sim/trekking_gazebo/…`.

### 5.7 Barreira das texturas (`tests/test_sign_textures.py`, D21)

- Para cada uma das 6 texturas, cole a textura num fundo cinza 640×480, com perspectiva leve, em 3 tamanhos: 40, 70 e 110 px de lado, que equivalem a cerca de 2,5, 1,4 e 0,8 m. Use posições dentro de `sign_roi`.
- Rode `SignDetector(TrainedSignRuntime(manifest), confidence do vision.json, roi)` e exija `route` igual à classe.
- O teste é marcado `slow` e roda na suíte padrão; conta no limite de 75 s.
- Se alguma textura falhar:
  - registre quais e com que score;
  - ajuste o desenho (cor, espessura, margens) até 2 tentativas;
  - persistindo, **não** bloqueie o ciclo: marque esse teste `xfail(strict=False)` com o motivo, registre em 9.6 e siga com o `scripted` (D22).

### 5.8 Roteiro reproduzível (`tools/run_gazebo_mission.sh`)

`bash` com `set -euo pipefail`. Opções: `--signs {scripted,detector}`, `--gui`, `--sigint-after S` e `--max-duration-s S`. A sequência:

1. `source /opt/ros/jazzy/setup.bash` e `cd robocar`.
2. `colcon --log-base .colcon/log build --base-paths sim --build-base .colcon/build --install-base .colcon/install` e `source .colcon/install/setup.bash`.
3. `gz sdf -k` no mundo e no URDF expandido (`xacro … > $TMP/robot.urdf && gz sdf -k $TMP/robot.urdf`).
4. Cria um roteiro temporário com `sign_source` trocado conforme `--signs`.
5. `ros2 launch trekking_gazebo spawn_robot.launch.py headless:=<!gui> world:=<share>/worlds/trekking_mission.sdf &` com log em `.colcon/log/gazebo_<data>.log`. Um `trap` mata o grupo de processos em `EXIT`.
6. `.venv/bin/python -m robocar --mode gazebo --scenario $TMP/... [--max-duration-s]`. Com `--sigint-after`, um `kill -INT` é agendado.
7. **Diagnósticos:**
   - `gz topic -e -t /stats -n 1` (fator de tempo real);
   - pose do modelo pelo Gazebo (`gz model -m Margarete -p` ou o tópico de pose equivalente);
   - `ros2 topic echo --once /odom` para a velocidade final.

   Tudo vai para o stdout com prefixo `DIAG`.
8. Sai com o código da CLI.

### 5.9 Testes

- **`test_gazebo_backend.py`** (`FakeTransport` em memória, sem ROS): A3 inteiro, mais:
  - a conversão `angular` para `δ = ±max_steer` e o sinal (esquerda positiva);
  - wrap `int32` com posição grande;
  - `seq` não avança com o mesmo `stamp`;
  - a guarda real com `real_clock` falso.
- **`test_gazebo_camera.py`:** A4, com `ImageSample` montados em numpy, incluindo `step` com preenchimento por linha.
- **`test_gazebo_harness.py`:**
  - roteiro, com um `ConfigError` por regra;
  - `sign_pose` nas 4 direções;
  - `project_to_image` dentro de `sign_roi` para todas as placas do roteiro a 2,5, 1,6 e 0,8 m (A5);
  - `ScriptedSignDetector`: janela, par (esquina, chegada), sem placa;
  - sequenciador com `wait_until` e `run_command` falsos: ordem, instantes, texto do `--req`, falha que não propaga, `stop`;
  - `generate_world` igual ao arquivo versionado;
  - texturas com hash estável e iguais às versionadas;
  - `MissionApp.on_start` chamado uma vez e sequenciador parado na limpeza (via `run_app` com um app mock).
- **`test_sign_textures.py`:** 5.7.
- **`test_gazebo_integration.py`** (opcional): `pytest.mark.skipif` sem `ROBOCAR_GAZEBO=1` ou sem `rclpy` importável. Roda `tools/run_gazebo_mission.sh --signs scripted` com timeout de 600 s e exige `RESULT state=FINISHED`.
- **`test_cli.py`:** `--mode gazebo --check-config` sem ROS sai com código 2 e a mensagem. Subprocesso dos modos `mock` e `esp32 --check-config` sem `rclpy` em `sys.modules`.

### 5.10 Ajustes em testes existentes (só estes)

- `tests/test_layout.py`:
  - `rclpy` só em `bridge/gazebo.py`, por import tardio;
  - `config/gazebo.json`, `scenarios/gazebo_default.json`, `requirements-gazebo.txt`, `tools/run_gazebo_mission.sh`, `sim/trekking_gazebo/worlds/trekking_mission.sdf` e `sim/trekking_gazebo/models/` no layout.
- `tests/test_cli.py`: só acréscimos de 5.9.
- Se algum teste afirma o raio 0,033 do URDF, ajuste-o para 0,0325 (`L-006`).

## 6. Steps

- [x] **S1. Sondagem do ambiente**
  - Files: nenhum de produção. Notas no Report.
  - Do:
    1. `.venv/bin/pip install -r requirements-gazebo.txt` (crie o arquivo).
    2. Reproduza a sondagem do `rclpy` de 1.
    3. Compile e suba `trekking.sdf` atual com `headless:=true`. Se o argumento ainda não existir, use `gz sim -s -r --headless-rendering`. Meça o fator de tempo real com `gz topic -e -t /stats -n 1`.
    4. Publique `Twist(0.2, 0)` por 2 s em `/cmd_vel` e confira em `/Margarete/joint_states` que as posições das rodas traseiras crescem (sinal para frente de D23).
    5. A14: leia a implementação do `AckermannSteering` instalada (headers e biblioteca em `/opt/ros/jazzy/opt/gz_sim_vendor/`, ou o fonte do `gz-sim` 8 se necessário) e registre como `angular.z` vira esterço.
    6. Encerre todos os processos.
  - Test: notas no Report.
  - Done when: as sondagens estão registradas. Se a renderização sem interface falhar, tente `--render-engine ogre` e registre. Se as duas falharem, aplique a regra de 8.

- [x] **S2. URDF, launch e CMake**
  - Files: `sim/robot_description/urdf/robot.urdf.xacro`, `sim/trekking_gazebo/launch/spawn_robot.launch.py`, `sim/trekking_gazebo/CMakeLists.txt`
  - Do: 5.2 (sem o mundo).
  - Test: `colcon build`; `xacro` → `gz sdf -k` sem avisos; sobe sem interface e confere com `ros2 topic hz` os tópicos `/camera/color/image_raw`, `/camera/depth/image_raw` e `/joint_states`. Faça também a medição de raio de A14 e a imagem de A15.
  - Done when: confere.

- [x] **S3. Harness, texturas, modelos e mundo**
  - Files: `src/robocar/gazebo_harness.py`, `config/scenarios/gazebo_default.json`, `sim/trekking_gazebo/models/**`, `sim/trekking_gazebo/worlds/trekking_mission.sdf`, `tests/test_gazebo_harness.py`, `tests/test_sign_textures.py`
  - Do: 5.6 e 5.7. Gere as texturas e o mundo pela CLI do harness.
  - Test: os dois arquivos de teste; `gz sdf -k worlds/trekking_mission.sdf` sem avisos.
  - Done when: verde (ou `xfail` documentado em 5.7).

- [x] **S4. Config e backend Gazebo**
  - Files: `config/gazebo.json`, `src/robocar/settings.py`, `src/robocar/bridge/gazebo.py`, `tests/test_gazebo_backend.py`, `tests/test_settings.py`
  - Do: 5.3 e 5.5 (`GazeboConfig`).
  - Test: os arquivos de teste.
  - Done when: verde.

- [x] **S5. Câmera Gazebo**
  - Files: `src/robocar/camera/gazebo.py`, `tests/test_gazebo_camera.py`
  - Do: 5.4.
  - Test: o arquivo.
  - Done when: verde.

- [x] **S6. App e CLI**
  - Files: `src/robocar/app.py`, `src/robocar/__main__.py`, `tests/test_cli.py`, `tests/test_layout.py`
  - Do: 5.5 e 5.10.
  - Test: a suíte offline inteira **sem** `source` do ROS.
  - Done when: verde, em menos de 75 s.

- [x] **S7. Missão no Gazebo**
  - Files: `tools/run_gazebo_mission.sh`, `tests/test_gazebo_integration.py`
  - Do: 5.8 e 5.9. Rode, nesta ordem:
    1. `--signs scripted` (A9);
    2. `--signs scripted --sigint-after 20` (A11);
    3. `--signs detector` (A10);
    4. `ROBOCAR_GAZEBO=1 pytest tests/test_gazebo_integration.py`.

    Depois de cada execução, confira que nenhum processo `gz`, `ros2` ou `parameter_bridge` ficou vivo (`pgrep -a`).
  - Test: os critérios A9 a A11.
  - Done when: A9 e A11 conferem e A10 está registrado.

- [x] **S8. Docs e verificação**
  - Files: `README.md` (de `robocar/`)
  - Do: seção "Gazebo", seguindo `skills/writing.md`. Depois, a seção 7 inteira.
  - Done when: tudo confere.

**Revisão 2:**

- [x] **R1. Diagnóstico**
  - Files: nenhum de produção.
  - Do:
    1. Meça o raio real (A17) com os parâmetros atuais, às duas velocidades.
    2. Confira a geometria do plugin contra as juntas (A16).
    3. Leia o atrito e o contato do piso no mundo (`trekking.sdf` e `trekking_mission.sdf`; o asfalto, a ground plane e os meio-fios).
    4. Confira se os colisores das rodas são cilindros com o raio certo e se o chassi encosta no chão.
  - Done when: as causas estão listadas em 9.4, com os números.
- [x] **R2. Física**
  - Files: `sim/robot_description/urdf/robot.urdf.xacro`; o gerador do mundo em `src/robocar/gazebo_harness.py` (o atrito do piso entra no mundo derivado; `trekking.sdf` continua intocado) e o `trekking_mission.sdf` regerado; `tests/test_gazebo_harness.py` ou um novo `tests/test_urdf_geometry.py`.
  - Do: ajuste `mu`/`mu2` (e, se preciso, `kp`/`kd`, `min_depth`, `fdir1` e `slip`) dos pneus e do piso, e a geometria do plugin (A16), até A17.
  - Regra para a velocidade: a mudança de velocidade só entra se a física sozinha não chegar a 3% nas duas velocidades. Nesse caso, ela vem de uma sobreposição só do Gazebo (`navigation_overrides` no roteiro `gazebo_default.json`, aplicada em `build_gazebo_app`); `navigation.json` não muda. Registre a escolha em 9.3.
  - Test: A16 e A17.
  - Done when: confere.
- [x] **R3. Verdade de campo**
  - Files: `tools/run_gazebo_mission.sh`, `tools/gz_pose_trace.py`, a lógica geométrica em `src/robocar/gazebo_harness.py`, `tests/test_gazebo_harness.py`.
  - Do: A18 (folga e erro por esquina, com o código de saída).
  - Test: unitários da geometria (trajetória que encosta e que não encosta, erro por esquina); depois A18 e A19 no Gazebo, e A11 uma vez.
  - Done when: A18, A19 e A11 conferem, e não sobra nenhum processo `gz` ou ROS.
- [x] **R4. Docs e verificação**
  - Files: `README.md` (só a seção "Gazebo": critério de verdade de campo e parâmetros físicos).
  - Do: a seção 7 inteira, mais A16 a A20.
  - Done when: tudo confere.

## 7. Verification

```bash
cd robocar && PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider    # SEM source do ROS; verde, < 75 s
cd robocar && .venv/bin/python -m ruff check src tests --no-cache                             # 0 problemas
cd robocar && PYTHONPATH=src .venv/bin/python -m robocar --mode mock --time sim               # RESULT state=FINISHED ... exit=0
cd robocar && PYTHONPATH=src .venv/bin/python -m robocar --mode gazebo --check-config         # SEM ROS: código 2
bash -c 'source /opt/ros/jazzy/setup.bash && cd robocar && PYTHONPATH=src .venv/bin/python -m robocar --mode gazebo --check-config'   # código 0, numpy do .venv
bash robocar/tools/run_gazebo_mission.sh --signs scripted                                     # RESULT state=FINISHED ... corners=4 exit=0
cd robocar && sha256sum models/signs/*.pt                                                     # = manifest.json
git -C robocar/firmware/trekking-firmware-ESP32 status --short                                # vazio
git -C robocar/firmware/trekking-firmware-ESP32 rev-parse --short HEAD                        # 4d5b183
git diff --quiet -- robocar/config/vehicle.json && echo intacto                               # intacto
cd robocar && grep -rn "time.sleep\|import time" src/robocar/mission                          # vazio
pgrep -a "gz|ros2|parameter_bridge" || echo "nenhum processo"                                 # nenhum processo
git status --short                                                                            # só arquivos da seção 4
```

## 8. Stop conditions

- Qualquer acesso a `/dev/i2c*`, `/dev/tty*` ou câmera real, ou `--mode esp32` sem `--check-config`.
- Necessidade de editar o firmware, os pesos, `vehicle.json`, `trekking.sdf`, `POLARIS.md`, `AGENT.md` ou `PROJECT.md`.
- A suíte offline passa a exigir ROS 2 ou Gazebo para passar.
- A renderização sem interface falha com `ogre2` e com `ogre`. Nesse caso, registre os erros, rode S7 com `--gui` (há `DISPLAY` local) e marque BLOCKED só se nem com GUI a câmera publicar.
- A missão `scripted` no Gazebo não termina por um problema de física ou de controle que exija mudar ganhos de `navigation.json` ou de `mission.json`. Registre a pose, os eventos e o fator de tempo real e pare.
- Um processo do Gazebo ou do ROS fica vivo depois do roteiro e não morre com o `trap`.
- Apagar qualquer arquivo existente.

- **Revisão 2:**
  - Mudar o núcleo da missão, `navigation.json`, `vehicle*.json` ou o firmware.
  - A17 não chega a 3% depois de ajustes razoáveis de atrito e contato (por exemplo, `mu` até 3 e `kp`/`kd` dentro do usual). Registre o melhor resultado, os parâmetros e os gráficos ou números, e pare.
  - Redesenhar as texturas das placas.

---

## 9. Report

<Written by the coder. Facts only. An empty subsection is written as `None`.>

### 9.1 Implemented

- **S1:** `requirements-gazebo.txt` (`PyYAML==6.0.4`) instalado no `.venv`. `rclpy` importa com numpy 2.5.5 e torch 2.7.1+cpu do `.venv`. Renderização sem interface funciona com `ogre2` e `--headless-rendering`. A14: o fonte do `gz-sim` 8 (`AckermannSteering.cc`, ramo `gz-sim8` no GitHub; o fonte não vem instalado em `/opt/ros/jazzy`, só as bibliotecas) calcula `turningRadius = linVel / angVel`, ou seja, `angular.z` é taxa de guinada.
- **S2:** URDF com raio 0,0325 m, `gz_frame_id` removido do IMU (o `/camera/imu/data` passa a publicar `frame_id` `Margarete/dummy_link/realsense_imu`), sensor `rgbd_camera` (69 graus, 640x480, 30 Hz). Launch com `headless`, `GZ_SIM_RESOURCE_PATH` dos modelos e pontes de cor, profundidade e `joint_states`. `CMakeLists.txt` instala `models`.
- **S3:** `gazebo_harness.py` (roteiro, `sign_pose`, `project_to_image`, `ScriptedSignDetector`, `TrafficLightSequencer`, texturas, modelos, mundo e CLI `generate-world` / `generate-models`). `config/scenarios/gazebo_default.json`, 10 modelos em `sim/trekking_gazebo/models/` (6 placas, semáforo, 3 lâmpadas acesas) e `worlds/trekking_mission.sdf` gerado.
- **S4:** `GazeboConfig` e `load_gazebo` em `settings.py`, `config/gazebo.json`, `bridge/gazebo.py` (`GazeboBackend`, `RosGazeboTransport`, `JointSample`, `ImageSample`).
- **S5:** `camera/gazebo.py` (`GazeboCamera`).
- **S6:** `build_gazebo_app`, `check_config("gazebo")`, `MissionApp.on_start` e `on_stop`, `--mode gazebo` na CLI.
- **S7:** `tools/run_gazebo_mission.sh` e `tools/gz_pose_trace.py` (grava a pose real do modelo para os diagnósticos), `tests/test_gazebo_integration.py`.
- **S8:** seção "Gazebo" no `README.md`.
- **A14 (medição):** com `Twist(v=0.2, omega=0.4173)` a pose do `/odom` dá raio 0,472 m (esperado `L/tan(0,3)` = 0,479 m, erro de 1,5%) no sentido anti-horário (yaw crescente). Pela pose real do Gazebo (ajuste de círculo sobre o arco estável, no `base_link`), o raio é 0,520 m (erro de 8,5% sobre 0,479 m; 0,485 m no `base_link`).
- **A15:** imagem em `robocar/.colcon/log/camera_check.png`, com o carro parado na largada. Nenhum pixel do carro na imagem: as linhas de baixo são só asfalto, e a profundidade mínima é 0,306 m na última linha (chão), sem nada mais perto. Faixa ocupada pelo carro: 0% (limite 10%). Aprovado.
- **Revisão 2:**
  - **R1 (diagnóstico):** causas em 9.4.
  - **R2 (física):** em `sim/robot_description/urdf/robot.urdf.xacro`, a colisão das 4 rodas passou de cilindro para esfera de raio `wheel_radius` (0,0325 m). `mu1 = mu2 = 1,5`, as massas e `trekking.sdf` ficam como estavam; `trekking_mission.sdf` não precisou ser regerado. Nenhuma sobreposição de velocidade: `navigation.json` e o roteiro não ganharam `navigation_overrides`.
  - **R3 (verdade de campo):**
    - `src/robocar/gazebo_truth.py`: pose real do eixo traseiro, interpolação no tempo dos eventos da missão, retângulo do chassi e das rodas, folga até as caixas e a rotatória do mundo e até a borda da arena, e a CLI `python -m robocar.gazebo_truth` (linhas `DIAG ground_truth ...`, código 5 se algum limite falhar).
    - `config/scenarios/gazebo_default.json` ganhou a seção `ground_truth` (0,40 m, 0,30 m, 0,02 m), lida por `load_gazebo_scenario` em `GroundTruthLimits`.
    - `tools/run_gazebo_mission.sh` chama a CLI quando a missão sai com 0 e propaga o código 5. Os gravadores `ros2 topic echo` de fundo passaram a ser encerrados com `SIGKILL`: um deles sobreviveu ao `SIGTERM` numa execução.
  - **R4:** seção "Gazebo" do `README.md`, com os limites de verdade de campo e a física do carro.
  - **Testes novos:** `tests/test_urdf_geometry.py` (A16, 9 testes), `tests/test_gazebo_truth.py` (20 testes), 2 casos em `tests/test_gazebo_harness.py` para `ground_truth`, e `robocar.gazebo_truth` em `tests/test_layout.py`.

### 9.2 Verification results

| Check | Command | Result |
|---|---|---|
| A1 suíte offline, sem ROS | `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider` | 505 passed, 1 skipped (integração), 3 xfailed (texturas azuis), 35,9 s |
| A2 lint | `.venv/bin/python -m ruff check src tests --no-cache` | All checks passed |
| A7 build e SDF | `colcon build`; `gz sdf -k` no mundo e no URDF expandido | 2 pacotes compilados; os dois `Valid.`, sem avisos (o mundo exige `SDF_PATH` com a pasta `models`) |
| A8 check-config | com ROS (`PYTHONPATH=src:$PYTHONPATH`) e sem ROS | com ROS: código 0, numpy 2.5.5 e torch 2.7.1+cpu dentro de `.venv`, rclpy em `/opt/ros/jazzy`. Sem ROS: código 2 e a mensagem pedida |
| A9 missão scripted | `bash tools/run_gazebo_mission.sh --signs scripted` | `RESULT state=FINISHED reason=- elapsed_s=45.07 corners=4 exit=0` |
| A9 detalhes | idem | fator de tempo real 0,655 (45 s simulados em 68 s reais, com os gravadores de diagnóstico ligados; 1,0 só com o Gazebo); tempo simulado 45,07 s; verde do sequenciador em 8,08 s e `green_confirmed` em 9,082 s; pose final pela odometria (3,156; 4,000), pela pose real do Gazebo (1,544; 3,581); último `cmd_vel` publicado: 0,0,0,0,0,0 |
| A10 detector | `bash tools/run_gazebo_mission.sh --signs detector` | `RESULT state=FAILSAFE reason=sign_timeout elapsed_s=24.80 corners=0 exit=1`; 0 eventos `SIGN_CONFIRMED` (esquina 1: 0, esquinas 2 a 4 não alcançadas); o detector não confirmou placa, e os votos abaixo do limiar não aparecem no log |
| A11 SIGINT | `... --signs scripted --sigint-after 20` | `RESULT state=FAILSAFE reason=aborted elapsed_s=12.33 corners=0 exit=3`; `/odom`: 0,45 m/s no instante do abort e 0,000 m/s 1 s simulado depois; pose real do Gazebo: 0,45 m/s caindo a 0 em cerca de 0,1 s, e 0,000 m/s 1 s depois |
| A12 fronteiras | `tests/test_layout.py`, `tests/test_cli.py` | `rclpy` só em `bridge/gazebo.py`, dentro de `__init__`; `gazebo_harness.py` sem ROS; `mock` e `esp32 --check-config` não carregam `rclpy` (subprocesso) |
| A13 | `sha256sum models/signs/*.pt`; `git -C firmware/... status --short` e `rev-parse`; `git diff --quiet config/vehicle.json`; `grep` em `mission` | hashes iguais ao manifesto; firmware limpo no HEAD `4d5b183`; `vehicle.json` intacto; `trekking.sdf` intacto; `grep` vazio |
| Mock | `PYTHONPATH=src .venv/bin/python -m robocar --mode mock --time sim` | `RESULT state=FINISHED ... corners=4 exit=0` |
| Integração opcional | `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 ROBOCAR_GAZEBO=1 pytest tests/test_gazebo_integration.py` (com ROS) | 1 passed, 82,7 s |
| Processos | `pgrep -af` depois de cada execução | `DIAG leftover_processes: none` em todas as execuções do roteiro |
| **Revisão 2:** A16 geometria | `pytest tests/test_urdf_geometry.py` | 9 passed: `wheel_base`, `wheel_separation`, `kingpin_width` e `wheel_radius` do plugin iguais às origens das juntas do `.xacro` e a `vehicle_sim.json` (tolerância 1e-6); a colisão das 4 rodas é esfera com o raio de `vehicle_sim.json` |
| **Revisão 2:** A17 raio em regime | `Twist(v, v·tan(0,3)/L)` por 12 s, pose real do `base_link` (`/world/trekking_mission/pose/info`), ajuste de círculo no eixo traseiro depois de 3 s, carro teletransportado para (0, -7) | antes (cilindros, `mu` 1,5): 0,4996 m a 0,29 m/s (+4,24%) e 0,4993 m a 0,45 m/s (+4,18%); depois (esferas, `mu` 1,5): 0,4793 m nas duas velocidades (+0,01%), alvo `L/tan(0,3)` = 0,4792 m; resíduo do ajuste de 0,4 a 1,9 mm |
| **Revisão 2:** A18 e A19 missão, 3 execuções | `bash tools/run_gazebo_mission.sh --signs scripted` (3 vezes seguidas) | as 3: `RESULT state=FINISHED ... corners=4 exit=0` e `DIAG ground_truth OK`; números em 9.6 |
| **Revisão 2:** A11 SIGINT | `... --signs scripted --sigint-after 20` | `RESULT state=FAILSAFE reason=aborted elapsed_s=12.28 corners=0 exit=3`; `/odom`: 0,4500 m/s no abort (t = 12,157 s simulados) e 0,0000 m/s 1 s depois; pose real do Gazebo: 0,0000 m/s depois de 1 s; a verdade de campo é pulada (a missão não terminou) |
| **Revisão 2:** A20 | suíte sem ROS; `ruff`; `gz sdf -k` (feito pelo roteiro, com `set -e`); mock; A13 | 537 passed, 1 skipped, 3 xfailed em 36,7 s; `ruff`: All checks passed; `gz sdf -k` no mundo e no URDF expandido passou em todas as execuções do roteiro; `--mode mock --time sim`: `RESULT state=FINISHED reason=- elapsed_s=36.90 corners=4 exit=0`; pesos conferem com o manifesto, firmware limpo no HEAD `4d5b183`, `vehicle*.json`, `navigation.json` e `mission.json` intactos, `grep` de `time` em `mission` vazio |

### 9.3 Deviations from the plan

- **`sign_setback_m` virou `sign_ahead_m` (0,25 m), `sign_lateral_m` 0,30 m.** As placas ficam além da esquina, não antes. Com a placa 0,30 m antes da esquina e 0,40 m ao lado, a 0,8 m ela sai do campo de visão (u = 692 px de 640); A5 exige a projeção dentro de `sign_roi` a 2,5, 1,6 e 0,8 m, e o teste confere.
- **Caixa do `ScriptedSignDetector` na projeção da placa**, não fixa em (0,75·w, 0,3·h), para a profundidade real medida no Gazebo ser a da placa. A janela vem de `mission.json` (`sign_window_min_m`, `sign_window_max_m`).
- **Spawn em x = 3,4258775** (era 3,50): o eixo traseiro, origem da odometria, fica `wheelbase/2` atrás do `base_link`. Com isso a pose da odometria e a do mundo coincidem. Um teste confere.
- **Caminho da textura `model://placa_<classe>/materials/textures/<classe>.png`** em vez de relativo, mais `emissive_map`. Um teste anterior de iluminação foi enganado por um `gz sim` órfão (ver 9.4); mantive as duas mudanças por robustez, e o `emissive_map` deixa a cor da placa independente da luz.
- **`wait_for_images` ganhou `require_depth`**, para o transporte esperar o par cor/profundidade do mesmo `stamp`.
- **`MissionApp` ganhou `on_start` e `on_stop`** (o plano só citava `on_start`; o encerramento do sequenciador precisava de um gancho).
- **Nó `robocar_mission` sem `use_sim_time`**: o transporte já assina `/clock` e lê os `stamp` dos cabeçalhos, e a segunda assinatura dobraria o tráfego de cerca de 900 Hz em Python.
- **`generate-models` além de `make-textures`**: um comando só grava modelos e texturas, para uma única fonte de constantes.
- **`JointStatePublisher` sem `update_rate`**: o plugin não tem esse parâmetro; taxa medida em `/joint_states`: cerca de 670 Hz (`/clock` 920 Hz, `/odom` 49 Hz, cor 30 Hz, profundidade 24 Hz).
- **`--time real` explícito no gazebo é aceito**, porque `real` é o padrão e a CLI não distingue; só `--time sim` é recusado.
- **Comando de verificação do plano com `PYTHONPATH=src` sozinho perde o `rclpy`**; o correto é `PYTHONPATH=src:$PYTHONPATH` (o roteiro e o README usam esse).
- **Teste de texturas sem marca `slow`** (marca não registrada geraria aviso; o teste leva cerca de 3 s). As 3 placas azuis ficam `xfail(strict=False)` (5.7).
- **Seção "Simulação" do README (só `colcon build`) substituída pela seção "Gazebo"**, que já inclui a compilação.
- **Revisão 2:**
  - **Sem mudança de velocidade e sem `navigation_overrides`:** a física sozinha chegou a 0,01% nas duas velocidades, então a regra de R2 não exigiu a sobreposição.
  - **Sem mudança de atrito do piso no mundo derivado:** `mu` dos pneus de 1,5 para 3,0 não muda o raio (veja 9.4), então `generate_world` ficou como estava.
  - **Medição do raio fora do repositório:** o roteiro de medição (publicar o `Twist` por 12 s e ajustar o círculo no eixo traseiro) ficou na pasta de rascunho, não em `tools/`. Os números de A17 saem dele.
  - **Módulo novo `gazebo_truth.py`** em vez de acrescentar a `gazebo_harness.py` (que já passa de 500 linhas). Os limites ficam no roteiro (`ground_truth`), não no código.
  - **Massa total mantida em 3,272 kg** (chassi 2,78 + câmera 0,072 + 4 rodas de 0,08 + 2 mangas de 0,05), contra cerca de 3,1 kg: a esfera no lugar do cilindro não depende da massa, e o raio já bate com 0,01%.

### 9.4 Problems encountered and fixed

- **Placas pretas e imagens estranhas no Gazebo.** Causa: um `gz sim` órfão de uma execução anterior (SIGINT só no `ros2 launch`) continuou vivo e respondia nos mesmos tópicos, com modelos antigos. Correção: matei o processo; o roteiro encerra o grupo de processos inteiro (SIGINT, depois SIGKILL) e imprime `leftover_processes`.
- **Medição do raio de A14 no spawn.** O círculo de R = 0,48 m a partir da largada encosta no meio-fio (2 cm) do quarteirão. Refiz a medição depois de teletransportar o carro para (0, -3) com `gz service set_pose`.
- **`ros2 topic echo` iniciado antes do tópico existir** gravava só o aviso. O roteiro espera `/odom` aparecer antes.
- **Diagnóstico de A11 sem amostras** depois do encerramento da CLI (RTF abaixo de 1): o roteiro espera 4 s reais antes de ler as gravações e imprime `no samples` quando faltam.
- **`pytest` com o ROS carregado** falha em `launch_testing` (falta `lark` no venv): usar `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` (README).
- **Revisão 2 (R1, causas do raio 4,2% acima do ideal, medidas com os cilindros e os parâmetros da revisão 1; a revisão 1 registrou 8,5% e 0,520 m, e a medição repetida no eixo traseiro dá +4,24% e 0,4996 m):**
  - **Geometria do plugin e do esterço, correta.** `wheel_base` 0,148245 m = distância entre as juntas traseiras (x = -0,0741225) e as dianteiras (x = +0,0741225); `wheel_separation` 0,168 m = espaçamento das juntas traseiras; `kingpin_width` 0,1245 m = espaçamento das juntas de direção. Com δ = 0,3, as juntas de direção chegam a 0,34158 rad (interna) e 0,26723 rad (externa), o Ackermann ideal.
  - **Velocidades das rodas traseiras, corretas.** `/joint_states` a 0,29 m/s: direita 10,487 rad/s e esquerda 7,359 rad/s, razão 1,425 (= (R + T/2)/(R - T/2) com R = 0,4792 m e T = 0,168 m); `(vd - ve)/T` = 0,605 rad/s, igual ao `angular.z` comandado.
  - **A guinada real é menor que a imposta pelas rodas.** Pela pose real: 0,574 rad/s a 0,29 m/s (-5%) e 0,893 rad/s a 0,45 m/s (comandado 0,939, -4,9%); a velocidade do eixo traseiro é 0,287 e 0,444 m/s; o deslizamento lateral (ângulo entre o vetor velocidade e o rumo) no eixo traseiro é 0,018 rad. As rodas traseiras giram na velocidade comandada e deslizam no contato.
  - **O atrito não é a causa.** `mu` = `mu2` de 1,5 para 3,0 nos pneus: 0,4997 m e 0,4992 m, contra 0,4996 m e 0,4993 m. O raio também não depende da velocidade (+4,24% e +4,18%). O piso é o `ground_plane` de `trekking.sdf` sem `<surface>` (atrito padrão); o carpete não tem colisão; meios-fios e canteiros são caixas de 2 cm sem `<surface>`.
  - **Colisores das rodas:** cilindros com raio 0,0325 m e comprimento 0,0301 m (traseiras) e 0,0260 m (dianteiras), eixo ao longo de y: o raio e a orientação estão certos. A caixa de colisão do chassi vai de z = 0,03 a 0,11 m acima do `base_link`, com as rodas em z = -0,0325 m: o chassi fica a 0,0625 m do chão e não toca nele.
  - **Causa isolada por experimento:** trocar só o cilindro pela esfera de mesmo raio nas 4 rodas leva o raio de +4,2% a +0,01%, sem mudar atrito, massa nem esterço. O cilindro apoia nas duas bordas da largura. Que isso alarga a bitola efetiva do eixo traseiro (a razão 0,949 entre a guinada real e a imposta corresponde a uma bitola de cerca de 0,177 m, contra 0,168 m) é uma inferência minha, que não isolei com outro experimento.

### 9.5 Blocked or unresolved

- **Detector YOLO não lê as texturas azuis** (D22). Barreira A6: as 3 placas de proibição passam nas 3 escalas, mas virar à esquerda, virar à direita e seguir em frente (azuis) não são lidas: scores abaixo de 0,1, ou nenhuma proposta, nas 3 escalas. Dois desenhos testados (setas retas; setas dobradas no estilo do CTB; variantes de azul, anel branco e fundo quadrado). Marcadas `xfail(strict=False)`. Com `--signs detector` o resultado é `sign_timeout` na primeira esquina. Pede decisão: texturas oficiais da prova (D21) ou retreino (fora deste ciclo).
- Nenhuma condição de parada da seção 8 foi acionada.
- **Revisão 2:** nenhuma condição de parada da revisão 2 foi acionada. A17 chegou a 0,01% com uma troca de geometria de colisão, sem mudar o núcleo, `navigation.json`, `vehicle*.json` nem as texturas. O que segue sem solução vem da revisão 1: placas azuis no YOLO (`L-015`) e fusão da IMU (`L-016`).

### 9.6 Observations

- **Odometria x pose real.** A pose real do Gazebo termina em (1,544; 3,581), ou seja, o carro parou contra o meio-fio do quarteirão nordeste (y = 3,5) a cerca de 1,9 m da largada, enquanto a odometria diz (3,156; 4,000) e o `FINISHED` vale pela odometria (D27). Causa provável: o raio real das curvas é cerca de 8% maior que o ideal (escorregamento), então o rumo estimado adianta cerca de 0,25 rad depois de 3 curvas à esquerda e o carro corta a última esquina (física, não ganhos).
- **Fator de tempo real** 0,65 a 0,81 durante a missão (os gravadores de diagnóstico e o Python do transporte, com cerca de 1,6 kHz de callbacks, pesam); o Gazebo sozinho marca 1,0.
- **`green_confirmed`** sai cerca de 1 s depois do verde do sequenciador (5 quadros de vermelho, 3 de verde na detecção real, a 30 Hz simulados).
- **`/odom` do plugin** reporta 0,45 m/s no instante do abort e 0 logo depois; a pose real confirma a parada em cerca de 0,1 s.
- **Estado do `.venv`**: `PyYAML` instalado; `torch` CPU conforme `memory/build`.
- **`PROJECT.md`** e a nota de memória da quarentena já estavam modificados antes do ciclo; D27 (emenda ao `PROJECT.md`) não foi aplicada por mim (restrição: não tocar no `PROJECT.md`).
- **`depth` a 24 Hz** contra 30 Hz da cor: quadros sem par de profundidade são descartados pela câmera (`CameraTimeoutError`) e a percepção segue com o próximo.
- **`_para_revisar_excluir/`** não foi tocada nem usada.
- **Revisão 2:**
  - **Verdade de campo A18/A19, as 3 execuções seguidas de `--signs scripted`** (distâncias do eixo traseiro real; erros da odometria em cada esquina deixada e na chegada, na ordem das 4 esquinas e da chegada):

    | Execução | Fim | Distância real final a `start_finish` | Erro odometria x real (esquinas 1 a 4; chegada) | Maior erro | Menor folga ao meio-fio | Fator de tempo real |
    |---|---|---|---|---|---|---|
    | 1 | `FINISHED corners=4 exit=0`, 45,24 s | 0,352 m | 0,018; 0,066; 0,099; 0,080; 0,085 m | 0,099 m | 0,285 m | 0,743 |
    | 2 | `FINISHED corners=4 exit=0`, 45,21 s | 0,362 m | 0,019; 0,066; 0,100; 0,081; 0,085 m | 0,100 m | 0,285 m | 0,757 |
    | 3 | `FINISHED corners=4 exit=0`, 45,13 s | 0,350 m | 0,019; 0,065; 0,100; 0,080; 0,084 m | 0,100 m | 0,285 m | 0,733 |

    Limites: 0,40 m, 0,30 m e 0,02 m. Última linha de `DIAG`: `ground_truth OK` nas 3. O último `cmd_vel` publicado é 0 nas 3. A pose do `base_link` final é (3,2315; 3,9169), (3,2209; 3,9172) e (3,2331; 3,9181).
  - A distância final de 0,35 a 0,36 m é perto do limite de 0,40 m: a missão declara `FINISHED` pela odometria cerca de 0,34 m antes de `start_finish` (a odometria termina em x = 3,158 m, com a chegada em x = 3,5 m), regra do núcleo que esta revisão não toca.
  - A velocidade do carro depois do fim da missão é 0 (`DIAG gazebo_max_speed_after_1s=0.0000` no A11).
  - O fator de tempo real 0,73 a 0,76 inclui os gravadores de diagnóstico; o Gazebo sozinho marca 1,0.

### 9.7 Proposed next steps

- Decidir D21 (texturas oficiais) ou um retreino do detector com placas azuis; só então `--signs detector` pode fechar a missão no Gazebo.
- Reduzir o erro de rumo da odometria nas curvas (por exemplo, calibrar a odometria no simulador ou fundir a IMU, hoje fora da missão) antes de confiar na pose do Gazebo.
- Aplicar a emenda D27 ao `PROJECT.md` (item do planejador).
- **Revisão 2:**
  - Se a odometria precisar corrigir o escorregamento real do carro, a IMU entra por `L-016`; com a física corrigida, o erro odometria x real ficou em até 0,10 m no Gazebo.
  - A distância final de 0,35 a 0,36 m (limite 0,40 m) pode ser refinada no núcleo da missão (`goal_tolerance_m` e a regra de `finish_reached`), fora do escopo desta revisão.
  - A medição do raio em regime (A17) pode virar um roteiro de `tools/` se o humano quiser repeti-la no futuro.

---

## 10. Review

<Written by the planner.>

**Revisão 1 → Verdict:** REWORK (revisão 2, aprovada pelo humano).

- **Reverificação pelo planejador:**
  - suíte offline sem ROS: 505 passed, 1 skipped, 3 xfailed, em 35,9 s;
  - `ruff` sem problemas;
  - URDF com o diff conferido.
- **Medição do planejador:** com `Twist(0,2; 0,2·tan(0,3)/L)`, as juntas de direção ficam em 0,3416 (interna) e 0,2672 rad (externa), exatamente o Ackermann ideal. O `angular.z` como taxa de guinada está confirmado, e o esterço não é a causa do desvio.
- **Motivo:** o `FINISHED` de A9 só vale pela odometria. A pose real do Gazebo terminou contra o meio-fio, a 1,9 m da largada (9.6), e o objetivo do M5 (o mesmo núcleo percorre a arena) não foi cumprido de fato.
- **Destino das demais pendências:**
  - placas azuis no YOLO: `L-015`;
  - fusão da IMU na odometria: `L-016`.
- **Desvios de 9.3:** aceitos, incluindo as placas 0,25 m além da esquina, o spawn no eixo traseiro e os ganchos `on_start`/`on_stop`.

**Revisão 2 → Verdict:** ACCEPTED

- **Reverificação pelo planejador:**
  - suíte offline sem ROS: 537 passed, 1 skipped, 3 xfailed, em 36,4 s;
  - `ruff` sem problemas;
  - diff do URDF conferido: colisores das 4 rodas trocados de cilindro para esfera; `mu` mantido em 1,5;
  - arquivos protegidos intocados: núcleo, `navigation.json`, `mission.json`, `vehicle*.json`, `trekking.sdf` e firmware limpo;
  - nenhum processo `gz` ou ROS sobrou.
- **Execução independente do planejador:**
  - comando: `tools/run_gazebo_mission.sh --signs scripted`;
  - resultado: `RESULT state=FINISHED elapsed_s=45.11 corners=4 exit=0`;
  - verdade de campo: distância real final de 0,357 m (limite 0,40), maior erro entre odometria e pose real de 0,099 m (limite 0,30) e menor folga ao meio-fio de 0,285 m (limite 0,02). A verificação deu `ground_truth OK`;
  - os números conferem com as 3 execuções do coder (A19).
- **A16 a A20 atendidos.** A física do raio de curva passou de +4,2% para +0,01% só com a troca do colisor. Nenhuma sobreposição de velocidade foi necessária.
- **Desvios aceitos:**
  - o módulo `gazebo_truth.py` separado;
  - os limites de verdade de campo no roteiro;
  - o script de medição de A17 fora de `tools/`;
  - o atrito do piso inalterado.
- **Observações:**
  - A distância final (cerca de 0,35 m) fica perto do limite de 0,40 m porque o núcleo declara `FINISHED` com 0,35 m de tolerância pela odometria. É comportamento do núcleo e está fora desta revisão.
  - A linha `DIAG leftover_processes` do roteiro casou com o texto do comando do próprio shell do planejador. É um falso positivo inofensivo, e `pgrep` confirmou que não sobrou nenhum processo.
- **LATER:**
  - resolvidos: `L-005`, `L-006`, `L-008`;
  - adicionados: `L-015` (placas azuis no YOLO, imagens oficiais) e `L-016` (fusão da IMU).
