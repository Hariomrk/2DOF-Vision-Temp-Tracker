# 2-DOF Pan-Tilt Vision-Guided Non-Contact Forehead Temperature Tracker

A Raspberry Pi + OpenCV **YuNet** automated targeting and non-contact IR temperature-sensing system using a **3-servo 2-DOF gimbal** (**2 synchronized vertical Tilt servos for Up/Down + 1 horizontal Pan servo for Left/Right**) with **Mobile SSH** headless operation.

---

## Hardware Architecture
- **Compute:** Raspberry Pi (3B+ / 4 / 5) with **Raspberry Pi Camera**
- **Vision Model:** OpenCV **YuNet** (`face_detection_yunet_2023mar.onnx`) — fast, lightweight CNN face detector tuned for ARM CPU
- **Actuation (3 Servos — 2-DOF):**
  - **1× Pan Servo (Left / Right)** → `GPIO 18`
  - **2× Tilt Servos (Up / Down, mechanically mirrored)** → `GPIO 12` (Left arm) & `GPIO 13` (Right arm, driven at `180° - tilt`) for balanced torque
- **Temperature Sensor:** Non-contact IR sensor (**MLX90614**) over **I2C (`0x5A`)** (`SDA → GPIO 2`, `SCL → GPIO 3`)
- **Remote Control:** Headless **Mobile SSH** (Termius / JuiceSSH) over Wi-Fi / hotspot

---

## Wiring Summary (Raspberry Pi BCM)
| Component | Signal | Raspberry Pi Pin |
|---|---|---|
| Pan Servo (Left/Right) | PWM | `GPIO 18` (Pin 12) |
| Tilt Servo Left (Up/Down) | PWM | `GPIO 12` (Pin 32) |
| Tilt Servo Right (Up/Down, mirrored) | PWM | `GPIO 13` (Pin 33) |
| MLX90614 IR Sensor | SDA / SCL | `GPIO 2` / `GPIO 3` (I2C1) |
| Servo Power | 5 V / GND | **External 5 V ≥3 A supply** (common GND with Pi!) |

---

## Quickstart

### 1. Install Dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Download OpenCV YuNet Model
Place `face_detection_yunet_2023mar.onnx` inside `models/` from:
https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet

### 3. Run
```bash
# Desktop dry-run (no Pi/camera needed)
python3 face_tracker.py --simulate-demo

# Raspberry Pi headless (recommended over Mobile SSH)
python3 face_tracker.py --headless

# With live OpenCV preview window
python3 face_tracker.py
```

See [`setup_mobile_ssh.md`](setup_mobile_ssh.md) for full Mobile SSH (`Termius` / `JuiceSSH` + `tmux`) instructions.
