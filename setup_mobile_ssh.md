# Mobile SSH Headless Setup Guide (Raspberry Pi)

Control and monitor the **2-DOF Vision-Guided Forehead Temperature Tracker** directly from your smartphone over Wi-Fi — no HDMI monitor or keyboard needed!

## 1. Enable SSH & I2C on Raspberry Pi
```bash
sudo raspi-config
# Interface Options -> SSH -> Enable
# Interface Options -> I2C -> Enable (for MLX90614)
# Interface Options -> Camera -> Enable (if using legacy Pi Cam stack)
```
Find the Pi's IP address on your router/hotspot:
```bash
hostname -I
```

## 2. Connect from Mobile (Termius / JuiceSSH / ConnectBot)
1. Connect your phone and Raspberry Pi to the **same Wi-Fi or mobile hotspot**.
2. Open **Termius** (Android/iOS) or **JuiceSSH** (Android).
3. Create a new host:
   - **Host:** `<raspberry-pi-ip>` (e.g. `192.168.43.120` or `raspberrypi.local`)
   - **Port:** `22`
   - **Username:** `pi` (or your Pi username)
4. Tap **Connect** and enter your password.

## 3. Run Headless & Monitor Readings
```bash
cd 2dof-vision-temp-tracker
source .venv/bin/activate
python3 face_tracker.py --headless
```

### Keep Running After Closing Mobile SSH (`tmux`)
```bash
tmux new -s tracker
python3 face_tracker.py --headless
# Detach safely: Ctrl+B then D
# Re-attach later: tmux attach -t tracker
```

### View Logged Temperature Readings
```bash
tail -f logs/temperature_readings.csv
```
