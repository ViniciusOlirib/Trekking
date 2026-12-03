"""Interfaces e tipos de fronteira entre a navegação e o hardware (ou sua simulação)."""
from dataclasses import dataclass
from typing import Protocol

from .protocol import StatusFlags


@dataclass(frozen=True)
class DriveCommand:
    """Comando de movimento no eixo traseiro: `speed_m_s` em m/s e `steer_rad` em rad (+ à esquerda)."""
    speed_m_s: float
    steer_rad: float


@dataclass(frozen=True)
class RobotStatus:
    """Último status do ESP32, com o instante `stamp_s` (s, relógio injetado) em que foi lido."""
    seq: int
    flags: StatusFlags
    enc_left_ticks: int
    enc_right_ticks: int
    stamp_s: float


class LinkLostError(RuntimeError):
    """O enlace com o ESP32 parou: CRCs inválidos em sequência ou `seq` sem avançar."""


class RobotBackend(Protocol):
    """Contrato do carro para a navegação e a FSM. As flags de watchdog e e-stop são só repassadas."""

    def send(self, command: DriveCommand) -> None:
        """Envia o comando. Levanta `ValueError` se exceder os limites do veículo."""

    def stop(self) -> None:
        """Envia o modo de parada (`STOP_ESTOP`)."""

    def read_status(self) -> RobotStatus:
        """Lê o status. Levanta `LinkLostError` se o enlace parou."""

    def close(self) -> None:
        """Libera o barramento."""


class I2cBus(Protocol):
    """Barramento I2C em bytes crus, sem byte de comando SMBus implícito."""

    def write(self, address: int, data: bytes) -> None:
        """Uma mensagem de escrita com exatamente `data`."""

    def write_read(self, address: int, data: bytes, read_size: int) -> bytes:
        """Escrita de `data` seguida de leitura de `read_size` bytes, com repeated start."""

    def close(self) -> None:
        """Libera o barramento."""
