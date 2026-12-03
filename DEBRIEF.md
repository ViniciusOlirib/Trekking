# DEBRIEF.md: Cycle 2, Contrato I2C, backends, odometria e interfaces padronizadas

The explanation of the last closed cycle, written by the aide (under planner direction) for the human under `POLARIS.md` section 6.5 after the review is accepted. Rewritten at every close. Earlier debriefs are not kept: the history of all cycles is in `LOGS.md`. Natural language at the level of system logic: no code, and part names as they appear in `SYSTEM.md`.

| | |
|---|---|
| Closed | 2026-12-03 |
| Milestone | M2, completed (pending human confirmation) |

## 1. TL;DR

- O navegador agora guia o carro de esquina em esquina pelos mesmos bytes que o ESP32 vai receber. A odometria fecha a malha, tudo offline.
- Perda de enlace, CRC e watchdog estão tratados nas duas pontas. Quem decide a reação é a máquina de estados, que ainda não existe.
- Nada fala com o carro de verdade. O backend real se recusa a subir enquanto três valores de `vehicle.json` estão vazios.
- Para decidir: preencher esses três valores, confirmar M2 e escolher o próximo ciclo, a máquina de estados (C3).

## 2. What was built

### Ponte com o carro

Os comandos e o status trafegam em pacotes de tamanho fixo: 11 bytes para o comando e 13 para o status. Cada pacote começa com um byte de registrador (um para comando, outro para status) e termina com um checksum de 8 bits (CRC-8). O checksum cobre todos os bytes antes dele, inclusive o registrador. Assim, um byte deslocado ou um registrador trocado falha como erro de CRC, e não passa como dado válido.

O registrador entra no checksum porque ele também identifica a mensagem. Os métodos de bloco do SMBus acrescentam um byte de comando próprio e deslocariam o pacote. Por isso a ponte escreve só bytes crus.

Há uma única implementação do formato. O backend do carro e o ESP32 simulado usam as mesmas funções de codificar e decodificar, então um erro de formato não pode ficar escondido de um lado só.

### ESP32 simulado

O simulado não é uma cópia do backend. Ele é o backend real ligado a um dispositivo que fala em bytes. Assim, o que o teste verifica é exatamente o que chegaria ao carro. O dispositivo aplica o comando, calcula os ticks de cada roda pela mesma cinemática e mantém um contador de status que sobe a cada ciclo. Ele também sabe simular falhas: contador congelado e CRC errado.

### Watchdog e perda de enlace

Há dois lados, com regras separadas:

- **No carro.** Se nenhum comando válido chega por 0,25 s, o ESP32 para os motores e acende a flag de watchdog. A flag some no próximo comando válido. Essa proteção não depende do computador.
- **No computador.** O backend conta CRCs ruins. Três seguidos, ou um contador de status parado por mais de 0,25 s, indicam perda de enlace. O backend só informa. Quem para, tenta de novo ou desiste é a máquina de estados.

### Convenção de sinais e a roda traseira

Todo o projeto usa a convenção REP-103. O carro anda para frente no eixo x, e o y aponta para a esquerda. Esterço positivo vira à esquerda, e a rotação positiva é anti-horária. Na curva à esquerda a roda direita gira mais rápido.

Os encoders ficam nas rodas traseiras. Por isso a conta usa a bitola traseira, a distância entre as rodas de trás, e não a distância entre eixos. A convenção está escrita em um só lugar, e os outros módulos apenas a citam.

A odometria integra as rotações das rodas em posição e direção. A primeira leitura só registra o ponto de partida. Os contadores de 32 bits dão a volta sem gerar salto, e a integração usa a direção do meio do passo.

### Navegador de esquinas

O navegador segue o segmento entre a esquina anterior e a atual, e corrige a distância lateral até a linha. Perto da esquina, ou com erro de rumo grande, ele reduz a velocidade. A esquina é alcançada dentro de uma tolerância de curva, ou de 0,18 m na última.

Antes de criar o comando, o navegador limita velocidade e esterço aos limites do carro. O backend mantém a própria checagem como última barreira. Assim, um comando fora dos limites vira erro, e não é corrigido em silêncio.

Uma placa escolhe a esquina seguinte a partir da direção de chegada. Uma placa de proibição tenta as outras saídas na ordem da configuração. Se não houver saída no grid, o navegador levanta um erro para a máquina de estados tratar.

