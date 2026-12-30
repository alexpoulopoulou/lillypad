#!/bin/sh
# Saves an encrypted copy of the database in the bucket.
#
# DATABASE_URL       the database
# BUCKET             the name of the bucket
# BACKUP_PUBLIC_KEY  the age key to encrypt with. The private key is not here, so
#                    nobody can read the backups with the access of this script.
set -euo pipefail

KEEP=30d
name="daily/$(date -u +%Y-%m-%dT%H-%M-%SZ).dump.age"
file=$(mktemp)
trap 'rm -f "$file"' EXIT

pg_dump --format=custom --no-owner --no-privileges --dbname="$DATABASE_URL" |
  age --recipient "$BACKUP_PUBLIC_KEY" >"$file"
rclone copyto "$file" "backups:$BUCKET/$name"
echo "Saved $name ($(wc -c <"$file") bytes)."

# This runs only after a success. When backups stop working, the old ones stay.
rclone delete --min-age "$KEEP" "backups:$BUCKET/daily"
