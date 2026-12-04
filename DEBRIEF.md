# DEBRIEF.md: Cycle 4, percepção em thread, `python -m robocar` e missão offline ponta a ponta

The explanation of the last closed cycle, written by the aide (under planner direction) for the human under `POLARIS.md` section 6.5 after the review is accepted. Rewritten at every close. Earlier debriefs are not kept: the history of all cycles is in `LOGS.md`. Natural language at the level of system logic: no code, and part names as they appear in `SYSTEM.md`.

| | |
|---|---|
| Closed | 2026-12-03 |
| Milestone | M4, completed (pending human confirmation) |

## 1. TL;DR

- `python -m robocar --mode mock` roda a missão inteira contra o ESP32 simulado: 4 esquinas em 36,90 s simulados, saída 0.
- A percepção roda numa thread própria. A inferência de 0,3 s não atrasa o controle, e uma câmera parada é detectada em 1,70 a 1,80 s.
- Ctrl+C, SIGTERM, exceção ou limite de tempo passam pela mesma limpeza: o carro recebe `STOP_ESTOP` antes de o processo sair.
- **Não use o carro ainda.** `--mode esp32` está montado, mas nunca rodou. Antes da pista precisam ficar prontos o firmware (`L-004`) e os três valores de `vehicle.json` (`L-012`).
- Para decidir: confirmar M4. Depois, os dois pré-requisitos acima, e então o checklist de bancada em `robocar/docs/checklist-pista.md`.

## 2. What was built

### Entrypoint e modos

`python -m robocar` tem dois modos. `mock` (padrão) roda a missão inteira offline. `esp32` liga o carro real, e só segue depois da confirmação `SIM` ou de `--yes`. Sem terminal interativo, o modo `esp32` recusa. `--check-config` valida os JSONs do modo e sai sem abrir nada, e o modo `esp32` aponta as três chaves de `vehicle.json` que faltam.

No `mock`, o tempo pode ser real ou simulado. O simulado é determinístico e roda o teste inteiro em poucos segundos. O real serve para o teste de comportamento sob latência e para o SIGINT e o SIGTERM.

### Montagem e limpeza

A montagem liga as peças de cada modo, sem abrir hardware antes de validar a configuração. Depois, a missão roda e a limpeza acontece sempre, nesta ordem: o backend manda `STOP_ESTOP`, a percepção é fechada, o backend é fechado. Se uma etapa falhar, as outras ainda rodam.

O código de saída diz o desfecho: 0 para missão concluída, 1 para fail-safe por causa de falha, 3 para parada pedida (sinal ou limite de tempo), 2 para configuração ou uso errado, e 4 para exceção. A linha `RESULT` resume o mesmo.

### Percepção em thread

Uma thread captura a câmera sem parar e guarda só o quadro mais recente. Outra roda a inferência, sob pedido, sobre esse quadro. O laço de controle nunca espera pela inferência.

Um resultado só vale se já existe um quadro mais novo que ele. Assim, uma câmera parada não é disfarçada por uma leitura antiga. Enquanto a câmera entrega quadros, cada quadro novo vira um sinal de vida, e a missão só registra falha de câmera quando os quadros param de fato.

### Modo offline

O modo `mock` troca o mundo físico por quatro peças: relógio simulado, câmera sintética, processador que segue um roteiro de semáforo e placas, e um ESP32 simulado cuja física anda sozinha. O roteiro padrão tem o verde aos 1 s e uma placa em cada esquina. O mesmo roteiro cobre os casos de falha: placa com proibição, espera com recuperação e com estouro de tempo, câmera perdida e erro interno.

## 3. What differs from the plan

- Um resultado de inferência só é entregue depois de um quadro mais novo. O plano devolvia o resultado assim que ficava pronto, e com a câmera parada isso atrasava a falha para 2,10 s, fora do limite. Com a câmera viva, o custo é de um quadro (cerca de 33 ms).
- O relógio do modo `real` começa na montagem, e não no relógio do sistema. Os tempos do roteiro e os limites viram relativos ao início, não à hora do computador.
- No modo `sim`, a câmera entrega um quadro por passo do relógio, e o laço espera a percepção antes e depois de cada passo. Assim cada tick usa um quadro do instante atual. Latência de inferência e câmera parada são recusadas no modo `sim`.
- O resultado da missão diz `reason=aborted` tanto para Ctrl+C quanto para o limite de tempo. O motivo exato só aparece no log (`L-014`).
- Os testes do modo `esp32` rodam em processo, com peças falsas. Nenhum teste chama o hardware de verdade.

## 4. What is still open

- `--mode esp32` nunca rodou. A montagem real (I2C, RealSense, detector treinado) não foi exercitada, por regra do projeto.
- O firmware ainda não implementa o contrato (`L-004`). Sem isso, o carro não se move com o modo `esp32`.
- Os três valores `null` de `vehicle.json` seguem com o humano (`L-012`). Sem eles, o modo `esp32` recusa a configuração.
- Precisão do detector de placas e do semáforo, e a latência real da percepção na Raspberry Pi, só se medem na pista (`L-009`).
- Dois itens do backlog foram tocados sem fechar: `L-010` (tamanho de `settings.py`, leitura pública de JSON para `offline.py`) e `L-011` (chaves legadas de `vision.json` já removidas; a duplicação `largada_chegada` continua).
- Novo no backlog: `L-014`, distinguir o motivo de parada no `RESULT`.
- A suíte leva cerca de 32 s, quase tudo em testes de tempo real.

## 5. Decisions

- **D16. Confirmação no modo `esp32`.** O operador digita `SIM`. `--yes` dispensa, e sem terminal interativo o modo recusa.
- **D17. Configuração de simulação.** `config/vehicle_sim.json` alimenta o modo `mock` e a fixture dos testes.
- **D18. Tempo.** `--time real` é o padrão. `--time sim` é determinístico e serve para os testes ponta a ponta.
- **D19. Emenda ao `PROJECT.md`.** A CLI única substitui `--hardware` e `--dry-run` por `--mode esp32` e `--mode mock`.
- **D20. Chaves legadas.** `vision.json` só aceita `sign_roi` e `sign_detector`. Chave desconhecida agora é recusada, e não ignorada em silêncio.
- **Travas T1 a T3.** T1: resultado de uma geração antiga nunca é entregue. T2: a câmera parada é medida pela captura, e a inferência lenta não causa falha falsa. T3: o encerramento tem prazo, threads de fundo não seguram o processo, e a câmera não é fechada enquanto uma thread ainda usa.