No teste de malha fechada, a partida até a primeira esquina leva 10 s simulados. Com uma placa de esquerda, a esquina seguinte leva mais 7,4 s, e o carro para a menos de 0,28 m dela.

### Semáforo de largada

A lógica é a mesma de antes. Os limiares passaram para um arquivo de configuração. O tempo chega de fora, e não é lido do relógio do sistema, então o teste roda em tempo simulado. Os avisos saem pelo sistema de log. A interface de webcam foi para um módulo próprio.

Para provar que a refatoração não mudou o comportamento, a nova detecção de lâmpadas foi comparada com a antiga em 40 quadros aleatórios. As 63 regiões encontradas foram idênticas em centro, diâmetro, caixa e área.

Foi acrescentado um modo em que o verde sozinho autoriza a largada. Ele fica desligado. A sequência completa continua sendo o padrão.

### Profundidade e câmera

A distância de uma placa é a mediana dos pixels de profundidade válidos no miolo da caixa, com metade da largura e da altura. Pixels zerados ou não finitos são descartados. Se sobrarem menos de 20 pixels, não há resposta. O miolo importa porque as bordas da caixa costumam pegar o fundo, que está mais longe.

A câmera tem uma interface única, usada pela RealSense e por sequências de quadros nos testes. Sem o pacote da RealSense, o erro diz isso com clareza. Não há troca silenciosa de câmera.

### Configurações

Cada arquivo de configuração tem um leitor próprio e estrito. Chave ausente, chave desconhecida, tipo errado, valor fora da faixa ou `null` geram erro, com o nome do arquivo e da chave. Limites e ganhos vêm de configuração, e o código não tem números físicos soltos.

### Bloqueio de lint

Ao rodar o lint, o `ruff` reportou três problemas de ordem de imports em dois arquivos de placa que estavam fora do escopo. A execução parou nesse ponto. A correção foi uma revisão do plano: o escopo ganhou esses dois arquivos, só para reordenar os imports. Nenhuma regra foi desligada. A revisão 3 fechou o ciclo com o lint limpo.

## 3. What differs from the plan

- O navegador para um ciclo ao chegar a uma esquina. O plano previa que ele seguisse direto. Isso é um problema para a pista, e a máquina de estados deve decidir (`L-002`).
- O mock não simula as flags de parada de emergência e de falha de encoder, nem o modo de PWM. O contrato não diz quando elas acendem. A máquina de estados deve tratar essas flags como vindas só do carro real.
- As esquinas da configuração viraram índices do grid, e os trajetos estão em metros. Os nomes antigos das esquinas saíram.
- O ruff, na versão fixada, cobra a ordem dos imports nas regras padrão. O plano não previa isso fora dos arquivos do ciclo.

## 4. What is still open

- Nada decide a missão. A máquina de estados (`L-002`) precisa definir o que fazer numa parada de esquina, em perda de enlace e diante das flags do carro.
- O carro não pode ser comandado de verdade. Os três valores `null` de `vehicle.json` estão pendentes com o humano, sem ID no `LATER.md`.
- O firmware ainda não implementa o contrato (`L-004`). Os testes usam o simulado como referência.
- Falta validar a RealSense e os limiares do semáforo na pista, e a missão ponta a ponta (`L-003`).
- O raio da roda no modelo Gazebo (`L-006`) e a precisão das placas (`L-009`) seguem abertos.
- Novos no backlog: `L-010`, dividir `settings.py` e decidir sobre o formatador do ruff. `L-011`, limpar as chaves legadas de `vision.json`.

## 5. Decisions

- **Biblioteca I2C.** `smbus2` foi escolhida, e o import fica isolado no backend I2C. Os testes injetam um módulo falso.
- **Velocidades em metros por segundo.** Cruzeiro de 0,45 m/s e esquina de 0,29 m/s, derivadas das velocidades antigas por fator de escala. Ficam em `config/navigation.json`.
- **Ramo de cones e tempo de espera saíram do navegador.** O pipeline de cones está na quarentena, e o tempo de espera nunca era usado.
- **Travas técnicas do humano (revisão 2).** Bytes no fio com registrador dentro do checksum. Saturação antes da barreira. Convenção única REP-103 com bitola traseira. Mediana no miolo da caixa, com mínimo de pixels.
- **Mock é o backend real.** Decisão do planner. Testa o código de produção nos bytes reais, e não uma segunda implementação.
