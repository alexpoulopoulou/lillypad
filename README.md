# Lillypad

A private personal finance app.

- [`backend`](backend/README.md): Python API
- [`frontend`](frontend/README.md): React app
- [`backup`](backup/README.md): daily backup of the database, and how to restore it
- [Deployment](DEPLOYMENT.md): how the app runs on Railway

## Local database

You need Docker. From this folder:

```bash
docker compose up -d --wait
```

This starts Postgres on `localhost:5432` and waits until it accepts connections. The database, user and password are all `lillypad`.

To stop it and keep the data:

```bash
docker compose down
```

To reset it, which deletes all local data:

```bash
docker compose down --volumes
docker compose up -d --wait
```
