#!/usr/bin/env bash
set -euo pipefail

export DISPLAY=:99

Xvfb :99 -screen 0 1280x800x24 -ac &
XVFB_PID=$!

cleanup() {
  if ps -p "${XVFB_PID}" >/dev/null 2>&1; then
    kill "${XVFB_PID}" || true
  fi
}

trap cleanup EXIT INT TERM

sleep 1
sleep infinity
