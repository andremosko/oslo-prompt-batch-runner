#!/bin/bash
cd "$(dirname "$0")"
VENV=".venv"
[ ! -d "$VENV" ] && python3 -m venv "$VENV"
source "$VENV/bin/activate"
pip install -q -r requirements.txt 2>/dev/null
python run.py
