"""EBU6350 e-puck2. Run from Webots, not as a standalone program."""
import os
from math import atan2, sin, cos, pi
from statistics import median
import numpy as np
from PIL import Image
from controller import Robot
from grid import Grid, centre, neighbour, SIDE, GOAL
from outputs import Evidence
from monitor import OFFSET, PositionMonitor, reference
from vision import templates, recognise, ice_ahead, floor_offset

RULE_ON = True
TRIAL = os.environ.get('CR_TRIAL', '')
if TRIAL in ('on', 'off'):
    RULE_ON = TRIAL == 'on'
QUARTER = pi / 2
RAW = [19.8, 58.5, 111, 218.9, 531.9, 1052, 1780.5, 2000]
METRES = [0, .05, .10, .20, .50, 1, 1.70, 2]


def wrap(angle):
    return atan2(sin(angle), cos(angle))


def clip(x, limit):
    return min(limit, max(-limit, x))


class End(Exception):
    pass


class Explorer:
    def __init__(self):
        self.robot = Robot()
        self.dt = int(self.robot.getBasicTimeStep())
        self.grid, self.out = Grid(), Evidence()
        self.cell, self.face = (1, 1), 0
        self.x, self.y = centre(self.cell)
        self.yaw = self.t = self.left = self.right = 0.
        self.motors = [self.robot.getDevice(s + ' wheel motor') for s in ('left', 'right')]
        for m in self.motors:
            m.setPosition(float('inf'))
            m.setVelocity(0)
        self.enc = [self.robot.getDevice(s + ' wheel sensor') for s in ('left', 'right')]
        self.ps = [self.robot.getDevice('ps' + str(i)) for i in range(8)]
        self.tof = self.robot.getDevice('tof')
        self.gyro = self.robot.getDevice('gyro')
        self.cam = self.robot.getDevice('camera')
        for device in [*self.enc, *self.ps, self.tof, self.gyro]:
            device.enable(self.dt)
        self.masks = templates()
        self.ice_cells = set()
        self.cooldown = 0.
        self.monitor = PositionMonitor()
        self.confidence = 1.
        self.grid.visited.add(self.cell)
        self.out.record(self.grid, 0)

    def step(self, speed=0., steer=0., ray=None):
        for motor, command in zip(self.motors, (speed - steer, speed + steer)):
            motor.setVelocity(clip(command, 7.5))
        if self.robot.step(self.dt) == -1:
            raise SystemExit
        self.t = round(self.robot.getTime(), 3)
        l, r = (e.getValue() for e in self.enc)
        dl, dr = .02 * (l - self.left), .02 * (r - self.right)
        self.left, self.right = l, r
        dyaw = self.gyro.getValues()[2] * self.dt / 7510000
        self.x += .5 * (dl + dr) * cos(self.yaw + dyaw / 2)
        self.y += .5 * (dl + dr) * sin(self.yaw + dyaw / 2)
        self.yaw = wrap(self.yaw + dyaw)
        self.range = float(np.interp(self.tof.getValue(), RAW, METRES))
        self.out.pose.write(f'{self.t:.3f},{self.x:.6f},{self.y:.6f},{self.yaw:.6f}\n')
        self.confidence = self.monitor.update(ray, self.axis(), self.range, self.angle())
        if TRIAL in ('on', 'off') and self.t >= 600:
            raise End('600s')
        if TRIAL in ('on', 'off') and max(p.getValue() for p in self.ps) > 1000:
            raise End('proximity')
        if self.out.end and self.x > 3.5 and self.y < -3.5 and not self.out.goal:
            self.out.goal = self.t
            self.grid.visited.add(GOAL)
            self.out.record(self.grid, self.t)
            if TRIAL in ('on', 'off'):
                raise End('goal')
        if self.out.end and self.x > 3.54 and self.y < -3.54:
            self.out.goal = self.out.goal or self.t
            self.grid.visited.add(GOAL)
            raise End('goal')

    def axis(self):
        return (self.x, self.y, -self.x, -self.y)[self.face]

    def angle(self):
        return wrap(self.face * QUARTER - self.yaw)

    def turn(self, direction):
        self.face = direction
        for i in range(560):
            error = self.angle()
            if abs(error) < .009:
                self.step()
                if abs(self.angle()) < .014:
                    return
            else:
                self.step(0, clip(error * 36, 7.45))
        raise End('turn timeout')

    def distance(self, arrived=None):
        samples = [self.range]
        sides = []
        for _ in range(4):
            self.step()
            samples.append(self.range)
            if arrived is not None:
                sides.append((self.ps[2].getValue(), self.ps[5].getValue()))
        if sides:
            self.side_fix(arrived, [median(s) for s in zip(*sides)])
        return median(samples)

    def side_fix(self, cell, sensors):
        # Passive Task A update during the existing cell-centre range sample.
        # ps2 looks right, ps5 left. Ignore the noisy far end of the IR table.
        for offset, raw in zip((-1, 1), sensors):
            d = (self.face + offset) % 4
            if self.grid.edges[cell][d] is not True or not 94 <= raw <= 158:
                continue
            gap = float(np.interp(raw, [67.19, 104.09, 120, 158.03], [.07, .06, .05, .04]))
            # Half pitch minus sensor offset and half wall thickness.
            component = d % 2
            sign = 1 if d < 2 else -1
            target = centre(cell)[component] + sign * (.125 - .031 - .010 - gap)
            delta = target - (self.x, self.y)[component]
            if .012 < abs(delta) < .055:
                if component == 0:
                    self.x += delta
                else:
                    self.y += delta
                print(f'[side] t={self.t} axis={component} delta={delta:.4f}')
                return

    def fix(self, distance):
        # Facing an axis-aligned wall: its centre line is on the 25 cm lattice.
        # Offset from range sensor to robot centre plus half the wall thickness.
        if distance > 1.15:
            return
        wall = self.axis() + distance + OFFSET
        delta = round(wall / .25) * .25 - wall
        if abs(delta) < .09:
            self.x += delta * cos(self.face * QUARTER)
            self.y += delta * sin(self.face * QUARTER)

    def check(self, wall):
        before = self.x, self.y, self.yaw
        t, confidence = self.t, self.confidence
        self.step()
        self.turn(self.face)
        distance = self.distance()
        delta = wall - self.axis() - distance - OFFSET
        # A fresh measurement must agree before applying a large correction.
        if .045 <= distance <= 1.15 and abs(delta) < .20:
            self.x += delta * cos(self.face * QUARTER)
            self.y += delta * sin(self.face * QUARTER)
        dx, dy, da = self.x - before[0], self.y - before[1], wrap(self.yaw - before[2])
        self.out.checks.write(f'{t:.3f},{confidence:.5f},{dx:.6f},{dy:.6f},{da:.6f}\n')
        print(f'[check] t={t} confidence={confidence:.3f} correction={dx:.3f},{dy:.3f},{da:.3f}')
        self.cooldown = self.t + 1.5

    def photo(self, cell):
        self.cam.enable(self.dt)
        self.step()
        self.step()
        image = Image.frombytes('RGBA', (160, 120), self.cam.getImage(), 'raw', 'BGRA').convert('RGB')
        self.cam.disable()
        result = recognise(image, self.range, self.masks)
        if result:
            n, score = result
            if score > self.out.signs.get(n, (0,))[0]:
                self.out.signs[n] = (score, cell, self.face, self.t)
                image.save(f'signs/sign_{n}.png')
                print(f'[sign] t={self.t} number={n} score={score:.3f} cell={cell} side={SIDE[self.face]}')

    def scan(self):
        edges = self.grid.edges[self.cell]
        directions = {d for d, value in enumerate(edges) if value is None}
        # A shared wall observed from its other side may carry an unseen sign.
        directions.update(d for d in range(4) if edges[d] and edges[(d+2)%4] is not True)
        incoming = self.face
        calibrated = False
        while directions:
            d = min(directions, key=lambda k: min((k-self.face)%4, (self.face-k)%4))
            directions.remove(d)
            self.turn(d)
            dist = self.distance()
            self.grid.observe(self.cell, d, dist < .195)
            old_x, old_y = self.x, self.y
            self.fix(dist)
            # A transverse range after a straight move also measures cross-track drift.
            if not calibrated and (incoming - d) % 2 and dist < .42 and self.cell != (1, 1):
                lateral = (self.y-old_y, old_x-self.x, old_y-self.y, self.x-old_x)[incoming]
                self.yaw = wrap(self.yaw + clip(.12 * lateral / .25, .005))
                calibrated = True
            if dist < .195:
                self.photo(self.cell)

    def ice_edges(self, d):
        self.grid.observe(self.cell, d, False)
        for side in ((d+1)%4, (d-1)%4):
            self.grid.observe(self.cell, side, True)

    def correct_lateral(self, frame):
        # Reuse the routine ice image. No extra measurement or turn.
        observed = floor_offset(frame, self.angle())
        if observed is None:
            return
        cx, cy = centre(self.cell)
        dx, dy = self.x - cx, self.y - cy
        lateral = (dy, -dx, -dy, dx)[self.face]
        delta = observed - lateral
        # The image also includes heading drift over its look-ahead distance.
        # Ignore small discrepancies and reject possible seam mismatches.
        if .012 < abs(delta) < .045:
            shift = .7 * delta
            self.x -= shift * sin(self.face * QUARTER)
            self.y += shift * cos(self.face * QUARTER)
            self.yaw = wrap(self.yaw + clip(.12 * shift / .25, .005))
            print(f'[floor] t={self.t} offset={observed:.4f} shift={shift:.4f}')

    def drive(self, d):
        incoming = self.face
        self.turn(d)
        nxt = neighbour(self.cell, d)
        x, y = centre(nxt)
        dist = self.distance()
        old_x, old_y = self.x, self.y
        self.fix(dist)
        # On the final route there are no scans. A normal right-angle
        # turn exposes cross-track drift from the preceding straight run.
        if self.out.end and (incoming - d) % 2 and dist < .42:
            lateral = (self.y-old_y, old_x-self.x, old_y-self.y, self.x-old_x)[incoming]
            self.yaw = wrap(self.yaw + clip(.12 * lateral / .25, .005))
        ray = reference(self.axis(), dist)
        self.cam.enable(self.dt)
        self.step()
        self.step()
        frame = self.cam.getImage()
        ice = ice_ahead(frame)
        if ice and nxt != GOAL and dist > .43:
            self.ice_cells.add(nxt)
            print(f'[ice] t={self.t} ahead={nxt} heading={SIDE[d]}')
        self.cam.disable()
        crossing = self.cell in self.ice_cells or nxt in self.ice_cells
        if not crossing and not ice and incoming == d and abs(self.angle()) < .02:
            self.correct_lateral(frame)
        # Carry momentum across the patch. Restarting from rest with one
        # wheel on ice can turn encoder motion into almost pure wheel spin.
        beyond = neighbour(nxt, d)
        coast = nxt in self.ice_cells and (beyond != GOAL or self.out.end)
        captured = entered = False
        peak = 0.
        for i in range(180):
            dx, dy = x - self.x, y - self.y
            remaining = (dx, dy, -dx, -dy)[d]
            if coast and remaining <= .008:
                self.cell = nxt
                self.grid.visited.add(nxt)
                self.ice_edges(d)
                self.out.record(self.grid, self.t)
                nxt, coast, entered = beyond, False, False
                x, y = centre(nxt)
                continue
            if remaining < .125 and not entered:
                entered = True

                self.out.record(self.grid, self.t)
            if remaining < .002:
                break
            if not captured and .145 < self.range < .18 and remaining < .13:
                self.photo(nxt)
                captured = True
                continue
            if self.range < .045 and abs(self.angle()) < .15:
                break
            lateral = (dy, -dx, -dy, dx)[d]
            target = clip(atan2(lateral, max(.08, remaining)), .14)
            # Do not turn to centre the chassis while one wheel is on ice.
            if crossing:
                steer = clip(10 * self.angle(), 1.0)
            else:
                steer = clip(14 * (self.angle() + target), 2.2)
            peak = max(peak, abs(self.angle()))
            self.step(min(7.35, remaining * 950), steer, ray)
            if RULE_ON and self.confidence < .5 and self.t > self.cooldown:
                self.check(ray)
        else:
            raise End('translation timeout')
        self.step()
        self.turn(d)
        self.fix(self.distance(nxt))
        if self.cell in self.ice_cells:
            print(f'[recovery] t={self.t} exited={self.cell} peak={peak:.4f} yaw_residual={self.angle():.4f}')
        self.cell = nxt
        new = nxt not in self.grid.visited
        self.grid.visited.add(nxt)
        self.out.record(self.grid, self.t)
        if new and nxt in self.ice_cells and self.range > .195:
            # The brief restricts ice to straight, sign-free corridors. Confirm
            # forward clearance and avoid a pivot with one wheel on the patch.
            self.ice_edges(d)
        elif new:
            self.scan()
        print(f'[cell] {self.t} {nxt} {SIDE[d]} x={self.x:.3f} y={self.y:.3f} a={self.yaw:.3f} visited={len(self.grid.visited)} signs={len(self.out.signs)}')

    def run(self):
        try:
            for _ in range(6):
                self.step()
            print(f'[start] dt={self.dt} rule={RULE_ON} trial={TRIAL or "normal"}')
            self.scan()
            while True:
                self.out.record(self.grid, self.t)
                path = self.grid.route(self.cell, self.face)
                if path is None:
                    break
                self.drive(path[0])
            self.out.end = self.t
            path = self.grid.route(self.cell, self.face, True)
            print('[plan]', path)
            if not path:
                raise End('no known path to goal')
            while path:
                self.drive(path[0])
                path = self.grid.route(self.cell, self.face, True)
            raise End('path exhausted')
        except End as reason:
            for m in self.motors:
                m.setVelocity(0)
            self.out.record(self.grid, self.t)
            print(f'[stop] t={self.t} reason={reason} cell={self.cell} heading={self.yaw:.4f}')
            while self.robot.step(self.dt) != -1:
                pass


if __name__ == '__main__':
    Explorer().run()
