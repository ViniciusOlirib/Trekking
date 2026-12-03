# Firmware atual vs. contrato I2C

**Escopo:** `robocar/firmware/trekking-firmware-ESP32/include/components/i2c_general.hpp`, `PROJECT.md` seção 6.1, `LATER.md` L-004.

O contrato vale o que está em `PROJECT.md` 6.1. Não copie para cá. O header do firmware diverge dele em três pontos, decididos no Cycle 1:

- `enc_left` e `enc_right` são `float` no header e `int32` (ticks acumulados) no contrato. `float32` perde precisão acima de 2²⁴ ticks (D7).
- `flags` é `uint16` no header. Isso mantém os 13 bytes do status. Os bits 5 a 15 são reservados e valem zero.
- O comando não tem campo de direção, e o firmware não tem servo. Com o modo 1 não há como mandar esterço. Por isso a ponte usa o modo 2 (`ACKERMANN_V_STEER`) como padrão, e o firmware precisa implementá-lo (D8).

O firmware hoje não implementa o protocolo nem o watchdog de 250 ms. Editá-lo exige aprovação explícita (L-004). Ao escrever a ponte, teste contra o contrato de `PROJECT.md` 6.1, não contra o header.
