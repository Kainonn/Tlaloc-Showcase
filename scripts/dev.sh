#!/usr/bin/env sh
set -e

uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
