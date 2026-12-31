"""Configuration for 2-DOF Pan-Tilt Vision-Guided Forehead Temperature Tracker."""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Camera & OpenCV YuNet Face Detector
# ---------------------------------------------------------------------------
CAMERA_INDEX = 0
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
YUNET_MODEL_PATH = "models/face_detection_yunet_2023mar.onnx"
SCORE_THRESHOLD = 0.70
NMS_THRESHOLD = 0.30
TOP_K = 5

# ---------------------------------------------------------------------------
# 3-Servo 2-DOF Gimbal Pinout (BCM numbering on Raspberry Pi)
#   - 1 Pan servo  (Left / Right)
#   - 2 Tilt servos (Up / Down, mechanically mirrored for torque & balance)
# ---------------------------------------------------------------------------
SERVO_PAN_PIN = 18          # Horizontal Pan (Left / Right)
SERVO_TILT_LEFT_PIN = 12    # Vertical Tilt - Left arm (Up / Down)
SERVO_TILT_RIGHT_PIN = 13   # Vertical Tilt - Right arm (inverted angle: 180 - tilt)

PAN_MIN_DEG = 20.0
PAN_MAX_DEG = 160.0
PAN_HOME_DEG = 90.0

TILT_MIN_DEG = 45.0
TILT_MAX_DEG = 135.0
TILT_HOME_DEG = 90.0

# ---------------------------------------------------------------------------
# Tracking Controller (Proportional + deadband to prevent servo jitter)
# ---------------------------------------------------------------------------
KP_PAN = 0.045              # Degrees per pixel X error
KP_TILT = 0.040             # Degrees per pixel Y error
DEADBAND_PX = 22            # Ignore tiny errors inside deadband
MAX_STEP_DEG = 5.0          # Smooth motion limit per frame
INVERT_PAN = False          # Flip True if camera mirrors horizontal axis
INVERT_TILT = False         # Flip True if tilt moves opposite to face

# Forehead ROI sits ~18% down from the top of the detected face bounding box
FOREHEAD_Y_OFFSET_RATIO = 0.18

# ---------------------------------------------------------------------------
# Non-Contact IR Temperature Sensor (MLX90614 over I2C @ 0x5A)
# ---------------------------------------------------------------------------
I2C_BUS = 1
MLX90614_ADDR = 0x5A
TEMP_STABLE_FRAMES = 6      # Lock duration before logging reading
FEVER_THRESHOLD_C = 37.5    # Alert threshold in Celsius
LOG_CSV_PATH = "logs/temperature_readings.csv"
