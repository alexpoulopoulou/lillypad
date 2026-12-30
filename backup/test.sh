#!/bin/sh
# Tests a backup and a restore with Docker, a made-up database and a local bucket.
set -eu
cd "$(dirname "$0")"

id="lillypad-backup-test-$$"
image="$id"
work=$(mktemp -d)
clean() {
  docker rm --force --volumes "$id-db" "$id-s3" >/dev/null 2>&1 || true
  docker network rm "$id" >/dev/null 2>&1 || true
  docker image rm "$image" >/dev/null 2>&1 || true
  rm -rf "$work"
}
trap clean EXIT
fail() {
  echo "FAILED: $1" >&2
  exit 1
}

docker build --quiet --tag "$image" . >/dev/null
docker network create "$id" >/dev/null
docker run --detach --name "$id-db" --network "$id" --env POSTGRES_PASSWORD=test \
  postgres:18-alpine >/dev/null
docker run --detach --name "$id-s3" --network "$id" "$image" sh -c '
  mkdir -p /tmp/s3/bucket/daily
  touch -d "2020-01-01 00:00" /tmp/s3/bucket/daily/2020-01-01T00-00-00Z.dump.age
  exec rclone serve s3 --auth-key test-access-key,test-secret-key --addr :9000 /tmp/s3' >/dev/null

docker run --rm "$image" age-keygen >"$work/key.txt" 2>/dev/null
public_key=$(sed -n 's/^# public key: //p' "$work/key.txt")

url() { echo "postgresql://postgres:test@$id-db:5432/$1"; }
run() {
  # As the current user, because only that one can read the key.
  docker run --rm --network "$id" --volume "$work:/work:ro" --user "$(id -u)" \
    --env RCLONE_CONFIG_BACKUPS_ENDPOINT="http://$id-s3:9000" \
    --env RCLONE_CONFIG_BACKUPS_ACCESS_KEY_ID=test-access-key \
    --env RCLONE_CONFIG_BACKUPS_SECRET_ACCESS_KEY=test-secret-key \
    --env RCLONE_CONFIG_BACKUPS_FORCE_PATH_STYLE=true \
    --env BUCKET=bucket --env KEY_FILE=/work/key.txt \
    --env BACKUP_PUBLIC_KEY="$public_key" \
    --env DATABASE_URL="$(url original)" \
    --env TARGET_DATABASE_URL="$(url restored)" "$image" "$@"
}
list() { run rclone lsf backups:bucket/daily; }

tries=0
until docker exec "$id-db" pg_isready --quiet --host 127.0.0.1 && list >/dev/null 2>&1; do
  tries=$((tries + 1))
  [ "$tries" -lt 30 ] || fail "the database or the bucket did not start"
  sleep 1
done
docker exec "$id-db" createdb -U postgres original
docker exec "$id-db" createdb -U postgres restored
docker exec "$id-db" psql -U postgres --quiet --set=ON_ERROR_STOP=1 original --command "
  create table item (id uuid primary key, name text not null, amount bigint, at timestamptz);
  insert into item select gen_random_uuid(), 'Καφές secret-text ' || n, -n, now() from generate_series(1, 500) n;
  create table note (id int primary key, item_id uuid references item (id));"

# A failed backup must fail loudly, and must keep the old backups.
if run env DATABASE_URL="$(url missing)" backup.sh >/dev/null 2>&1; then
  fail "a backup of a missing database succeeded"
fi
[ "$(list)" = "2020-01-01T00-00-00Z.dump.age" ] || fail "a failed backup changed the bucket"

run backup.sh
[ "$(list | wc -l)" -eq 1 ] || fail "there is not exactly one backup"
list | grep -q 2020 && fail "the old backup is still there"
run sh -c 'rclone cat backups:bucket/daily | head -c 21' | grep -q "age-encryption.org/v1" ||
  fail "the backup is not encrypted"

run restore.sh
run summary.sh "$(url original)" >"$work/original"
run summary.sh "$(url restored)" >"$work/restored"
grep -q "^item|500|" "$work/original" || fail "the summary has no data"
cmp "$work/original" "$work/restored" || fail "the restored data is different"

if run restore.sh >/dev/null 2>&1; then
  fail "a restore changed a database that is not empty"
fi
echo "The backup and the restore work."
