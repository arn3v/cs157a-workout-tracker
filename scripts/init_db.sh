#!/usr/bin/env bash
set -euo pipefail

# Load .env if present
if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

MYSQL_HOST="${MYSQL_HOST:-127.0.0.1}"
MYSQL_PORT="${MYSQL_PORT:-3306}"
MYSQL_DATABASE="${MYSQL_DATABASE:-workout_tracker}"
MYSQL_ROOT_PASSWORD="${MYSQL_ROOT_PASSWORD:-root_pass_dev}"

if command -v docker >/dev/null 2>&1 && docker ps --format '{{.Names}}' | grep -qx 'workout_tracker_mysql'; then
  echo "Resetting schema and seed data inside Docker container workout_tracker_mysql..."
  docker exec -i workout_tracker_mysql mysql -u root -p"${MYSQL_ROOT_PASSWORD}" < db/create_schema.sql
  docker exec -i workout_tracker_mysql mysql -u root -p"${MYSQL_ROOT_PASSWORD}" "${MYSQL_DATABASE}" < db/initialize_data.sql
  echo "Done (Docker MySQL)."
else
  MYSQL_BIN="${MYSQL_BIN:-mysql}"
  echo "Resetting schema and seed data on local MySQL (${MYSQL_HOST}:${MYSQL_PORT})..."
  "${MYSQL_BIN}" -h "${MYSQL_HOST}" -P "${MYSQL_PORT}" -u root -p"${MYSQL_ROOT_PASSWORD}" < db/create_schema.sql
  "${MYSQL_BIN}" -h "${MYSQL_HOST}" -P "${MYSQL_PORT}" -u root -p"${MYSQL_ROOT_PASSWORD}" "${MYSQL_DATABASE}" < db/initialize_data.sql
  echo "Done (local MySQL)."
fi
