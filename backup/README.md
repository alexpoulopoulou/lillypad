# Backup

`backup.sh` runs every day on Railway. It saves the whole database in a bucket, encrypted with [age](https://github.com/FiloSottile/age), and deletes backups older than 30 days. If backups stop working, the old ones stay.

Railway only has the public key, which can't decrypt anything. The private key is in your password manager.

The database and the bucket are in the same Railway account. Now and then, also keep a copy of a backup somewhere else.

## Restore

You need Docker and the private key. These steps restore the newest backup into an empty database on your own computer, from the main folder of the repository.

1. Save the private key as `~/lillypad-backup-key.txt`.

2. Write the credentials of the bucket in `.env.backup`, which git ignores. They are in the Credentials tab of the bucket on Railway. The read-only ones are enough.

   ```bash
   BUCKET=...
   RCLONE_CONFIG_BACKUPS_ENDPOINT=...
   RCLONE_CONFIG_BACKUPS_REGION=...
   RCLONE_CONFIG_BACKUPS_ACCESS_KEY_ID=...
   RCLONE_CONFIG_BACKUPS_SECRET_ACCESS_KEY=...
   ```

3. Make an empty database:

   ```bash
   docker compose up -d --wait
   docker compose exec postgres createdb -U lillypad restored
   ```

4. Restore the backup:

   ```bash
   docker build -t lillypad-backup backup
   docker run --rm --network lillypad_default --env-file .env.backup --user "$(id -u)" \
     -v ~/lillypad-backup-key.txt:/key.txt:ro -e KEY_FILE=/key.txt \
     -e TARGET_DATABASE_URL=postgresql://lillypad:lillypad@postgres:5432/restored \
     lillypad-backup restore.sh
   ```

   For an older backup, add its name at the end. This lists the names:

   ```bash
   docker run --rm --env-file .env.backup lillypad-backup sh -c 'rclone lsf "backups:$BUCKET/daily"'
   ```

5. Print the number of rows and a checksum of each table:

   ```bash
   docker run --rm --network lillypad_default lillypad-backup \
     summary.sh postgresql://lillypad:lillypad@postgres:5432/restored
   ```

6. Compare it with the original. This opens a connection to the database on Railway, and prints its URL:

   ```bash
   railway connect postgres --tunnel-only
   ```

   Run step 5 again with that URL, and with `host.docker.internal` in place of `localhost` or `127.0.0.1`. The text must be the same, if nothing changed since the backup.

7. Delete the copy and the credentials:

   ```bash
   docker compose exec postgres dropdb -U lillypad restored
   rm .env.backup ~/lillypad-backup-key.txt
   ```

To replace a lost database, make a new empty one on Railway, and use the URL of its tunnel as `TARGET_DATABASE_URL` in step 4.

## Test

This tests a backup and a restore with made-up data and a local bucket. It needs Docker.

```bash
backup/test.sh
```
