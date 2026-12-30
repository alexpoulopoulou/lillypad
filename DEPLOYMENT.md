# Deployment

The app runs on [Railway](https://railway.com), in Amsterdam. [`.railway/railway.ts`](.railway/railway.ts) describes all of it:

| Name | What it does |
|---|---|
| `postgres` | The database. It is not open to the internet |
| `api` | The backend, which also serves the frontend. A deploy first applies the new migrations |
| `sync` | Syncs the banks every day at 04:00 UTC |
| `backup` | Saves an encrypted backup every day at 03:00 UTC |
| `backups` | The bucket with the backups of the last 30 days |

After the first time, every change on `main` is deployed when its checks on GitHub pass.

## First time

This repository is public, so never write a secret, an email address or a domain in it.

1. Install the tools, from this folder:

   ```bash
   brew install railway age
   (cd .railway && pnpm install)
   ```

2. Make the key for the backups:

   ```bash
   age-keygen -o ~/lillypad-backup-key.txt
   ```

   It prints the public key. Save the whole file in your password manager. **Without it, nobody can read the backups.** Never upload it to Railway.

3. Create the project:

   ```bash
   railway login
   railway init --name lillypad
   ```

4. Give the [Railway GitHub app](https://github.com/apps/railway-app) access to this repository.

5. In the project settings on Railway, add these shared variables to the production environment:

   | Name | Value |
   |---|---|
   | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | From the [Google client](backend/README.md) |
   | `ALLOWED_EMAIL` | Your Google account |
   | `SESSION_SECRET` | A new one: `python3 -c "import secrets; print(secrets.token_urlsafe(32))"` |
   | `BACKUP_PUBLIC_KEY` | The public key of step 2. It starts with `age1` |
   | `ENABLE_BANKING_APP_ID`, `ENABLE_BANKING_PRIVATE_KEY` | From the production application at Enable Banking. Empty until you have one |

6. Look at the plan, and then apply it:

   ```bash
   railway config plan
   railway config apply
   ```

7. Make the public address, and deploy again so that the app knows it. The first deploy of `api` fails without it.

   ```bash
   railway domain --service api
   railway redeploy --service api
   ```

8. Add `https://<address>/api/v1/auth/callback` to the redirect URIs of the Google client, and `https://<address>/api/v1/bank/callback` to the application at Enable Banking.

## Check

- `https://<address>/api/v1/health` answers `{"status":"ok"}`.
- `https://<address>` shows the sign-in page. It signs you in, and refuses another Google account.
- `railway cron run --service backup` saves a backup. Then [restore it once](backup/README.md#restore).
- `railway cron run --service sync` works after a bank is linked. Until Enable Banking is set up, this run fails every day.

A failed run of `sync` means that an account failed. The bank accounts in Settings say why.

## Try the image

To build it on your own computer, from this folder:

```bash
docker build -f backend/Dockerfile -t lillypad .
```

## Change it

Edit `.railway/railway.ts`, and run `railway config plan` and `railway config apply` again. Read the plan first: a service that is not in the file is deleted.
