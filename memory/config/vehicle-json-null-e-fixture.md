# vehicle.json com valores null e fixture de teste

**Escopo:** `robocar/config/vehicle.json`, `robocar/src/robocar/settings.py`, `robocar/tests/conftest.py`.

- O `vehicle.json` real carrega só quando `max_speed_m_s`, `max_wheel_rad_s` e `encoder_ticks_per_rev` estão preenchidos. Sem eles, `load_vehicle` levanta `ConfigError` citando as três chaves. É intencional: o backend real não sobe com limites inventados.
- Não preencha esses valores com palpites. Eles são medidas do carro, e cabe ao humano informá-los.
- Os testes usam o `VehicleConfig` de `robocar/tests/conftest.py`: valores do URDF e limites de teste (1,0 m/s, 40 rad/s, 1000 ticks). Esses limites não entram em `config/`.
- O ESP32 simulado usa a mesma fixture. Por isso os testes passam mesmo com o `vehicle.json` real incompleto.
