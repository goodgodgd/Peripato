#!/bin/sh
# Make server/.venv, install the web server's packages and build the theme decks. Safe to run again (murmur app deploy runs it each time).
# Set PYTHON to choose the interpreter; otherwise the first one that can make a venv (system python3 may lack ensurepip).
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  for py in "$PYTHON" python3.12 "$HOME"/.pyenv/versions/3.12*/bin/python3 python3; do
    [ -n "$py" ] && command -v "$py" >/dev/null 2>&1 && "$py" -c 'import ensurepip, venv' 2>/dev/null && break
    py=""
  done
  [ -n "$py" ] || { echo "no python3 with venv/ensurepip (install python3-venv or set PYTHON)" >&2; exit 1; }
  "$py" -m venv .venv
fi
.venv/bin/pip install -q --disable-pip-version-check -r requirements.txt
# the 4 theme decks (/themes/<theme>/templates.html) are not in git: build them from design/themes/src
.venv/bin/python ../design/themes/build.py decks >/dev/null
