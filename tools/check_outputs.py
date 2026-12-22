"""Local format preflight only. The supplied MATLAB checker remains authoritative."""
import csv
import math
import sys
from pathlib import Path

from PIL import Image

DEFAULT = Path(__file__).resolve().parents[1] / "MazeDev/controllers/maze_explorer"
TIME = "explore_start_s,explore_end_s,explore_duration_s,goal_reached_s,cells_visited,signs_found"


def rows(file, header=None):
    with file.open(encoding="utf-8-sig", newline="") as stream:
        data = csv.reader(stream)
        if header and next(data, []) != header.split(","):
            raise ValueError(f"expected header {header}")
        for row in data:
            if row:
                yield row


def numbers(row, width):
    result = list(map(float, row))
    if len(result) != width or not all(map(math.isfinite, result)):
        raise ValueError(f"expected {width} finite numbers")
    return result


def check(folder, name):
    file = folder / name
    if name == "wallmap.csv":
        data = list(rows(file))
        if len(data) != 15 or not all(
            x.is_integer() and 0 <= x <= 15 for row in data for x in numbers(row, 15)
        ):
            raise ValueError("expected 15 x 15 integers in 0..15")
    elif name == "pose_log.csv":
        last, count = -math.inf, 0
        for count, row in enumerate(rows(file), 1):
            t, x, y, yaw = numbers(row, 4)
            if t <= last or abs(yaw) > 3.2:
                raise ValueError(f"invalid time or heading at row {count}")
            last = t
        if count < 10:
            raise ValueError("fewer than 10 samples")
    elif name == "signs_found.csv":
        seen = set()
        for row in rows(file, "number,score,row,col,side,time"):
            n, score, r, c, side, t = row
            n, r, c = int(n), int(r), int(c)
            numbers([score, t], 2)
            if n in seen or not (0 <= n <= 11 and 1 <= r <= 15 and 1 <= c <= 15):
                raise ValueError(f"duplicate or invalid sign {row}")
            if side not in {"N", "E", "S", "W"}:
                raise ValueError(f"invalid wall side {side}")
            seen.add(n)
            with Image.open(folder / "signs" / f"sign_{n}.png") as image:
                if image.format != "PNG":
                    raise ValueError("expected PNG")
                image.verify()
    elif name == "signs":
        if not any(file.glob("sign_*.png")):
            raise ValueError("no sign photos")
    elif name == "confidence_log.csv":
        for row in rows(file, "time,confidence,dx,dy,dheading"):
            numbers(row, 5)
    elif name == "exploration_times.csv":
        (row,) = rows(file, TIME)
        numbers(row, 6)


def main(folder):
    failed = False
    for name in ("wallmap.csv", "pose_log.csv", "signs_found.csv", "signs",
                 "confidence_log.csv", "exploration_times.csv"):
        try:
            check(folder, name)
            print("PASS", name)
        except (OSError, ValueError, csv.Error, SyntaxError) as error:
            failed = True
            print("FAIL", name, error)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT))
