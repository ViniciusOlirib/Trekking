# SYSTEM.md: RoboCar Trekking (Mini-Cidade), System Overview

A visual, plain-language guide to how the system works today, written for the human. `PROJECT.md` is the intent, `MEMORY.md` holds agent working memory, and this file is the human's high-level view. Maintained by the aide at every close from the actual code. Nothing planned or aspirational appears here.

## 1. Snapshot

- **Does today:** Offline, o navegador guia o carro de esquina em esquina. Cada comando vira bytes do protocolo I2C, com CRC e watchdog, que um ESP32 simulado recebe. Os ticks dos encoders voltam pela odometria e fecham a malha. Semáforo e placas funcionam sozinhos, em testes. Nenhuma máquina de estados liga as peças, e nada fala com o carro real.
- **Milestone:** M2, contrato e backends, concluído. Aguarda confirmação do humano.

## 2. System map

Mostra o que existe em `robocar/` hoje. Peças sem seta não conversam entre si: câmera, placas e semáforo ainda não alimentam o navegador (`L-002`).

```mermaid
flowchart LR
  cfg[("config/*.json")]
  subgraph perc["Percepção"]
    cam["Câmera"]
    sg["Leitor de placas"]
    tl["Semáforo de largada"]
  end
  subgraph ctrl["Controle e estimativa"]
    nav["Navegador de esquinas"]
    odo["Odometria"]
    kin["Cinemática"]
  end
  subgraph ponte["Ponte com o carro"]
    be["Backend I2C"]
    mock["ESP32 simulado"]
  end
  real["ESP32 real (não ligado)"]
  cfg -.->|"lê limites de"| nav
  nav -->|"envia comando a"| be
  be <-->|"troca bytes com"| mock
  be -->|"entrega ticks a"| odo
  odo -->|"envia pose a"| nav
  kin -.->|"converte com"| be
  kin -.->|"converte com"| odo
  be -.->|"I2C, sem teste em hardware"| real
```

## 3. Key flows

Os três fluxos rodam hoje, offline. Nenhum deles comanda o carro real.

### 3.1 Malha fechada a 50 Hz

Um ciclo a cada 20 ms. Os passos são os do teste de malha fechada, com relógio simulado.

```mermaid
sequenceDiagram
  participant N as Navegador
  participant B as Backend I2C
  participant E as ESP32 simulado
  participant O as Odometria
  loop a cada 20 ms
    O-->>N: pose atual
    N->>B: comando de velocidade e esterço
    B->>E: comando de 11 bytes
    Note over E: aplica o comando e avança 20 ms
    B->>E: lê status de 13 bytes
    E-->>B: seq, flags e ticks dos encoders
    B->>O: ticks dos encoders
  end
```

O comando sai limitado aos limites do veículo, e o backend recusa valores fora deles como última barreira. Não há laço de tempo real ainda: só o teste roda os 50 Hz.

### 3.2 Troca I2C com CRC e watchdog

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

O CRC cobre também o byte do registrador, então um byte deslocado falha como erro de CRC. No carro, sem comando válido por 0,25 s, o ESP32 para os motores e acende a flag de watchdog. O backend só informa a perda de enlace. Quem reage é a máquina de estados (`L-002`).

### 3.3 Semáforo de largada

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
| Configurações | Carrega e valida os JSON de `config/`. Recusa chave ausente, desconhecida ou `null` | `robocar/src/robocar/settings.py`, `robocar/config/` |
| Codec da ponte | Monta e lê os pacotes de 11 e 13 bytes com CRC-8. Única implementação do formato | `robocar/src/robocar/bridge/protocol.py` |
| Backend I2C | Envia comandos, lê status e detecta perda de enlace. Único módulo que importa `smbus2` | `robocar/src/robocar/bridge/backend.py`, `bridge/esp32_i2c.py` |
| ESP32 simulado | Dispositivo em bytes, com watchdog e ticks de encoder. Usa o mesmo backend I2C | `robocar/src/robocar/bridge/mock_esp32.py` |
| Cinemática | Converte velocidade e esterço nas rodas traseiras, com a convenção de sinais do projeto | `robocar/src/robocar/kinematics.py` |
| Odometria | Integra os ticks dos encoders em pose (x, y, yaw) | `robocar/src/robocar/odometry.py` |
| Câmera | Entrega quadros de cor e profundidade. RealSense ainda não validada em hardware | `robocar/src/robocar/camera/` |
| Semáforo de largada | Confirma vermelho, amarelo e verde em ordem. A interface de webcam é separada | `robocar/src/robocar/traffic_light.py`, `traffic_light_cli.py` |
| Leitor de placas | Detecta a placa em uma imagem e devolve uma rota tipada (`Route`) | `robocar/src/robocar/signs/`, pesos em `robocar/models/signs/` |
| Navegador de esquinas | Guia até a próxima esquina e produz velocidade e esterço | `robocar/src/robocar/navigation.py`, `robocar/config/navigation.json` |
| Simulação Gazebo | Arena 13 × 9 m e modelo Ackermann. Compila e valida, não roda | `robocar/sim/` |
| Firmware ESP32 | Referência do contrato. Ainda não fala o protocolo | `robocar/firmware/trekking-firmware-ESP32/` (repositório próprio) |
| Testes | 187 testes offline, sem câmera, serial ou I2C | `robocar/tests/` |
| Quarentena | Código antigo, sem uso. Originais preservados | `_para_revisar_excluir/` |

## 5. Not real yet

- **Máquina de estados da missão.** Não existe. Nada encadeia semáforo, placas e navegador. Ela também decide o que fazer quando o navegador para numa esquina, quando o enlace cai e quando o carro sinaliza watchdog ou parada de emergência. `L-002`
- **Missão offline ponta a ponta.** Não há simulador cinemático, ponto de entrada da missão nem checklist de pista. A RealSense só será validada no carro. `L-003`
- **Firmware.** Não implementa o contrato: não tem protocolo, watchdog, modo de Ackermann nem servo de direção, e os encoders ainda são `float`. Editar exige aprovação. `L-004`
- **Gazebo.** Não há backend, câmera no modelo, nem semáforo e placas na arena. `L-005`
- **Raio da roda no modelo.** O modelo usa 0,033 m. A configuração usa 0,0325 m. `L-006`
- **Carro real.** `config/vehicle.json` tem três valores `null` (velocidade máxima, velocidade máxima da roda e ticks por volta). Até o humano preenchê-los, o backend real não sobe. Os testes usam valores de fixture.
- **Precisão das placas e do semáforo.** Não foi medida com a câmera do carro. `L-009`
