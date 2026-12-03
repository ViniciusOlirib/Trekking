# SYSTEM.md: RoboCar Trekking (Mini-Cidade), System Overview

A visual, plain-language guide to how the system works today, written for the human. `PROJECT.md` is the intent, `MEMORY.md` holds agent working memory, and this file is the human's high-level view. Maintained by the aide at every close from the actual code. Nothing planned or aspirational appears here.

## 1. Snapshot

- **Does today:** Offline, uma máquina de estados (a missão) liga semáforo, placas e navegador. Ela faz a missão inteira no carro simulado: espera o verde, lê as placas perto de cada esquina, faz as curvas e para na largada. Cada comando vira bytes do protocolo I2C, com CRC e watchdog, que um ESP32 simulado recebe. Nada fala com o carro real.
- **Milestone:** M3, Mission Manager, concluído. Aguarda confirmação do humano.

## 2. System map

Mostra o que existe em `robocar/` hoje. Seta é fluxo de dados ou comando. Nada chega ao carro real: a linha pontilhada é o caminho ainda não ligado.

```mermaid
flowchart LR
  cfg[("config/*.json")]
  subgraph perc["Percepção"]
    cam["Câmera"]
    det["Detectores de luz e placa"]
  end
  subgraph miss["Missão"]
    fsm["Máquina da missão"]
    nav["Navegador de esquinas"]
    odo["Odometria"]
  end
  subgraph ponte["Ponte com o carro"]
    be["Backend I2C"]
    mock["ESP32 simulado"]
  end
  real["ESP32 real (não ligado)"]
  cfg -.->|"lê limites de"| fsm
  cam -->|"entrega quadros a"| det
  det -->|"envia luz e placa a"| fsm
  fsm -->|"pede guiamento a"| nav
  nav -->|"devolve comando a"| fsm
  fsm -->|"envia comando a"| be
  be <-->|"troca bytes com"| mock
  be -->|"entrega ticks a"| odo
  odo -->|"envia pose a"| fsm
  be -.->|"I2C, sem teste em hardware"| real
```

## 3. Key flows

Os fluxos rodam hoje, offline. Nenhum deles comanda o carro real.

### 3.1 Estados da missão

Seis estados. `FINISHED` e `FAILSAFE` são terminais: não há retomada. Qualquer estado ativo vai para `FAILSAFE` por uma de onze causas, como enlace perdido, flag do ESP32, câmera parada ou tempo de espera estourado. As setas dessas causas não aparecem no diagrama.

```mermaid
stateDiagram-v2
  [*] --> WAIT_TRAFFIC_LIGHT: start()
  state "Espera verde" as WAIT_TRAFFIC_LIGHT
  state "Navega à esquina" as NAVIGATE_TO_WAYPOINT
  state "Procura placa" as DETECT_CORNER_SIGN
  state "Espera placa na esquina" as CORNER_WAIT_SIGN
  state "Fim" as FINISHED
  state "Fail-safe" as FAILSAFE
  WAIT_TRAFFIC_LIGHT --> NAVIGATE_TO_WAYPOINT: verde confirmado
  NAVIGATE_TO_WAYPOINT --> DETECT_CORNER_SIGN: entra na janela de placa
  DETECT_CORNER_SIGN --> NAVIGATE_TO_WAYPOINT: placa confirmada ou sai da janela
  NAVIGATE_TO_WAYPOINT --> CORNER_WAIT_SIGN: esquina sem placa
  DETECT_CORNER_SIGN --> CORNER_WAIT_SIGN: esquina sem placa
  CORNER_WAIT_SIGN --> NAVIGATE_TO_WAYPOINT: placa confirmada
  NAVIGATE_TO_WAYPOINT --> FINISHED: chegou à largada
  DETECT_CORNER_SIGN --> FINISHED: chegou à largada
  FINISHED --> [*]
  FAILSAFE --> [*]
```

A placa só é lida numa janela de 0,8 a 2,5 m antes da esquina, e precisa de três votos para a mesma rota numa janela de 1 s. Com a placa confirmada antes da esquina, a curva é contínua e o carro não para. Sem placa, o carro para e espera até 5 s. Depois disso, `FAILSAFE`. A missão termina quando passa por três esquinas e fica a 0,35 m da largada.

### 3.2 Ciclo de controle a 50 Hz

Um ciclo a cada 20 ms. A percepção roda a cada 5 ciclos (0,1 s) só nos estados que pedem câmera.

```mermaid
sequenceDiagram
  participant M as Máquina da missão
  participant P as Percepção
  participant N as Navegador
  participant B as Backend I2C
  participant E as ESP32 simulado
  loop a cada 20 ms
    M->>B: lê status
    B->>E: registrador de status
    E-->>B: status de 13 bytes
    B-->>M: ticks e flags
    Note over M: checa flags e atualiza odometria
    opt a cada 5 ciclos, em espera de luz ou placa
      M->>P: pede quadro
      P-->>M: luz ou placa
    end
    M->>N: pose atual
    N-->>M: comando e esquina passada
    M->>B: envia comando
    B->>E: comando de 11 bytes
  end
```

Entre o verde e a chegada, o carro só para nas esquinas sem placa. O comando sai limitado aos limites do veículo, e o backend recusa valores fora deles como última barreira. Não há laço de tempo real ainda: o `MissionRunner` existe, mas só os testes rodam os 50 Hz.

### 3.3 Troca I2C com CRC e watchdog

```mermaid
sequenceDiagram
  participant B as Backend I2C
  participant E as ESP32 simulado
  B->>E: comando de 11 bytes, com registrador e CRC
  alt CRC confere
    E->>E: guarda o comando e reinicia o watchdog
  else CRC errado
    E->>E: marca erro de CRC e ignora o comando
  end
  B->>E: registrador de status
  E-->>B: status de 13 bytes, com CRC
  alt CRC errado 3 vezes seguidas, ou seq parado por mais de 0,25 s
    B->>B: perda de enlace
  end
```

