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
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check src tests
```

O carro só liga depois de preencher os campos `todo` de `config/vehicle.json`: o carregador recusa o arquivo enquanto houver valor nulo.

## Simulação

Compila os pacotes ROS 2 de `sim/` sem abrir o Gazebo:

```bash
bash -c 'source /opt/ros/jazzy/setup.bash && colcon --log-base .colcon/log build --base-paths sim --build-base .colcon/build --install-base .colcon/install'
```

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
