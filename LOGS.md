# LOGS.md: Timeline

One entry per closed cycle, appended by the aide (under planner direction) at close under `POLARIS.md` section 6.5. Oldest first, newest at the end. Entries are never edited. Each entry says what happened, never how it works: the explanation of the last cycle is in `DEBRIEF.md`, and the visual overview of the system is in `SYSTEM.md`.

At most three bullets per entry. A part of the third bullet that does not apply is omitted, and the whole bullet is omitted when none applies.

```markdown
## Cycle <N>, <title> (<YYYY-MM-DD>)

- <One or two lines: what the system can do now that it could not before.>
- <Revisions and blocks, each with its cause in a few words, or `Closed on the first revision.`>
- <Milestone completed, amendments applied, `LATER.md` IDs resolved.>
```

## Cycle 1, Consolidação em robocar/ e quarentena (2026-12-03)

- Projeto ativo reunido em `robocar/`: leitor de placas e semáforo testados offline, simulação Gazebo compila; `Trekking/` foi para a quarentena sem perda (6224 arquivos).
- Revisões 2 e 3 vieram das respostas do humano (Gazebo entra no escopo; `sim/` copiado e torch só em CPU). Revisão 4 fez rework do `torchvision` CUDA baixado do PyPI.
- M1 concluído, aguarda confirmação do humano. Emenda da seção 8 do `PROJECT.md` (testes no `.venv`) aplicada.