O CRC cobre também o byte do registrador, então um byte deslocado falha como erro de CRC. No carro, sem comando válido por 0,25 s, o ESP32 para os motores e acende a flag de watchdog. O backend só informa a perda de enlace. A máquina da missão decide a reação.

### 3.4 Semáforo de largada

Entrada: quadros da câmera, pela CLI de webcam. Saída: largada autorizada ou não. As lâmpadas aparecem nesta ordem, uma abaixo da outra.

```mermaid
stateDiagram-v2
  [*] --> vermelho
  state "Espera vermelho" as vermelho
  state "Espera amarelo" as amarelo
  state "Espera verde" as verde
  state "Largada autorizada" as autorizada
  vermelho --> amarelo: 5 quadros de vermelho
  amarelo --> verde: 1 quadro de amarelo
  verde --> autorizada: 3 quadros de verde
  autorizada --> [*]
```

Se passar mais de 30 s entre duas etapas, ou se a tecla R for pressionada, a sequência recomeça do vermelho. Verde sozinho não autoriza.

## 4. Parts at a glance

O contrato de bytes com o carro está em `PROJECT.md` 6.1.

| Part | What it does | Where it lives |
|---|---|---|
| Configurações | Carrega e valida os JSON de `config/`, inclusive `mission.json`. Recusa chave ausente, desconhecida ou `null`, e checa a compatibilidade entre missão, navegação e detector | `robocar/src/robocar/settings.py`, `robocar/config/` |
| Codec da ponte | Monta e lê os pacotes de 11 e 13 bytes com CRC-8. Única implementação do formato | `robocar/src/robocar/bridge/protocol.py` |
| Backend I2C | Envia comandos, lê status e detecta perda de enlace. Único módulo que importa `smbus2` | `robocar/src/robocar/bridge/backend.py`, `bridge/esp32_i2c.py` |
| ESP32 simulado | Dispositivo em bytes, com watchdog e ticks de encoder. Usa o mesmo backend I2C | `robocar/src/robocar/bridge/mock_esp32.py` |
| Cinemática | Converte velocidade e esterço nas rodas traseiras, com a convenção de sinais do projeto | `robocar/src/robocar/kinematics.py` |
| Odometria | Integra os ticks dos encoders em pose (x, y, yaw) | `robocar/src/robocar/odometry.py` |
| Câmera | Entrega quadros de cor e profundidade. RealSense ainda não validada em hardware | `robocar/src/robocar/camera/` |
| Semáforo de largada | Confirma vermelho, amarelo e verde em ordem. A interface de webcam é separada | `robocar/src/robocar/traffic_light.py`, `traffic_light_cli.py` |
| Leitor de placas | Detecta a placa em uma imagem e devolve uma rota tipada (`Route`) | `robocar/src/robocar/signs/`, pesos em `robocar/models/signs/` |
| Navegador de esquinas | Guia até a esquina seguinte. Com placa aplicada, passa a esquina sem parar; sem placa, espera | `robocar/src/robocar/navigation.py`, `robocar/config/navigation.json` |
| Máquina da missão | Dona dos seis estados. Decide quando ler a placa, quando parar, quando terminar e quando entrar em fail-safe. Emite eventos | `robocar/src/robocar/mission/manager.py` |
| Percepção | Lê a câmera no ciclo de controle e entrega luz ou placa, com a profundidade da placa | `robocar/src/robocar/mission/perception.py` |
| Votação de placas | Confirma uma rota com três votos na janela de 1 s, sem repetir a confirmação | `robocar/src/robocar/mission/sign_vote.py` |
| Laço de controle | Chama a missão a 50 Hz, com relógio e `sleep` injetados | `robocar/src/robocar/mission/runner.py` |
| Simulação Gazebo | Arena 13 × 9 m e modelo Ackermann. Compila e valida, não roda | `robocar/sim/` |
| Firmware ESP32 | Referência do contrato. Ainda não fala o protocolo | `robocar/firmware/trekking-firmware-ESP32/` (repositório próprio) |
| Testes | 291 testes offline, sem câmera, serial ou I2C. Inclui a missão em malha fechada sobre o simulado | `robocar/tests/` |
| Quarentena | Código antigo, sem uso. Originais preservados | `_para_revisar_excluir/` |

## 5. Not real yet

- **Missão no carro.** Não há ponto de entrada (`python -m robocar`) nem montagem dos objetos a partir dos configs. O limiar real do detector só é checado nessa montagem. `L-003`
- **Percepção em thread.** A percepção roda no próprio ciclo de controle. O custo na Raspberry Pi não foi medido, e a versão em thread ainda não existe. `L-003`
- **Missão offline ponta a ponta com simulador.** A malha fechada usa o ESP32 simulado e sinais sintéticos. Não há simulador cinemático com câmera sintética nem checklist de pista. A RealSense só será validada no carro. `L-003`
- **Firmware.** Não implementa o contrato: não tem protocolo, watchdog, modo de Ackermann nem servo de direção, e os encoders ainda são `float`. Editar exige aprovação. `L-004`
- **Gazebo.** Não há backend, câmera no modelo, nem semáforo e placas na arena. `L-005`
- **Raio da roda no modelo.** O modelo usa 0,033 m. A configuração usa 0,0325 m. `L-006`
- **Carro real.** `config/vehicle.json` tem três valores `null` (velocidade máxima, velocidade máxima da roda e ticks por volta). Até o humano preenchê-los, o backend real não sobe. Os testes usam valores de fixture.
- **Precisão das placas e do semáforo.** Não foi medida com a câmera do carro. `L-009`
