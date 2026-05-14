#!/bin/sh
set -e

python -m app.db.wait_for_db
alembic upgrade head

exec "$@"
