"""Webots R2025a device check. Wheels stay stopped until motion control is added."""
import sys
from controller import Robot

RULE_ON = True


def main():
    robot = Robot()
    dt = int(robot.getBasicTimeStep())
    for side in ("left", "right"):
        motor = robot.getDevice(f"{side} wheel motor")
        motor.setPosition(float("inf"))
        motor.setVelocity(0.0)
    names = ["left wheel sensor", "right wheel sensor", "gyro", "tof", "camera"]
    names.extend(f"ps{i}" for i in range(8))
    devices = {name: robot.getDevice(name) for name in names}
    for sensor in devices.values():
        sensor.enable(dt)
    for _ in range(5):
        if robot.step(dt) == -1:
            return
    cam = devices["camera"]
    frame = cam.getImage()
    assert len(frame) == 4 * cam.getWidth() * cam.getHeight()
    print(f"[ready] Python {sys.version.split()[0]} {sys.executable}, dt={dt}ms, "
          f"camera={cam.getWidth()}x{cam.getHeight()}, frame={len(frame)} bytes, "
          f"gyro={devices['gyro'].getValues()}, tof={devices['tof'].getValue()}, "
          f"IR={[devices[f'ps{i}'].getValue() for i in range(8)]}, "
          f"encoders={[devices[n].getValue() for n in names[:2]]}", flush=True)
    while robot.step(dt) != -1:
        pass


if __name__ == "__main__":
    main()
