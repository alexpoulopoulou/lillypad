// Describes everything that runs on Railway. DEPLOYMENT.md says how to apply it.
// This repository is public: secrets are shared variables that are set on Railway.
import {
  bucket,
  defineRailway,
  github,
  postgres,
  project,
  ref,
  service,
} from "railway/iac";

const REGION = "europe-west4-drams3a";

// Deploys the main branch, after its checks on GitHub pass.
const source = (rootDirectory?: string) =>
  github("alexpoulopoulou/lillypad", { branch: "main", rootDirectory, checkSuites: true });

const build = (dockerfilePath: string, folders: string[]) => ({
  builder: "DOCKERFILE" as const,
  dockerfilePath,
  watchPatterns: folders.map((folder) => `/${folder}/**`),
});

// The image has the backend and the frontend, so it is built from the whole repository.
const APP = "backend/Dockerfile";

export default defineRailway((ctx) => {
  const db = postgres("postgres", { region: REGION });

  const api = service("api", {
    source: source(),
    build: build(APP, ["backend", "frontend"]),
    preDeploy: "alembic upgrade head",
    healthcheck: "/api/v1/health",
    replicas: { [REGION]: 1 },
    env: {
      DATABASE_URL: db.env.DATABASE_URL,
      GOOGLE_CLIENT_ID: ctx.shared.GOOGLE_CLIENT_ID,
      GOOGLE_CLIENT_SECRET: ctx.shared.GOOGLE_CLIENT_SECRET,
      GOOGLE_REDIRECT_URI: "https://${{RAILWAY_PUBLIC_DOMAIN}}/api/v1/auth/callback",
      SESSION_SECRET: ctx.shared.SESSION_SECRET,
      ALLOWED_EMAIL: ctx.shared.ALLOWED_EMAIL,
      ENABLE_BANKING_APP_ID: ctx.shared.ENABLE_BANKING_APP_ID,
      ENABLE_BANKING_PRIVATE_KEY: ctx.shared.ENABLE_BANKING_PRIVATE_KEY,
      ENABLE_BANKING_REDIRECT_URI:
        "https://${{RAILWAY_PUBLIC_DOMAIN}}/api/v1/bank/callback",
    },
  });

  // It gets no sign-in secrets, because it doesn't need them. The time is in UTC.
  const sync = service("sync", {
    source: source(),
    // It never shows the frontend, so a change there is no reason to deploy it.
    build: build(APP, ["backend"]),
    start: "python -m backend.commands.sync_banks",
    deploy: { cronSchedule: "0 4 * * *", restartPolicyType: "NEVER" },
    replicas: { [REGION]: 1 },
    env: {
      DATABASE_URL: db.env.DATABASE_URL,
      ENABLE_BANKING_APP_ID: ctx.shared.ENABLE_BANKING_APP_ID,
      ENABLE_BANKING_PRIVATE_KEY: ctx.shared.ENABLE_BANKING_PRIVATE_KEY,
      ENABLE_BANKING_REDIRECT_URI: api.env.ENABLE_BANKING_REDIRECT_URI,
    },
  });

  const backups = bucket("backups", { region: "ams" });

  // An hour before the sync.
  const backup = service("backup", {
    source: source("backup"),
    build: build("Dockerfile", ["backup"]),
    deploy: { cronSchedule: "0 3 * * *", restartPolicyType: "NEVER" },
    replicas: { [REGION]: 1 },
    env: {
      DATABASE_URL: db.env.DATABASE_URL,
      BACKUP_PUBLIC_KEY: ctx.shared.BACKUP_PUBLIC_KEY,
      BUCKET: ref(backups, "BUCKET"),
      RCLONE_CONFIG_BACKUPS_ENDPOINT: ref(backups, "ENDPOINT"),
      RCLONE_CONFIG_BACKUPS_REGION: ref(backups, "REGION"),
      RCLONE_CONFIG_BACKUPS_ACCESS_KEY_ID: ref(backups, "ACCESS_KEY_ID"),
      RCLONE_CONFIG_BACKUPS_SECRET_ACCESS_KEY: ref(backups, "SECRET_ACCESS_KEY"),
    },
  });

  return project("lillypad", { resources: [db, api, sync, backups, backup] });
});
