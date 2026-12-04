# TASKS.md: Cycle 7, rota por objetivo, 10 placas no Gazebo e placas da prova (`L-015`)

| | |
|---|---|
| Status | CLOSED |
| Milestone | M7: a missão chega à largada por uma rota de pontos de passagem, obedecendo às placas, com o detector real lendo as 6 placas |
| Planned | 2026-12-04 |
| Revision | 5 (rev. 1: escopo aprovado pelo humano em 2026-12-04; rev. 2: calibração da bitola efetiva da odometria (D36) e a falha `link_lost` na largada, aprovadas pelo humano no chat em 2026-12-04: "Sim, calibrar"; rev. 3: calibração pelo perfil de curva da missão, decisão do planejador dentro da aprovação; rev. 4: `finish_radius_m` 0,18, bitola 0,169 e interface do Gazebo em `ogre2`, aprovadas pelo humano no chat em 2026-12-04: "Faça as alterações que forem necessárias"; rev. 5: placa mais próxima na percepção (D37), para a volta com o detector, aprovada pelo humano: "Faça acontecer então") |
| Coder | Claude Code subagent, Claude Sonnet 5.5, thinking medium |
| Aide | Claude Code subagent, Claude Haiku 5.5, thinking low |

> Layout: o kit Polaris está na RAIZ do repositório. Todo caminho de código abaixo é relativo a `robocar/`, salvo indicação.

## 0000. Revision 5 (2026-12-04): a volta inteira com o detector real

A rev. 4 passou B4 (3/3: chegada 0,207–0,212 m, erro máx. por esquina 0,071–0,075 m). B5 leu certo 7 das 9 esquinas alcançadas e parou em `sign_timeout` na 9ª (log `.colcon/log/mission_20261204_105524.log`). O humano pediu a volta completa lendo as placas ("Faça acontecer então").

Hipótese do planejador: as 2 falhas (esquinas 6 e 9) são as únicas em que a placa da esquina seguinte fica **alinhada atrás**, no mesmo lado e com a face para o carro, a 2,0 m (placa_7 atrás da placa_6) e a 2,9 m (placa_10 atrás da placa_9). `SignDetector.detect` devolve, por quadro, a detecção de **maior score** na ROI, não a mais próxima. Com as duas no quadro, os votos se dividem (`SignVote` não confirma enquanto outra rota empata), e na esquina 6 o `no_left` da placa_7 acabou confirmado já em `CORNER_WAIT_SIGN`. Nas esquinas que passaram, a placa seguinte estava a 5 m ou mais. Na esquina 9 há também a janela que abre ainda antes da curva da esquina 8 (as esquinas estão a 2,2 m e `sign_window_max_m` é 2,5).

- **E1. Confirmar com quadros.** Com o Gazebo headless e `set_pose` (como em `/tmp/claude-1000/s/983965051533/scratchpad/rtest/run.sh`, que grava um quadro de `/camera/color/image_raw`), grave quadros na aproximação das esquinas 6 (carro em x = −3,5; −2,5; −1,8, y = −1,1, rumo leste) e 9 (x = 6, y = −0,6; 0,0; 0,5, rumo norte). Rode o detector real em cada um e registre **todas** as detecções (rótulo, score, caixa, profundidade mediana) e qual o `detect` escolhe. Registre se a hipótese se confirma.
- **E2. Placa mais próxima (D37).** Se confirmada: a percepção da missão (`src/robocar/mission/perception.py`, não `signs/**`) passa a escolher, entre as detecções aceitas na ROI (`score >= confidence` do detector), a de **menor profundidade mediana**; sem profundidade válida, a de maior área de caixa; empate, maior score. A `SignObservation` que vai para o voto é a dessa detecção. Testes sem ROS (2 detecções de rotas diferentes, a mais próxima vence mesmo com score menor; sem profundidade, área; 1 detecção, como hoje).
- **E3. Janela da esquina 9.** Se, depois de E2, a esquina 9 ainda falhar por a janela fechar antes da leitura (registre os quadros), pare e relate com números antes de mexer em `mission.json` ou no `manager.py`.
- **E4. Validação.** B5 (`--signs detector`) até 3 execuções: o objetivo é `FINISHED corners=10` com a verdade de campo OK e as 10 placas confirmadas iguais à D35 (tabela com `route`, `best_score`, `depth_m` por esquina). Depois, 1 execução de B4 (`--signs scripted`) para regressão. O Gazebo tem que estar livre antes de cada execução (nunca encerre um `gz sim` alheio).
- Excluded continua: `signs/**`, pesos, `vision.json`, `mission.json`, ganhos, física. Uma correção que exija algum deles: pare e relate.

Relatório em 9R5.

## 000. Revision 4 (2026-12-04): chegada, bitola 0,169 e placas visíveis na interface

O que as revs. 1 a 3 mostraram: a bitola ótima fica entre 0,168 e 0,169 m (0,1662 e 0,1791 pioram a volta). Na rev. 1 a odometria errou só ~0,17 m em 34 m (0,5 %), mas a missão termina quando a odometria entra a `finish_radius_m` = 0,35 m da largada, e o limite de chegada é 0,40 m: sobram 5 cm para a odometria. A navegação já usa `goal_tolerance_m` 0,18.

Diagnóstico do planejador sobre as placas: as texturas da foto estão no modelo e no `install`, e a câmera do robô (`ogre2`) as vê (quadro em `/tmp/claude-1000/s/983965051533/scratchpad/rtest/cam_1.9.png`: `no_straight` nítida). A interface gráfica sobe com `--render-engine ogre` (Ogre 1, herdado do projeto original), que não mostra a textura PBR (`albedo_map`) das placas; o humano vê as placas sem a imagem.

- **D1. Chegada.** `config/mission.json` `finish_radius_m`: 0,35 → **0,18** (aprovado pelo humano). Nada mais muda no `mission.json`. Ajuste os testes que dependem do número.
- **D2. Bitola.** `config/vehicle_sim.json` `odom_track_width_m` = **0,169**, `todo`: "melhor valor entre as calibrações do Cycle 7 (0,1662 no perfil das curvas isoladas e 0,1791 a esterço máximo pioram a volta; 0,169 pelo rumo real da 1ª curva da missão)". O procedimento de calibração e as ferramentas ficam. `docs/checklist-pista.md`: registre que a calibração final se confere pela volta inteira (rumo e posição na chegada), não só pelas curvas isoladas.
- **D3. Interface do Gazebo.** `sim/trekking_gazebo/launch/spawn_robot.launch.py`: novo argumento `gui_render_engine` (padrão `ogre2`) usado no `--render-engine` da interface; `tools/run_gazebo_mission.sh` aceita `--gui-engine ogre|ogre2` (padrão `ogre2`) e repassa. Teste rápido de que a interface sobe com `ogre2` nesta máquina (processo `gz sim gui` vivo por 20 s e sem erro de render no log; pare-a em seguida). Se `ogre2` falhar na interface, mantenha `ogre` como padrão, registre o erro e pare só este item. README: o comando para assistir.
- **D4. Validação, com o Gazebo livre** (confira antes de cada execução que nenhum `gz sim` de outra pessoa está no ar; se houver, espere e não o encerre). B4: 3 execuções `--signs scripted`. B5: `--signs detector`, 1 execução (2 se a 1ª falhar por motivo alheio à visão), com as placas confirmadas (`sign_confirmed`: `route`, `best_score`, `depth_m`) comparadas com a tabela D35.
- Paradas: as de 8 e 8R. A verdade de campo continua: até 0,30 m por esquina, chegada a no máximo 0,40 m, folga acima de 0,02 m.

Escopo: `config/mission.json` (só D1), `config/vehicle_sim.json` (só D2), o launch e o roteiro (D3), testes, README, checklist. Relatório em 9R4.

## 00. Revision 3 (2026-12-04): calibrar no perfil de curva da missão

A rev. 2 mostrou (9R) que a bitola efetiva do carro simulado depende do esterço (0,1719 m a 0,30 rad; 0,1741 a 0,40; 0,1791 a 0,5236) e que o valor medido a esterço máximo piora a missão (chegada a 6,1 m). A estimativa pelo rumo real da 1ª curva da missão dá ~0,169 m, e o erro de rumo da rev. 1 (−0,023 rad na perna leste depois de ~3,1 rad de curvas) bate com uma bitola de ~0,169 contra a geométrica 0,168. Decisão do planejador: a constante é medida **no perfil de esterço que a missão usa**, que é também o que o carro real fará na pista (dar voltas no percurso e comparar com o rumo real). A B8 da rev. 2 fica aceita como está.

- **C1. Calibração no perfil da missão.** Volte `odom_track_width_m` do `vehicle_sim.json` para 0,168 antes de medir. Rode 2 missões `--signs scripted` **só para calibrar** (não contam para B4), gravando `/joint_states` (rodas traseiras) e a pose real do Gazebo, de forma passiva (sem publicar nada; pode ser um modo `record`/`analyze` do `calibrate_odom_track.py` ou um gravador ao lado do roteiro). Para cada uma das 10 curvas (janela de curva definida pelo rumo real, de quando ele começa a mudar até estabilizar, ou entre esquinas; registre o critério): `b_i = |Δs_R − Δs_L| / |Δθ_real|`. `b_eff = Σ|Δs_R − Δs_L| / Σ|Δθ_real|` sobre as 10.
  - Portão: as 2 execuções dão `b_eff` a menos de 1 % uma da outra; `b_eff` entre 0,160 e 0,180 m; registre `b_i` de cada curva (mín., máx., a única curva à direita separada). Falhou: pare e relate.
  - Passou: grave a média, a 0,1 mm, no `vehicle_sim.json` com `todo` (data, ferramenta, método "perfil da missão", números). O procedimento de esterço fixo (rev. 2) continua no código como diagnóstico.
- **C2. Mock coerente.** O `MockEsp32Device` passa a gerar a diferença de ticks entre as rodas com `odom_track_width_m` (o mock representa um carro já calibrado), para a odometria do `mock` não sub-registrar o giro. Teste. Se isso exigir mais que essa troca, pare e relate.
- **C3. Validação.** Com o valor gravado: B4 (3 execuções novas) e B5, como na rev. 1. Ainda falhou a verdade de campo: pare e relate como em 8R, com o erro por esquina comparado à rev. 1 e à rev. 2.
- **C4. Docs.** `docs/checklist-pista.md`: a calibração no carro real é feita no perfil de curva do percurso (voltas guiadas pela própria missão ou curvas reais da pista), não a esterço fixo; o esterço fixo fica como checagem.

Escopo: o da rev. 2 mais `src/robocar/bridge/mock_esp32.py` (só C2) e seus testes. Paradas: as de 8 e 8R. O relatório vai em 9R3.

## 0. Revision 2 (2026-12-04): o que muda

A rev. 1 parou em B4 (9.5): rota e ordem certas, mas a odometria de rodas erra o rumo nas curvas e a pose real termina a 0,49–0,50 m da largada (limite 0,40), com 0,302 m numa esquina (limite 0,30). Uma execução caiu em `link_lost` (0,323 s sem `/wheel_odom` em `WAIT_TRAFFIC_LIGHT`). O humano aprovou:

1. **D36. Bitola efetiva da odometria.** Nova chave `odom_track_width_m` no `VehicleConfig`, usada **só** pela integração do rumo na odometria de rodas (`odometry.py` e o nó de encoders). A bitola geométrica `track_width_rear_m` continua em tudo o mais (`kinematics.py`, `gazebo_truth.py`, URDF). É a calibração padrão de odometria por rodas (tipo UMBmark): o carro real faz a mesma na pista.
   - `vehicle_sim.json`: ganha `odom_track_width_m` com o valor **medido** pelo procedimento de 5.4; nenhuma outra chave muda.
   - `vehicle.json`: ganha `odom_track_width_m` = o `track_width_rear_m` dele (0,168), com `todo` "calibrar na pista (docs/checklist-pista.md)". Nenhuma outra chave muda.
   - A chave é obrigatória (`gt=0`) e aparece no `--check-config`.
2. **Falha na largada.** Achar a causa do buraco de 0,32 s no `/wheel_odom` e corrigi-la sem mexer em `link_timeout_s` (0,25), na física nem no período do nó (0,02 s).
3. **B1.b.** O desvio de 9.3 está aceito: com só a chegada como meta, norte e leste custam 9,6 m e o empate vai para `prohibition_priority` (leste). O caso de teste do coder substitui o do texto.

