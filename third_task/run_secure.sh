#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source .venv/bin/activate 2>/dev/null || true
: "${PLUTO_KEY:?Задайте PLUTO_KEY=ваш_секрет}"
exec python pluto_chat_secure.py --cipher "${PLUTO_CIPHER:-aes128}" "$@"
