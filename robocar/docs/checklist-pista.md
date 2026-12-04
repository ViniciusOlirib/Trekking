# Checklist de bancada e pista

Use esta lista na ordem. Pare no primeiro item que falhar. Todos os comandos rodam dentro de `robocar/`.

## 1. Pré-requisitos

- [ ] O firmware implementa o contrato I2C de `PROJECT.md` 6.1 (`L-004`). Sem isso, pare aqui: o modo `esp32` não move o carro.
- [ ] `config/vehicle.json` tem `max_speed_m_s`, `max_wheel_rad_s` e `encoder_ticks_per_rev` medidos (`L-012`).
- [ ] A validação passa:

  ```bash
  PYTHONPATH=src .venv/bin/python -m robocar --mode esp32 --check-config
  ```

  A saída termina em `CONFIG OK` e o código é 0. Esse comando não aciona motor, I2C nem câmera.
- [ ] `pyrealsense2` está instalado na Raspberry Pi 5.
- [ ] A bateria está carregada.

## 2. Bancada, com as rodas fora do chão

- [ ] `i2cdetect -y 1` mostra o endereço `42`.
- [ ] `rs-enumerate-devices` lista a D435i, com cabo e fonte firmes.
- [ ] Primeira execução curta:

  ```bash
  PYTHONPATH=src .venv/bin/python -m robocar --mode esp32 --max-duration-s 5
  ```

  Digite `SIM` na confirmação. A linha final `RESULT` mostra `reason=aborted` e o ESP32 termina em `STOP_ESTOP`.
- [ ] Ctrl+C no meio da execução para as rodas na hora.
- [ ] Watchdog: com o carro andando na bancada, mate o processo com `kill -9` ou solte o SDA. As rodas param em até 250 ms.
- [ ] O e-stop físico leva a `FAILSAFE` com `reason=estop_active`.

## 3. Pista

- [ ] O carro está em (3,5; 4,0), apontando para oeste, com o semáforo visível.
- [ ] Primeira volta com limite de tempo curto:

  ```bash
  PYTHONPATH=src .venv/bin/python -m robocar --mode esp32 --max-duration-s 60
  ```

- [ ] No log, cada esquina tem um evento `sign_confirmed` com a distância de leitura (`depth_m`).
- [ ] Anote a latência real da percepção na RPi5 (`L-009`).

## 4. Depois

- [ ] Anote os ajustes de `config/mission.json` e `config/navigation.json`. Não mude o código na pista.
