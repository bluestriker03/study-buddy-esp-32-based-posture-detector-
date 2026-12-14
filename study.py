import argparse
from pathlib import Path
from time import monotonic

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from posture import COLUMNS, DT, RATE, SIZE, Monitor, Settings, calibrate, demo

POSE = 5 * RATE


def replay(data):
    if data.shape[0] < 2 * POSE + SIZE:
        raise ValueError("Need two 5 s reference poses and at least 0.5 s of study data")
    if not np.isfinite(data).all() or not np.allclose(np.diff(data[:, 0]), 1 / RATE, atol=0.005):
        raise ValueError("Expected finite data at continuous 50 Hz with time in seconds")
    refs = calibrate(data[:2 * POSE, 1:])
    yield refs
    for i in range(2 * POSE, len(data) - SIZE + 1, SIZE):
        yield data[i:i + SIZE, 1:]


def live(port):
    import serial

    with serial.Serial(port, 115200, timeout=2) as device:
        def read(count):
            # one comma-separated xyz triple per sample
            rows = []
            start = monotonic()
            while len(rows) < count:
                line = device.readline().decode("ascii", errors="replace").strip()
                try:
                    values = [float(value) for value in line.split(",")]
                except ValueError:
                    values = []
                if len(values) != 3 or not np.isfinite(values).all():
                    raise ValueError("Expected three numeric values per line at 115200 baud")
                rows.append(values)
            if abs(monotonic() - start - count / RATE) > 0.3:
                raise ValueError("Check the 50 Hz serial sample rate and connection")
            return np.array(rows)

        blocks = []
        for pose in ["your usual upright position", "a comfortable forward lean"]:
            input(f"Hold {pose}. Press Enter and stay still for 5 seconds. ")
            device.reset_input_buffer()
            blocks.append(read(POSE))
        refs = calibrate(np.vstack(blocks))
        input("Return to your starting position. Press Enter to begin. Ctrl+C to finish. ")
        device.reset_input_buffer()
        yield refs
        while True:
            yield read(SIZE)


def report(rows, settings, folder):
    df = pd.DataFrame(rows, columns=["elapsed_s", "forward_deg", "state", "reminder"])
    df.to_csv(folder / "session.csv", index=False)
    valid = df.state != "unscored"
    high = df.state == "forward"
    print(f"Scored: {valid.sum() * DT:.1f} s | Unscored: {(~valid).sum() * DT:.1f} s")
    print(f"Forward tilt: {high.sum() * DT:.1f} s | Reminders: {df.reminder.sum()}")
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(df.elapsed_s, df.forward_deg, color="#126761", label="Forward tilt")
    ax.axhline(settings.angle, color="#a65914", ls="--", label="Personal threshold")
    alerts = df[df.reminder]
    ax.scatter(alerts.elapsed_s, alerts.forward_deg, color="#c93c47", s=55, zorder=3, label="Reminder")
    ax.set(xlabel="Study time (s)", ylabel="Tilt from baseline (degrees)")
    ax.set_title("Study session   /   Upper torso tilt", loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3)
    fig.tight_layout()
    fig.savefig(folder / "session.png", dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Personal study tilt reminder")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--port", help="ESP32 serial port")
    source.add_argument("--csv", help="50 Hz recording with two reference poses")
    parser.add_argument("--angle", type=float, default=15)
    parser.add_argument("--delay", type=float, default=30)
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    if not 1 <= args.angle <= 90 or not 0.5 <= args.delay <= 86400:
        parser.error("Choose 1–90 degrees and 0.5–86400 seconds")
    settings = Settings(args.angle, args.delay)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.port:
        stream = live(args.port)
    elif args.csv:
        stream = replay(pd.read_csv(args.csv)[COLUMNS].to_numpy(dtype=float))
    else:
        print("Simulated study session")
        stream = replay(demo())

    monitor = Monitor(next(stream), settings)
    rows = []
    try:
        for samples in stream:
            angle, state, reminder = monitor.update(samples)
            elapsed = (len(rows) + 1) * DT
            rows.append((elapsed, angle, state, reminder))
            if reminder:
                print(f"\a{elapsed:.1f} s | Sustained forward tilt. Time for a posture check?", flush=True)
    except KeyboardInterrupt:
        print("\nSession ended")
    finally:
        stream.close()
        if rows:
            report(rows, settings, args.out)


if __name__ == "__main__":
    main()
