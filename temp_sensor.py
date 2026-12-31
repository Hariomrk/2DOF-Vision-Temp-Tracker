"""Non-contact IR forehead temperature sensor wrapper (MLX90614 over I2C).

Automatically falls back to realistic simulated readings on non-Pi hosts.
"""

from __future__ import annotations

import logging
import random

from config import I2C_BUS, MLX90614_ADDR

log = logging.getLogger(__name__)


class NonContactTempSensor:
    """Reads ambient and forehead object temperatures from MLX90614 (I2C 0x5A)."""

    def __init__(self, simulate: bool | None = None) -> None:
        self.simulate = simulate if simulate is not None else False
        self._bus = None

        if not self.simulate:
            try:
                import smbus2  # type: ignore

                self._bus = smbus2.SMBus(I2C_BUS)
                # Probe sensor ambient register (0x06)
                _ = self._bus.read_word_data(MLX90614_ADDR, 0x06)
                log.info("MLX90614 connected on I2C bus %d (0x%02X).", I2C_BUS, MLX90614_ADDR)
            except Exception as exc:
                self.simulate = True
                log.warning("MLX90614 unavailable (%s) — using simulated readings.", exc)

    def _raw_to_c(self, raw: int) -> float:
        return (raw * 0.02) - 273.15

    def read_object_temp_c(self) -> float:
        """Return target (forehead) temperature in Celsius."""
        if self.simulate or self._bus is None:
            return round(random.uniform(36.3, 37.9), 2)
        raw = self._bus.read_word_data(MLX90614_ADDR, 0x07)
        return round(self._raw_to_c(raw), 2)

    def read_ambient_temp_c(self) -> float:
        """Return ambient temperature in Celsius."""
        if self.simulate or self._bus is None:
            return round(random.uniform(24.0, 29.0), 2)
        raw = self._bus.read_word_data(MLX90614_ADDR, 0x06)
        return round(self._raw_to_c(raw), 2)

    def close(self) -> None:
        if self._bus is not None:
            self._bus.close()
