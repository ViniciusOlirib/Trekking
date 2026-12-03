# DEBRIEF.md: Cycle 1, Consolidação em robocar/ e quarentena

The explanation of the last closed cycle, written by the aide (under planner direction) for the human under `POLARIS.md` section 6.5 after the review is accepted. Rewritten at every close. Earlier debriefs are not kept: the history of all cycles is in `LOGS.md`. Natural language at the level of system logic: no code, and part names as they appear in `SYSTEM.md`.

| | |
|---|---|
| Closed | 2026-12-03 |
| Milestone | M1, completed (pending human confirmation) |

## 1. TL;DR

- O projeto ativo agora está em `robocar/`: firmware, pesos, leitor de placas, semáforo, navegador e simulação Gazebo, com 29 testes offline.
- O sistema lê placas e confirma a largada do semáforo. Ainda não há missão nem ponte com o carro, então nada comanda o motor.
- Nada foi apagado. A pasta antiga `Trekking/` foi para `_para_revisar_excluir/`, e a contagem de arquivos (6224) bate com a linha de base.
- Para decidir: confirmar que M1 está concluído. O próximo ciclo é a ponte I2C (L-001).

## 2. What was built

### Consolidação em robocar/

Código entrou de duas formas. Partes com um único lugar no plano foram movidas: o firmware, com seu histórico git, os pesos e o código de placas. Partes que também precisam ficar no repositório de origem foram copiadas: o navegador e os arquivos do Gazebo. Eles estão no repositório `Trekking_2026`, que deve permanecer igual. A cópia duplica a malha do chassi (48,7 MB), custo que o humano aceitou.

### Quarentena sem perda

A pasta `Trekking/` foi movida inteira para `_para_revisar_excluir/`. Nada foi apagado. A prova é a contagem: 6204 arquivos antes, mais 11 cópias e 9 arquivos novos, somando 6224 depois. O repositório `Trekking_2026` mostra as mesmas 55 linhas de `git status` de antes. `INVENTARIO.md` registra o caminho original e o motivo de cada item. Excluir é decisão do humano.

### Leitor de placas

Antes de carregar os pesos, o runtime confere o SHA-256 de cada arquivo com o manifesto e recusa divergência. Um detector localiza as placas na imagem inteira, e um classificador identifica cada uma. Depois, o detector mantém só as caixas cujo centro cai na metade direita e nos 75% de cima da imagem, com confiança de pelo menos 0,4. Se as caixas restantes apontam para rotas diferentes, o resultado é vazio, com o motivo `ambiguous`. A CLI imprime uma linha JSON por quadro. A única mudança de código foi a leitura da configuração a partir de `robocar/`.

### Semáforo de largada

O semáforo é lido como três lâmpadas empilhadas. A sequência exige vermelho por 5 quadros, amarelo por 1 e verde por 3, nesta ordem. Só a sequência completa autoriza a largada. Verde sozinho nunca autoriza. A máquina volta ao início se passar mais de 30 s entre etapas ou se a tecla R for pressionada no teste. O arquivo foi movido sem edição, então os limiares continuam no código.

### Navegador de esquinas

O código é uma cópia sem edição. O grafo das ruas e das esquinas da arena vem de `config/navigation.json`. Dada a direção de uma placa, o navegador escolhe a próxima esquina e calcula aceleração e esterço até ela. Nada chama o navegador ainda, e ele só tem o teste de importação. A saída é um valor sem unidade. O próximo ciclo a transforma em velocidade e ângulo de direção.

### Simulação Gazebo

O mundo da arena e o modelo do carro foram copiados para `robocar/sim/`. Os dois pacotes ROS 2 compilam com colcon, e o mundo e o modelo passam na validação `gz sdf -k`. Nada foi executado: sem janela do Gazebo e sem ponte com o código Python. O modelo ainda não tem câmera.

### Configurações e firmware

`config/` tem três arquivos: visão (placas), navegação (esquinas) e veículo (geometria). Os valores do veículo vêm do modelo, exceto o raio da roda, 0,0325 m, definido pelo humano. Campos ainda `null`, como velocidade máxima e ticks do encoder, esperam o leitor do próximo ciclo, que deve falhar com erro claro quando encontrá-los. O firmware foi movido com seu histórico, no mesmo commit, e não foi alterado.

### Testes e ambiente

Os 29 testes cobrem imports, arquivos de configuração, hashes dos pesos, a sequência do semáforo, arquivos da simulação e uma inferência em imagem preta. Eles rodam no `.venv` com torch em CPU. Nenhum abre câmera, porta serial ou barramento I2C.

## 3. What differs from the plan

- O Gazebo saiu da quarentena e foi para `robocar/sim/` por resposta do humano (revisão 2). Ele estava fora do escopo no primeiro rascunho.
- `sim/` foi copiado, e não movido, para que o repositório `Trekking_2026` continue íntegro. O torch foi instalado só em CPU (revisão 3, aprovado pelo humano).
- O pip baixou um `torchvision` com build CUDA, incompatível com o torch em CPU. Os testes de placa falharam com `torchvision::nms does not exist`. A revisão 4 fixou `torchvision==0.22.1` e o instalou do índice CPU.
- O `python3` do sistema não tem torch, então 28 de 29 testes passam nele. O README e `PROJECT.md` seção 8 passaram a apontar para o `.venv`.

## 4. What is still open

- Nada está ligado: não há missão, ponte nem Gazebo guiado. São os ciclos 2 a 5 (L-001 a L-005).
- LATER IDs novos neste ciclo: L-006 (raio da roda no modelo), L-007 (`numpy` e `opencv-python` sem versão fixa) e L-008 (aviso de frame da IMU no `gz sdf`). Nenhum foi resolvido. O próximo ID livre é L-009.
- Sem ID no `LATER.md`: a precisão das placas na pista não foi medida.
- O header do firmware diverge do contrato. Corrigir exige aprovação (L-004).

## 5. Decisions

- Gazebo dentro do projeto (revisão 2, humano). Registrado em `PROJECT.md` seções 2 e 7.
- `sim/` copiado e torch só em CPU (revisão 3, humano). Registrado em `memory/quarentena/sim-copias-e-trekking-2026.md` e `memory/build/torch-cpu-e-testes.md`.
- Firmware com repositório próprio, ignorado pelo `.gitignore` da raiz (D3 e D5). Registrado em `memory/layout/kit-na-raiz-e-robocar.md`.
- Contagem de ticks como `int32` (D7) e modo 2 como padrão da ponte (D8). Registrado em `memory/contracts/firmware-vs-contrato-i2c.md` e em `LATER.md` L-004.
- Testes rodam no `.venv`. Registrado como emenda de `PROJECT.md` seção 10.
