#!/usr/bin/env bash
# Start/stop Peripato's local TTS engines (server/tts/<engine>/server.py, each with its own .venv).
#   server/tts/run.sh start|stop|restart|status [engine ...]     (no engine = all)
#   TTS_GPU=1 server/tts/run.sh start voxcpm2    overrides the GPU for the engines started
# Logs: data/logs/tts-<engine>.log, pid files: data/logs/tts-<engine>.pid
# The Murmur services (Supertonic :8713, Fish :8716, STT :8701) are not managed here.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
LOGS="$ROOT/data/logs"
mkdir -p "$LOGS"

# engine  port  gpu   (GPU 0 also holds Murmur STT ~2.3 GB; GPU 1 holds Murmur Fish ~7.6 GB while it is loaded)
ENGINES="qwen3:8721:0 voxcpm2:8722:0 ming:8723:1 cosyvoice3:8724:1"

spec() { for e in $ENGINES; do [ "${e%%:*}" = "$1" ] && echo "$e" && return; done; }

start() {
  local s port gpu
  s=$(spec "$1") || true; [ -z "$s" ] && { echo "unknown engine $1"; return 1; }
  port=$(echo "$s" | cut -d: -f2); gpu=${TTS_GPU:-$(echo "$s" | cut -d: -f3)}
  if [ -f "$LOGS/tts-$1.pid" ] && kill -0 "$(cat "$LOGS/tts-$1.pid")" 2>/dev/null; then
    echo "$1 already running (pid $(cat "$LOGS/tts-$1.pid"), port $port)"; return 0; fi
  [ -x "$HERE/$1/.venv/bin/python" ] || { echo "$1: no venv at $HERE/$1/.venv"; return 1; }
  ( cd "$HERE/$1" && exec env CUDA_VISIBLE_DEVICES="$gpu" PYTHONUNBUFFERED=1 TQDM_DISABLE=1 \
      nohup .venv/bin/python -m uvicorn server:app --host 127.0.0.1 --port "$port" >> "$LOGS/tts-$1.log" 2>&1 ) &
  echo $! > "$LOGS/tts-$1.pid"
  disown 2>/dev/null || true
  echo "$1 started (pid $(cat "$LOGS/tts-$1.pid"), port $port, GPU $gpu)"
}

stop() {
  local pidf="$LOGS/tts-$1.pid"
  if [ -f "$pidf" ] && kill -0 "$(cat "$pidf")" 2>/dev/null; then
    kill "$(cat "$pidf")"; for _ in $(seq 20); do kill -0 "$(cat "$pidf")" 2>/dev/null || break; sleep 0.5; done
    kill -0 "$(cat "$pidf")" 2>/dev/null && kill -9 "$(cat "$pidf")"
    echo "$1 stopped"
  else echo "$1 not running"; fi
  rm -f "$pidf"
}

status() {
  local s port; s=$(spec "$1"); port=$(echo "$s" | cut -d: -f2)
  if [ -f "$LOGS/tts-$1.pid" ] && kill -0 "$(cat "$LOGS/tts-$1.pid")" 2>/dev/null; then
    echo "$1 running pid $(cat "$LOGS/tts-$1.pid") port $port: $(curl -s -m 3 "http://127.0.0.1:$port/health")"
  else echo "$1 stopped (port $port)"; fi
}

cmd="${1:-status}"; shift || true
names="$*"; [ -z "$names" ] && names=$(for e in $ENGINES; do echo -n "${e%%:*} "; done)
for n in $names; do
  case "$cmd" in
    start) start "$n" ;;
    stop) stop "$n" ;;
    restart) stop "$n"; start "$n" ;;
    status) status "$n" ;;
    *) echo "usage: $0 start|stop|restart|status [engine ...]"; exit 2 ;;
  esac
done
