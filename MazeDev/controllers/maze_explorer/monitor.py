"""Task C: confirm displacement against a fixed wall, not wheel skid alone."""
from collections import deque
from math import cos

OFFSET = .044  # sensor to chassis centre plus half wall thickness (m)
LIMIT = .040


def reference(axis, distance):
    """Anchor only a nearby, unambiguous wall after the routine grid fix."""
    wall = axis + distance + OFFSET
    snapped = round(wall / .25) * .25
    if .045 <= distance <= 1.15 and abs(snapped - wall) < .03:
        return snapped
    return None


class PositionMonitor:
    def __init__(self):
        self.samples = deque(maxlen=3)

    def update(self, wall, axis, distance, angle):
        # Turns and missing returns break continuity. Never mix two rays.
        if wall is None or not .045 <= distance <= 1.15 or abs(angle) > .065:
            self.samples.clear()
            return 1.
        error = wall - axis - (distance + OFFSET) * cos(angle)
        if self.samples and self.samples[-1] * error <= 0:
            self.samples.clear()
        self.samples.append(error)
        strength = min(map(abs, self.samples)) if len(self.samples) == 3 else 0.
        return 1 / (1 + strength / LIMIT)