As travas de verdade de campo não mudam. A rev. 1 (seções 1 a 9) continua valendo, com as mudanças abaixo; o relatório da rev. 1 fica em 9 e o da rev. 2 vai em 9R.

### 0.1 Critérios novos

- **B7. Calibração (5.4).** `tools/calibrate_odom_track.sh` roda 2 vezes no Gazebo e dá, em cada uma, `b_left`, `b_right`, `b_eff` e a deriva de rumo nas retas.
  - Portão: `b_left` e `b_right` diferem menos de 2 % entre si; as 2 execuções dão `b_eff` a menos de 1 % uma da outra; a deriva de rumo nas retas fica abaixo de 0,005 rad/m; `b_eff` fica entre 0,143 e 0,193 m (±15 % de 0,168).
  - Falhou um portão: **pare e relate** (não é um erro de escala, e a chave não resolve).
  - Passou: `odom_track_width_m` do `vehicle_sim.json` = média das 2, arredondada a 0,1 mm; o `todo` registra data, ferramenta e os números.
- **B8. Largada.** Causa do `link_lost` registrada com números (intervalos de chegada do `/joint_states` e do `/wheel_odom` em tempo de parede e de simulação na janela antes do verde) e corrigida. Prova: 5 subidas seguidas do roteiro até o verde sem `link_lost` (podem ser as 3 de B4 + B5 + 1 extra, ou um modo curto do roteiro que só espera o verde).
- **B9. Testes da chave.** `odometry.py` usa `odom_track_width_m` no rumo (teste: com bitola efetiva ≠ geométrica, o yaw integrado segue a efetiva); `load_vehicle` rejeita a chave ausente ou ≤ 0; `kinematics.py` e `gazebo_truth.py` continuam na geométrica (teste ou `grep` registrado).
- **B4 e B5** como na rev. 1, refeitos com o valor calibrado: 3 execuções `--signs scripted`, depois `--signs detector`.

### 0.2 Escopo novo (soma ao 4)

**Create:** `tools/calibrate_odom_track.py` (nó ROS 2 com `rclpy` importado dentro de `main`, como o `encoder_odom_node.py`; a matemática em funções puras testáveis sem ROS) e `tools/calibrate_odom_track.sh` (sobe o Gazebo headless como o `run_gazebo_mission.sh`, com o mesmo `trap` e `pgrep` limpo no fim); `tests/test_calibrate_odom_track.py`.

**Modify:** `src/robocar/settings.py`, `src/robocar/odometry.py`, `tools/encoder_odom_node.py`, `config/vehicle.json` e `config/vehicle_sim.json` (só a chave nova), `tests/test_odometry.py`, `tests/test_settings.py` (ou onde `load_vehicle` é testado), `tests/test_layout.py`, `tests/test_encoder_odom_node.py`, `tools/run_gazebo_mission.sh` (se a correção de B8 estiver nele), `docs/checklist-pista.md` (procedimento da calibração no carro real), `README.md`, `docs/contrato-ros2.md` (uma linha: no Gazebo, o nó usa a bitola efetiva).

**Continua Excluded:** a física, o URDF, `gazebo.json`, `link_timeout_s`, ganhos, velocidades e tolerâncias do `navigation.json`, `mission.json`, `vision.json`, as outras chaves de `vehicle*.json`.

### 5.4 Procedimento de calibração (D36)

- **Onde.** O carro é posto por `set_pose` (como na sondagem da rev. 4 do Cycle 6) num trecho aberto da arena onde as manobras abaixo não encostam em bloco nem meio-fio; registre a pose escolhida e por quê.
- **Manobra** (comandada por `/cmd_vel`, sem a missão): 4 curvas de 90° à esquerda, depois 4 à direita, no esterço e na velocidade das curvas da missão (os do guiamento nas esquinas; registre os valores e de onde vieram), com 1 m de reta entre elas; mais 2 retas de 2 m para a deriva. Se não houver espaço para isso, use giros completos no mesmo esterço e registre.
- **Medida.** De `/joint_states` (rodas traseiras): `Δs_R − Δs_L = r·(Δφ_R − Δφ_L)` em cada curva; da pose real do Gazebo (o mesmo `gz topic` do `gz_pose_trace.py`): `Δθ_real` da mesma curva, entre instantes casados em tempo de simulação. `b = Σ(Δs_R − Δs_L) / Σ Δθ_real`, por lado (`b_left`, `b_right`) e no total (`b_eff`). Deriva nas retas: `Δθ_real` por metro.
- **Saída.** Uma linha `CALIB b_left=... b_right=... b_eff=... straight_drift_rad_per_m=... turns=8` e um CSV no `.colcon/log/`.
- **Carro real** (`docs/checklist-pista.md`): o mesmo princípio, sem Gazebo: N voltas no esterço das curvas para cada lado, rumo real medido no chão (marcas ou fita), ticks do ESP32 → `b_eff`; escrever no `vehicle.json`. Curto e prático.

### 6R. Passos da rev. 2

- [x] **R1. Chave e odometria** — `settings.py`, `odometry.py`, `encoder_odom_node.py`, os 2 `vehicle*.json` (no sim, provisoriamente = 0,168 até R2), testes. Test: B9 e a suíte.
- [x] **R2. Calibração** — 5.4; B7 (2 execuções). Escreve o valor no `vehicle_sim.json`.
- [x] **R3. Largada** — B8: medir, achar a causa, corrigir.
- [ ] **R4. Gazebo** — `ros2 daemon stop`; B4 (3×) e B5, com `pgrep` vazio depois de cada uma.
- [x] **R5. Documentação e verificação** — checklist, README, contrato; seção 7 com as linhas da rev. 2 abaixo.

### 7R. Verificação (soma ao 7)

```bash
bash robocar/tools/calibrate_odom_track.sh                                                       # CALIB ... (x2), portões de B7
git diff -U0 -- robocar/config/vehicle.json robocar/config/vehicle_sim.json                      # só a chave odom_track_width_m entra
git diff --quiet -- robocar/sim/robot_description robocar/sim/trekking_gazebo/launch robocar/sim/trekking_gazebo/worlds/trekking.sdf robocar/config/mission.json robocar/config/vision.json robocar/config/bridge.json robocar/config/gazebo.json robocar/src/robocar/signs robocar/src/robocar/kinematics.py && echo intactos
```

### 8R. Paradas novas (somam ao 8)

- Um portão de B7 falha: pare e relate os números (não grave valor nenhum).
- B8 só se resolve mudando `link_timeout_s`, o período do nó, a física ou o `mission/manager.py`: pare e relate a causa.
- Com o valor calibrado, B4 ainda falha a verdade de campo: pare e relate como na rev. 1 (pose, eventos, números por esquina, comparação com a rev. 1).

## 1. Brief

Hoje a rota é uma lista fixa de esquinas (`navigation.json` `waypoints`), e cada placa só reescreve a próxima esquina da lista. As 4 placas do cenário do Gazebo levam o carro para um lado e a lista para outro, e o carro "se perde" até cruzar a largada por acaso. Além disso, o detector real não lê as 3 placas obrigatórias desenhadas em azul (`L-015`): com `--signs detector`, a missão para por tempo na 1ª esquina.

Este ciclo:

1. **Rota por objetivo (D33).** Os `waypoints` passam a ser **pontos de passagem obrigatórios**, e o último é a chegada (meta de longo prazo). Em cada esquina, o carro obedece à placa: a obrigatória força a saída; a de proibição só elimina uma opção, e o carro escolhe, entre as saídas permitidas e dentro da grade, a que dá o caminho mais curto (sem retorno) até o próximo ponto de passagem. Empate: `prohibition_priority`. Depois de cada placa, o caminho é recalculado.
2. **Placas da prova (D34, `L-015`).** As texturas das 6 placas no Gazebo passam a vir da foto das placas da prova enviada pelo humano (aro vermelho, fundo branco, seta preta). Sondagem do planejador (2026-12-04): o detector atual lê as 6 recortadas da foto nas 3 escalas de `tests/test_sign_textures.py`, com score de 0,90 a 0,97 e classe certa; o aro vermelho desenhado pelo gerador dá só 0,41 a 0,77 nas setas laterais. Sem retreino.
3. **Distribuição de 10 placas (D35).** Uma volta de cerca de 34 m e 10 esquinas que usa os 6 tipos de placa, com um ponto de passagem em (6; −1,1), no Gazebo e no `mock`.

A verdade de campo do Gazebo não muda: até 0,30 m de erro por esquina, chegada a no máximo 0,40 m, folga ao meio-fio acima de 0,02 m. Agora vale para 10 esquinas.

### Rota D35 (frame da arena; o carro larga em (3,5; 4,0) com yaw π, rumo oeste)

| # | Esquina (m) | Chega indo para | Placa (`route`) | Saída esperada |
|---|---|---|---|---|
| 1 | (1,0; 4,0) | oeste | `no_straight` | sul (a direita sai da grade) |
| 2 | (1,0; 1,1) | sul | `right` | oeste |
| 3 | (−1,0; 1,1) | oeste | `straight` | oeste |
| 4 | (−6,0; 1,1) | oeste | `left` | sul |
| 5 | (−6,0; −1,1) | sul | `no_straight` | leste (a direita sai da grade) |
| 6 | (−1,0; −1,1) | leste | `no_right` | leste, pelo custo até o ponto de passagem (norte seria permitido) |
| 7 | (1,0; −1,1) | leste | `no_left` | leste, pelo custo (sul seria permitido) |
| 8 | (6,0; −1,1) | leste | `left` | norte; é o ponto de passagem `passagem_leste_sul` |
| 9 | (6,0; 1,1) | norte | `straight` | norte |
| 10 | (6,0; 4,0) | norte | `left` | oeste, até a chegada (3,5; 4,0) |

Sem o ponto de passagem na esquina 8, o caminho mais curto a partir da esquina 6 até a chegada seria virar ao norte, e o carro pularia o leste: é ele que define a rota.

## 2. Acceptance criteria

- **B1. Navegação por objetivo, testes sem ROS (`tests/test_navigation.py`).**
  - B1.a placa obrigatória força a saída mesmo quando ela aumenta o caminho;
  - B1.b proibição escolhe a saída de menor custo até o ponto de passagem: em (−1; −1,1) chegando a leste com `no_right`, com o ponto de passagem (6; −1,1) → leste; com só a chegada como meta → norte;
  - B1.c empate de custo → ordem de `prohibition_priority`;
  - B1.d nunca escolhe retorno nem saída fora da grade; sem saída válida → `NoValidExitError` (como hoje);
  - B1.e passar pela esquina de um ponto de passagem avança para o próximo; o último (a chegada, que fica no meio da rua norte) vira alvo final com `goal_tolerance_m` quando o carro entra na rua dela rumo a ela;
  - B1.f o 1º alvo depois do verde é a esquina à frente da largada pelo rumo inicial: (1; 4);
  - B1.g a rota D35 inteira, alimentada placa a placa pelo navegador (sem física), visita as 10 esquinas na ordem da tabela e termina com alvo na chegada.
- **B2. `mock` (`--time sim`).** `mock_default.json` com as 10 placas da tabela: `RESULT state=FINISHED ... corners=10 exit=0`, no tempo simulado.
- **B3. Placas da prova.** `tests/test_sign_textures.py` passa nas 6 classes nas 3 escalas, **sem `xfail`**. As texturas vêm de `assets/signs/` (recortes da foto; 5.2).
- **B4. Gazebo, placas roteirizadas.** `tools/run_gazebo_mission.sh --signs scripted`, 3 execuções: `FINISHED corners=10 exit=0` e a verdade de campo OK em cada uma (até 0,30 m por esquina, chegada a no máximo 0,40 m, folga acima de 0,02 m). A ordem das esquinas nos eventos `corner_passed` é a da tabela D35.
- **B5. Gazebo, detector real (`L-015`).** `tools/run_gazebo_mission.sh --signs detector`, 1 execução (2 se a 1ª falhar por motivo alheio à visão): registrar o resultado, as placas confirmadas (`sign_confirmed` com `route`, `best_score`, `depth_m`) e a verdade de campo. Esperado: `FINISHED corners=10` com a verdade de campo OK. Se falhar por leitura de placa, registre (D22) e siga; não ajuste `mission.json`, `vision.json` nem os pesos.
- **B6. Sem regressão.** Suíte inteira sem ROS verde em menos de 75 s; `ruff` limpo; `--check-config` dos 4 modos como no Cycle 6; A12 do Cycle 6 vira B4 (o padrão `corners=4` de `tests/test_gazebo_integration.py` passa a `corners=10`).

