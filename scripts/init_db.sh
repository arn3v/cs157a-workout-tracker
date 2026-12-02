#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Load .env if present
if [ -f "${REPO_ROOT}/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "${REPO_ROOT}/.env"
  set +a
fi

MYSQL_HOST="${MYSQL_HOST:-127.0.0.1}"
MYSQL_PORT="${MYSQL_PORT:-3306}"
MYSQL_USER="${MYSQL_USER:-workout_app}"
MYSQL_ROOT_PASSWORD="${MYSQL_ROOT_PASSWORD:-root_pass_dev}"
TARGET_DB="${1:-${DEMO_DATABASE:-workout_tracker_demo}}"

# Refuse destructive resets unless the target is explicitly a disposable demo/test database.
if [[ ! "${TARGET_DB}" =~ ^[A-Za-z0-9_]+_(demo|test)$ ]]; then
  echo "Refusing destructive reset on non-disposable database '${TARGET_DB}'." >&2
  echo "Target a disposable *_demo or *_test database (default: workout_tracker_demo)." >&2
  exit 1
fi

run_schema_and_seed() {
  local user_host="$1"
  shift
  local mysql_cmd=("$@")
  # Rewrites only the database selection header in memory so official SQL files remain unchanged.
  sed \
    -e "s/^CREATE DATABASE IF NOT EXISTS workout_tracker$/CREATE DATABASE IF NOT EXISTS \`${TARGET_DB}\`/" \
    -e "s/^USE workout_tracker;$/USE \`${TARGET_DB}\`;/" \
    "${REPO_ROOT}/db/create_schema.sql" | "${mysql_cmd[@]}"

  sed \
    -e "s/^USE workout_tracker;$/USE \`${TARGET_DB}\`;/" \
    "${REPO_ROOT}/db/initialize_data.sql" | "${mysql_cmd[@]}" "${TARGET_DB}"

  "${mysql_cmd[@]}" -e \
    "GRANT ALL PRIVILEGES ON \`${TARGET_DB}\`.* TO '${MYSQL_USER}'@'${user_host}'; FLUSH PRIVILEGES;"
}

if command -v docker >/dev/null 2>&1 && docker ps --format '{{.Names}}' | grep -qx 'workout_tracker_mysql'; then
  echo "Resetting disposable demo database '${TARGET_DB}' inside Docker container workout_tracker_mysql..."
  run_schema_and_seed "%" docker exec -i workout_tracker_mysql mysql -u root -p"${MYSQL_ROOT_PASSWORD}"
  echo "Done (Docker MySQL -> ${TARGET_DB})."
else
  MYSQL_BIN="${MYSQL_BIN:-mysql}"
  echo "Resetting disposable demo database '${TARGET_DB}' on local MySQL (${MYSQL_HOST}:${MYSQL_PORT})..."
  run_schema_and_seed "localhost" "${MYSQL_BIN}" -h "${MYSQL_HOST}" -P "${MYSQL_PORT}" -u root -p"${MYSQL_ROOT_PASSWORD}"
  echo "Done (local MySQL -> ${TARGET_DB})."
fi
