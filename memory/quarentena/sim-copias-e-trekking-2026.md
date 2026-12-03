# Cópias de sim/ e do navegador vs. repositório Trekking_2026

**Escopo:** `robocar/sim/**`, `robocar/src/robocar/navigation.py`, `robocar/config/navigation.json`, `_para_revisar_excluir/Trekking/trekking_sim_ws/src/Trekking_2026/`.

- `robocar/sim/**` e `navigation.py` são cópias. Os originais ficam no repositório `Trekking_2026`, em quarentena. Esse repositório tem 55 linhas em `git status --short`, que devem continuar iguais. Não rode `git add`, `clean` ou `checkout` lá.
- Verificação: `git -C _para_revisar_excluir/Trekking/trekking_sim_ws/src/Trekking_2026 status --short | wc -l` deve dar 55.
- Há duas fontes da mesma geometria. Uma mudança em `sim/` (por exemplo, o raio da roda em L-006) não chega ao original, e o contrário vale também. Decida qual é a fonte antes de editar uma das duas.
- A contagem de arquivos do Cycle 1 foi 6224 (`robocar/` e `_para_revisar_excluir/`, sem `.colcon` e `.venv`). Ela só deve crescer pelo que um ciclo cria.
