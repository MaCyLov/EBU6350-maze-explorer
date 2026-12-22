#!/bin/zsh
set -eu
export PYTHONDONTWRITEBYTECODE=1
cd "${0:A:h}"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8 WEBOTS_HOME=/Applications/Webots.app
unset PYTHONPATH PYTHONHOME
"$WEBOTS_HOME/Contents/MacOS/webots" --version
.venv/bin/python -V
.venv/bin/python -m pip check
.venv/bin/python -m pytest -q tests