## 3. Context

- `src/robocar/navigation.py`: `CircuitNavigator` (`start`, `set_sign`, `update`, `target`, `_resolve_exit`). A API pública fica; muda a escolha da saída e o que é "rota".
- `src/robocar/settings.py`: `NavigationConfig` e `load_navigation`. O formato do `navigation.json` não muda (os `waypoints` só mudam de sentido).
- `src/robocar/mission/manager.py`: `_reached_finish` (raio da chegada e mínimo de esquinas), `CORNER_WAIT_SIGN` sem placa (regra do projeto: toda esquina visitada tem placa).
- `src/robocar/gazebo_harness.py`: `make_sign_texture`, `generate_models`, `generate_world`, `ScriptedSignDetector`, `sign_pose`.
- `tests/test_sign_textures.py`: a barreira das texturas.
- Foto das placas: `/tmp/claude-1000/s/983965051533/scratchpad/placas_foto.png` (588×234; linha de cima: seguir em frente, virar à esquerda, virar à direita; linha de baixo: proibido virar à esquerda, proibido seguir em frente, proibido virar à direita). Os recortes do planejador (`foto_<route>.png`, quadrados, fundo branco) estão na mesma pasta, e o roteiro que os fez é `l015_probe.py`.

## 4. Scope

**Create:**

- `assets/signs/placas_prova.png` (a foto, como veio) e `assets/signs/<route>.png` (6 recortes quadrados, fundo branco), com `assets/signs/README.md` curto: origem (foto das placas da prova, fornecida pelo humano em 2026-12-04) e como os recortes foram feitos.

**Modify:**

- `src/robocar/navigation.py` (D33) e `tests/test_navigation.py` (B1; testes antigos que dependem de "a placa reescreve a próxima da lista" são reescritos para a semântica nova, sem perder o que testavam de guiamento).
- `config/navigation.json`: `waypoints` = `[{"name": "passagem_leste_sul", "x_m": 6.0, "y_m": -1.1}, {"name": "largada_chegada", "x_m": 3.5, "y_m": 4.0}]`. Nada mais muda nesse arquivo.
- `config/scenarios/gazebo_default.json` e `config/scenarios/mock_default.json`: as 10 placas da tabela D35 (no `mock`, mesmo `score`/`depth_m` de hoje); `max_duration_s` do `mock` 240.
- `src/robocar/gazebo_harness.py`: `make_sign_texture(route)` passa a carregar `assets/signs/<route>.png` e redimensionar para `SIGN_TEXTURE_PX` (o desenho azul sai). O resto do gerador não muda.
- `sim/trekking_gazebo/models/placa_*/materials/textures/*.png` e `sim/trekking_gazebo/worlds/trekking_mission.sdf`: **regerados** com `python -m robocar.gazebo_harness generate-models` e `generate-world`, nunca à mão.
- `tests/test_sign_textures.py` (tira o `xfail`), `tests/test_gazebo_harness.py`, `tests/test_offline.py`, `tests/test_app.py`, `tests/test_cli.py`, `tests/test_gazebo_integration.py` e `tests/test_layout.py`: só os números e caminhos que mudam (4 → 10 placas e esquinas, caminho de `assets/signs`).
- `README.md` e `docs/checklist-pista.md`: como a rota é definida (pontos de passagem + placas) e como montar as placas na pista.
- `tools/run_gazebo_mission.sh`: o `trap` passa a encerrar também o `gz topic -e` do gravador de pose (hoje sobra um `gz-transport-topic` a cada execução; Review do Cycle 6), por exemplo rodando o pipe num grupo de processos próprio e matando o grupo. `tools/gz_pose_trace.py`: só os 2 avisos de `ruff` (EXE002, F541).

**Excluded:**

- Firmware, pesos (`models/signs/*.pt`, `manifest.json`), `signs/**`, `vision.json`, `mission.json`, `bridge.json`, `vehicle*.json`, `traffic_light.json`, `gazebo.json` (o `/wheel_odom` do Cycle 6 fica).
- URDF, launch e `trekking.sdf` (o mundo base); a física.
- Ganhos, velocidades e tolerâncias do `navigation.json`.
- Retreinar o detector.
- `PROJECT.md` (o planejador aplica a emenda da D33), `SYSTEM.md`, `MEMORY.md`, `memory/`, `LOGS.md`, `LATER.md`.

## 5. Design

### 5.1 Navegação por objetivo (`navigation.py`, D33)

- **Grafo.** Nós = cruzamentos `(i, j)` de `street_x_m × street_y_m`; arestas entre vizinhos na grade (como `_resolve_exit` já assume). Estado de busca = `(nó, rumo cardinal)`. Movimentos: frente, esquerda, direita; nunca retorno. Custo = comprimento da aresta em m.
- **Pontos de passagem.** `config.waypoints` em ordem. Um ponto pode estar num cruzamento (alcançado ao chegar no nó) ou no meio de uma rua (a chegada): alcançado ao percorrer a aresta que o contém rumo a ele; o custo inclui só o trecho até o ponto.
- **Custo até o ponto** `cost_to_go(nó, rumo, ponto)`: Dijkstra sobre os estados. Sem caminho → infinito.
- **Escolha da saída** (`set_sign(route)` na esquina-alvo, com o rumo de chegada):
  - obrigatória → `[route]`;
  - proibição → as duas manobras não proibidas;
  - descarta saída fora da grade; se nada sobra → `NoValidExitError`;
  - escolhe a de menor `comprimento(aresta) + cost_to_go(próximo nó, novo rumo, ponto atual)`; empate (diferença < 1e-6 m) ou ambos infinitos → ordem de `prohibition_priority`.
  - Se a aresta escolhida contém o ponto de passagem atual e é a chegada, o próximo alvo é a própria chegada (alvo final, `goal_tolerance_m`); senão, o próximo cruzamento.
- **Avanço.** Ao passar uma esquina (o `passed_corner` de hoje), se ela é o ponto de passagem atual, avança para o próximo.
- **Início.** `start(pose)`: 1º alvo = cruzamento à frente da largada pelo rumo cardinal do yaw inicial (o mais próximo nesse sentido na mesma rua).
- **Esquina sem placa:** igual a hoje (`CORNER_REACHED` → `CORNER_WAIT_SIGN` → `SIGN_TIMEOUT`).
- O guiamento (`_guide`) e os nomes `corner_x{i}_y{j}` não mudam. `loop` continua aceito e `false`.
- Registre no log (INFO) a escolha: placa, saídas candidatas e custos.

### 5.2 Texturas da prova (`L-015`, D34)

- Recortes: cada célula da grade 3×2 da foto, centralizada num quadrado branco do lado maior (como o `l015_probe.py` do planejador). Pode usar os recortes do planejador direto ou refazer com o mesmo método; registre o método no `assets/signs/README.md`.
- `make_sign_texture(route)`: `cv2.imread(ASSETS_DIR / f"{route.value}.png")`, erro claro se faltar, `cv2.resize(..., (SIGN_TEXTURE_PX, SIGN_TEXTURE_PX), INTER_CUBIC)`. Determinística.
- Constantes e funções do desenho azul que ficarem sem uso saem (`ruff` limpo).
- Regere modelos e mundo pelo gerador; confira com `gz sdf -k`.

### 5.3 Cenários (D35)

- `gazebo_default.json` `signs`: as 10 linhas da tabela (`approach` = "chega indo para"). `sign_ahead_m` e `sign_lateral_m` não mudam. Confira no mundo gerado que nenhuma placa fica sobre a pista de outra rua nem dentro de um bloco (registre as poses).
- `mock_default.json` `signs`: as mesmas 10 esquinas e rotas.

## 6. Steps

- [x] **S1. Navegação por objetivo** — Files: `src/robocar/navigation.py`, `config/navigation.json`, `tests/test_navigation.py`. Do: 5.1. Test: B1 e a suíte. Done when: verde.
- [x] **S2. Cenário do `mock`** — Files: `config/scenarios/mock_default.json`, `tests/test_offline.py`, `tests/test_app.py`, `tests/test_cli.py`. Do: 5.3. Test: B2. Done when: verde.
- [x] **S3. Placas da prova** — Files: `assets/signs/**`, `src/robocar/gazebo_harness.py`, `tests/test_sign_textures.py`, `tests/test_gazebo_harness.py`, `tests/test_layout.py`, modelos regerados. Do: 5.2. Test: B3. Done when: verde, sem `xfail`.
- [x] **S4. Cenário do Gazebo** — Files: `config/scenarios/gazebo_default.json`, `sim/trekking_gazebo/worlds/trekking_mission.sdf` (regerado), `tests/test_gazebo_integration.py`. Do: 5.3. Test: `gz sdf -k`, a suíte.
- [x] **S4b. Roteiro do Gazebo** — Files: `tools/run_gazebo_mission.sh`, `tools/gz_pose_trace.py`, `src/robocar/app.py` (só o docstring de `build_gazebo_app`, que ainda diz `/odom` do simulador: passa a `/wheel_odom` do nó de encoders). Do: o `trap` encerra o gravador; os 2 avisos do `ruff`. Test: depois de uma execução, `pgrep -a "gz|ros2|parameter_bridge|encoder_odom"` vazio sem matar nada à mão.
- [ ] **S5. Gazebo** — `ros2 daemon stop`; B4 (3×), depois B5. Depois de cada execução, `pgrep -a "gz|ros2|parameter_bridge|encoder_odom"`.
- [x] **S6. Documentação e verificação** — `README.md`, `docs/checklist-pista.md`; seção 7.

## 7. Verification

```bash
cd robocar && PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider     # SEM ROS; verde, < 75 s, 0 xfail em test_sign_textures
cd robocar && .venv/bin/python -m ruff check src tests tools --no-cache                        # 0 problemas (agora com tools/ inteiro)
cd robocar && PYTHONPATH=src .venv/bin/python -m robocar --mode mock --time sim                # FINISHED corners=10 exit=0
for m in mock esp32 gazebo ros2; do bash -c "source /opt/ros/jazzy/setup.bash && cd robocar && PYTHONPATH=src:\$PYTHONPATH .venv/bin/python -m robocar --mode $m --check-config"; done   # CONFIG OK x4
bash robocar/tools/run_gazebo_mission.sh --signs scripted                                       # FINISHED corners=10; ground_truth OK (x3)
bash robocar/tools/run_gazebo_mission.sh --signs detector                                       # registrado (B5)
cd robocar && sha256sum models/signs/*.pt                                                       # = manifest.json
git -C robocar/firmware/trekking-firmware-ESP32 status --short                                  # vazio
git diff --quiet -- robocar/sim/robot_description robocar/sim/trekking_gazebo/launch robocar/sim/trekking_gazebo/worlds/trekking.sdf robocar/config/mission.json robocar/config/vision.json robocar/config/bridge.json robocar/config/vehicle.json robocar/config/vehicle_sim.json robocar/config/gazebo.json robocar/src/robocar/signs && echo intactos
pgrep -a "gz|ros2|parameter_bridge|encoder_odom" || echo "nenhum processo"
```

## 8. Stop conditions

- **Hardware real:** qualquer acesso a `/dev/i2c*`, `/dev/tty*` ou câmera real; `--mode esp32`/`ros2` sem `--check-config`.
- **Arquivos protegidos:** precisar editar algo de "Excluded" em 4, ou editar à mão um arquivo gerado em `sim/`.
- **Verdade de campo (B4).** Uma execução falha um limite (0,30 m por esquina, 0,40 m na chegada, folga 0,02 m) ou a ordem das esquinas difere da tabela: registre pose, eventos e números e pare. Não ajuste ganhos, tolerâncias, velocidades, `mission.json` nem a física.
- **Detector (B5):** falha de leitura é registrada e não para o ciclo; retreino ou mudança de `vision.json`/`mission.json` volta ao planejador.
- **Semântica.** Qualquer caso em que a regra de 5.1 pareça exigir retorno, esquina sem placa ou mudar o `mission/manager.py`: pare e pergunte ao planejador.
- **Processos.** Um processo `gz`, ROS ou `encoder_odom` sobra depois do roteiro.
- Não execute `git commit`, `git push`, `git add` nem `git stash`; não apague arquivos fora do que 5.2 manda (constantes mortas).

