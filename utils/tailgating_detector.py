"""
Tailgating Detector — checks safe following distance between vehicles in the same lane.
"""

import time
import config as cfg


class TailgatingDetector:
    def __init__(self):
        # (leader_id, follower_id) -> last_alert_time
        self.alert_cooldowns: dict[tuple[int, int], float] = {}

    def check(self, active_tracks: list[dict]) -> list[tuple[int, int]]:
        """
        Checks active tracks for tailgating violations.
        Returns list of (leader_id, follower_id) tuples.
        """
        if len(active_tracks) < 2:
            return []

        now = time.time()
        min_speed = getattr(cfg, "TAILGATE_MIN_SPEED_KMPH", 20)
        min_dist = getattr(cfg, "TAILGATE_MIN_DIST_PX", 80)
        lane_tol = getattr(cfg, "TAILGATE_SAME_LANE_TOL", 60)
        allowed_dir = getattr(cfg, "ALLOWED_DIRECTION", "down")

        violations = []
        n = len(active_tracks)

        for i in range(n):
            for j in range(i + 1, n):
                t1 = active_tracks[i]
                t2 = active_tracks[j]

                # Check lateral lane alignment
                if abs(t1["cx"] - t2["cx"]) > lane_tol:
                    continue

                # Speed check (both should be moving at speed)
                s1 = t1.get("speed_kmph", 0)
                s2 = t2.get("speed_kmph", 0)
                if s1 < min_speed and s2 < min_speed:
                    continue

                # Identify leader vs follower
                # If traffic moves down, leader is further down (higher y)
                if allowed_dir == "down":
                    leader = t1 if t1["cy"] > t2["cy"] else t2
                    follower = t2 if t1["cy"] > t2["cy"] else t1
                    y_gap = leader["bbox"][1] - follower["bbox"][3]
                elif allowed_dir == "up":
                    leader = t1 if t1["cy"] < t2["cy"] else t2
                    follower = t2 if t1["cy"] < t2["cy"] else t1
                    y_gap = follower["bbox"][1] - leader["bbox"][3]
                else:
                    leader = t1 if t1["cx"] > t2["cx"] else t2
                    follower = t2 if t1["cx"] > t2["cx"] else t1
                    y_gap = abs(t1["cx"] - t2["cx"])

                # Fallback to center-to-center distance if boxes overlap slightly
                dist = y_gap if y_gap > 0 else abs(leader["cy"] - follower["cy"])

                if 0 < dist < min_dist:
                    lid = leader["track_id"]
                    fid = follower["track_id"]
                    pair = (lid, fid)

                    # Cooldown to avoid alert flood
                    if now - self.alert_cooldowns.get(pair, 0) > 4.0:
                        self.alert_cooldowns[pair] = now
                        violations.append(pair)

        return violations
