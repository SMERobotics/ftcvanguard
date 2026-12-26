#!/usr/bin/env bash
set -e

if [[ -z "${1:-}" ]]; then
  echo "please provide a message for your migration!"
  exit 1
fi

uv run alembic revision --autogenerate -m "$*"
uv run alembic upgrade head