## 9. Report

<Written by the coder. Facts only. An empty subsection is written as `None`.>

### 9.1 Implemented

- `src/robocar/navigation.py` (D33): grafo de cruzamentos com Dijkstra sobre `(nó, rumo)` sem retorno; `set_sign` escolhe a saída de menor custo até o ponto de passagem (empate < 1e-6 m: `prohibition_priority`); o último ponto, no meio da rua, vira alvo final com `goal_tolerance_m` quando a aresta escolhida o contém; `start` mira o cruzamento à frente do yaw da largada; log INFO com placa, custos e saída. O construtor rejeita `loop=true`, ponto de passagem fora das ruas e ponto no meio da rua que não seja o último. `set_sign` na chegada levanta `RuntimeError`.
- `config/navigation.json`: `waypoints` = `passagem_leste_sul` (6,0; −1,1) e `largada_chegada` (3,5; 4,0).
- `config/scenarios/mock_default.json` (10 placas da tabela D35, `max_duration_s` 240) e `config/scenarios/gazebo_default.json` (10 placas com `approach`).
- `assets/signs/` com `placas_prova.png`, 6 recortes `<route>.png` e `README.md` (método dos recortes). `make_sign_texture` carrega o recorte e redimensiona (`INTER_CUBIC`); constantes e funções do desenho azul removidas. Modelos e mundo regerados por `generate-models` e `generate-world`; `gz sdf -k` dá `Valid.`.
- `tools/run_gazebo_mission.sh`: o gravador de pose roda em grupo de processos próprio (`setsid bash -c`), morto no `cleanup`. `tools/gz_pose_trace.py`: EXE002 (bit de execução removido) e F541. `src/robocar/app.py`: docstring de `build_gazebo_app` cita o `/wheel_odom`.
- `README.md` (seção Rota, exemplo `corners=10`, limites) e `docs/checklist-pista.md` (placas da rota).
- Testes: `test_navigation.py` reescrito (B1.a a B1.g); `test_sign_textures.py` sem `xfail`; ajustes numéricos em `test_offline.py`, `test_app.py`, `test_cli.py`, `test_gazebo_harness.py`, `test_gazebo_integration.py` (`corners=10`), `test_layout.py`.

Poses das 10 placas no mundo gerado (x; y; yaw em rad): placa_1 (0,75; 4,30; 0), placa_2 (0,70; 0,85; 1,5708), placa_3 (−1,25; 1,40; 0), placa_4 (−6,25; 1,40; 0), placa_5 (−6,30; −1,35; 1,5708), placa_6 (−0,75; −1,40; 3,1416), placa_7 (1,25; −1,40; 3,1416), placa_8 (6,25; −1,40; 3,1416), placa_9 (6,30; 1,35; −1,5708), placa_10 (6,30; 4,25; −1,5708). Nenhuma cai dentro de um bloco (conferido contra os 8 blocos de `trekking.sdf`) nem dentro da arena. A menor distância de uma placa à rota D35 é 0,25 m (placa_2 até a perna oeste da rua y = 1,1); as demais ficam a 0,30 m ou mais.

### 9.2 Verification results

- B1: verde (33 testes em `tests/test_navigation.py`), com a ressalva de 9.3 sobre B1.b.
- B2: `RESULT state=FINISHED reason=- elapsed_s=84.90 corners=10 exit=0 esp32_mode=STOP_ESTOP`.
- B3: `tests/test_sign_textures.py` passa nas 6 classes nas 3 escalas, sem `xfail`.
- B4: REPROVADO. Execução 1: `FINISHED corners=10 exit=0`, `final_distance_m=0.489` (limite 0,40: FAIL), erro máximo por esquina 0,290 m em `corner_x3_y3`, folga mínima 0,076 m, RTF 0,744, ordem das esquinas igual à da tabela. Execução 2: `FAILSAFE reason=link_lost` em t_s=3,557 (`/odom parado há 0.323 s`, estado `WAIT_TRAFFIC_LIGHT`), `corners=0`, sem verdade de campo; causa não investigada. Execução 3: `FINISHED corners=10 exit=0`, `final_distance_m=0.500` (FAIL), erro máximo 0,302 m em `corner_x3_y3` (FAIL), folga mínima 0,064 m, RTF 0,727, ordem igual à da tabela. Erro por esquina nas execuções 1 e 3 (m): 0,016/0,019, 0,064/0,065, 0,010/0,012, 0,022/0,022, 0,093/0,093, 0,135/0,138, 0,162/0,170, 0,253/0,266, 0,280/0,292, 0,290/0,302, FINISHED 0,202/0,213. Ordem em `corner_passed` (nomes `corner_x{i}_y{j}`): x2_y3, x2_y2, x1_y2, x0_y2, x0_y1, x1_y1, x2_y1, x3_y1, x3_y2, x3_y3.
- B5: não executado (parada pela condição de B4).
- B6: suíte `621 passed, 5 skipped` em 40,5 s, 0 `xfail`; `ruff check src tests tools --no-cache` limpo; `--mode mock --time sim` dá `corners=10 exit=0`; `--check-config` dos 4 modos dá `CONFIG OK`; `sha256sum models/signs/*.pt` igual ao `manifest.json`; `git status` do firmware vazio; `git diff --quiet` nos arquivos protegidos imprime `intactos`; `pgrep -a "gz|ros2|parameter_bridge|encoder_odom"` vazio depois de cada execução e no fim, e `DIAG leftover_processes: none` em cada uma (o gravador de pose não sobra mais).

### 9.3 Deviations from the plan

- B1.b, segunda cláusula: em (−1; −1,1) chegando a leste com `no_right` e só a chegada como meta, norte e leste custam o mesmo (9,6 m cada: 2,2 + 2,9 + 2 + 2,5 contra 2 + 2,2 + 2,9 + 2,5). Pela 5.1, o empate vai para `prohibition_priority` (`straight` primeiro), então a saída é leste, e não norte como o texto de B1.b diz. Implementei a 5.1 sem desempate novo. O teste usa outro caso em que o ponto de passagem decide: (1; 1,1) chegando a leste com `no_right` vai a (6; 1,1) com o ponto (6; −1,1) e a (1; 4) só com a chegada.
- Esquina que é o ponto de passagem atual: a escolha da saída persegue o ponto seguinte (a 5.1 diz "o ponto atual", o que mandaria o carro de volta à própria esquina); o índice do ponto avança ao passar a esquina, como na 5.1.
- Testes fora da lista de 4 que tiveram de mudar por a primeira esquina passar de (−1; 4) a (1; 4) e o carro entrar na janela de placa já na largada: `test_closed_loop.py`, `test_mission.py`, `test_mission_closed_loop.py` (10 esquinas, 120 s, eventos `sign_window_entered`/`sign_window_left` antes de `finish_reached`), `test_mission_failsafe.py`, `test_ros2_mission.py`. Em `test_mission.py`, `test_finish_is_detected_inside_the_sign_window` passa a usar `sign_window_min_m` 0,3 (a chegada deixou de ser cruzada no meio da perna para (6; 4)).
- Mudei o `README.md` (limites do `/wheel_odom` e do detector) para os fatos medidos neste ciclo.

### 9.4 Problems encountered and fixed

- Edição em massa trocou `== 5` por `== 11` também em `test_a_failed_command_does_not_stop_the_remaining_lamps`; restaurado e conferido pela suíte.

### 9.5 Blocked or unresolved

- B4 reprova a verdade de campo (seção 8): `final_distance_m` 0,489 e 0,500 (limite 0,40) e erro de odometria 0,302 m em `corner_x3_y3` na execução 3 (limite 0,30). Pose real contra a odometria nas esquinas (execução 3, `d` = real − odom em x; y): perna leste da rua sul, de (−1,3; −1,1) a (5,7; −1,1): −0,038; −0,080, −0,040; −0,125, −0,043; −0,239. Na perna leste o yaw real é −0,023 rad, e a pose real fica 0,24 m ao sul da odometria em 7 m. Na chegada, odom (3,848; 4,000) e real (3,907; 3,839). A missão termina quando a odometria chega a 0,35 m da largada (`finish_radius_m`), e a pose real fica a 0,50 m. Não ajustei ganhos, tolerâncias, velocidades, `mission.json` nem a física.
- Execução 2 de B4: `link_lost` no `/odom` em `WAIT_TRAFFIC_LIGHT` com a primeira execução limpa (`pgrep` vazio). Não reexecutei.
- B5 não rodou.

### 9.6 Observations

- Com a primeira esquina a 2,5 m da largada e `sign_window_max_m` 2,5, a janela de placa abre no mesmo ciclo do verde.
- O desvio da pose real em relação à odometria nesta rota aparece como erro de rumo (yaw real −0,023 rad na perna leste), não como erro de escolha de saída (a ordem das esquinas confere); a causa na odometria não foi investigada: a rota D35 tem 10 esquinas contra 4 do Cycle 6, e o erro cresce monotonicamente até a 10ª esquina (0,29 a 0,30 m, no limite).
- O trace de pose da execução 1 está em `robocar/.colcon/log/pose_trace_20261204_023130.csv` e o da 3 em `pose_trace_20261204_023419.csv`, com os logs `mission_*` do mesmo carimbo.

### 9.7 Proposed next steps

- O planejador decide o que fazer com o desvio de yaw da odometria de rodas em rotas longas (limite de 0,40 m na chegada e de 0,30 m por esquina), e se `finish_radius_m` e a chegada continuam como estão.
- Depois da decisão, reexecutar B4 (3x) e B5.

### 9R. Report da rev. 2

#### 9R.1 Implemented

- `odom_track_width_m` (D36): campo novo e obrigatório (`gt=0`) do `VehicleConfig` em `src/robocar/settings.py`; `src/robocar/odometry.py` integra o rumo com ela (`odometry.py:63`); `tools/encoder_odom_node.py` herda isso pela `WheelOdometry` (saiu o atributo morto `_track_width_m`). `kinematics.py` e `gazebo_truth.py` não foram tocados e seguem na geométrica. `--check-config` imprime a linha `odom_track_width_m=... (bitola efetiva da odometria)` (`src/robocar/app.py`).
- `config/vehicle.json`: `odom_track_width_m` = 0,168, `todo` "calibrar na pista (docs/checklist-pista.md)". `config/vehicle_sim.json`: `odom_track_width_m` = 0,1791 (média de B7), `todo` com data, ferramenta e números. Nenhuma outra chave mudou (`git diff -U0` dos dois só mostra a chave nova).
- `tools/calibrate_odom_track.py` (nó `rclpy` importado dentro de `_run`; manobra, medição, ajuste e portões em funções puras; subcomandos `run`, `analyze`, `gate`) e `tools/calibrate_odom_track.sh` (Gazebo headless, mesmo `trap` e `pgrep` do roteiro da missão, `CALIB_START` e `CALIB_STEER` opcionais). `tests/test_calibrate_odom_track.py` (10 testes).
- B8: `tools/run_gazebo_mission.sh` só sobe os 3 `ros2 topic echo` de diagnóstico (`/cmd_vel`, `/odom`, `/wheel_odom`) com `--sigint-after`, e só imprime os `DIAG` que dependem deles nesse caso.
- Testes: `tests/test_odometry.py` (yaw segue a efetiva; `kinematics.py` e `gazebo_truth.py` não citam `odom_track_width_m`), `tests/test_encoder_odom_node.py` (efetiva no nó; os 2 testes que usavam a geométrica passam à efetiva), `tests/test_settings.py` (carrega nos dois JSONs; rejeita nula, 0, negativa e ausente), `tests/test_layout.py`. O teste de ida e volta da cinemática (`test_arc_yaw_rate_matches_v_tan_delta_over_wheelbase`) fixa a efetiva igual à geométrica, porque a cinemática é geométrica.
- `README.md`, `docs/checklist-pista.md` (item de calibração da bitola no carro real) e `docs/contrato-ros2.md` (uma frase na seção 7).

#### 9R.2 Verification results

