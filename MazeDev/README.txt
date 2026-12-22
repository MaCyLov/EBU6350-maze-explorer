# EBU6350 maze project: student pack

Open `worlds/random_maze.wbt` in Webots R2025a (double-click it). Every time the world is
loaded, the referee picks one of 1000 mazes at random, places the twelve numbered signs and
the two ice patches at random positions inside it, and puts the robot on the green start tile
(top left, facing east); the red tile (bottom right) is the goal. The console tells you which
maze was drawn. Your controller
therefore has to work in any maze, and cannot know where the signs are.

- 15 x 15 cells, 0.25 m pitch, walls 0.02 m thick and 0.10 m high. Start cell (1,1), top
  left, robot facing east; goal cell (15,15), bottom right. Green and red floor tiles mark them.
- Two ice patches (low friction, one twentieth of the normal floor, light blue strips 0.25 m by 0.125 m, flush with the floor) cover one half of two
  random straight corridors in every run; one wheel runs over the ice, spins, and the robot
  veers. Your controller must notice and recover. Their positions are in `run_truth.csv` at
  the end of the run, with the signs. `MAZE_SIGN_SEED` fixes the signs and the ice together.
- Twelve blue signs numbered 0 to 11, 0.08 m square, on wall faces that a corridor runs
  straight into, so the camera sees each one on approach.
- Robot: e-puck2 with front time-of-flight sensor `tof`, eight IR sensors `ps0` to `ps7`,
  wheel encoders, gyro, camera 160 x 120.
- Write your controller in `controllers/maze_explorer/maze_explorer.m`. The file provided
  is a skeleton with the device set-up and the list of output files your controller must
  write (`wallmap.csv`, `signs_found.csv`, `pose_log.csv`, `exploration_times.csv`, and
  the sign images in `signs/`). Marking reads those files.
- `controllers/maze_supervisor/maze_supervisor.py` is the referee: it builds the maze,
  places the signs, times you from the start cell to the goal cell and, when you reach the
  goal or stop the simulation, writes the true pose log `maze_run.csv` and the true sign
  positions `run_truth.csv` next to itself. Use them to measure your own localisation and
  sign-detection error after a run. Do not edit the referee and do not call the Supervisor
  API from your controller; the marking run uses the referee as supplied.
- For repeatable experiments set two environment variables before launching Webots:
  `MAZE_MAP` (for example `maze417`) fixes the maze and `MAZE_SIGN_SEED` (for example `12345`)
  fixes the sign layout. On Windows: Settings > System > About > Advanced system settings >
  Environment Variables > New (user variable), then close and reopen Webots. To go back to
  random mazes, delete the variables. This is allowed and changes no file.
- `check_outputs.m` in your controller folder checks the format of your six output files; run
  it after every test run. The marking program uses the same checks.
- Keep `RULE_ON = true;` at the top of `maze_explorer.m` for submission; set it to false only
  for the "rule off" experiment runs described in the brief.
- Never save the world file from Webots (answer No if asked on closing). To start again with
  a new random maze use Reload World (File menu, Ctrl+Shift+R). If you do save by accident,
  the referee still clears the saved maze, but the signs and the viewpoint may be wrong; take
  a fresh copy of `worlds/random_maze.wbt` from the pack.
- MATLAB is the preferred language (skeleton, lectures and demonstrator help are in MATLAB),
  but a Python or C controller in the same folder that writes the same output files is marked
  in the same way.
- `mazes/` holds the 1000 maze definitions the referee draws from. Leave the folder in place.

Submit the whole `controllers/maze_explorer` folder (code plus the output files of one
complete run, with the console line naming the maze), your report and your individual
reflection.
