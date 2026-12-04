# DEBRIEF.md: Cycle 7, rota por objetivo, 10 placas no Gazebo e placas da prova

The explanation of the last closed cycle, written by the aide (under planner direction) for the human under `POLARIS.md` section 6.5 after the review is accepted. Rewritten at every close. Earlier debriefs are not kept: the history of all cycles is in `LOGS.md`. Natural language at the level of system logic: no code, and part names as they appear in `SYSTEM.md`.

| | |
|---|---|
| Closed | 2026-12-04 |
| Milestone | M7, completed (pending human confirmation) |

## 1. TL;DR

- O carro vai até a largada por uma rota de pontos de passagem, e a placa de cada esquina escolhe a saída. Antes, a rota era uma lista fixa, e cada placa só mudava a esquina seguinte.
- No Gazebo, o detector real lê as 6 placas da prova nas 10 esquinas. Três voltas completas com o detector terminam em `FINISHED`, com as 10 placas certas. Chegada a 0,204 a 0,207 m da largada (limite 0,40 m), erro máximo de 0,070 a 0,071 m por esquina (limite 0,30 m).
- **Limites:** o carro real não foi testado (`L-004`). A bitola do carro real segue a geométrica (0,168 m) até ser calibrada na pista. As placas não foram medidas com a câmera do carro (`L-009`).
- **Decidir:** confirmar M7.

## 2. What was built

### Rota por objetivo

O navegador não segue mais uma lista fixa de esquinas. Ele conhece a grade de ruas e os pontos de passagem, definidos em `config/navigation.json`. Em cada esquina, a placa escolhe a saída: a placa obrigatória força a manobra, e a de proibição tira uma manobra. Entre as que sobram, o carro toma a saída de menor caminho até o próximo ponto de passagem, sem voltar e dentro da grade. Em caso de empate, vale a prioridade de `prohibition_priority`. A largada pode ficar no meio de uma rua: ela vira o alvo final quando a saída escolhida passa por ela.

### Placas da prova

A foto oficial das placas (`robocar/assets/signs/placas_prova.png`) foi recortada em 6 placas. Elas são as texturas dos modelos de placa do Gazebo, e a interface com `ogre2` as mostra. A arena tem 10 esquinas com placa (D35), e o roteiro do modo `mock` e o do Gazebo usam as 10. O modelo do detector tem as 6 classes da prova, e lê também as placas azuis, que antes ficavam de fora.

### Placa mais próxima

Quando duas placas aparecem na mesma imagem, uma atrás da outra, o detector descarta o quadro, porque duas rotas passam do limiar. A percepção da missão passou a escolher a placa mais próxima, pela profundidade mediana (D37). Sem profundidade válida, vence a maior caixa. Assim, a placa da esquina seguinte, que fica atrás, não divide os votos.

### Bitola efetiva da odometria

A odometria de rodas calcula o rumo com uma bitola efetiva (`odom_track_width_m`, D36), que é a bitola medida pelo comportamento do carro. Ela vale 0,169 m no Gazebo e 0,168 m no carro real, até a calibração na pista. Só o rumo da odometria usa essa bitola. A cinemática, a física e a verdade de campo continuam com a bitola geométrica. Duas ferramentas fazem a calibração (`tools/calibrate_odom_track.py` e `.sh`): uma roda uma manobra no Gazebo, a outra mede as curvas da própria missão.

### Chegada e interface

A chegada agora exige 0,18 m da largada (`finish_radius_m`, aprovado pelo humano). O roteiro do Gazebo aceita `--gui`, com `--gui-engine ogre2` como padrão. Com o motor antigo, Ogre 1, a interface não mostra as placas.

## 3. What differs from the plan

- **Revisão 1:** parou no B4. A odometria errava o rumo nas curvas, e a chegada ficou a 0,49 a 0,50 m. Uma execução caiu em `link_lost` na largada.
- **Revisão 2:** calibração da bitola efetiva (D36), aprovada pelo humano, e a causa do `link_lost`.
- **Revisão 3:** calibrar a esterço fixo não bastou. As curvas isoladas davam 0,1662 m, e o esterço máximo, 0,1791 m. Os dois valores pioraram a volta. A calibração passou a usar o perfil de curvas da própria missão, e deu 0,169 m.
- **Revisão 4:** chegada em 0,18 m, bitola 0,169 m e interface `ogre2`, aprovados pelo humano.
- **Revisão 5:** o B5 com o detector parou por tempo na 9ª esquina. Nas esquinas 6 e 9, a placa da esquina seguinte ficava alinhada atrás da atual, e os votos se dividiam. A correção foi a placa mais próxima (D37).

## 4. What we learned

- **A bitola efetiva depende do esterço.** Uma constante calibrada numa curva isolada não fecha a volta. Só a volta inteira, com rumo e posição na chegada, diz se a calibração está certa. Isso foi para o `docs/checklist-pista.md`.
- **Placas colineares dividem os votos.** A placa de trás tem score alto e confunde a escolha por score. A profundidade resolve.
- **O Ogre 1 esconde as texturas PBR.** A textura está no modelo, mas a interface antiga não a desenha. Por isso as placas apareciam em branco.
- **Interface gráfica e diagnóstico atrapalham a missão.** Uma interface aberta por um humano durante os testes carregou a máquina e causou `link_lost`. Os `ros2 topic echo` de diagnóstico também atrasavam o `/wheel_odom`. Agora eles só sobem com `--sigint-after`.

## 5. What is still open

- **Carro real:** segue sem teste. O firmware não implementa o contrato (`L-004`). A bitola efetiva do carro real (0,168 m) precisa de calibração na pista (ver `LATER.md`).
- **Câmera real:** a precisão das 6 placas e a escolha da placa mais próxima dependem da profundidade válida da D435i. Nada disso foi medido com o carro (`L-009`).
- **Fusão da IMU:** a odometria usa só as rodas traseiras. No Gazebo ela errou cerca de 0,07 m em 34 m (`L-016`).

## 6. Decisions

- **D33. Rota por objetivo.** O carro vai à largada pelos pontos de passagem, e a placa escolhe a saída de cada esquina.
- **D34. Texturas da prova.** As 6 placas da foto oficial viram texturas do Gazebo. `L-015` resolvido.
- **D35. 10 placas.** A rota de teste tem 10 esquinas com placa, no mock e no Gazebo.
- **D36. Bitola efetiva da odometria.** 0,169 m no Gazebo, só no rumo da odometria. No carro real, 0,168 m até a calibração.
- **D37. Placa mais próxima.** Entre as placas aceitas na mesma imagem, a percepção usa a de menor profundidade.
- **Aprovados pelo humano:** `finish_radius_m` de 0,35 para 0,18, e a interface do Gazebo com `ogre2`.
