"""
Dwell Tracker — detects stationary or stalled vehicles causing road obstruction.
"""

import time
import math
import config as cfg


class DwellTracker:
    def __init__(self):
        # track_id -> {"anchor": (x, y), "start_time": float, "frame_count": int, "last_alert": float}
        self.dwell_data: dict[int, dict] = {}

    def update(self, track_id: int, cx: float, cy: float) -> bool:
        """
        Returns True if vehicle has dwelled beyond DWELL_TIME_SECONDS.
        """
        now = time.time()
        move_thresh = getattr(cfg, "DWELL_MOVE_THRESHOLD", 5)
        dwell_limit = getattr(cfg, "DWELL_TIME_SECONDS", 30)

        if track_id not in self.dwell_data:
            self.dwell_data[track_id] = {
                "anchor": (cx, cy),
                "start_time": now,
                "frame_count": 1,
                "last_alert": 0.0,
            }
            return False

        data = self.dwell_data[track_id]
        data["frame_count"] += 1
        ax, ay = data["anchor"]
        dist = math.hypot(cx - ax, cy - ay)

        # Vehicle moved noticeably -> reset dwell anchor
        if dist > move_thresh:
            data["anchor"] = (cx, cy)
            data["start_time"] = now
            data["frame_count"] = 1
            return False

        # Stationary duration in seconds (wall-clock or frame-based for fast demos)
        elapsed_sec = now - data["start_time"]
        fps = getattr(cfg, "FPS_CAP", 30)
        frame_elapsed_sec = data["frame_count"] / max(fps, 1)

        effective_sec = max(elapsed_sec, frame_elapsed_sec)

        if effective_sec >= dwell_limit:
            # Alert cooldown: 5 seconds between repeated alerts for the same track
            if now - data["last_alert"] > 5.0:
                data["last_alert"] = now
                return True

        return False
