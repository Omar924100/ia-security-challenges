#!/bin/sh
# Writes the runtime-injected flag to /run/ctf/flag (tmpfs; /flag is a
# symlink to it), then starts the app. The flag never lives in the image
# layers and the rootfs stays read-only.
set -eu
umask 077
printf '%s\n' "$FLAG" > /run/ctf/flag
chmod 444 /run/ctf/flag
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 \
  --no-server-header --limit-concurrency 64 --timeout-keep-alive 5
