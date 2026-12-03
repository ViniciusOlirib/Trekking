# Esquina: curva com placa aplicada e espera sem placa

**Escopo:** `robocar/src/robocar/navigation.py`, `robocar/config/navigation.json`, `robocar/tests/test_navigation.py`, `robocar/tests/test_closed_loop.py`, `robocar/tests/test_mission*.py`.

- **Com placa aplicada** (`set_sign` antes da chegada): o navegador passa a esquina no mesmo `update`. O passo sai em `DRIVING`, com `passed_corner` = a esquina deixada e `target` = a seguinte. Não há parada.
- **Sem placa:** ao chegar, o passo sai em `CORNER_REACHED` com `STOP_COMMAND`. Cada `update` repete isso até `set_sign`. Depois, o próximo `update` avança e guia.
- **Esquina final:** só termina em `FINISHED` quando `loop` é falso, é o último índice e `target == waypoints[-1]`. Uma saída de placa no fim da lista é esquina comum: sem placa, espera.
- **Segundo `set_sign` na mesma esquina** levanta `RuntimeError`. O estado `_sign_applied` zera ao avançar.
- **Chegada** a uma esquina intermediária usa `corner_turn_radius_m` (0,28 m). Na malha fechada, o carro declara a chegada a cerca de 0,276 m do alvo.
- `set_sign` só vale em `DRIVING` ou `CORNER_REACHED`. Fora desses estados levanta `RuntimeError`.
- O construtor recusa `cruise_speed_m_s` acima de `max_speed_m_s`, e `corner_speed_m_s` acima de `cruise_speed_m_s`.
- Quem decide quando chamar `set_sign` e o que fazer quando a espera estoura é a máquina da missão (`memory/mission/fsm-gotchas.md`).
