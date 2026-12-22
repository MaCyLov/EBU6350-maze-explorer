"""Random maze supervisor: one world file, 1000 mazes.

At start-up it picks one maze from ../../mazes/maze000.json .. maze999.json at random (or
the one named by the environment variable MAZE_MAP, e.g. maze417), builds its walls into the scene, places the
twelve signs on twelve random legal slots of that maze, and places two near-zero-friction ice
patches on two random straight corridor cells, each under one wheel track (MAZE_SIGN_SEED
for a repeatable draw of signs and patches). It then times the e-puck from the start cell to the goal cell and logs the true pose
to maze_run.csv. The map id and the sign positions of the run are written to
run_truth.csv, and the true pose to maze_run.csv, only when the goal is reached or the
simulation is stopped or reset (so the robot controller cannot read them during the run).
"""
import os, glob, json, random, time
from controller import Supervisor

U = 0.25
WALL_H = 0.10
N_SIGNS = 12
HERE = os.path.dirname(os.path.abspath(__file__))
MAZES = sorted(glob.glob(os.path.join(HERE, "..", "..", "mazes", "*.json")))

sup = Supervisor()
dt = int(sup.getBasicTimeStep())

# ---- choose the maze
want = os.environ.get("MAZE_MAP")
path = next((m for m in MAZES if os.path.basename(m)[:-5] == want), None) if want else None
if path is None:
    path = random.choice(MAZES)
M = json.load(open(path))
START, GOAL = M["start_xy"], M["goal_xy"]

# ---- build the walls: one Solid with every box as a child, and the same group as bounding object
parts = []
for i, (x, y, z, bx, by, bz) in enumerate(M["boxes"]):
    app = "DEF WALL_APP PBRAppearance { baseColor 0.85 0.85 0.8 roughness 0.9 metalness 0 }" if i == 0 else "USE WALL_APP"
    parts.append(f"Pose {{ translation {x:.4f} {y:.4f} {z:.4f} children [ Shape {{ appearance {app} geometry Box {{ size {bx:.4f} {by:.4f} {bz:.4f} }} }} ] }}")
walls = "DEF WALLS Solid { children [ DEF WALL_SHAPES Group { children [ " + " ".join(parts) + \
        " ] } ] name \"maze walls\" model \"maze\" boundingObject USE WALL_SHAPES }"
holder = sup.getFromDef("WALLS_HOLDER").getField("children")
stale = holder.getCount()
for _ in range(stale):                      # a world saved with a maze in it: throw that maze away first
    holder.removeMF(0)
if stale:
    print(f"[maze] removed {stale} wall node(s) left in the world file; please do not save the world with a maze loaded")
holder.importMFNodeFromString(-1, walls)
# robot back to the start cell in case the world was saved mid-run
ep = sup.getFromDef("EPUCK")
ep.getField("translation").setSFVec3f([START[0], START[1], 0.0]); ep.getField("rotation").setSFRotation([0, 0, 1, 0]); ep.resetPhysics()

# ---- place the signs
seed_env = os.environ.get("MAZE_SIGN_SEED")
seed = int(seed_env) if seed_env else int(time.time())
rng = random.Random(seed)
order = M["slots"][:]; rng.shuffle(order); chosen = []
for s in order:
    if len(chosen) == N_SIGNS: break
    if any(abs(s[0] - c[0]) + abs(s[1] - c[1]) < 2 for c in chosen): continue
    chosen.append(s)
for s in order:
    if len(chosen) == N_SIGNS: break
    if s not in chosen and all((s[0], s[1]) != (c[0], c[1]) for c in chosen): chosen.append(s)
truth_rows = []
for k, s in enumerate(chosen):
    node = sup.getFromDef(f"SIGN_{k}")
    node.getField("translation").setSFVec3f([s[3], s[4], 0.0])
    node.getField("rotation").setSFRotation([0, 0, 1, s[5]])
    truth_rows.append(f"{M['id']},{seed},{k},{s[0]},{s[1]},{s[2]},{s[3]},{s[4]}\n")
# ---- place two ice patches (friction 0.05, one twentieth of the floor) on random straight corridor cells, each under one
#      wheel track only, so the robot veers when it drives over it; same seed as the signs
sign_cells = {(s[0], s[1]) for s in chosen}
cands = [c for c in M.get("straight_cells", []) if (c[0], c[1]) not in sign_cells]
rng.shuffle(cands)
ice = []
for c in cands:
    if len(ice) == 2: break
    if ice and abs(c[0] - ice[0][0]) + abs(c[1] - ice[0][1]) < 4: continue
    ice.append(c)
