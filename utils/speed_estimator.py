"""
Speed Estimator — calculates vehicle speed using pixel displacement over time
and maps coordinates to configured traffic zones.
"""

import math
from collections import deque
import config as cfg


class SpeedEstimator:
    def __init__(self, fps: float = 30.0):
        self.fps = fps if fps > 0 else cfg.FPS_CAP
        self.track_history: dict[int, deque] = {}
        self.speed_history: dict[int, deque] = {}

    def update(self, track_id: int, cx: float, cy: float) -> float:
        """
        Update position for track_id and calculate rolling average speed in km/h.
        """
        if track_id not in self.track_history:
            self.track_history[track_id] = deque(maxlen=cfg.SPEED_SMOOTH_N)
            self.speed_history[track_id] = deque(maxlen=cfg.SPEED_SMOOTH_N)

        history = self.track_history[track_id]
        history.append((cx, cy))

        if len(history) < 2:
            return 0.0

        # Calculate speed between the most recent 2 points
        p_prev = history[-2]
        p_curr = history[-1]
        dist_px = math.hypot(p_curr[0] - p_prev[0], p_curr[1] - p_prev[1])

        # Convert to real-world units
        # speed (m/s) = (dist_px / pixels_per_meter) * fps
        ppm = max(cfg.PIXELS_PER_METER, 1.0)
        speed_mps = (dist_px / ppm) * self.fps
        speed_kmph = speed_mps * cfg.SPEED_KMPH_FACTOR

        speeds = self.speed_history[track_id]
        speeds.append(speed_kmph)

        return float(sum(speeds) / len(speeds))

    def get_zone(self, cy: float) -> tuple[str, int]:
        """
        Returns (zone_name, speed_limit_kmph) based on y-coordinate.
        """
        for zone_name, info in cfg.ZONES.items():
            y_min, y_max = info.get("y_range", (0, cfg.FRAME_HEIGHT))
            if y_min <= cy <= y_max:
                return zone_name, info.get("limit", 60)

        return "main_road", 60
