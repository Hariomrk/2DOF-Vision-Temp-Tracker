#!/usr/bin/env python3
"""2-DOF Pan-Tilt Vision-Guided Non-Contact Forehead Temperature Tracker.

Pipeline:
  1. Capture live video frame from Raspberry Pi Camera (or USB webcam).
  2. Detect face using OpenCV YuNet (`FaceDetectorYN`, ONNX).
  3. Compute forehead ROI from the face bounding box.
  4. Drive 3 servos (1 Pan Left/Right + 2 mirrored Tilt Up/Down) to center
     the forehead target on the non-contact IR temperature sensor axis.
  5. Once aligned for `TEMP_STABLE_FRAMES`, capture MLX90614 temperature,
     flag fever (> 37.5 C), and log reading to CSV for Mobile SSH inspection.

Usage:
  python face_tracker.py                 # Live camera + hardware (auto-fallback sim)
  python face_tracker.py --headless      # No GUI window (ideal for Mobile SSH!)
  python face_tracker.py --simulate-demo # Dry-run test without camera/Pi hardware
"""

from __future__ import annotations

import argparse
import csv
import logging
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from config import (
    CAMERA_INDEX,
    DEADBAND_PX,
    FEVER_THRESHOLD_C,
    FOREHEAD_Y_OFFSET_RATIO,
    FRAME_HEIGHT,
    FRAME_WIDTH,
    INVERT_PAN,
    INVERT_TILT,
    KP_PAN,
    KP_TILT,
    LOG_CSV_PATH,
    MAX_STEP_DEG,
    NMS_THRESHOLD,
    SCORE_THRESHOLD,
    TEMP_STABLE_FRAMES,
    TOP_K,
    YUNET_MODEL_PATH,
)
from servo_controller import PanTiltController
from temp_sensor import NonContactTempSensor

logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(levelname)s: %(message)s")
log = logging.getLogger("2dof_tracker")


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _append_csv(path: Path, temp_c: float, ambient_c: float, pan: float, tilt: float, status: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        if new_file:
            writer.writerow(["timestamp", "forehead_temp_c", "ambient_temp_c", "pan_deg", "tilt_deg", "status"])
        writer.writerow([datetime.now().isoformat(timespec="seconds"), f"{temp_c:.2f}", f"{ambient_c:.2f}", f"{pan:.1f}", f"{tilt:.1f}", status])


def _load_yunet(model_path: str, width: int, height: int):
    if not Path(model_path).exists():
        log.warning(
            "YuNet model '%s' not found. Download from OpenCV Zoo:\n"
            "  https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet",
            model_path,
        )
        return None
    return cv2.FaceDetectorYN.create(
        model=model_path,
        config="",
        input_size=(width, height),
        score_threshold=SCORE_THRESHOLD,
        nms_threshold=NMS_THRESHOLD,
        top_k=TOP_K,
    )


def run_simulate_demo(gimbal: PanTiltController, sensor: NonContactTempSensor) -> None:
    """Quick headless verification simulating a moving forehead target."""
    log.info("Running simulated 2-DOF YuNet tracking verification (Mobile SSH friendly)...")
    cx, cy = FRAME_WIDTH / 2.0, FRAME_HEIGHT / 2.0
    # Simulated forehead offset sequence (px from frame center)
    targets = [(420, 175), (365, 205), (332, 232), (324, 238), (320, 240), (321, 240), (319, 241), (320, 239)]
    stable = 0
    for idx, (fx, fy) in enumerate(targets, 1):
        err_x = fx - cx
        err_y = fy - cy
        d_pan = 0.0 if abs(err_x) < DEADBAND_PX else _clamp((-1 if INVERT_PAN else 1) * err_x * KP_PAN, -MAX_STEP_DEG, MAX_STEP_DEG)
        d_tilt = 0.0 if abs(err_y) < DEADBAND_PX else _clamp((-1 if INVERT_TILT else 1) * err_y * KP_TILT, -MAX_STEP_DEG, MAX_STEP_DEG)
        pan, tilt = gimbal.step(d_pan, d_tilt)
        if abs(err_x) < DEADBAND_PX and abs(err_y) < DEADBAND_PX:
            stable += 1
        else:
            stable = 0
        log.info("Frame %d: forehead=(%d,%d) err=(%.0f,%.0f) -> Pan=%.1f° Tilt=%.1f° (TiltR=%.1f°) lock=%d/%d",
                 idx, fx, fy, err_x, err_y, pan, tilt, 180.0 - tilt, stable, TEMP_STABLE_FRAMES)
        if stable >= TEMP_STABLE_FRAMES:
            temp_c = sensor.read_object_temp_c()
            amb_c = sensor.read_ambient_temp_c()
            status = "FEVER_ALERT" if temp_c >= FEVER_THRESHOLD_C else "NORMAL"
            _append_csv(Path(LOG_CSV_PATH), temp_c, amb_c, pan, tilt, status)
            log.info("CAPTURED! Forehead=%.2f°C (Ambient=%.2f°C) [%s] -> logged to %s", temp_c, amb_c, status, LOG_CSV_PATH)
            break
        time.sleep(0.15)


def main() -> int:
    parser = argparse.ArgumentParser(description="2-DOF Pan-Tilt YuNet Forehead Temp Tracker")
    parser.add_argument("--headless", action="store_true", help="Disable GUI window (use over Mobile SSH)")
    parser.add_argument("--simulate-demo", action="store_true", help="Run synthetic tracking test without hardware")
    parser.add_argument("--model", default=YUNET_MODEL_PATH, help="Path to YuNet ONNX model")
    args = parser.parse_args()

    gimbal = PanTiltController(simulate=args.simulate_demo)
    sensor = NonContactTempSensor(simulate=args.simulate_demo)

    try:
        if args.simulate_demo:
            run_simulate_demo(gimbal, sensor)
            return 0

        detector = _load_yunet(args.model, FRAME_WIDTH, FRAME_HEIGHT)
        if detector is None:
            return 1

        cap = cv2.VideoCapture(CAMERA_INDEX)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        if not cap.isOpened():
            log.error("Failed to open camera index %d.", CAMERA_INDEX)
            return 1

        log.info("Tracking started (headless=%s). Press Ctrl+C or 'q' to quit.", args.headless)
        cx, cy = FRAME_WIDTH / 2.0, FRAME_HEIGHT / 2.0
        stable_frames = 0
        last_log_t = 0.0

        while True:
            ok, frame = cap.read()
            if not ok:
                continue

            h, w = frame.shape[:2]
            detector.setInputSize((w, h))
            _, faces = detector.detect(frame)

            if faces is not None and len(faces) > 0:
                # Track largest detected face
                face = max(faces, key=lambda f: f[2] * f[3])
                x, y, bw, bh = [int(v) for v in face[:4]]
                fx = x + bw / 2.0
                fy = y + bh * FOREHEAD_Y_OFFSET_RATIO

                err_x = fx - cx
                err_y = fy - cy

                d_pan = 0.0 if abs(err_x) < DEADBAND_PX else _clamp(
                    (-1 if INVERT_PAN else 1) * err_x * KP_PAN, -MAX_STEP_DEG, MAX_STEP_DEG
                )
                d_tilt = 0.0 if abs(err_y) < DEADBAND_PX else _clamp(
                    (-1 if INVERT_TILT else 1) * err_y * KP_TILT, -MAX_STEP_DEG, MAX_STEP_DEG
                )
                pan, tilt = gimbal.step(d_pan, d_tilt)

                aligned = abs(err_x) < DEADBAND_PX and abs(err_y) < DEADBAND_PX
                stable_frames = (stable_frames + 1) if aligned else 0

                status_text = "TRACKING"
                color = (0, 200, 255)
                if stable_frames >= TEMP_STABLE_FRAMES and (time.time() - last_log_t) > 2.5:
                    temp_c = sensor.read_object_temp_c()
                    amb_c = sensor.read_ambient_temp_c()
                    is_fever = temp_c >= FEVER_THRESHOLD_C
                    status_text = f"{temp_c:.1f}C {'FEVER!' if is_fever else 'OK'}"
                    color = (0, 0, 255) if is_fever else (0, 255, 0)
                    _append_csv(Path(LOG_CSV_PATH), temp_c, amb_c, pan, tilt, "FEVER_ALERT" if is_fever else "NORMAL")
                    log.info("Forehead=%.2f°C | Ambient=%.2f°C | Pan=%.1f° Tilt=%.1f° | %s",
                             temp_c, amb_c, pan, tilt, status_text)
                    last_log_t = time.time()

                if not args.headless:
                    cv2.rectangle(frame, (x, y), (x + bw, y + bh), (255, 180, 0), 2)
                    cv2.circle(frame, (int(fx), int(fy)), 7, color, -1)
                    cv2.putText(frame, f"{status_text} | P:{pan:.0f} T:{tilt:.0f}", (x, max(20, y - 10)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            else:
                stable_frames = 0

            if not args.headless:
                cv2.drawMarker(frame, (int(cx), int(cy)), (255, 255, 255), cv2.MARKER_CROSS, 18, 1)
                cv2.imshow("2-DOF YuNet Forehead Temp Tracker", frame)
                if (cv2.waitKey(1) & 0xFF) == ord("q"):
                    break

        cap.release()
        if not args.headless:
            cv2.destroyAllWindows()
    except KeyboardInterrupt:
        log.info("Stopped by user.")
    finally:
        gimbal.home()
        gimbal.close()
        sensor.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
