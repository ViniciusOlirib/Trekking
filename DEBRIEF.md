# DEBRIEF.md: Cycle 3, Mission Manager (FSM), confirmação de placas e fail-safe

The explanation of the last closed cycle, written by the aide (under planner direction) for the human under `POLARIS.md` section 6.5 after the review is accepted. Rewritten at every close. Earlier debriefs are not kept: the history of all cycles is in `LOGS.md`. Natural language at the level of system logic: no code, and part names as they appear in `SYSTEM.md`.

| | |
|---|---|
| Closed | 2026-12-03 |
| Milestone | M3, completed (pending human confirmation) |

## 1. TL;DR

- A missão roda inteira, offline: espera o verde, lê as placas, faz as curvas sem parar e termina na largada. Em simulação, faz as quatro esquinas em 36,78 s e para a 0,343 m do início.
- Com a placa confirmada antes da esquina, a curva é contínua. Sem placa, o carro para e espera até 5 s; depois disso, fail-safe.
- Qualquer causa de fail-safe (enlace, flags do ESP32, câmera, placa sem saída, tempo esgotado) para o carro e não retoma.
- Para decidir: confirmar M3. O próximo passo é ligar a missão ao `python -m robocar` (C4). As três medidas de `vehicle.json` seguem pendentes com o humano.

## 2. What was built

### Missão em seis estados

A missão começa esperando o verde. Quando o semáforo autoriza, o navegador é ligado e o carro sai. Entre as esquinas, a missão alterna entre navegar e procurar placa. A procura só acontece numa janela de 0,8 a 2,5 m antes da esquina. Fora dela, a câmera não é lida. A cada ciclo, a missão lê os sensores, atualiza a pose e envia exatamente um comando.

Só `FINISHED` e `FAILSAFE` são terminais. Depois deles, o carro só recebe parada.

### Esquina com placa e esquina sem placa

A placa é a decisão da esquina, e o navegador segue a regra de cada caso:

- **Com placa antes da chegada:** o carro passa a esquina no mesmo ciclo e segue para a saída. A curva é contínua.
- **Sem placa:** o carro para na esquina e fica parado. Ele repete a leitura até confirmar uma placa. Se o tempo estoura, o fail-safe leva o carro a parar de vez.

Uma placa vale depois de três votos para a mesma rota numa janela de 1 s. Uma leitura com profundidade fora de 0,3 a 3,0 m não vota. Uma leitura sem profundidade vota normalmente. Cada esquina aceita uma placa só. Depois de passar a esquina, a contagem recomeça.

### Fim da missão

A missão termina quando o carro já passou pelo menos três esquinas e está a 0,35 m da largada. Essa checagem roda tanto na navegação quanto na procura de placa. A largada fica a 2,5 m das esquinas de janela, então o fim pode acontecer em qualquer um dos dois estados.

### Fail-safe

São onze causas: enlace perdido, erro de I2C, as três flags do ESP32 (parada de emergência, watchdog e falha de encoder), câmera indisponível, câmera parada, placa sem saída, espera de placa estourada, fim da rota antes do mínimo de esquinas e erro inesperado. Em todas, o carro para, o motivo fica registrado e a missão não volta. A parada do próprio ESP32 é a rede de segurança: se o `stop()` falhar, o watchdog de 250 ms ainda para o carro.

Um erro inesperado também é relançado depois do fail-safe. Ele não some em silêncio.

### Câmera parada

A câmera só é checada quando a percepção está ativa. A contagem começa de novo a cada troca de modo. Assim, um longo trecho sem câmera não dispara falha, e a falha só vem se a câmera ficar parada enquanto a missão precisa dela.

### Configuração

Os limiares estão em `config/mission.json`. Na montagem, a missão confere se é compatível com a navegação: a janela mínima de placa precisa ser maior que o raio de chegada à esquina. A confiança mínima do voto também não pode ser menor que a do detector. Um valor fora dessas regras falha com o nome da chave.

### Log

O log de missão registra só eventos: transições, placas confirmadas, esquinas passadas e fail-safe. Não há linha por ciclo. O laço de 50 Hz registra seu atraso no próprio logger, separado dos eventos.

## 3. What differs from the plan

- Com a placa aplicada, o carro passa a esquina sem parar. Antes, ele parava um ciclo. Isso resolve o `L-002`.
- Ao confirmar a placa na espera, o carro manda uma parada de um ciclo antes de seguir (20 ms). O plano previa o efeito a partir do ciclo seguinte, e a regra fica como estava.
- O comando de navegação já sai no ciclo em que o verde é confirmado, sem parada extra. Isso mantém a regra de nunca parar entre o verde e a chegada.
- Foram acrescentados à interface o valor da melhor confiança de uma placa confirmada e o contador de erros de CRC vindos do ESP32. Os dois alimentam o log.

## 4. What is still open

- A missão ainda não roda no carro: não há ponto de entrada, nem montagem a partir dos configs. Isso é o C4 (`L-003`).
- A percepção roda no ciclo de controle. O custo na Raspberry Pi não foi medido, e a versão em thread ainda não existe (`L-003`).
- A RealSense e os limiares de semáforo e placa só serão validados na pista (`L-003`, `L-009`).
- Os três valores `null` de `vehicle.json` seguem pendentes com o humano, sem ID no `LATER.md`.
- O firmware ainda não implementa o contrato (`L-004`). Os testes usam o simulado como referência.
- O raio da roda no modelo Gazebo (`L-006`) segue aberto. O backend Gazebo é o C5 (`L-005`).
- Novos no backlog: `L-013`, separar tipos e eventos do `manager.py` (382 linhas). `L-010` foi atualizado com o comando de pytest do README. `L-011` segue para limpar as chaves legadas de `vision.json`.

## 5. Decisions

- **Percepção inline (D12).** A percepção roda no próprio ciclo de controle, atrás de uma interface. A versão em thread entra no C4, com a mesma interface.
- **Estado `CORNER_WAIT_SIGN` (D13).** Foi aprovada uma emenda em `PROJECT.md` seção 2. A espera sem placa virou estado próprio, e o cálculo da próxima esquina virou ação da transição de placa confirmada.
- **Fim por proximidade (D14).** Três esquinas passadas e 0,35 m da largada.
- **Faixa de profundidade da placa (D15).** Entre 0,3 e 3,0 m. Sem profundidade, a leitura vota.
- **Travas T1 a T3.** T1: o fim também é checado na janela de placa. T2: a câmera parada só é checada com a percepção ativa. T3: a janela mínima de placa precisa ser maior que o raio de chegada à esquina, e a confiança do voto não pode ficar abaixo da do detector.
