#!/bin/sh
# Restores a backup into an empty database: restore.sh [name]
#
# Without a name, it takes the newest backup.
#
# TARGET_DATABASE_URL  the empty database
# BUCKET               the name of the bucket
# KEY_FILE             the file with the private age key
set -euo pipefail

tables=$(psql "$TARGET_DATABASE_URL" --no-align --tuples-only --command \
  "select count(*) from pg_tables where schemaname = 'public'")
if [ "$tables" != 0 ]; then
  echo "The target database is not empty, so nothing was changed." >&2
  exit 1
fi

name=${1:-$(rclone lsf --files-only "backups:$BUCKET/daily" | sort | tail -n 1)}
if [ -z "$name" ]; then
  echo "The bucket has no backup." >&2
  exit 1
fi
file=$(mktemp)
trap 'rm -f "$file"' EXIT

rclone copyto "backups:$BUCKET/daily/$name" "$file"
age --decrypt --identity "$KEY_FILE" "$file" |
  pg_restore --no-owner --no-privileges --exit-on-error --single-transaction \
    --dbname="$TARGET_DATABASE_URL"
echo "Restored $name."
