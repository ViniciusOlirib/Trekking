# Cópias de sim/ vs. repositório Trekking_2026

**Escopo:** `robocar/sim/**`, `robocar/src/robocar/navigation.py`, `robocar/config/navigation.json`, `_para_revisar_excluir/Trekking/trekking_sim_ws/src/Trekking_2026/`.

- `robocar/sim/**` é cópia. O original fica no repositório `Trekking_2026`, em quarentena. Esse repositório tem 55 linhas em `git status --short`, que devem continuar iguais. Não rode `git add`, `clean` ou `checkout` lá.
- Verificação: `git -C _para_revisar_excluir/Trekking/trekking_sim_ws/src/Trekking_2026 status --short | wc -l` deve dar 55.
- `robocar/src/robocar/navigation.py` não é mais cópia. Foi reescrito no Cycle 2 (`CircuitNavigator`), sem a odometria interna, os cones e os `print`. O original na quarentena é outro programa. Não restaure nem compare com ele.
- A geometria da arena vem de `config/navigation.json`, que é a fonte do navegador. Não há mais duas fontes para o grafo.
- Ainda há duas fontes para o modelo do carro: `sim/` (raio da roda de 0,033 m, `L-006`) e `config/vehicle.json` (0,0325 m). Uma mudança em uma não chega à outra. Decida a fonte antes de editar.
- A contagem de arquivos do Cycle 1 foi 6224 (`robocar/` e `_para_revisar_excluir/`, sem `.colcon` e `.venv`). Ela só cresce pelo que um ciclo cria.
