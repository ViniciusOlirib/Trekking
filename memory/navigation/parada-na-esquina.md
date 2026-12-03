# Parada de um ciclo ao chegar a uma esquina

**Escopo:** `robocar/src/robocar/navigation.py`, `robocar/config/navigation.json`, `robocar/tests/test_navigation.py`, `robocar/tests/test_closed_loop.py`.

- Ao alcançar uma esquina, `CircuitNavigator` devolve `CORNER_REACHED` com comando de parada. O próximo `update` já guia para a esquina seguinte. Isso não estava no plano e é um defeito para a pista. A máquina de estados do C3 decide se para, segue ou faz outra coisa (`L-002`). Não "corrija" isso no navegador.
- A chegada a uma esquina intermediária usa `corner_turn_radius_m` (0,28 m). Na prática, o carro declara a chegada a cerca de 0,276 m do alvo, e a curva fica com raio mínimo de cerca de 0,26 m, no limite do esterço.
- `set_sign` só vale em `DRIVING` ou `CORNER_REACHED`. Fora desses estados levanta `RuntimeError`.
- O construtor recusa `cruise_speed_m_s` acima de `max_speed_m_s`, e `corner_speed_m_s` acima de `cruise_speed_m_s`.