- **B7, portões: PASSAM.** A manobra usa o esterço máximo (`max_steer_rad` = 0,5236, que é o que o `kp_yaw` satura nas curvas das esquinas) e a velocidade `corner_speed_m_s` = 0,29 m/s do `navigation.json`; retas a `cruise_speed_m_s` = 0,45 m/s; curvas com duração 1,2× a de 90° comandada (o Gazebo realiza ~82% do `ω` comandado), o que dá 87,4° a 89,0° por curva. Pose inicial `(7,5; −2,0)`, yaw 0, a leste da arena. Execuções de B7 (as preliminares estão em 9R.3):

  | Execução | b_left | b_right | b_eff | deriva (rad/m) | curvas |
  |---|---|---|---|---|---|
  | 1 (`calib_20261204_091550.log`) | 0,17980 | 0,17845 | 0,17912 | 0,00000 | 8 |
  | 2 (`calib_20261204_091745.log`) | 0,17975 | 0,17850 | 0,17912 | 0,00000 | 8 |

  `|b_left−b_right|/média` = 0,70% e 0,75% (< 2%); `b_eff` das 2 execuções difere 0,0000 (< 1%); deriva 0 (< 0,005); `b_eff` dentro de [0,143; 0,193]. Valor escrito: **0,1791** (média 0,17912, a 0,1 mm), contra 0,168 geométrico (+6,6%).
- **B7, esterço menor (diagnóstico, não grava nada):** `CALIB_STEER=0.40`: b_left 0,17433, b_right 0,17390, b_eff 0,17411; `CALIB_STEER=0.30`: b_left 0,17205, b_right 0,17176, b_eff 0,17190. A bitola efetiva cresce com o esterço (0,1719 a 0,30 rad, 0,1741 a 0,40 rad, 0,1791 a 0,5236 rad).
- **B8, causa e correção:** ver 9R.3 e 9R.6. Prova: 5 subidas seguidas sem `link_lost` com o roteiro corrigido (3 de B4 e 2 do modo curto `--max-duration-s 12`, que espera o verde e termina por tempo: `RESULT ... reason=aborted exit=3`).
- **B9:** testes acima; `grep`/teste de que `kinematics.py` e `gazebo_truth.py` só citam `track_width_rear_m`; `load_vehicle` rejeita a chave nula, 0, negativa e ausente.
- **B4: REPROVADO nas 3 execuções.** O roteiro dá `FINISHED corners=10 exit=0` e a ordem das esquinas em `corner_passed` é a da tabela D35, mas a verdade de campo falha (código 5). Com `odom_track_width_m` = 0,1791:

  | Execução | final_distance_m (≤ 0,40) | erro máx. por esquina (≤ 0,30) | folga mín. (> 0,02) | ordem |
  |---|---|---|---|---|
  | 1 | 6,105 | 7,934 m em `corner_x3_y3` | −0,385 | OK |
  | 2 | 6,096 | 7,930 m em `corner_x3_y3` | −0,390 | OK |
  | 3 | 6,097 | 7,929 m em `corner_x3_y3` | −0,390 | OK |

  Erro por esquina da execução 1 (m): 0,014; 0,206; 0,269; 0,268; 0,388; 0,840; 1,765; 6,615; 6,936; 7,934; FINISHED 6,358. As execuções 2 e 3 repetem esses valores a menos de 0,03 m nas 7 primeiras. A rev. 1 (0,168) deu 0,016/0,019; 0,064/0,065; 0,010/0,012; 0,022/0,022; 0,093/0,093; 0,135/0,138; 0,162/0,170; 0,253/0,266; 0,280/0,292; 0,290/0,302 e chegada a 0,489 e 0,500 m. Poses reais nas esquinas da execução 1 (x; y; yaw): `corner_x2_y3` (1,221; 4,000; 3,142), `corner_x2_y2` (1,208; 1,348; −1,482), `corner_x1_y2` (−0,539; 1,106; 3,141), `corner_x0_y2` (−5,528; 1,129; 3,137), `corner_x0_y1` (−5,613; −0,824; −1,484); as execuções 2 e 3 dão os mesmos valores a menos de 0,01 m e 0,002 rad. RTF 0,81. `pgrep -a "gz|ros2|parameter_bridge|encoder_odom"` vazio depois de cada uma e `DIAG leftover_processes: none`.
- **B5:** não executado (parada pela seção 8R).
- **B6 / seção 7:** suíte `640 passed, 5 skipped` em 40,08 s, 0 `xfail`; `ruff check src tests tools --no-cache` limpo; `--mode mock --time sim` dá `corners=10 exit=0`; `--check-config` dos 4 modos dá `CONFIG OK` (a linha `odom_track_width_m=` sai com 0,1791 em `mock` e `gazebo` e 0,168 em `esp32` e `ros2`); `git diff --quiet` dos arquivos de 7R imprime `intactos`; o `git diff` dos `vehicle*.json` só mostra a chave `odom_track_width_m`; `sim/robot_description`, `launch`, `trekking.sdf`, `mission.json`, `vision.json`, `bridge.json`, `gazebo.json`, `signs/` e `kinematics.py` sem diferença; firmware sem mudança; pesos não tocados.

#### 9R.3 Deviations from the plan

- **Pose da calibração fora da arena.** Não há trecho da arena livre de quarteirões, meio-fios e rotatória para 4+4 curvas de 90° com retas de 1 m: as ruas têm 0,8 a 1 m de largura. Pus o carro em `(7,5; −2,0)`, yaw 0, a leste da arena (x > 6,5). O chão do Gazebo é um único plano (`ground_plane`, atrito padrão): o asfalto, os quarteirões e o meio-fio de 2 cm só existem no visual e em `col_*`, e a manobra de ~4 m a leste não encosta em nada. Não foi feita uma volta completa no lugar.
- **Duração das curvas × 1,2** (`--turn-scale`, padrão 1,2): na execução preliminar (esterço máximo, escala 1,0, `calib_20261204_091118.log`) o giro real saía em ~74° (1,25 a 1,30 rad) por o Gazebo realizar ~82% do `ω` comandado; com a escala ficou em 87,4° a 89,0°. Essa execução preliminar deu b_left 0,17917, b_right 0,17785, b_eff 0,17851 e uma segunda, já com a escala, b_eff 0,17938 (`calib_20261204_091342.log`); nenhuma das duas entra nas 2 execuções de B7.
- **`b_eff`** é `Σ|Δs_R−Δs_L| / Σ|Δθ_real|` sobre as 8 curvas (a soma com sinal se anularia); `b_left` e `b_right` são as razões das somas com sinal por lado.
- **Mock não foi alterado.** O `MockEsp32Device` gera ticks com a bitola geométrica e a odometria da missão agora usa a efetiva do `vehicle_sim.json` (0,1791): no `mock` a odometria sub-registra o giro em ~6%. O `mock` fecha o laço na própria odometria e não tem pose real, então `corners=10 exit=0` não muda; não mexi em `mock_esp32.py`, que não está no escopo.
- **B8 mexeu em `tools/run_gazebo_mission.sh`** (previsto em 0.2): os `echo` de diagnóstico só sobem com `--sigint-after`. Os `DIAG last_cmd_vel`, `odom_last_twist_linear_x`, `wheel_odom_last_twist_linear_x` e os de depois do aborto só saem com `--sigint-after`.
- `tools/calibrate_odom_track.py` ganhou `--steer-rad` e `calibrate_odom_track.sh` a variável `CALIB_STEER` (não previstos) para o diagnóstico de esterço menor.

#### 9R.4 Problems encountered and fixed

- `test_arc_yaw_rate_matches_v_tan_delta_over_wheelbase` quebrou com a bitola efetiva ≠ geométrica (a cinemática é geométrica); o teste fixa a efetiva igual à geométrica, que é o que a ida e volta cinemática exige.
- O `ruff` pegou 5 avisos nos arquivos novos (C402 e S110/BLE001); corrigidos.
- `pgrep` do `cleanup` e `DIAG leftover_processes` listaram o próprio shell do agente nas execuções em que o texto do comando continha `encoder_odom`; é falso positivo do padrão `.*encoder_odom`, e o `pgrep` à parte deu vazio.

#### 9R.5 Blocked or unresolved

- **B4 reprova com o valor calibrado (condição de 8R).** Pior que a rev. 1: a pose real termina a 6,1 m da largada e o erro por esquina passa de 0,30 m já na 5ª esquina. A causa está na própria calibração: a bitola efetiva medida a esterço máximo (0,1791 m) não vale para as curvas da missão. Depois da 1ª curva (yaw esperado −π/2), o rumo real nas execuções 1 a 3 é −1,482 rad, isto é, o carro girou 0,089 rad (5,7%) mais do que a odometria com 0,1791 acredita; isso corresponde a uma bitola efetiva de cerca de 0,169 m nas curvas da missão (estimativa pelo rumo real, não medida por B7). O esterço da missão cai conforme o erro de rumo fecha (`kp_yaw` × erro, saturado em 0,5236 só nos primeiros ~36° do erro), e a bitola efetiva medida cresce com o esterço (0,1719 m a 0,30 rad, 0,1741 m a 0,40 rad, 0,1791 m a 0,5236 rad). A 5.4 pede os valores "do guiamento nas esquinas", e usei o esterço saturado. Não regravei `vehicle_sim.json`, não ajustei nada e não executei B5.
- O valor 0,1791 que B7 mandou gravar continua em `config/vehicle_sim.json`; a rev. 1 (0,168) dava 0,49 a 0,50 m na chegada.

#### 9R.6 Observations

- **B8, medições.** Nas subidas do roteiro até o verde com os 3 `echo` ligados, `link_lost` em 7 de 14 (3 execuções: 1/3, 3/6, 3/5), todas em `WAIT_TRAFFIC_LIGHT` entre 1,2 e 6,1 s de tempo simulado, com `/odom parado há` 0,253 a 0,313 s. Sem nenhum `echo`: 0 de 6. Sem o `echo` do `/wheel_odom` e com os outros 2: 1 de 8. Os 3 `echo` com `--qos-reliability best_effort`: 1 de 6. Com o roteiro corrigido: 0 de 5 (3 de B4 e 2 curtas). Intervalos medidos por um subscritor `best_effort` à parte e dentro da CLI: nas execuções boas, o maior intervalo de chegada do `/joint_states` é 0,10 s de parede e 0,005 s de simulação, e o do `/wheel_odom` 0,13 s de parede e 0,02 s de simulação, na janela de 12 s de simulação até depois do verde. Nas execuções com `link_lost` (8 com subscritor à parte; as de `best_effort` entram), em 6 o `/wheel_odom` chega com intervalo de simulação de 0,106 a 0,277 s (0,223 s e 0,277 s nas maiores; os de parede são de 0,13 a 0,36 s), enquanto o `/joint_states` do mesmo subscritor não tem intervalo de simulação acima de 0,17 s; em 2 (carimbos 093020 e 093236) o subscritor à parte não viu intervalo acima de 0,13 s de parede. Dentro da CLI de uma execução com falha, o callback do `/wheel_odom` ficou 0,347 s de parede sem chamar (e o relógio visto andou 0,329 s) com o `/clock` chegando sem interrupção e com stamps consecutivos (0,020 s) no `/wheel_odom` depois do buraco; o callback do nó de encoders, numa execução instrumentada, não tem intervalo de entrada acima de 0,13 s de parede e leva 0,0 ms por mensagem. Há também uma parada de ~0,34 s de parede em `/clock`, `/joint_states` e `/wheel_odom` quando o semáforo acende o vermelho (`red_at_s` = 2,0 s, `gz service set_pose` da lâmpada), com salto de relógio de 0,10 a 0,15 s de simulação nas execuções em que apareceu (abaixo do `link_timeout_s`).
  Conclusão: o atraso de entrega do `/wheel_odom` à CLI na largada acontece fora do nó (a publicação e as juntas seguem contínuas), e a taxa de falha acompanha o número de processos `ros2 topic echo` do roteiro. O mecanismo exato dentro do DDS não foi isolado. Uma execução instrumentada (3 `echo` ligados, 1 de 5) terminou em `camera_stale` por 0,505 s em um trecho com tempo simulado a ~0,2 do tempo real; é do mesmo tipo (atraso de entrega, aqui da câmera), e não aconteceu depois da correção.
