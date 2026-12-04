# robocar

Software do carro autônomo Ackermann para a arena Mini-Cidade (13 × 9 m) do RoboCar Race 2026: leitura de placas, semáforo de largada e navegação por pontos de passagem e placas, com simulação no Gazebo e dois caminhos para o carro real: firmware ESP32 por I2C ou `hardware_interface` em ROS 2.

O projeto roda offline: os testes não abrem câmera, porta serial nem barramento I2C. Todos os comandos abaixo rodam dentro de `robocar/`.

## Pré-requisitos

- Python 3.12.
- ROS 2 Jazzy e Gazebo Harmonic 8 em `/opt/ros/jazzy`, só para compilar `sim/`.

O firmware vive em `firmware/trekking-firmware-ESP32/`, com histórico próprio em `artur-scachetti/trekking-firmware-ESP32`. O repositório raiz o ignora.

## Instalação

```bash
python3 -m venv .venv
.venv/bin/pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu
.venv/bin/pip install -r requirements.txt -r requirements-dev.txt
```

Em um computador com GPU, instale `torch` e `torchvision` da variante CUDA correspondente no lugar da variante CPU.

## Testes e lint

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider
.venv/bin/python -m ruff check src tests --no-cache
```

`config/vehicle.json` tem os limites medidos do carro real (0,715 m/s, 21,99 rad/s na roda, 937 ticks por volta), e o carregador recusa o arquivo se algum valor ficar nulo. Os testes, o `mock` e o `gazebo` usam `config/vehicle_sim.json`, com limites de simulação.

## Missão

`robocar.mission.MissionManager` conduz a prova em seis estados, com um ciclo de controle a 50 Hz (`command_rate_hz` em `config/bridge.json`):

| Estado | O que faz |
|---|---|
| `WAIT_TRAFFIC_LIGHT` | Parado, lê só o semáforo e espera o verde. |
| `NAVIGATE_TO_WAYPOINT` | Segue para a próxima esquina sem ler a câmera. |
| `DETECT_CORNER_SIGN` | Lê placas na janela de aproximação da esquina e confirma por votos. |
| `CORNER_WAIT_SIGN` | Chegou sem placa: para e espera a confirmação, até o timeout. |
| `FINISHED` | Voltou à largada depois de `min_corners_before_finish` esquinas. |
| `FAILSAFE` | Link, flags do ESP32, câmera, placa sem saída ou timeout: para o carro e não retoma. |

Com a placa confirmada antes da esquina, a curva é feita sem parar. Os limiares ficam em `config/mission.json`: `sign_min_confidence` (0,6) decide quais leituras votam, e `sign_detector.confidence` (0,4) em `config/vision.json` decide quais o detector entrega. A primeira não pode ser menor que a segunda.

A câmera e a inferência rodam em threads próprias, para que uma inferência lenta não atrase o ciclo de 50 Hz.

### Rota

A rota não é uma lista de esquinas: `waypoints` em `config/navigation.json` são os pontos de passagem obrigatórios, em ordem, e o último é a chegada (`largada_chegada`, no meio da rua norte). O primeiro alvo depois do verde é o cruzamento à frente da largada pelo rumo do carro. Em cada esquina, o carro obedece à placa lida antes dela:

- placa obrigatória (`straight`, `left`, `right`): a saída é a da placa;
- placa de proibição (`no_straight`, `no_left`, `no_right`): elimina uma manobra, e o carro escolhe, entre as outras duas que ficam dentro da grade, a de menor caminho até o próximo ponto de passagem. Nunca há retorno. Em empate de caminho, vale a ordem de `prohibition_priority`;
- esquina sem placa: o carro para em `CORNER_WAIT_SIGN`, e a espera acaba em `FAILSAFE` por `sign_timeout`.

A rota da prova simulada tem 10 esquinas e usa os 6 tipos de placa (`config/scenarios/gazebo_default.json` e `config/scenarios/mock_default.json`): do `no_straight` em (1,0; 4,0) ao `left` em (6,0; 4,0), passando pelo ponto de passagem (6,0; −1,1).

Faixa da direita (D40): o carro anda sempre na faixa da direita. O alvo do guiamento é o eixo da rua deslocado `largura / 4` à direita do rumo (`street_x_width_m`, `street_y_width_m` e `drive_side` em `config/navigation.json`; 0,25 m nas ruas de 1,0 m e 0,20 m nas de 0,8 m). O ponto de virada de cada esquina é o encontro da faixa da direita de chegada com a de saída (no reto, a própria faixa). A largada e a chegada ficam no centro da faixa da rua norte, em (3,5; 4,25). A escolha de saída, as placas e os pontos de passagem seguem pelos eixos.

## Executar

```bash
PYTHONPATH=src .venv/bin/python -m robocar --mode mock --time sim
```

Roda a missão inteira contra o ESP32 simulado, com o roteiro `config/scenarios/mock_default.json`, e termina com uma linha de resumo:

```text
RESULT state=FINISHED reason=- elapsed_s=84.90 corners=10 exit=0 esp32_mode=STOP_ESTOP
```

| Opção | Efeito |
|---|---|
| `--mode {mock,esp32,ros2,gazebo}` | `mock` (padrão): ESP32 simulado. `esp32`: carro real por I2C. `ros2`: carro real pelo contrato ROS 2. `gazebo`: simulador, exige ROS 2 e Gazebo no ar. `esp32` e `ros2` movem o carro e pedem a confirmação `SIM` (ou `--yes`). |
| `--time {real,sim}` | `real` (padrão): relógio do sistema. `sim`: relógio simulado e determinístico, só no `mock`. |
| `--check-config` | Valida os JSONs do modo e sai, sem acionar nada. |
| `--scenario`, `--max-duration-s`, `--config-dir` | Roteiro do `mock` ou do `gazebo`, limite de tempo e pasta dos JSONs. |

Códigos de saída: 0 missão concluída, 1 fail-safe, 2 configuração ou uso inválido, 3 interrompida (Ctrl+C, `SIGTERM` ou limite de tempo), 4 erro interno. Todo encerramento envia `STOP_ESTOP`.

O modo `esp32` só move o carro depois de implementado o lado ESP32 do contrato I2C. Siga [docs/checklist-pista.md](docs/checklist-pista.md).

## Robô com ROS 2

O modo `ros2` publica `/cmd_vel` e lê `/odom` de uma `hardware_interface` em ROS 2, com a RealSense e o relógio do sistema. É o mesmo núcleo e o mesmo contrato do `gazebo`. [docs/contrato-ros2.md](docs/contrato-ros2.md) define o que a `hardware_interface` precisa cumprir.

Pré-requisitos: ROS 2 Jazzy carregado, `pyrealsense2` na Raspberry Pi 5 e a `hardware_interface` publicando o `/odom`. Valide a configuração antes, sem acionar nada:

```bash
source /opt/ros/jazzy/setup.bash
PYTHONPATH=src:$PYTHONPATH .venv/bin/python -m robocar --mode ros2 --check-config
```

A execução move o carro e pede a confirmação `SIM` (ou `--yes`). Em `FINISHED`, `FAILSAFE`, `SIGINT` e `SIGTERM`, a missão publica velocidade zero antes de sair. O tipo do `/cmd_vel` (`Twist` ou `TwistStamped`) e os tópicos ficam em `config/ros2.json`.

## Gazebo

O modo `gazebo` roda o mesmo núcleo da missão contra o Gazebo Sim 8 (ROS 2 Jazzy), sem interface gráfica, pelo mesmo contrato do modo `ros2`: `/cmd_vel` para o plugin Ackermann e `/wheel_odom` como fonte de pose, publicado pelo nó de encoders `tools/encoder_odom_node.py` (juntas das rodas traseiras, a 50 Hz; o roteiro sobe e encerra o nó). Instale `PyYAML` no mesmo `.venv`, só onde houver ROS 2:

```bash
.venv/bin/pip install -r requirements-gazebo.txt
```

Compila `sim/`, sobe o simulador, roda a missão, encerra tudo e imprime o `RESULT`:

```bash
bash tools/run_gazebo_mission.sh --signs scripted
```

| Opção | Efeito |
|---|---|
| `--signs {scripted,detector}` | `scripted`: placas do roteiro. `detector`: YOLO treinado lendo as texturas do mundo. |
| `--gui` | Abre a interface gráfica do Gazebo. |
| `--gui-engine {ogre2,ogre}` | Motor de render da interface (padrão `ogre2`). Com `--gui`, só `ogre2` mostra as texturas das placas; `ogre` (Ogre 1) as deixa sem imagem. A câmera do robô usa `ogre2` em qualquer caso. |
| `--log-level {DEBUG,INFO,...}` | Nível de log da missão (padrão `INFO`). Com `DEBUG` cada voto de placa deixa uma linha `sign_vote` (stamp, rota, score, profundidade) no log da missão. |
| `--sigint-after S` | Envia `SIGINT` à missão depois de `S` s reais e sobe os 3 `ros2 topic echo` de diagnóstico do desligamento (`/cmd_vel`, `/odom`, `/wheel_odom`). Sem a opção eles não sobem: ligados em toda execução, atrasavam a entrega do `/wheel_odom` à missão na largada (`link_lost`). |
| `--max-duration-s S` | Limite de tempo simulado da missão. |

Para assistir à missão com as placas visíveis: `bash tools/run_gazebo_mission.sh --signs scripted --gui` (a interface sobe com `ogre2`; verificado nesta máquina: `gz sim gui` vivo por 25 s, sem erro de render).

Para rodar a CLI à mão, com o Gazebo já no ar (o `PYTHONPATH` do ROS precisa ser mantido):

```bash
source /opt/ros/jazzy/setup.bash
PYTHONPATH=src:$PYTHONPATH .venv/bin/python -m robocar --mode gazebo --check-config
```

- Sem ROS carregado, `--check-config` sai com código 2.
- A suíte opcional do Gazebo roda com `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 ROBOCAR_GAZEBO=1 .venv/bin/python -m pytest tests/test_gazebo_integration.py`, com o ROS carregado.
- O mundo `sim/trekking_gazebo/worlds/trekking_mission.sdf`, os modelos e as texturas são gerados por `python -m robocar.gazebo_harness {generate-world,generate-models}` a partir de `config/scenarios/gazebo_default.json`. As listras do eixo (traços brancos de 0,15 m a cada 0,30 m, só visuais, fora dos cruzamentos e da rotatória) são uma seção marcada do `trekking.sdf`, gerada por `python -m robocar.gazebo_harness generate-stripes` a partir das ruas de `config/navigation.json`. As placas ficam fora do asfalto, à direita do rumo de chegada (borda do quarteirão, da ilha ou da arena), com o verso opaco, e o semáforo da largada fica em (2,0; 4,65), ao norte da rua norte.

Bitola efetiva da odometria (D36): `odom_track_width_m` em `config/vehicle*.json` é a única bitola que a integração do rumo da odometria de rodas usa (`odometry.py` e o nó de encoders); a cinemática e a verdade de campo ficam na geométrica `track_width_rear_m`. `bash tools/calibrate_odom_track.sh` mede `b_left`, `b_right`, `b_eff` e a deriva nas retas no Gazebo (4 curvas de 90° para cada lado, com 1 m de reta entre elas, e 2 retas de 2 m; carro posto por `set_pose` a leste da arena, onde o chão é o mesmo plano sem quarteirões) e imprime a linha `CALIB ...`; `PYTHONPATH=src .venv/bin/python tools/calibrate_odom_track.py gate <logs>` aplica os portões de B7. O valor medido depende do esterço: 0,1719 m a 0,30 rad, 0,1741 m a 0,40 rad e 0,1791 m a 0,5236 rad (`CALIB_STEER`), contra 0,168 m geométrico. O valor gravado no `vehicle_sim.json` vem do perfil de curva da missão: `--record-joints` do `run_gazebo_mission.sh` grava as juntas e `tools/calibrate_odom_track.py analyze-mission` mede cada curva pelo rumo real (a esterço fixo, o procedimento acima fica como diagnóstico). No carro real, o procedimento está em `docs/checklist-pista.md`.

Verdade de campo: depois de uma missão que termina em `FINISHED`, o roteiro compara a pose real do Gazebo (`tools/gz_pose_trace.py`, eixo traseiro) com a largada, a odometria e o meio-fio (`python -m robocar.gazebo_truth`). Imprime linhas `DIAG ground_truth ...` e sai com código 5 se algum limite de `ground_truth` em `config/scenarios/gazebo_default.json` falhar:

| Limite | Valor |
|---|---|
| Pose real final até `start_finish` (`final_distance_m`) | 0,40 m |
| Pose real contra a odometria, em cada esquina deixada e na chegada (`odometry_error_m`) | 0,30 m |
| Menor folga do retângulo do chassi e das rodas até meio-fios, canteiros, rotatória e borda da arena (`min_curb_clearance_m`) | 0,02 m |
| Faixa (`lane_violations`, `min_lane_margin_m`): fora das zonas de cruzamento (interseção das duas ruas ampliada em 0,25 m, e a rotatória), nenhum ponto do contorno do carro passa do eixo da rua | 0 violações |

Física do carro (`sim/robot_description/urdf/robot.urdf.xacro`):

- As rodas colidem como esferas de raio `wheel_radius` (32,5 mm), não como cilindros. Com cilindros, o contato pelas duas bordas da largura aumentava a bitola efetiva do eixo traseiro, e o raio real da curva ficava 4,2% acima de `L/tan(delta)`. Com esferas, a diferença é 0,01%, a 0,29 e a 0,45 m/s.
- Atrito `mu1 = mu2 = 1,5` nos pneus. O piso é o `ground_plane` do mundo, com o atrito padrão do Gazebo. `mu` até 3,0 não muda o raio.
- Massa total do modelo: 3,27 kg.

Limites:

- O `/odom` do plugin Ackermann é cinemático e não vê o escorregamento das curvas fechadas (raio de 0,28 m): na única missão rodada com ele, o erro da pose contra a real chegou a 0,62 m na chegada, e a verdade de campo falhou. Por isso a missão lê o `/wheel_odom`, que vem das rodas traseiras. Na rota de 10 esquinas (`--signs scripted`), o erro da pose contra a real cresce ao longo da volta (na perna leste da rua sul, o rumo real fica em −0,022 rad e a pose real se desloca 0,24 m para o sul em 7 m): em 2 execuções chegou a 0,29 e 0,30 m na 9ª e na 10ª esquina e a chegada ficou a 0,49 e 0,50 m da largada, acima dos limites da tabela. Em curva fechada o `/wheel_odom` também se afasta da pose real (até 0,03 m aos 90° com esterço de 0,3 rad); o `/odom` do plugin fica no ar só como diagnóstico.
- Histórico da bitola efetiva: com 0,1791 m (calibrado com o esterço máximo, D36), a verdade de campo piora em vez de melhorar: o erro da pose contra a real chega a 0,206 m na 2ª esquina, o rumo real depois da 1ª curva passa de 90° em 0,089 rad e a pose real termina a 6,1 m da largada nas 3 execuções (rev. 1, com 0,168 m: 0,49 e 0,50 m). Pelo rumo real depois da 1ª curva, a bitola efetiva nas curvas da missão fica perto de 0,169 m (estimativa), não de 0,1791 m. Com 0,1662 m (curvas isoladas da missão) também piorou (chegada a 6,0 m). Com `odom_track_width_m` = 0,169 m e `finish_radius_m` = 0,18 m, 3 execuções deram chegada a 0,207 a 0,212 m e erro por esquina de no máximo 0,075 m.
- As texturas das placas no Gazebo são os recortes da foto das placas da prova (`assets/signs/`); `tests/test_sign_textures.py` confere que o detector treinado lê as 6 em 3 escalas de perspectiva.
- O plugin Ackermann mantém o último `Twist` recebido: só o `stop()` da missão para o carro.

## Exemplo: ler uma placa em uma imagem

```bash
PYTHONPATH=src .venv/bin/python -m robocar.signs.cli --source imagem.png --device cpu --full-frame
```

Imprime uma linha JSON por quadro com a rota lida (`route`), o score e o motivo (`no_detection` quando não há placa).

## Exemplo: diagnosticar o semáforo com a webcam

```bash
PYTHONPATH=src .venv/bin/python -m robocar.traffic_light_cli --camera-index 0
```

Mostra as lâmpadas candidatas e a fase da sequência. `R` reinicia e `Q` sai. Os limiares ficam em `config/traffic_light.json`.

## Licença

O código de `src/robocar/signs/` é de terceiro, sob Apache-2.0 (`src/robocar/signs/LICENSE`).
