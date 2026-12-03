# MEMORY.md: Agent Memory Catalog

Index of `polaris/memory/`. Agents read this catalog first, then open only the notes whose scope matches the current task.

Maintained by the aide (under planner direction) at cycle close. The `polaris/memory/` directory starts empty and is created on first write; notes may be organized into nested subdirectories (for example, `memory/subsystems/`, `memory/conventions/`, `memory/gotchas/`).

**Rules:**
- **High bar:** Record only what is non-obvious, cross-cutting, or costly to rediscover from code (subsystem contracts and boundaries, subtle invariants, gotchas, external API quirks, non-obvious test/build setup). Never duplicate code or mirror obvious file trees.
- **Scoped freshness:** Every entry lists the code paths or topic it covers. At cycle close, check only the notes whose scope overlaps the cycle's changed files; update or delete any note that is stale.

| Note | Scope (paths / topic) | Summary | Last verified |
|---|---|---|---|
| `memory/layout/kit-na-raiz-e-robocar.md` | `.gitignore`, `robocar/`, `_para_revisar_excluir/`, arquivos do loop na raiz | Kit na raiz sem subpasta `polaris/`; `robocar/` é a pasta única; firmware com git próprio, ignorado pela raiz | 2026-12-03 |
| `memory/build/torch-cpu-e-testes.md` | `robocar/requirements.txt`, `robocar/README.md`, `robocar/tests/test_signs_runtime.py`, `robocar/.venv/` | torch e torchvision do índice CPU juntos (senão `torchvision::nms`); testes só no `.venv`, sem cache | 2026-12-03 |
| `memory/contracts/firmware-vs-contrato-i2c.md` | `robocar/firmware/.../i2c_general.hpp`, `PROJECT.md` 6.1, `LATER.md` L-004 | Três divergências do header do firmware e as decisões D7 e D8 | 2026-12-03 |
| `memory/quarentena/sim-copias-e-trekking-2026.md` | `robocar/sim/**`, `navigation.py`, `_para_revisar_excluir/Trekking/.../Trekking_2026/` | Cópias ativas; originais e as 55 linhas de `git status` do repositório de quarentena devem ficar intactos | 2026-12-03 |
