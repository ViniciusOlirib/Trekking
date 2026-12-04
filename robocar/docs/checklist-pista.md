# Checklist de bancada e pista

Use esta lista na ordem. Pare no primeiro item que falhar. Todos os comandos rodam dentro de `robocar/`.

Há dois caminhos para o carro real, e os itens dizem qual vale para cada um: `esp32` (I2C, firmware) e `ros2` (`hardware_interface` da equipe de baixo nível, contrato em [contrato-ros2.md](contrato-ros2.md)). Nos comandos, troque `--mode esp32` por `--mode ros2` no segundo caminho.

## 1. Pré-requisitos

- [ ] **`esp32`:** o firmware implementa o contrato I2C de `PROJECT.md` 6.1 (`L-004`). Sem isso, pare aqui: o modo `esp32` não move o carro.
- [ ] **`ros2`:** a `hardware_interface` cumpre [contrato-ros2.md](contrato-ros2.md): `/odom` a 50 Hz no eixo traseiro e watchdog de 0,25 s no `/cmd_vel`. Confira com `ros2 topic hz /odom`.
- [x] `config/vehicle.json` tem `max_speed_m_s`, `max_wheel_rad_s` e `encoder_ticks_per_rev` medidos (`L-012`, resolvido: 0,715 m/s, 21,99 rad/s e 937 ticks).
- [ ] **Calibrar a bitola efetiva da odometria** (`odom_track_width_m` do `config/vehicle.json`; hoje é o valor geométrico, 0,168 m, com `todo` de calibrar na pista). A bitola efetiva depende do esterço (no Gazebo foi 0,1719 a 0,1791 m com esterço fixo e 0,1662 m nas curvas da missão), então calibre no **perfil de curva do percurso**, não a esterço fixo:
  1. Dê voltas no percurso guiadas pela própria missão (ou conduza as curvas reais da pista, na velocidade da missão), com marcas ou fita no chão para medir o rumo real de cada curva (de cardeal a cardeal, por exemplo 90°).
  2. Para cada curva, leia os ticks do ESP32 (`enc_left_ticks` e `enc_right_ticks` do status) no início e no fim da janela e calcule `b_i = |Δs_R − Δs_L| / |Δθ_real|`, com `Δs = Δticks · 2π · wheel_radius_m / encoder_ticks_per_rev`.
  3. `b_eff = Σ|Δs_R − Δs_L| / Σ|Δθ_real|` sobre todas as curvas de pelo menos 2 voltas; as 2 voltas devem dar `b_eff` a menos de 1% uma da outra. Escreva o `b_eff` (a 0,1 mm) em `odom_track_width_m` no `vehicle.json`.
  4. Checagem opcional a esterço fixo: voltas completas para cada lado no esterço máximo; `b_left` e `b_right` diferem menos de 2% e a deriva do rumo nas retas fica abaixo de 0,005 rad/m. O valor a esterço fixo é só diagnóstico.
  5. Confira o valor pela volta inteira, não só pelas curvas isoladas: rumo e posição na chegada contra a marca de largada (no Gazebo, as curvas isoladas deram 0,1662 m e o esterço fixo 0,1791 m, e os dois pioraram a volta; 0,169 m fechou a volta a 0,21 m da largada).
  6. Rode `--check-config` de novo: a saída mostra a linha `odom_track_width_m=...`.
- [ ] A validação passa:

  ```bash
  PYTHONPATH=src .venv/bin/python -m robocar --mode esp32 --check-config
  source /opt/ros/jazzy/setup.bash && PYTHONPATH=src:$PYTHONPATH .venv/bin/python -m robocar --mode ros2 --check-config
  ```

  A saída termina em `CONFIG OK` e o código é 0. Esses comandos não acionam motor, I2C nem câmera.
- [ ] `pyrealsense2` está instalado na Raspberry Pi 5.
- [ ] A bateria está carregada.

## 2. Bancada, com as rodas fora do chão

- [ ] **`esp32`:** `i2cdetect -y 1` mostra o endereço `42`.
- [ ] **`ros2`:** `ros2 topic hz /odom` mostra 50 Hz com o carro parado, e `ros2 topic pub -r 50 /cmd_vel ...` (contrato, seção 5) move as rodas e as para em até 0,25 s depois de interrompido.
- [ ] `rs-enumerate-devices` lista a D435i, com cabo e fonte firmes.
- [ ] Primeira execução curta:

  ```bash
  PYTHONPATH=src .venv/bin/python -m robocar --mode esp32 --max-duration-s 5
  ```

  Digite `SIM` na confirmação. A linha final `RESULT` mostra `reason=aborted` e o ESP32 termina em `STOP_ESTOP`.
- [ ] Ctrl+C no meio da execução para as rodas na hora.
- [ ] Watchdog: com o carro andando na bancada, mate o processo com `kill -9` (`ros2`) ou, no `esp32`, também solte o SDA. As rodas param em até 250 ms.
- [ ] O e-stop físico leva a `FAILSAFE` com `reason=estop_active`.

## 3. Pista

- [ ] O carro está em (3,5; 4,0), apontando para oeste, com o semáforo visível.
- [ ] Primeira volta com limite de tempo curto:

  ```bash
  PYTHONPATH=src .venv/bin/python -m robocar --mode esp32 --max-duration-s 60
  ```

- [ ] Cada esquina da rota tem a sua placa montada e legível desde a aproximação. A rota vem dos pontos de passagem de `config/navigation.json` e das placas: a placa obrigatória força a saída e a de proibição só elimina uma, e o carro segue pelo caminho mais curto até o próximo ponto de passagem. Esquina sem placa para o carro (`sign_timeout`).
- [ ] As placas ficam fora da pista, à direita do rumo de chegada de cada esquina (calçada ou borda do quarteirão, a pelo menos 5 cm da borda da rua), e o semáforo da largada fora da rua. O carro anda na faixa da direita: meça a largura real de cada rua (`street_x_width_m`, `street_y_width_m` em `config/navigation.json`; o alvo é o eixo deslocado `largura / 4`) e confira se a largada e a chegada ficam no centro da faixa da direita da rua norte (`start_finish`).
- [ ] No log, cada esquina tem um evento `sign_confirmed` com a distância de leitura (`depth_m`).
- [ ] Anote a latência real da percepção na RPi5 (`L-009`).

## 4. Depois

- [ ] Anote os ajustes de `config/mission.json` e `config/navigation.json`. Não mude o código na pista.
