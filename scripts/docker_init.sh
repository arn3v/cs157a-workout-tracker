#!/bin/sh
set -e

if [ -s /opt/db/create_schema.sql ]; then
  echo "Applying /opt/db/create_schema.sql..."
  mysql -u root -p"$MYSQL_ROOT_PASSWORD" < /opt/db/create_schema.sql
fi

if [ -s /opt/db/initialize_data.sql ]; then
  echo "Applying /opt/db/initialize_data.sql..."
  mysql -u root -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE" < /opt/db/initialize_data.sql
fi