- O valor de `b_eff` do carro simulado depende do esterço (0,1719 m, 0,1741 m e 0,1791 m a 0,30, 0,40 e 0,5236 rad), e a deriva nas retas é 0 (o plugin anda reto exatamente), então a 5.4, com uma única constante, só pode acertar a média das curvas da missão se o esterço dela for o das curvas da missão.
- O trace de pose, o log da missão e os CSV das 3 execuções de B4 estão em `robocar/.colcon/log/` (carimbos 20261204_094942, 095156, 095431); os da calibração, em `calib_*_20261204_091550.*` e `calib_*_20261204_091745.*`.

#### 9R.7 Proposed next steps

- O planejador decide como calibrar a constante: pelo esterço médio das curvas da missão (a medida a 0,30 rad dá 0,1719 m e a estimativa pelo rumo real da missão dá ~0,169 m), ou por uma manobra que reproduza o perfil de esterço do guiamento (curva de 90° com o `CircuitNavigator` em malha fechada), ou por corrigir a odometria em função do esterço.
- Decidir se `link_lost` na largada deve virar item de robustez do transporte (a CLI lê o `/wheel_odom` com QoS `best_effort`, o nó o publica `reliable`) em vez de depender de menos processos de diagnóstico no roteiro.
- Depois da decisão, reexecutar B4 (3x) e B5.

### 9R3. Report da rev. 3

<Written by the coder.>

### 9R3. Report da rev. 3

#### 9R3.1 Implemented

- `vehicle_sim.json` voltou a 0,168 antes de medir (C1) e, depois dos portões, recebeu `odom_track_width_m` = **0,1662** com `todo` (data, ferramenta, método "perfil da missão", números). O `git diff -U0` do arquivo só mostra a chave.
- `tools/calibrate_odom_track.py`: subcomandos `record` (gravador passivo de `/joint_states`, só assina), `analyze-mission` (janelas de curva pelo rumo real, `CALIBM ...` e CSV por curva) e `gate-mission` (portão de C1). O esterço fixo da rev. 2 (`run`/`analyze`/`gate`) continua como diagnóstico. `tools/run_gazebo_mission.sh` ganhou `--record-joints ARQ.csv`. Testes novos em `tests/test_calibrate_odom_track.py` (14 no total): janelas de curva (inclusive na virada de ±π e desvio que volta ao mesmo cardeal), `b_i` mín./máx./à direita, portões.
- C2: `MockEsp32Device` gera a diferença de ticks entre as rodas com `odom_track_width_m` (`dataclasses.replace(vehicle, track_width_rear_m=vehicle.odom_track_width_m)` só para a física do mock; `kinematics.py` intacto). Teste em `tests/test_mock_esp32.py`: com a efetiva 10% abaixo da geométrica, o yaw da `WheelOdometry` fica a 3% do `v·tan(δ)/L·t`.
- C4: `docs/checklist-pista.md` calibra no perfil de curva do percurso (esterço fixo como checagem opcional); `README.md` descreve `--record-joints` e `analyze-mission`.

#### 9R3.2 Verification results

- **C1: portão passa.** Critério da janela de curva: começa na última amostra em que o rumo real está a menos de 0,02 rad do cardeal da reta e termina na primeira a menos de 0,02 rad do cardeal seguinte (ou 2 s depois de chegar a 0,087 rad dele); `b_i = |Δs_R − Δs_L| / |Δθ_real|`. A rota tem 6 curvas (esquinas 1, 2, 4, 5, 8 e 10; as outras 4 esquinas seguem em frente) e não 10: 5 à esquerda e 1 à direita. Duas missões `--signs scripted` com 0,168 (só calibração; `FINISHED corners=10`, `final_distance_m` 0,498 e 0,490 como na rev. 1):

  | Execução | b_eff | b_i mín. | b_i máx. | curva à direita | curvas |
  |---|---|---|---|---|---|
  | 1 (`calibm_20261204_100657.log`) | 0,16616 | 0,16382 | 0,16976 | 0,16976 | 6 |
  | 2 (`calibm_20261204_100928.log`) | 0,16620 | 0,16365 | 0,16965 | 0,16965 | 6 |

  `b_i` por curva (exec. 1): 0,16689; 0,16976 (direita); 0,16640; 0,16554; 0,16454; 0,16382. Exec. 2: 0,16719; 0,16965 (direita); 0,16689; 0,16528; 0,16455; 0,16365. As 2 `b_eff` diferem 0,02% (< 1%) e estão em [0,160; 0,180]. Valor gravado: média 0,16618, a 0,1 mm = **0,1662**. Giro real por curva 87,8° a 88,5°.
- **C2:** suíte `645 passed, 5 skipped`; o `--mode mock --time sim` dá `corners=10 exit=0`.
- **C3, B4: REPROVADO** (2 execuções com falha da verdade de campo; a 3ª foi interrompida por `link_lost`, ver abaixo). Com 0,1662, `FINISHED corners=10 exit=0` e ordem das esquinas igual à da tabela nas execuções 1 e 2:

  | Execução | final_distance_m (≤ 0,40) | erro máx. por esquina (≤ 0,30) | folga mín. (> 0,02) |
  |---|---|---|---|
  | 1 | 5,993 | 7,073 m em `corner_x3_y3` | −0,077 |
  | 2 | 6,003 | 7,082 m em `corner_x3_y3` | −0,078 |
  | 3 | sem verdade de campo (`FAILSAFE link_lost`, `corners=7`) | | |

  Erro por esquina (m), da 1ª à 10ª e chegada:

  | Revisão | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | chegada |
  |---|---|---|---|---|---|---|---|---|---|---|---|
  | rev. 1 (0,168, exec. 1) | 0,016 | 0,064 | 0,010 | 0,022 | 0,093 | 0,135 | 0,162 | 0,253 | 0,280 | 0,290 | 0,202 (final 0,489) |
  | rev. 2 (0,1791, exec. 1) | 0,014 | 0,206 | 0,269 | 0,268 | 0,388 | 0,840 | 1,765 | 6,615 | 6,936 | 7,934 | 6,358 (final 6,105) |
  | rev. 3 (0,1662, exec. 1) | 0,015 | 0,099 | 0,052 | 0,056 | 0,159 | 0,295 | 0,418 | 4,430 | 5,263 | 7,073 | 6,128 (final 5,993) |
  | rev. 3 (0,1662, exec. 2) | 0,018 | 0,096 | 0,052 | 0,058 | 0,159 | 0,296 | 0,408 | 4,427 | 5,267 | 7,082 | 6,139 (final 6,003) |

  Poses reais nas esquinas (exec. 1; x; y; yaw): `corner_x2_y3` (1,220; 4,000; 3,142), `corner_x2_y2` (0,912; 1,349; −1,597), `corner_x1_y2` (−0,848; 1,114; 3,140), `corner_x0_y2` (−5,848; 1,130; 3,139), `corner_x0_y1` (−6,143; −0,825; −1,598), `corner_x1_y1` (−1,401; −1,318; −0,055). A exec. 2 repete a menos de 0,006 m. RTF das execuções 1 e 2: 0,76 e 0,78. Execução 3: `link_lost` de 3,18 s reais (`link_timeout_real_s` 2,0) em t_s 68,7, RTF 0,085 (808 s reais para 68,6 s simulados).
- **B5:** não executado (parada de 8R).
- **Suíte/ruff:** `645 passed, 5 skipped` em 40,08 s (84,68 s na última passagem, com a máquina carregada, ver Observations); `ruff check src tests tools --no-cache` limpo; `--check-config` dos 4 modos `CONFIG OK` (`odom_track_width_m=0,1662` em `mock` e `gazebo`, 0,168 em `esp32` e `ros2`); `git diff --quiet` dos arquivos de 7R: `intactos`.

#### 9R3.3 Deviations from the plan

- "10 curvas" virou 6 janelas (a rota só curva em 6 das 10 esquinas). O critério de janela é por rumo real cardeal a cardeal, o que exclui a rampa de entrada da curva e as correções de rumo nas retas; não conferi se isso explica a diferença para o resultado da missão (ver 9R3.5).
- Execução 3 de B4 interrompida: ao terminar, um `pgrep` encontrou um `tools/run_gazebo_mission.sh --signs scripted --gui` que não é meu (pai PID 90513, iniciado depois das minhas execuções 1 e 2), com `gz sim` e um `gz topic` de pose no ar. Não o encerrei. Ele explica a carga da máquina (load 5,2) e o RTF 0,085 da execução 3; um simulador de outra execução na mesma rede de `gz-transport` pode ter cruzado tópicos com a minha execução 3. As execuções 1 e 2 (RTF ~0,77, `pgrep` vazio ao fim) não mostram esse efeito.

#### 9R3.4 Problems encountered and fixed

- Nenhum além do `ruff` (S110/BLE001 no gravador), corrigido.

#### 9R3.5 Blocked or unresolved

- **B4 reprova também com 0,1662 (8R).** O erro por esquina melhora em relação à rev. 2 e piora em relação à rev. 1 desde a 2ª esquina (0,099 contra 0,064), passa de 0,30 m na 7ª (0,41), e a partir da 8ª o carro sai da rota (4,4 m, folga −0,08 m). Rumo real depois da 1ª curva (esperado −π/2 = −1,571): −1,482 com 0,1791 (rev. 2), −1,597 com 0,1662 (rev. 3): 0,089 rad a mais e 0,026 rad a menos que 90°. Interpolando linearmente, o rumo da 1ª curva fecha em ~0,169 m, não em 0,1662 m. O valor medido pelas curvas isoladas (cardeal a cardeal) não é o que zera o rumo na missão; as retas entre as curvas (correção de rumo, esterço pequeno, `b` perto de 0,168 a 0,172 pela varredura da rev. 2) também integram o rumo e não entram em `b_i`.
- O `vehicle_sim.json` fica com 0,1662, que o portão de C1 mandou gravar.
- B5 não rodou.

#### 9R3.6 Observations

- A varredura de esterço fixo da rev. 2 (0,30 rad: 0,1719; 0,40: 0,1741; 0,5236: 0,1791) e as curvas da missão (0,1637 a 0,1698) dão bitolas efetivas que se afastam da geométrica 0,168 em sentidos opostos, o que sugere um efeito de transiente (rampa de esterço/aceleração) e não só um valor constante por esterço.
- Um critério alternativo de calibração de rumo que cabe no código: ajustar a bitola que zera o `Δθ` acumulado da odometria contra o real ao longo da rota inteira (não por curva); não implementei.
- A suíte levou 84,68 s na última passagem (limite 75 s) com a execução `--gui` de terceiros competindo por CPU; as passagens anteriores deram 40,08 s.
- Arquivos: `robocar/.colcon/log/mission_joints_c1_{1,2}.csv`, `calibm_turns_*.csv`, `calibm_*.log` e `pose_trace_20261204_{100657,100928,101308,101528,101752}.csv` com os `mission_*.log`.

#### 9R3.7 Proposed next steps

- O planejador decide entre (a) calibrar contra o rumo acumulado da rota inteira (uma única constante que zera o erro de rumo ao fim de uma volta), (b) incluir as retas e a rampa no `b_eff` (janela de curva a curva incluindo as correções), (c) tornar a odometria dependente do esterço. O ponto de partida é ~0,169 m (zera o rumo da 1ª curva).
- Reexecutar B4 (3x) e B5 só com a máquina livre (sem outra execução do Gazebo no ar).

### 9R4. Report da rev. 4

<Written by the coder.>

### 9R4. Report da rev. 4

#### 9R4.1 Implemented

- D1: `config/mission.json` `finish_radius_m` 0,35 → 0,18 (só essa linha). `tests/test_settings.py` (valor) e `tests/test_mission.py`: o teste `test_finish_is_detected_inside_the_sign_window` virou `test_finish_is_detected_after_the_sign_window_closes`, porque com `finish_radius_m` 0,18 e `sign_window_min_m` acima da tolerância de chegada (0,18) a chegada deixou de poder cair dentro da janela de placa; agora confere `finish_reached` vindo de `NAVIGATE_TO_WAYPOINT`.
- D2: `config/vehicle_sim.json` `odom_track_width_m` = 0,169, com o `todo` pedido. `docs/checklist-pista.md`: a calibração final se confere pela volta inteira.
- D3: `sim/trekking_gazebo/launch/spawn_robot.launch.py` ganhou o argumento `gui_render_engine` (padrão `ogre2`) no `--render-engine` da interface; `tools/run_gazebo_mission.sh` aceita `--gui-engine ogre|ogre2` (padrão `ogre2`, valida o valor) e repassa. README: opção na tabela e o comando para assistir.

