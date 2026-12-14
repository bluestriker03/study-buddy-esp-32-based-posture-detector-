import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from posture import Monitor, Settings, demo
from study import live, replay


def alerts(stream):
    monitor = Monitor(next(stream), Settings())
    return [i / 2 for i, block in enumerate(stream, 1) if monitor.update(block)[2]]


class StudyTests(unittest.TestCase):
    def test_demo(self):
        self.assertEqual(alerts(replay(demo())), [45, 100])

    def test_rotated_mount(self):
        data = demo()
        data[:, 1:] = data[:, [3, 1, 2]]
        self.assertEqual(alerts(replay(data)), [45, 100])

    def test_invalid_calibration(self):
        data = demo()
        data[250:500, 1:] = data[:250, 1:]
        with self.assertRaises(ValueError):
            next(replay(data))

    def test_interrupted_lean(self):
        data = demo()
        data[2000:2025, 1:] = 0
        self.assertEqual(alerts(replay(data)), [100])

    def test_serial(self):
        # simulated serial device and sample clock
        rows = iter(demo()[:, 1:])
        device = unittest.mock.MagicMock()
        device.__enter__.return_value = device
        device.readline.side_effect = lambda: (",".join(map(str, next(rows))) + "\n").encode()
        clock = iter([0, 5, 5, 10, 10, 10.5])
        with patch.dict(sys.modules, serial=SimpleNamespace(Serial=lambda *a, **kw: device)), \
                patch("builtins.input", return_value=""), patch("study.monotonic", lambda: next(clock)):
            stream = live("mock")
            next(stream)
            np.testing.assert_allclose(next(stream), demo()[500:525, 1:])
            stream.close()


if __name__ == "__main__":
    unittest.main()
