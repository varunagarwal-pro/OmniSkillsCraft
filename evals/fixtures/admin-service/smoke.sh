#!/usr/bin/env bash
# Run while the server is up.
set -e
base="http://127.0.0.1:${PORT:-8099}"
curl -fsS -o /dev/null "$base/health" && echo "health ok"
curl -fsS -o /dev/null "$base/admin" && echo "admin ok"
