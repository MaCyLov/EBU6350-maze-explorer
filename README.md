# EBU6350 Maze Explorer

The Python controller runs in Webots R2025a. The supplied MATLAB format checker
remains in the controller directory. The repository also contains original
development records and older deliverables.

## Run the current version

1. Clone the repository or unzip [the v5 project](deliverables/v5/Webots-project.zip).
   The ZIP includes the full set of outputs from one run. Git omits generated
   logs and sign photographs in the working tree.
2. Install the packages in [MazeDev/requirements.txt](MazeDev/requirements.txt)
   in the Python environment selected in Webots. We used Python 3.12.
3. Leave `MAZE_MAP`, `MAZE_SIGN_SEED` and `CR_TRIAL` unset for normal use.
   Open `MazeDev/worlds/random_maze.wbt` and run in Fast mode.
   Use Reload World for another layout. Do not save the generated scene.
4. Wait for the referee's GOAL message. Copy the outputs before reloading.
   Run `check_outputs` in MATLAB from the student controller folder.
   See [the run guide](MazeDev/README.txt) for the paired experiment.

## Current evidence

- [Captioned Webots video](deliverables/v5/Webots-demo.mp4) and
  [matching slides](deliverables/v5/Presentation.pdf)
- [Five full runs compared with v4](analysis/monitor_v5.csv)
- [Six trial results](analysis/task_c_v5/trials.csv) and
  [error traces](analysis/task_c_v5/six_trials.png)
- [Rule and hypothesis history](hypothesis.md)

The historical stop and controlled odometry fault in the video are labelled
separately. The diagnostic wrapper in `tools/drift_probe.py` is excluded from
the project ZIP, full runs and six trials. Only the offline tools compare
estimates with the referee's records.

Files directly under `deliverables/`, including the group submission ZIP
and report, belong to earlier versions. Do not submit them as v5 results.
The report needs updated methods, measurements and confirmed contributions.