#### 9R4.2 Verification results

- **D3:** com nenhum `gz sim` de outra pessoa no ar, subi o launch com `headless:=false gui_render_engine:=ogre2` (mundo `trekking_mission.sdf`): `gz sim -r -v4 --render-engine ogre2`, `gz sim gui` vivo aos 24 s, 0 linhas com `error`/`fail` no log, plugin `gz-rendering-ogre2` carregado na interface e no servidor; encerrado em seguida (`pgrep` vazio).
- **B4: PASSA nas 3 execuções** (`--signs scripted`, `pgrep` vazio ao fim de cada, sem `gz sim` alheio no ar antes de cada uma, RTF 0,72 a 0,76, sem `link_lost`):

  | Execução | resultado | final_distance_m (≤ 0,40) | erro máx. por esquina (≤ 0,30) | folga mín. (> 0,02) | ordem |
  |---|---|---|---|---|---|
  | 1 | FINISHED corners=10 exit=0 | 0,207 | 0,071 m | 0,233 | = D35 |
  | 2 | FINISHED corners=10 exit=0 | 0,210 | 0,073 m | 0,234 | = D35 |
  | 3 | FINISHED corners=10 exit=0 | 0,212 | 0,075 m | 0,235 | = D35 |

  Erro por esquina da execução 1 (m): 0,014; 0,049; 0,019; 0,026; 0,061; 0,069; 0,067; 0,070; 0,069; 0,071; chegada 0,046. Rev. 1 (0,168, `finish_radius_m` 0,35): máximo 0,290 a 0,302 m e chegada a 0,489 e 0,500 m. Ordem em `corner_passed`: x2_y3, x2_y2, x1_y2, x0_y2, x0_y1, x1_y1, x2_y1, x3_y1, x3_y2, x3_y3.
- **B5: FALHOU por leitura de placa (D22), 1 execução** (`--signs detector`; `FAILSAFE reason=sign_timeout elapsed_s=86,16 corners=8 exit=1`, sem verdade de campo porque a missão não terminou; RTF 0,70). Placas confirmadas contra a tabela D35:

  | # | Esquina | D35 | `sign_confirmed` | best_score | depth_m |
  |---|---|---|---|---|---|
  | 1 | x2_y3 | no_straight | no_straight | 0,960 | 1,284 |
  | 2 | x2_y2 | right | right | 0,938 | 2,313 |
  | 3 | x1_y2 | straight | straight | 0,961 | 1,463 |
  | 4 | x0_y2 | left | left | 0,971 | 1,704 |
  | 5 | x0_y1 | no_straight | no_straight | 0,959 | 1,590 |
  | 6 | x1_y1 | no_right | sem leitura na janela (`sign_window_left`); em `CORNER_WAIT_SIGN` confirmou **no_left** | 0,932 | 2,419 |
  | 7 | x2_y1 | no_left | no_left | 0,939 | 1,943 |
  | 8 | x3_y1 | left | left | 0,972 | 2,358 |
  | 9 | x3_y2 | straight | nenhuma: `sign_timeout` ("sem placa confirmada há 5,004 s") em t_s 95,116 | | |
  | 10 | x3_y3 | left | não chegou | | |

  Leitura certa em 7 das 9 esquinas alcançadas. Na esquina 6 a leitura (no_left) é a da placa da esquina seguinte (x2_y1, `no_left`), vista de 2,4 m, e o carro saiu pela mesma saída (reto) que o `no_right` daria; na 9, o detector não confirmou a `straight` a tempo. Não ajustei `mission.json`, `vision.json` nem pesos. Ordem das 8 esquinas passadas igual à da tabela. `DIAG leftover_processes: none`.
- **Suíte/ruff:** `645 passed, 5 skipped` em 43,64 s, 0 `xfail`; `ruff check src tests tools --no-cache` limpo; `--mode mock --time sim` dá `corners=10 exit=0`; `--check-config` dos 4 modos `CONFIG OK` (`odom_track_width_m` 0,169 em `mock` e `gazebo`, 0,168 em `esp32` e `ros2`); `git diff --quiet` de `sim/robot_description`, `trekking.sdf`, `vision.json`, `bridge.json`, `gazebo.json`, `signs/` e `kinematics.py`: `intactos` (o `launch`, o `mission.json` e o `vehicle_sim.json` mudaram por D1 a D3).

#### 9R4.3 Deviations from the plan

- O teste de chegada dentro da janela de placa foi reescrito (ver 9R4.1), o que o plano não previa.
- B5 só rodou 1 vez: a falha é de leitura (D22), não um motivo alheio à visão.

#### 9R4.4 Problems encountered and fixed

- Nenhum.

#### 9R4.5 Blocked or unresolved

- B5 não termina com `FINISHED`: placas 6 (`no_right`, lida como `no_left` fora da janela) e 9 (`straight`, não lida) falharam com o detector real. Registrado como D22.

#### 9R4.6 Observations

- Com `finish_radius_m` 0,18 a chegada acontece a 0,21 m da largada pela pose real (0,046 m pela odometria) e a odometria erra no máximo 0,075 m em 34 m, longe do limite de 0,30 m.
- A execução de B5 largou a ~18 s de simulação (o semáforo e a câmera demoraram mais que nas de B4) e as placas confirmadas têm `depth_m` de 1,28 a 2,42 m.
- Arquivos: logs, `pose_trace_*` e `mission_*` em `robocar/.colcon/log/` (B4: carimbos 10:49 a 10:54; B5: 10:55).

#### 9R4.7 Proposed next steps

- Decidir se as 2 falhas de leitura do detector (placas `no_right` na esquina 6 e `straight` na 9) viram trabalho de visão ou de janela de placa, já que `mission.json` e `vision.json` ficaram intactos.

### 9R5. Report da rev. 5

#### 9R5.1 Implemented

- E2: `src/robocar/mission/perception.py`: `DetectorProcessor.process` passa a escolher, entre as detecções aceitas (score ≥ `confidence`, centro dentro da ROI), a placa **mais próxima pela profundidade mediana** (`median_depth_m` sobre a caixa); sem profundidade usa a maior área da caixa; empate pelo maior score (D37). Devolve um `SignObservation` "accepted" com a rota da escolhida, no lugar do "ambiguous" do `detect`. `signs/**` não foi tocado.
- Testes: 5 novos em `tests/test_perception.py` (a mais próxima vence mesmo com score menor e não é ambígua; sem profundidade vence a maior caixa; abaixo do limiar não é candidata; profundidades iguais, vence o maior score; detecção única como antes).

#### 9R5.2 Verification results

- **E1 (hipótese CONFIRMADA)**, quadros por `set_pose` (cantos 6 e 9, 3 poses cada), todas as detecções do modelo (limiar 0,4, ROI x≥0,5, y≤0,75):

  | Pose | detecção | score | profundidade (m) | `detect` |
  |---|---|---|---|---|
  | canto 6, x=-1,8 | no_right / no_left / no_left | 0,966 / 0,675 / 0,012 | 0,96 / 2,96 / 7,96 | ambiguous |
  | canto 6, x=-2,5 | no_right / no_left | 0,956 / 0,795 | 1,66 / 3,66 | ambiguous |
  | canto 6, x=-3,5 | no_right / no_left | 0,868 / 0,528 | 2,66 / 4,66 | ambiguous |
  | canto 9, y=-0,6 | straight / left | 0,928 / 0,293 | 1,86 / 4,76 | accepted (straight) |
  | canto 9, y=0,0 | straight / left | 0,967 / 0,579 | 1,26 / 4,16 | ambiguous |
  | canto 9, y=0,5 | straight / left | 0,973 / 0,486 | 0,76 / 3,66 | ambiguous |

  A placa da esquina seguinte, colinear atrás, pontua ≥ 0,4 na maioria dos quadros e o `detect` devolve "ambiguous" (rota None); a mais próxima é sempre a placa certa. Com E2 os 6 quadros dão a rota e a profundidade certas.
- **E3:** não acionado (a janela da esquina 9 não fechou cedo).
- **B5 (`--signs detector`), execução 1:** `RESULT state=FINISHED reason=- elapsed_s=93.91 corners=10 exit=0`, RTF 0,733, verdade de campo OK: `final_distance_m` 0,204 (≤ 0,40), folga mín. 0,231 (> 0,02), erro por esquina (m) 0,013; 0,047; 0,021; 0,023; 0,056; 0,063; 0,066; 0,071; 0,066; 0,059 (≤ 0,30), chegada 0,039.

  | # | Esquina | D35 | `sign_confirmed` | best_score | depth_m |
  |---|---|---|---|---|---|
  | 1 | x2_y3 | no_straight | no_straight | 0,950 | 1,958 |
  | 2 | x2_y2 | right | right | 0,927 | 2,319 |
  | 3 | x1_y2 | straight | straight | 0,956 | 1,475 |
  | 4 | x0_y2 | left | left | 0,964 | 2,194 |
  | 5 | x0_y1 | no_straight | no_straight | 0,958 | 1,483 |
  | 6 | x1_y1 | no_right | no_right | 0,939 | 2,298 |
  | 7 | x2_y1 | no_left | no_left | 0,937 | 2,080 |
  | 8 | x3_y1 | left | left | 0,962 | 2,290 |
  | 9 | x3_y2 | straight | straight | 0,958 | 1,524 |
  | 10 | x3_y3 | left | left | 0,966 | 2,270 |

- **B5, repetibilidade (execuções 2 e 3, pedido do coordenador; `--signs detector`, sem `gz sim` alheio no ar antes de cada uma, `ros2 daemon stop` antes, `pgrep` vazio ao fim):** as 3 execuções de B5 passam, as 10 rotas confirmadas são iguais a D35 em todas (nenhuma esquina diverge).

  | Execução | RESULT | RTF | final_distance_m (≤ 0,40) | folga mín. (> 0,02) | erro máx. por esquina (≤ 0,30) | verdade de campo | esquinas ≠ D35 |
  |---|---|---|---|---|---|---|---|
  | 1 | FINISHED corners=10 exit=0, elapsed_s 93,91 | 0,733 | 0,204 | 0,231 | 0,071 | OK | nenhuma |
  | 2 | FINISHED corners=10 exit=0, elapsed_s 93,89 | 0,738 | 0,206 | 0,232 | 0,070 | OK | nenhuma |
  | 3 | FINISHED corners=10 exit=0, elapsed_s 93,88 | 0,721 | 0,207 | 0,232 | 0,070 | OK | nenhuma |

  `best_score` confirmados de 0,927 a 0,972 e `depth_m` de 1,42 a 2,36 m nas 3 execuções (execução 2: x2_y3 1,911 m, x3_y2 1,436 m; execução 3: x2_y3 1,825 m, x1_y2 1,420 m).
- **B4 de regressão (`--signs scripted`):** `RESULT state=FINISHED reason=- elapsed_s=93.88 corners=10 exit=0`, RTF 0,747, `final_distance_m` 0,206, folga mín. 0,234, verdade de campo OK, ordem = D35.
- Antes de cada execução não havia `gz sim` alheio no ar; `ros2 daemon stop` antes; `pgrep -a "gz|ros2|parameter_bridge|encoder_odom"` vazio ao fim.
- **Suíte/ruff:** `650 passed, 5 skipped` em 42,91 s; `ruff check src tests tools --no-cache` limpo; `--mode mock --time sim` dá `corners=10 exit=0` (FINISHED). `signs/**`, `vision.json` e `mission.json` (exceto o `finish_radius_m` 0,18 da rev. 4) e os demais protegidos sem alteração na rev. 5.

#### 9R5.3 Deviations from the plan

- B5 rodou 1 vez no pedido original (passou) e mais 2 vezes a pedido do coordenador para repetibilidade (passaram).

#### 9R5.4 Problems encountered and fixed

- Nenhum.

#### 9R5.5 Blocked or unresolved

- None

#### 9R5.6 Observations

- Em B5 as profundidades confirmadas ficam entre 1,48 e 2,32 m; a escolha pela mais próxima não depende do score, então uma placa distante com score alto não vence uma próxima com score menor.
- Repetibilidade de B5 medida em 3 execuções: todas FINISHED, sem divergência de rota.
- Logs, `pose_trace_*` e `mission_*` em `robocar/.colcon/log/`.

#### 9R5.7 Proposed next steps

