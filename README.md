# Study Buddy | ESP32 Posture Monitoring

A wearable posture monitoring system that uses an ESP32 and ADXL345 accelerometer to detect sustained forward tilt and provide real-time reminders during study sessions.

## Features

- Personalized posture calibration
- Real-time acceleration monitoring at 50 Hz
- Configurable tilt and duration thresholds
- Temporary movement filtering
- Session visualization and CSV export

## Tech Stack

Python, C++, ESP32, ADXL345, NumPy, Pandas, Matplotlib, PySerial

## How It Works

The system calibrates using two reference positions and calculates forward tilt using 0.5-second acceleration windows. By default, a reminder is triggered when forward tilt reaches or exceeds 15° for 30 consecutive seconds.

## Try It Without Hardware

Run a simulated study session using Python 3.

```bash
python3 -m pip install -r requirements.txt
python3 study.py
```

## Hardware Setup

1. Connect the ADXL345 to the ESP32 using I²C (SDA GPIO21, SCL GPIO22).
2. Install the Adafruit ADXL345 and Unified Sensor libraries.
3. Upload `study_sensor/study_sensor.ino` using Arduino IDE.
4. Secure the sensor to an upper-chest strap.
5. Identify your serial port and start monitoring.

```bash
python3 -m serial.tools.list_ports
python3 study.py --port /dev/cu.usbserial-0001
```

Replace the example port with your device's port and follow the calibration prompts.

## Testing

```bash
python3 -m unittest
```

## Output

- `session.csv` — tilt measurements and reminder history
- `session.png` — forward tilt visualization over time

Press `Ctrl+C` to end a live session and generate the summary.

## Limitations

The system estimates upper-torso tilt relative to a personalized baseline. Sensor placement and movement may affect accuracy.
