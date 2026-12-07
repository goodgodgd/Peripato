#!/bin/sh
# Peripato development environment: <repo>/.venv (uv), web server + authoring/research tools.
# Safe to run again. Needs uv (https://docs.astral.sh/uv/). The deployed copy uses server/setup.sh instead.
set -e
cd "$(dirname "$0")"
uv sync
# ffmpeg for yt-dlp clips and frame grabs: the static binary bundled with imageio-ffmpeg (no system ffmpeg needed)
ln -sf "$(.venv/bin/python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" .venv/bin/ffmpeg
# the 4 theme decks (design/themes/<theme>/templates.html) are not in git: build them from design/themes/src
.venv/bin/python design/themes/build.py >/dev/null
# requirements.txt files are exported from uv.lock; refresh them whenever dependencies change
uv export --no-dev --no-hashes --no-emit-project -q -o server/requirements.txt
uv export --no-hashes --no-emit-project -q -o requirements.txt
echo "ready: $(.venv/bin/python --version), ffmpeg $(.venv/bin/ffmpeg -version | head -1 | cut -d' ' -f3), yt-dlp $(.venv/bin/yt-dlp --version)"
