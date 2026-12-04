# robocar

Software do carro autônomo Ackermann para a arena Mini-Cidade (13 × 9 m) do RoboCar Race 2026: leitura de placas, semáforo de largada e navegação por esquinas, com simulação no Gazebo e firmware ESP32.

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

O carro real só liga depois de preencher os campos `todo` de `config/vehicle.json`: o carregador recusa o arquivo enquanto houver valor nulo. Os testes e o modo `mock` usam `config/vehicle_sim.json`, com limites de simulação.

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

## Executar

```bash
PYTHONPATH=src .venv/bin/python -m robocar --mode mock --time sim
```

Roda a missão inteira contra o ESP32 simulado, com o roteiro `config/scenarios/mock_default.json`, e termina com uma linha de resumo:

```text
RESULT state=FINISHED reason=- elapsed_s=36.90 corners=4 exit=0 esp32_mode=STOP_ESTOP
```

| Opção | Efeito |
|---|---|
| `--mode {mock,gazebo,esp32}` | `mock` (padrão): ESP32 simulado. `gazebo`: simulador, exige ROS 2 e Gazebo no ar. `esp32`: carro real, pede a confirmação `SIM` (ou `--yes`). |
| `--time {real,sim}` | `real` (padrão): relógio do sistema. `sim`: relógio simulado e determinístico, só no `mock`. |
| `--check-config` | Valida os JSONs do modo e sai, sem acionar nada. |
| `--scenario`, `--max-duration-s`, `--config-dir` | Roteiro do `mock` ou do `gazebo`, limite de tempo e pasta dos JSONs. |

Códigos de saída: 0 missão concluída, 1 fail-safe, 2 configuração ou uso inválido, 3 interrompida (Ctrl+C, `SIGTERM` ou limite de tempo), 4 erro interno. Todo encerramento envia `STOP_ESTOP`.

O modo `esp32` só move o carro depois de implementado o lado ESP32 do contrato I2C. Siga [docs/checklist-pista.md](docs/checklist-pista.md).

## Gazebo

O modo `gazebo` roda o mesmo núcleo da missão contra o Gazebo Sim 8 (ROS 2 Jazzy), sem interface gráfica. Instale `PyYAML` no mesmo `.venv`, só onde houver ROS 2:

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
| `--sigint-after S` | Envia `SIGINT` à missão depois de `S` s reais. |
| `--max-duration-s S` | Limite de tempo simulado da missão. |

Para rodar a CLI à mão, com o Gazebo já no ar (o `PYTHONPATH` do ROS precisa ser mantido):

```bash
source /opt/ros/jazzy/setup.bash
PYTHONPATH=src:$PYTHONPATH .venv/bin/python -m robocar --mode gazebo --check-config
```

- Sem ROS carregado, `--check-config` sai com código 2.
- A suíte opcional do Gazebo roda com `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 ROBOCAR_GAZEBO=1 .venv/bin/python -m pytest tests/test_gazebo_integration.py`, com o ROS carregado.
- O mundo `sim/trekking_gazebo/worlds/trekking_mission.sdf`, os modelos e as texturas são gerados por `python -m robocar.gazebo_harness {generate-world,generate-models}` a partir de `config/scenarios/gazebo_default.json`.

Verdade de campo: depois de uma missão que termina em `FINISHED`, o roteiro compara a pose real do Gazebo (`tools/gz_pose_trace.py`, eixo traseiro) com a largada, a odometria e o meio-fio (`python -m robocar.gazebo_truth`). Imprime linhas `DIAG ground_truth ...` e sai com código 5 se algum limite de `ground_truth` em `config/scenarios/gazebo_default.json` falhar:

| Limite | Valor |
|---|---|
| Pose real final até `start_finish` (`final_distance_m`) | 0,40 m |
| Pose real contra a odometria, em cada esquina deixada e na chegada (`odometry_error_m`) | 0,30 m |
| Menor folga do retângulo do chassi e das rodas até meio-fios, canteiros, rotatória e borda da arena (`min_curb_clearance_m`) | 0,02 m |

Física do carro (`sim/robot_description/urdf/robot.urdf.xacro`):

- As rodas colidem como esferas de raio `wheel_radius` (32,5 mm), não como cilindros. Com cilindros, o contato pelas duas bordas da largura aumentava a bitola efetiva do eixo traseiro, e o raio real da curva ficava 4,2% acima de `L/tan(delta)`. Com esferas, a diferença é 0,01%, a 0,29 e a 0,45 m/s.
- Atrito `mu1 = mu2 = 1,5` nos pneus. O piso é o `ground_plane` do mundo, com o atrito padrão do Gazebo. `mu` até 3,0 não muda o raio.
- Massa total do modelo: 3,27 kg.

Limites:

- A odometria usa as juntas das rodas traseiras e não vê escorregamento. Na missão do Gazebo, a pose real fica a até 0,10 m dela nas esquinas.
- O detector treinado não lê as texturas azuis geradas (virar e seguir em frente). Com `--signs detector` a missão termina em `sign_timeout`.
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
