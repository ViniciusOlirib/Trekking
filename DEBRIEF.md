# DEBRIEF.md: Cycle 5, integração Gazebo: arena com semáforo e placas e `--mode gazebo`

The explanation of the last closed cycle, written by the aide (under planner direction) for the human under `POLARIS.md` section 6.5 after the review is accepted. Rewritten at every close. Earlier debriefs are not kept: the history of all cycles is in `LOGS.md`. Natural language at the level of system logic: no code, and part names as they appear in `SYSTEM.md`.

| | |
|---|---|
| Closed | 2026-12-03 |
| Milestone | M5, completed (pending human confirmation) |

## 1. TL;DR

- `python -m robocar --mode gazebo` roda a mesma missão no Gazebo Harmonic, sem interface gráfica: espera o verde, lê as placas, faz 4 esquinas e para na largada.
- O critério de aceite é a pose real do carro no simulador, não só a odometria. A revisão 1 passou pela odometria e bateu no meio-fio. A causa eram as rodas com colisão cilíndrica, corrigidas na revisão 2.
- Agora o carro termina a 0,35 m da largada, com folga de 0,285 m do meio-fio, em 3 execuções seguidas.
- **Limite:** o detector não lê as 3 placas azuis. Com o detector real, a missão para por tempo na primeira esquina.
- **Decidir:** confirmar M5.

## 2. What was built

### URDF e câmera RGB-D

O modelo do carro usa a roda de 32,5 mm, a mesma da configuração. A câmera imita a D435i: 69° de campo, 640 × 480, cor a 30 Hz e profundidade a cerca de 24 Hz. A ponte leva as duas imagens para o ROS. A IMU continua no modelo, mas a missão não a usa.

### Mundo derivado com semáforo e placas

O mundo da missão é gerado por script a partir de um roteiro, e o arquivo gerado fica versionado. Um teste confere que ele bate com o gerado. O `trekking.sdf` original não mudou.

- **Semáforo:** três lâmpadas empilhadas. A missão acende uma por vez, na ordem vermelho, amarelo e verde.
- **Placas:** seis placas, uma por tipo, nas esquinas. As texturas seguem o estilo das placas de trânsito brasileiras. Antes de entrar no mundo, cada textura passa por uma barreira: o detector precisa acertar a classe em três escalas. As três proibições passam. As três placas azuis não passam.

### Backend, câmera e transporte

- **Backend Gazebo:** tem a mesma interface do ESP32 simulado. Envia velocidade e esterço convertidos em velocidade linear e taxa de guinada, que é como o plugin Ackermann espera. Lê as juntas das rodas traseiras e as converte em ticks, que alimentam a mesma odometria do ESP32. Sem amostras recentes, declara perda de enlace.
- **Câmera Gazebo:** entrega cor e profundidade do mesmo instante. Um quadro sem par de profundidade é descartado.
- **Transporte ROS 2:** única parte que fala com o ROS. Fica atrás de uma interface, o que deixa os testes rodarem com transporte falso. No modo `gazebo`, o relógio da missão é o do simulador. Se o Gazebo para de responder, a missão falha por perda de enlace.

### Ambiente `.venv` e ROS

Um único `.venv` serve a todos os modos. Com o ROS carregado, o `rclpy` vem do sistema, e numpy e torch vêm do `.venv`. `--check-config --mode gazebo` confere essa combinação. O `rclpy` só é importado quando o modo `gazebo` começa, então os 537 testes offline rodam sem ROS.

### Roteiro e verdade de campo

`tools/run_gazebo_mission.sh` compila `sim/`, valida o mundo e o URDF, sobe o Gazebo sem tela, roda a missão e grava a pose real do carro. Ao fim, encerra todos os processos do grupo e imprime uma linha `RESULT`.

A verdade de campo compara a pose real com três limites: a distância final da largada (0,40 m), o erro entre odometria e pose real (0,30 m) e a folga do meio-fio (0,02 m). Se um limite falha, o código de saída é 5. Assim, a missão só passa se o carro realmente fizer o percurso.

### Achado: rodas cilíndricas

Com colisores cilíndricos, as rodas apoiavam nas duas bordas e a curva saía 4,2% mais aberta que a geometria pedia. O carro parou contra o meio-fio, a cerca de 1,9 m da largada. A odometria não viu o problema, porque lê as rodas traseiras, que giram na velocidade comandada, mesmo quando deslizam.

Trocar só o colisor por esfera de mesmo raio levou o erro a 0,01%. Atrito, massa e esterço não mudaram. Por isso a verdade de campo entrou como critério: a odometria sozinha não basta.

### Limites

- **Placas azuis:** o detector lê as 3 proibições, mas não lê virar à esquerda, virar à direita nem seguir em frente. Essas placas precisam das imagens oficiais da prova ou de um retreino (`L-015`).
- **IMU:** a odometria usa só as rodas traseiras. Nas curvas, o rumo estimado deriva e a missão depende da odometria. Fundir a IMU é o caminho para corrigir isso (`L-016`).

## 3. What differs from the plan

- **Placas:** ficam 0,25 m depois da esquina, e não antes. Antes da esquina, a placa saía do campo da câmera na distância de leitura.
- **Largada:** o carro nasce com o eixo traseiro sobre a origem da odometria. Sem isso, a odometria ficava deslocada em 7,4 cm.
- **Verdade de campo:** entrou no roteiro como critério. A revisão 1 não tinha esse critério, e a revisão 2 o adicionou.
- **Ajuste na física:** só a colisão das rodas mudou. Velocidade de curva e navegação ficaram como estavam.

## 4. What is still open

- **Placas azuis:** o detector não lê as 3 placas azuis, e `--signs detector` termina por tempo na primeira esquina (`L-015`).
- **Rumo:** a odometria erra até 0,10 m em relação à pose real. A fusão com a IMU é o próximo passo (`L-016`).
- **Distância final:** a missão declara `FINISHED` pela odometria a cerca de 0,34 m da largada. A pose real fica a 0,35 m, perto do limite de 0,40 m. Mudar isso mexe no núcleo da missão, fora deste ciclo.
- **Tempo:** com os gravadores de diagnóstico, o tempo do Gazebo anda a cerca de 0,7 do tempo real. Sem eles, marca 1,0.
- **Carro real:** segue sem teste. Depende do firmware (`L-004`) e dos três valores de `vehicle.json` (`L-012`).

## 5. Decisions

- **D21. Texturas das placas.** Geradas por script, com barreira offline. Imagens oficiais substituem quando houver.
- **D22. Critério do detector no Gazebo.** `scripted` é obrigatório. `detector` é medido e registrado, e a falha vira item do LATER.
- **D23. Odometria no Gazebo.** Usa as juntas das rodas traseiras, como o ESP32. O `/odom` do plugin é só diagnóstico.
- **D24. Relógio.** A missão segue o `/clock` do simulador, com guarda de tempo real.
- **D25. `.venv` e ROS.** Um único `.venv`, com ROS carregado só no modo `gazebo`.
- **D26. Mundo derivado.** Gerado por script, versionado, com teste de igualdade.
- **D27. Emenda ao `PROJECT.md`.** `GazeboBackend` usa `/cmd_vel`, `/joint_states` e `/clock`. A malha fechada usa a odometria de rodas.
- **Revisão 2.** Critério de verdade de campo (A16 a A19), com esferas nas rodas.
