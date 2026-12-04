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

## Cycle 2, Contrato I2C, backends, odometria e interfaces padronizadas (2026-12-03)

- Navegador guia o carro até a esquina pelos bytes do protocolo I2C (CRC, watchdog, odometria) contra um ESP32 simulado; firmware e pesos intocados.
- Revisão 2 com travas T1–T4 do humano. Bloqueio na revisão 2 por `I001` do ruff em dois arquivos fora do escopo, resolvido na revisão 3 só com ordenação de imports.
- M2 concluído, aguarda confirmação do humano. L-001 e L-007 resolvidos; L-010 e L-011 adicionados.

## Cycle 3, Mission Manager (FSM), confirmação de placas e fail-safe (2026-12-03)

- Missão offline completa sobre o mock: espera o verde, confirma placas, faz as curvas sem parar e termina na largada em 36,78 s simulados, a 0,343 m do início, após 4 esquinas. Fail-safe em 11 causas, sem retomada. 291 testes.
- Decisões D12–D15 e travas T1–T3 do humano, aprovadas. Emenda D13 aplicada a `PROJECT.md` seção 2 (`CORNER_WAIT_SIGN` vira estado). Aceito na revisão 1, sem bloqueios.
- M3 concluído, aguarda confirmação do humano. `L-002` resolvido; `L-010` atualizado (comando de pytest do README); `L-013` adicionado (`manager.py` com 382 linhas).

## Cycle 4, Percepção em thread, `python -m robocar` e missão offline ponta a ponta (2026-12-03)

- `python -m robocar` roda a missão inteira offline: mock faz 4 esquinas em 36,90 s simulados, saída 0, com percepção em thread e limpeza garantida em qualquer saída. Checklist de pista pronto; `--mode esp32` montado mas não executado. 403 testes em cerca de 32 s.
- Aceito na revisão 1, sem bloqueios. Parada com câmera travada detectada em 1,70 a 1,80 s com inferência de 0,3 s, sem alarme falso de câmera. Resultado só vale com quadro mais novo (ajuste da revisão 1, registrado no Report).
- M4 concluído, aguarda confirmação do humano. Emenda D19 aplicada a `PROJECT.md` seção 10; decisões D16–D20 e travas T1–T3 aprovadas. `L-003` resolvido; `L-011` parcial (chaves legadas de `vision.json` removidas); `L-010` atualizado; `L-014` adicionado.

## Cycle 5, Integração Gazebo: arena com semáforo e placas e `--mode gazebo` (2026-12-03)

- A missão roda no Gazebo Harmonic com o mesmo núcleo, com placas roteirizadas (o detector ainda não lê as azuis), e termina em `FINISHED` com 4 esquinas. A pose real fica a 0,35 m da largada, com erro de odometria de até 0,10 m e folga de 0,285 m até o meio-fio. Os 537 testes offline levam cerca de 36 s, sem ROS.
- Revisão 2 foi retrabalho: a revisão 1 dava `FINISHED` só pela odometria, e o carro batia no meio-fio. A causa era a colisão cilíndrica das rodas, que deixava a curva 4,2% mais aberta; esferas corrigiram. Passou a valer o critério de verdade de campo, com a pose real do Gazebo.
- M5 concluído, aguarda confirmação do humano. Emenda D27 aplicada ao `PROJECT.md`; D21 a D27 aprovadas. `L-005`, `L-006` e `L-008` resolvidos; `L-015` (placas azuis no YOLO) e `L-016` (fusão da IMU) adicionados.