- O ensaio em pista real conforme `docs/checklist-pista.md`.

#### 9R5.8 Nota: remoção dos marcadores amarelos de waypoint (aprovada pelo humano)

- `sim/trekking_gazebo/worlds/trekking.sdf`: removidos os 6 visuais `wp_esquina_1` a `wp_esquina_6` e o comentário (32 linhas, só remoção; `faixa_largada_chegada` mantida). `trekking_mission.sdf` regenerado por `python -m robocar.gazebo_harness generate-world` (também só -32 linhas). `gz sdf -k` dá "Valid." nos dois.
- Suíte `650 passed, 5 skipped`; ruff limpo. B5 (1 volta, `--signs detector`): `RESULT state=FINISHED reason=- elapsed_s=93.89 corners=10 exit=0`, RTF 0,762, verdade de campo OK (final 0,203 m, folga mín. 0,234 m, erro máx. por esquina 0,071 m), as 10 rotas confirmadas = D35; `pgrep` vazio.

#### 9R5.9 Nota: pareamento cor/profundidade por stamp (bug do `--gui` com `--signs detector`) e verificação BLOQUEADA

- Implementado: `ImageBuffer` em `src/robocar/bridge/ros2.py` (últimas 10 imagens de cor e de profundidade por `stamp_s`); `RclpyTransport.wait_for_images` espera um stamp > `after_stamp_s` presente nos dois buffers (mesma regra de stamp exato e mesmos tempos limite) e `latest_images(require_depth)` devolve o par mais novo (`bridge/gazebo.py` e `camera/gazebo.py` passam `enable_depth`). 4 testes sem ROS em `tests/test_ros2_backend.py` (chegada fora de ordem dá o par t e depois t+1; sem stamp comum não há par; só cor; descarte). Suíte `654 passed, 5 skipped`; ruff limpo.
- O pareamento funciona ao vivo: com depuração temporária (removida), as leituras da câmera saem com cor e profundidade de mesmo stamp a cada ~33 ms simulados, também com `--gui`.
- **Verificação: 5 de 5 execuções falharam com `sign_timeout` na esquina 1** (GUI ×3, headless ×2; RTF 0,55 a 0,80), todas com `pgrep` vazio: `FAILSAFE reason=sign_timeout elapsed_s` 20,04 / 20,20 / 20,25 (GUI) e 20,44 / 20,39 (headless), `corners=0`, sem verdade de campo. Uma execução headless com `IMAGE_BUFFER_SIZE=1` (comportamento antigo) passou (FINISHED corners=10) por margem mínima.
- Causa da falha restante (medida): o detector entrega 1 leitura a cada ~1,1 s reais (≈ 0,6 s simulados; sozinho ele leva 0,09 s por quadro), então não cabem 3 votos em `sign_vote_window_s` = 1,0 s simulado (votos medidos nos instantes 15,25, 15,71, 16,34, 16,90, 17,52, 18,12 s). Na hora das execuções a máquina estava sob pressão de memória/E/S (PSI de E/S ~86 a 98 %, swap 2,7 GB usado, load 5 a 7; Chrome e o app do Claude fora do projeto), o que não havia nas execuções B5 anteriores (confirmação em ~2,1 s simulados).
- Não alterei `mission.json`, `vision.json`, `signs/**` nem o número de threads do detector. Decisão pendente do coordenador: repetir quando a máquina estiver livre, ou aliviar a carga do detector (por exemplo limitar as threads do torch ao lado do Gazebo) ou ampliar `sign_vote_window_s`.

#### 9R5.10 Nota: D38 (`sign_vote_window_s` 2,0 e log de voto) e verificação PARADA

- `config/mission.json`: `sign_vote_window_s` 1,0 → 2,0 (só essa chave; `sign_confirm_count` 3). Nenhum teste fixava 1,0. `mission/manager.py`: linha `LOGGER.debug("sign_vote stamp_s=... reason=... route=... score=... depth_m=...")` por voto (só com `--log-level DEBUG`); o teste "uma linha por evento, nada por ciclo" passou a rodar em INFO e há um teste novo para a linha de DEBUG. Pareamento por stamp mantido. Suíte `655 passed, 5 skipped`, ruff limpo.
- Verificação parada na 1ª volta com problema (a regra era parar e reportar), então as 2 voltas headless não rodaram. `pgrep` vazio ao fim das voltas feitas.
  - GUI 1: `RESULT state=FINISHED reason=- elapsed_s=119.17 corners=14 exit=0`, RTF 0,378, verdade de campo OK (final 0,209 m, folga 0,239 m, erro máx. 0,077 m), **mas com leitura errada na esquina 3**: `corner_x1_y2 route=no_left votes=3 best_score=0.632 depth_m=0.315` (D35: straight), 0,74 s simulados após `sign_window_entered` (carro em x=1,00, y=1,378, ainda saindo da esquina 2). O carro desviou por x1_y3 e fez 14 esquinas. Tempos entrada da janela → `sign_confirmed` (s simulados): 2,50; 0,58; 0,74 (errada); 0,66 (x1_y3); 1,50; 0,32; 1,86; 0,30; 2,44; 0,36; 0,40; 0,44; 2,38; 0,42.
  - GUI 2: `RESULT state=FINISHED reason=- elapsed_s=93.79 corners=10 exit=0`, RTF 0,399, verdade de campo OK (final 0,204 m, folga 0,233 m), 10 rotas = D35. Tempos (s simulados, esquinas 1 a 10): 2,40; 0,30; 1,84; 1,70; 2,14; 0,36; 0,30; 0,42; 2,16; 0,32.
- Leitura: com a janela maior a esquina 1 confirma (2,4 a 2,5 s) onde antes estourava, mas a seleção da placa mais próxima (D37) pode eleger uma placa vizinha vista de lado a 0,3 m logo na entrada da janela (a placa da esquina 2, recém passada, lida como `no_left` com score 0,63). Isso é um risco da seleção por profundidade, não do pareamento.
- Pendente (decisão do planejador): exigir score mínimo/profundidade mínima plausível na escolha da mais próxima (por exemplo ignorar candidatas a menos de ~0,6 m ou de score baixo quando há outra aceita com score alto), ou descartar votos na entrada da janela. Não mexi em `mission.json` além da janela, nem em `signs/**`.

#### 9R5.11 Nota: D39 (`sign_min_confidence` 0,8, `sign_depth_range_m` [0,6, 3,0]) e verificação

- `config/mission.json`: só `sign_min_confidence` 0,6 → 0,8 e `sign_depth_range_m` [0,3, 3,0] → [0,6, 3,0]; `tests/test_settings.py` (faixa de profundidade) ajustado. `tools/run_gazebo_mission.sh` ganhou `--log-level` (padrão INFO) repassado à missão; README atualizado. Suíte `655 passed, 5 skipped`, ruff limpo.
- 4 voltas `--signs detector --log-level DEBUG`, nenhuma com `gz sim` alheio no ar antes, `pgrep` vazio ao fim de cada. **As 4 passam** (`FINISHED corners=10 exit=0`, verdade de campo OK, 10 rotas = D35: no_straight, right, straight, left, no_straight, no_right, no_left, left, straight, left).

  | Volta | RESULT | RTF | final_distance_m | folga mín. | tempo entrada da janela → confirmação por esquina 1 a 10 (s simulados) |
  |---|---|---|---|---|---|
  | GUI 1 | elapsed_s=93.92 | 0,404 | 0,205 | 0,234 | 2,60; 0,62; 2,06; 1,50; 2,22; 0,54; 0,40; 0,54; 2,28; 0,32 |
  | GUI 2 | elapsed_s=93.68 | 0,392 | 0,211 | 0,232 | 2,50; 0,40; 1,96; 1,88; 2,44; 0,34; 0,48; 0,30; 2,36; 0,32 |
  | headless 1 | elapsed_s=93.84 | 0,687 | 0,203 | 0,230 | 2,60; 1,12; 2,95; 1,78; 2,85; 1,16; 1,28; 1,12; 3,06; 1,22 |
  | headless 2 | elapsed_s=93.81 | 0,685 | 0,212 | 0,232 | 2,50; 1,22; 2,96; 1,82; 2,96; 1,26; 1,28; 1,24; 2,98; 1,22 |

  Scores confirmados 0,89 a 0,97 e profundidades 1,41 a 2,61 m.
- Votos rejeitados pelos novos limites (`reason=accepted` do detector com score < 0,8 ou profundidade < 0,6 m): GUI 1: 4 (todos score < 0,8, 1 também < 0,6 m: no_left 0,626 a 0,345 m em t=27,457, a leitura lateral da placa da esquina 2 que na rev. anterior elegeu a rota errada); GUI 2: 5 (1 a < 0,6 m, no_left 0,634 a 0,349 m em t=29,074); headless 1: 2 (right 0,533 a 1,31 m em t=15,8; no_left 0,592 a 0,355 m em t=29,07); headless 2: 2 (right 0,530 a 1,31 m em t=16,17; no_left 0,592 a 0,349 m em t=29,47). O voto lateral perigoso aparece em todas as 4 voltas e foi descartado nas 4.
- Logs DEBUG (`sign_vote`): `robocar/.colcon/log/mission_20261204_122058.log`, `_122526.log`, `_123006.log` e `_123257.log`.

---

## 10. Review

Planner, 2026-12-04. **Verdict: ACCEPTED.** M7 atingido.

- **Critérios.**
  - B1–B3, B6 e B9 passam: 650 testes e 5 skipped em 43,8 s, ruff limpo; refeito pelo planejador.
  - B7 rodou: as ferramentas de calibração ficam, mas o valor final é 0,169 (rev. 4).
  - B8: `link_lost` corrigido no roteiro. Os `echo` de diagnóstico só sobem com `--sigint-after`.
  - B4 (`--signs scripted`): 3/3 na rev. 4 e 1 de regressão na rev. 5. Chegada a 0,206–0,212 m, erro máximo por esquina de 0,070–0,075 m, folga de 0,23 m.
  - B5 (`--signs detector`): 3/3 na rev. 5, com as 10 placas confirmadas iguais à D35 em todas. Score de 0,927 a 0,972, chegada a 0,204–0,207 m, erro máximo de 0,071 m.
- **Decisões do ciclo.**
  - D33: rota por pontos de passagem.
  - D34: texturas da foto da prova. `L-015` resolvido.
  - D35: 10 placas.
  - D36: `odom_track_width_m`. Gazebo 0,169; carro real 0,168, a calibrar na pista.
  - D37: placa mais próxima pela profundidade.
  - `finish_radius_m` 0,35 → 0,18, aprovado pelo humano.
  - Interface do Gazebo em `ogre2`; o `ogre` não mostrava as texturas PBR das placas.
- **Desvios aceitos.**
  - B1.b: o empate vai para a prioridade.
  - Calibração fora da arena (rev. 2).
  - Janela de curva por rumo (rev. 3).
  - O teste de chegada dentro da janela de placa virou chegada depois da janela (rev. 4).
- **Lição.**
  - A bitola efetiva do carro simulado depende do esterço. Uma constante só acerta perto da geométrica, e a calibração isolada das curvas (0,1662 e 0,1791) piorou a volta.
  - A verdade de campo da volta inteira é o juiz da calibração. Isso entrou no `docs/checklist-pista.md`.
- **Adendo pós-fechamento (2026-12-04).** Com a interface aberta, a volta com o detector falhava. Causas, na ordem:
  1. Cor e profundidade chegavam fora de ordem. Corrigido com um buffer pareado por stamp.
  2. O detector ficava lento sob carga e não juntava 3 votos em 1,0 s. A janela de votos passou a 2,0 s (D38).
  3. Uma placa vista de lado, a ~0,33 m, votava errado. Agora o voto exige score ≥ 0,8 e profundidade ≥ 0,6 m (D39).

  Resultado: 4/4 voltas com o detector (2 com a interface, 2 headless), as 10 placas iguais à D35, chegada a 0,203–0,212 m. A placa errada de lado apareceu nas 4 voltas e foi descartada em todas.
- **Limites conhecidos.**
  - O carro se localiza só pela odometria de rodas, que errou cerca de 0,07 m em 34 m no Gazebo. A pista real vai mostrar mais (`L-016`, IMU).
  - Placas alinhadas atrás umas das outras agora funcionam, mas dependem de profundidade válida da D435i.
