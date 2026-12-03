# SYSTEM.md: RoboCar Trekking (Mini-Cidade), System Overview

A visual, plain-language guide to how the system works today, written for the human. `PROJECT.md` is the intent, `MEMORY.md` holds agent working memory, and this file is the human's high-level view. Maintained by the aide at every close from the actual code. Nothing planned or aspirational appears here.

## 1. Snapshot

- **Does today:** Lê placas em uma imagem e confirma a sequência do semáforo de largada, com testes offline. Não há laço de missão nem ponte com o carro ou com o simulador: cada peça roda sozinha.
- **Milestone:** M1, projeto consolidado em `robocar/`, concluído. Aguarda confirmação do humano.

## 2. System map

Mostra o que existe em `robocar/` hoje e como as peças se ligam. Peças sem seta não conversam entre si.

```mermaid
flowchart LR
  subgraph robocar["robocar/ (projeto ativo)"]
    signs["Leitor de placas"]
    tl["Semáforo de largada"]
    nav["Navegador de esquinas"]
    cfg[("Configurações JSON")]
    models[("Pesos e manifesto")]
    sim["Simulação Gazebo"]
    fw["Firmware ESP32"]
  end
  quarentena[("Quarentena _para_revisar_excluir/")]
  signs -->|"lê limiares de"| cfg
  signs -->|"carrega pesos de"| models
  nav -->|"lê grafo de"| cfg
  quarentena -.->|"guarda originais de"| nav
  quarentena -.->|"guarda originais de"| sim
```

## 3. Key flows

Os dois fluxos abaixo funcionam hoje. Nenhum deles comanda o carro.

### 3.1 Leitura de placa e semáforo de largada

**Leitura de uma placa pela CLI de placas.** Entrada: uma imagem. Saída: uma linha JSON por quadro.

```mermaid
sequenceDiagram
  participant P as Pessoa
  participant C as CLI de placas
  participant R as Runtime de placas
  participant D as Detector de placas
  P->>C: imagem e dispositivo cpu
  C->>R: carrega pesos
  Note over R: SHA-256 confere com o manifesto
  C->>D: detect(imagem)
  D->>R: infer(imagem inteira)
  R-->>D: caixas, classes e scores
  Note over D: filtra por região, limiar e rotas conflitantes
  D-->>C: rota da placa ou motivo
  C-->>P: linha JSON
```

**Semáforo de largada.** Entrada: quadros da câmera. Saída: largada autorizada ou não. As lâmpadas aparecem nesta ordem, uma abaixo da outra.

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

Se passar mais de 30 s entre duas etapas, ou se a tecla R for pressionada no teste, a sequência recomeça do vermelho.

## 4. Parts at a glance

| Part | What it does | Where it lives |
|---|---|---|
| Leitor de placas | Lê a placa de uma imagem com detector e classificador (6 classes), com limiar e região | `robocar/src/robocar/signs/`, pesos em `robocar/models/signs/` |
| Semáforo de largada | Confirma vermelho, amarelo e verde nesta ordem, por contagem de quadros | `robocar/src/robocar/traffic_light.py` |
| Navegador de esquinas | Grafo da arena e guiamento até a próxima esquina, sem teste próprio | `robocar/src/robocar/navigation.py` |
| Configurações | Limiares, grafo e geometria do carro em JSON | `robocar/config/` |
| Simulação Gazebo | Arena 13 × 9 m e modelo Ackermann; compila e valida, não roda | `robocar/sim/` |
| Firmware ESP32 | Referência do contrato com o carro; ainda não fala o protocolo | `robocar/firmware/trekking-firmware-ESP32/` (repositório próprio) |
| Testes | 29 testes offline, sem câmera, serial ou I2C | `robocar/tests/` |
| Quarentena | Código antigo ou legado, sem uso; originais preservados | `_para_revisar_excluir/` |

## 5. Not real yet

- **Ponte com o carro.** Não existem codec I2C, backends nem odometria. Nada fala com o ESP32 nem com o simulador. `L-001`
- **Máquina de estados da missão.** Não existe. Semáforo e placas não se encadeiam. `L-002`
- **Missão offline ponta a ponta.** Não há simulador cinemático nem ponto de entrada da missão. `L-003`
- **Firmware.** Não recebe nem envia o contrato e não tem servo de direção. Editar exige aprovação. `L-004`
- **Gazebo.** Não há backend, câmera no modelo, nem semáforo e placas na arena. `L-005`
- **Raio da roda no modelo.** O modelo usa 0,033 m; a configuração usa 0,0325 m. `L-006`
- **Semáforo e navegador.** Limiares fixos no código, mensagens de diagnóstico no console, saída sem unidade. `L-001`
- **Configuração do carro.** `vehicle.json` tem campos `null` que nada lê ainda. `L-001`
- **Precisão das placas na pista.** Não foi medida. Sem ID em `LATER.md` ainda.
