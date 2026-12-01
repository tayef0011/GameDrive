#!/bin/bash

cd "$HOME/GameDrive" || exit 1
source .venv/bin/activate
python -m game_input.manager
