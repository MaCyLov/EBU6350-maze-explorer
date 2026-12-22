"""Grid coordinates are 1-based. Direction indices follow positive yaw."""
from collections import deque

GOAL = (15, 15)
DELTA = ((0, 1), (-1, 0), (0, -1), (1, 0))
BITS = (2, 1, 8, 4)
SIDE = "ENWS"
PITCH = 0.25


def centre(cell):
    r, c = cell
    return (c - .5) * PITCH, (.5 - r) * PITCH


def neighbour(cell, direction):
    dr, dc = DELTA[direction]
    return cell[0] + dr, cell[1] + dc


class Grid:
    def __init__(self):
        self.edges = {(r, c): [None] * 4 for r in range(1, 16) for c in range(1, 16)}
        self.visited = set()
        for cell in self.edges:
            for d in range(4):
                if neighbour(cell, d) not in self.edges:
                    self.edges[cell][d] = True

    def observe(self, cell, d, wall):
        other = neighbour(cell, d)
        if other in self.edges:
            self.edges[cell][d] = self.edges[other][(d + 2) % 4] = wall

    def table(self):
        for row in range(1, 16):
            yield [sum(bit for bit, wall in zip(BITS, self.edges[row, col]) if wall is not False)
                   if (row, col) in self.visited else 15 for col in range(1, 16)]

    def route(self, start, heading, finish=False):
        """Breadth-first search over measured open edges. Exclude goal during coverage."""
        queue = deque([(start, heading, [])])
        seen = {start}
        while queue:
            cell, face, path = queue.popleft()
            if (cell == GOAL if finish else cell not in self.visited):
                return path
            for turn in (0, 1, -1, 2):
                d = (face + turn) % 4
                nxt = neighbour(cell, d)
                if self.edges[cell][d] is not False or nxt in seen or (nxt == GOAL and not finish):
                    continue
                seen.add(nxt)
                queue.append((nxt, d, path + [d]))
        return None
