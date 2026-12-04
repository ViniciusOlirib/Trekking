# vehicle.json com valores null, vehicle_sim.json e fixture de teste

**Escopo:** `robocar/config/vehicle.json`, `robocar/config/vehicle_sim.json`, `robocar/src/robocar/settings.py`, `robocar/src/robocar/app.py`, `robocar/tests/conftest.py`.

- O `vehicle.json` real carrega só quando `max_speed_m_s`, `max_wheel_rad_s` e `encoder_ticks_per_rev` estão preenchidos. Sem eles, `load_vehicle` levanta `ConfigError` citando as três chaves. É intencional: o backend real não sobe com limites inventados.
- Não preencha esses valores com palpites. Eles são medidas do carro, e cabe ao humano informá-los.
- `config/vehicle_sim.json` tem os limites de simulação (1,0 m/s, 40 rad/s, 1000 ticks). É o arquivo carregado pelo modo `mock` (`build_mock_app` e `check_config` com `--mode mock`), pelo modo `gazebo` (`build_gazebo_app`) e pela fixture `vehicle` de `robocar/tests/conftest.py`.
- O modo `esp32` (`build_esp32_app` e `check_config` com `--mode esp32`) carrega só o `vehicle.json`, de forma estrita. Por isso os testes passam mesmo com o `vehicle.json` real incompleto, mas o modo `esp32` não sobe com ele.
- Não rode `python -m robocar --mode esp32` para testar esta configuração. Use `--check-config`, que não abre hardware.
