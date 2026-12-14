from dataclasses import dataclass

import numpy as np

RATE = 50
SIZE = 25
DT = SIZE / RATE
COLUMNS = ["time_s", "x_m_s2", "y_m_s2", "z_m_s2"]


def unit(vector):
    return vector / np.linalg.norm(vector)


@dataclass
class Settings:
    angle: float = 15
    delay: float = 30
    recovery: float = 5


def orientation(samples):
    # gravity estimate during low motion
    mean = samples.mean(axis=0)
    if not 8.3 <= np.linalg.norm(mean) <= 11.3:
        return None
    if np.linalg.norm(samples.std(axis=0)) > 0.65:
        return None
    return unit(mean)


def calibrate(samples):
    # neutral reference followed by a forward reference
    refs = [orientation(block) for block in np.split(samples, 2)]
    if any(ref is None for ref in refs):
        raise ValueError("Hold still during both reference poses and check units")
    neutral, forward = refs
    cosine = np.clip(neutral @ forward, -1, 1)
    if not 10 <= np.degrees(np.arccos(cosine)) <= 75:
        raise ValueError("Use two distinct poses about 10–75 degrees apart")
    return neutral, unit(forward - cosine * neutral)


class Monitor:
    def __init__(self, refs, settings):
        self.neutral, self.forward = refs
        self.settings = settings
        self.tilt_time = self.return_time = 0
        self.active = False

    def update(self, samples):
        direction = orientation(samples)
        if direction is None:
            # interrupted timer during movement or invalid readings
            self.tilt_time = self.return_time = 0
            return np.nan, "unscored", False

        # signed tilt in the calibrated forward plane
        angle = np.degrees(np.arctan2(direction @ self.forward, direction @ self.neutral))
        high = angle >= self.settings.angle
        self.tilt_time = self.tilt_time + DT if high else 0
        reminder = False
        if self.active:
            # lower reset angle for stable rearming
            recovered = abs(angle) <= self.settings.angle * 0.65
            self.return_time = self.return_time + DT if recovered else 0
            if self.return_time >= self.settings.recovery:
                self.active = False
                self.return_time = 0
        elif self.tilt_time >= self.settings.delay:
            reminder = self.active = True

        state = "forward" if high else "below_threshold"
        return angle, state, reminder


def demo():
    # five seconds per reference pose, then two study intervals
    rng = np.random.default_rng(8)
    time = np.arange(120 * RATE) / RATE
    degrees = np.zeros_like(time)
    for start, end, angle in [(5, 10, 28), (15, 20, 23), (25, 65, 22),
                              (70, 75, -18), (80, 115, 25)]:
        degrees[(time >= start) & (time < end)] = angle
    theta = np.radians(degrees)
    data = np.column_stack([np.sin(theta), np.zeros_like(theta), np.cos(theta)])
    data = 9.81 * data + rng.normal(0, 0.08, data.shape)
    data[21 * RATE:22 * RATE] = 0  # sample dropout
    return np.column_stack([time, data])
