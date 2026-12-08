#!/bin/bash
cd "$(dirname "$(realpath "$0")")" || exit 1
source .venv/bin/activate || exit 1
exec python -m game_input.launcher
