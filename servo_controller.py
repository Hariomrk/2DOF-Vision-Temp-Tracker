"""3-Servo 2-DOF Pan-Tilt Controller (1 Pan + 2 Mirrored Tilt Servos).

Runs on Raspberry Pi hardware via `gpiozero` / `RPi.GPIO` and automatically
falls back to a safe simulation mode when tested on a desktop PC.
"""

from __future__ import annotations

import logging

from config import (
    PAN_HOME_DEG,
    PAN_MAX_DEG,
    PAN_MIN_DEG,
    SERVO_PAN_PIN,
    SERVO_TILT_LEFT_PIN,
    SERVO_TILT_RIGHT_PIN,
    TILT_HOME_DEG,
    TILT_MAX_DEG,
    TILT_MIN_DEG,
)

log = logging.getLogger(__name__)


def _deg_to_duty(angle_deg: float) -> float:
    """Standard 50 Hz servo pulse mapping: 0 deg -> 2.5%, 180 deg -> 12.5%."""
    return 2.5 + (angle_deg / 180.0) * 10.0


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


class PanTiltController:
    """Coordinates 1 horizontal Pan servo and 2 synchronized vertical Tilt servos."""

    def __init__(self, simulate: bool | None = None) -> None:
        self.pan_deg = PAN_HOME_DEG
        self.tilt_deg = TILT_HOME_DEG
        self.simulate = simulate if simulate is not None else False
        self._gpio = None
        self._pwm_pan = None
        self._pwm_tilt_l = None
        self._pwm_tilt_r = None

        if not self.simulate:
            try:
                import RPi.GPIO as GPIO  # type: ignore

                self._gpio = GPIO
                GPIO.setwarnings(False)
                GPIO.setmode(GPIO.BCM)
                for pin in (SERVO_PAN_PIN, SERVO_TILT_LEFT_PIN, SERVO_TILT_RIGHT_PIN):
                    GPIO.setup(pin, GPIO.OUT)

                self._pwm_pan = GPIO.PWM(SERVO_PAN_PIN, 50)
                self._pwm_tilt_l = GPIO.PWM(SERVO_TILT_LEFT_PIN, 50)
                self._pwm_tilt_r = GPIO.PWM(SERVO_TILT_RIGHT_PIN, 50)

                self._pwm_pan.start(_deg_to_duty(self.pan_deg))
                self._pwm_tilt_l.start(_deg_to_duty(self.tilt_deg))
                # Second tilt servo is mounted opposite -> mirrored angle (180 - tilt)
                self._pwm_tilt_r.start(_deg_to_duty(180.0 - self.tilt_deg))
                log.info(
                    "Hardware PWM initialized (Pan=GPIO%d, TiltL=GPIO%d, TiltR=GPIO%d)",
                    SERVO_PAN_PIN,
                    SERVO_TILT_LEFT_PIN,
                    SERVO_TILT_RIGHT_PIN,
                )
            except Exception as exc:
                self.simulate = True
                log.warning("RPi.GPIO unavailable (%s) — running in simulation mode.", exc)

    def set_angles(self, pan_deg: float, tilt_deg: float) -> tuple[float, float]:
        """Clamp and apply Pan (1 servo) and Tilt (2 mirrored servos)."""
        self.pan_deg = _clamp(pan_deg, PAN_MIN_DEG, PAN_MAX_DEG)
        self.tilt_deg = _clamp(tilt_deg, TILT_MIN_DEG, TILT_MAX_DEG)
        tilt_right_deg = 180.0 - self.tilt_deg

        if not self.simulate and self._pwm_pan is not None:
            self._pwm_pan.ChangeDutyCycle(_deg_to_duty(self.pan_deg))
            self._pwm_tilt_l.ChangeDutyCycle(_deg_to_duty(self.tilt_deg))
            self._pwm_tilt_r.ChangeDutyCycle(_deg_to_duty(tilt_right_deg))

        return self.pan_deg, self.tilt_deg

    def step(self, delta_pan: float, delta_tilt: float) -> tuple[float, float]:
        """Increment gimbal orientation relative to current position."""
        return self.set_angles(self.pan_deg + delta_pan, self.tilt_deg + delta_tilt)

    def home(self) -> tuple[float, float]:
        """Return gimbal to neutral center pose."""
        return self.set_angles(PAN_HOME_DEG, TILT_HOME_DEG)

    def close(self) -> None:
        if not self.simulate and self._gpio is not None:
            for pwm in (self._pwm_pan, self._pwm_tilt_l, self._pwm_tilt_r):
                if pwm is not None:
                    pwm.stop()
            self._gpio.cleanup()
