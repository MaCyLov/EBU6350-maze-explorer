EBU6350 | Self-monitoring maze explorer
Rui MA, Haotian LIU, Jiancheng DONG

Open worlds/random_maze.wbt in Webots R2025a and run in Fast mode. The
controller is Python (tested on Python 3.12.6). Use a Webots Python interpreter
with NumPy and Pillow. If needed, install once from this project directory
using python3 -m pip install -r requirements.txt in that environment.
Webots provides the controller module. No trained model is required.

Use Reload World to restart. Never save a generated world. On a fresh Webots
installation, allow the R2025a assets to load or use the official asset cache.
The project includes the two missing e-puck surface textures from that release.
The supplied world, maze definitions, referee, robot PROTO and check_outputs.m
are unchanged. Optional robot-window and remote-control plugins are unused.

NORMAL RUN
Leave CR_TRIAL, MAZE_MAP and MAZE_SIGN_SEED unset. RULE_ON defaults to True.
Console messages mark the map, sign readings, ice crossings, checks, planned
route and final stop. At the end the robot holds position. Wait for the
referee's GOAL message. The supplied results are replaced on startup.
Copy the folder before running if you want to retain the submitted example.

CONTROLLER FILES
controllers/maze_explorer/maze_explorer.py  sensor updates, control, exploration
controllers/maze_explorer/monitor.py        wall reference and confidence rule
controllers/maze_explorer/grid.py           shared wall edges and BFS routing
controllers/maze_explorer/vision.py         floor segmentation and digit matching
controllers/maze_explorer/templates/        supplied sign templates copied locally
controllers/maze_explorer/outputs.py        incremental evidence files
controllers/maze_explorer/check_outputs.m   supplied MATLAB format checker

During straight driving, a reliable wall reference and three consecutive
same-direction range discrepancies above 40 mm trigger an active recheck
when armed. Confidence below 0.5 causes a stop, alignment and a fresh
median measurement. The cooldown is 1.5 s. If no check is needed,
confidence_log.csv contains only the header. Normal grid fixes continue.
Task A also samples side IR during the existing cell-centre measurement
and uses nearby transverse walls at ordinary turns on the final route.
These passive updates run in both experimental conditions.
On a straight, non-icy segment the existing ice camera frame also
provides a cross-track estimate from the floor seam. A missing or
inconsistent seam is ignored. This is a passive Task A observation.

EXPERIMENT ONLY
Before launching Webots, set MAZE_MAP=maze417 and MAZE_SIGN_SEED=12345.
Set CR_TRIAL=on or CR_TRIAL=off for the two rule conditions, three runs each.
These modes stop the controller at 600 simulation seconds, proximity above
1000, or the goal. The robot stays stopped. Exit Webots to flush referee data.
Match by simulation time up to the controller stop. Save each run separately.
Remove all three environment variables before an ordinary run.

After each run execute check_outputs in MATLAB in controllers/maze_explorer/.
Accuracy must be evaluated separately against the referee after simulation.
