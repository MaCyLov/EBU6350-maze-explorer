#!/bin/zsh
set -eu
export PYTHONDONTWRITEBYTECODE=1
cd "${0:A:h}"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
export WEBOTS_HOME="$PWD/.dev/Webots.app"
export PATH="$PWD/.venv/bin:$PATH"
unset PYTHONHOME PYTHONPATH MAZE_MAP MAZE_SIGN_SEED
exec "$WEBOTS_HOME/Contents/MacOS/webots" --stdout --stderr --mode=${SPEED:-realtime} "$@" "$PWD/MazeDev/worlds/random_maze.wbt"
