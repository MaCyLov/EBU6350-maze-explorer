"""Webots-only test harness. Never included in the actual project or trials."""
from math import cos, sin
from normal_controller import Explorer, QUARTER, End


class Probe(Explorer):
    injected = None

    def step(self, speed=0., steer=0., ray=None):
        if self.injected is None and ray is not None and speed > 0:
            # Simulate an odometry underestimate, without changing the world.
            self.x -= .12 * cos(self.face * QUARTER)
            self.y -= .12 * sin(self.face * QUARTER)
            self.injected = self.t
            print(f'[synthetic] t={self.t} axial_bias=-0.12 m')
        super().step(speed, steer, ray)
        if self.injected is not None and self.t - self.injected >= 12:
            raise End('synthetic-test-only')
        if self.t >= 90:
            raise End('no-test-ray')


if __name__ == '__main__':
    Probe().run()
