#!/usr/bin/env sh
set -e

uvicorn api.main:app --host ${APP_HOST:-0.0.0.0} --port ${APP_PORT:-8000}