ice_rows = []; ice_cells = []
for k, c in enumerate(ice):
    r, col, kind = c
    cx, cy = (col - 0.5) * U, -(r - 0.5) * U
    side = rng.choice([-1, 1])                      # which wheel track: +1 left of the corridor axis, -1 right
    off = 0.0625                                    # strip 0.125 m wide: the whole half of the corridor on that side
    if kind == "EW":                                # corridor runs east-west: patch long along x, offset in y
        x, y, rot = cx, cy + side * off, 0.0
    else:                                           # corridor runs north-south: offset in x, rotate 90 degrees
        x, y, rot = cx + side * off, cy, 1.5708
    node = sup.getFromDef(f"ICE_{k}")                # the visible (collision-free) marker of the patch
    node.getField("translation").setSFVec3f([x, y, 0.0002])
    node.getField("rotation").setSFRotation([0, 0, 1, rot])
    ice_rows.append(f"ICE,{k},{r},{col},{kind},{x:.4f},{y:.4f}\n")
    ice_cells.append((r, col, kind, side))

# ---- ice by wheel material. The floor stays one plain surface (a tiled collision floor was
# tried and its seams stopped the wheels). Instead the robot is a local copy of the e-puck
# PROTO (protos/EpuckIce.proto) whose two wheel contact materials are fields; every step the
# referee checks which wheel is over a patch and sets that wheel's material to "ice", so the
# ContactProperties pair ice/default applies to that wheel alone.
ice_rects = []                                      # (cx, cy, half-length in x, half-length in y)
for (r, col, kind, side) in ice_cells:
    cx, cy = (col - 0.5) * U, -(r - 0.5) * U
    if kind == "EW": ice_rects.append((cx, cy + side * 0.0625, 0.125, 0.0625))
    else:            ice_rects.append((cx + side * 0.0625, cy, 0.0625, 0.125))
def on_ice(px, py):
    return any(abs(px - cx) < hx and abs(py - cy) < hy for (cx, cy, hx, hy) in ice_rects)
wheel_fields = (ep.getField("leftWheelMaterial"), ep.getField("rightWheelMaterial"))
wheel_state = ["default", "default"]
print(f"[maze] map {M['id']} loaded ({len(M['boxes'])} wall boxes), {len(chosen)} signs and {len(ice)} ice patches placed (seed {seed}); truth in run_truth.csv")

# ---- referee. The true pose and the sign truth are kept in memory and written only when the
# goal is reached or the simulation stops, so a robot controller cannot read them during the run.
robot = sup.getFromDef("EPUCK")
trans = robot.getField("translation"); rot = robot.getField("rotation")
pose_rows = ["t,x,y,yaw\n"]
t_start = None; done = False
def write_outputs():
    with open(os.path.join(HERE, "maze_run.csv"), "w") as f:
        f.writelines(pose_rows)
    with open(os.path.join(HERE, "run_truth.csv"), "w") as f:
        f.write("map,sign_seed,number,row,col,side,x,y\n"); f.writelines(truth_rows)
        f.write("# ice patches: ICE,index,row,col,corridor,x,y\n"); f.writelines(ice_rows)
while sup.step(dt) != -1:
    x, y, _ = trans.getSFVec3f()
    ax, ay, az, ang = rot.getSFRotation()
    yaw = ang if az >= 0 else -ang
    t = sup.getTime()
    # wheels are 0.026 m either side of the centre; switch each one's material as it crosses a patch
    import math as _m
    for k, sgn in ((0, 1), (1, -1)):
        wx = x - sgn * 0.026 * _m.sin(yaw); wy = y + sgn * 0.026 * _m.cos(yaw)
        want = "ice" if on_ice(wx, wy) else "default"
        if want != wheel_state[k]:
            wheel_fields[k].setSFString(want); wheel_state[k] = want
    pose_rows.append(f"{t:.3f},{x:.4f},{y:.4f},{yaw:.4f}\n")
    if t_start is None and max(abs(x - START[0]), abs(y - START[1])) > U / 2:
        t_start = t; print(f"[maze] e-puck left the start cell at t = {t:.2f} s")
    if not done and max(abs(x - GOAL[0]), abs(y - GOAL[1])) < U / 2:
        done = True; print(f"[maze] GOAL reached at t = {t:.2f} s, elapsed {t - (t_start or 0.0):.2f} s")
        write_outputs()
write_outputs()
print("[maze] maze_run.csv and run_truth.csv written")
