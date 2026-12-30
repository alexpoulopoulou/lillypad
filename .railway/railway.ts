// Describes everything that runs on Railway. DEPLOYMENT.md says how to apply it.
// This repository is public: secrets are shared variables that are set on Railway.
import { defineRailway, github, postgres, project, service } from "railway/iac";

const REGION = "europe-west4-drams3a";

// Deploys the main branch, after its checks on GitHub pass.
const source = (rootDirectory: string) =>
  github("alexpoulopoulou/lillypad", { branch: "main", rootDirectory, checkSuites: true });

const build = (folder: string) => ({
  builder: "DOCKERFILE" as const,
  dockerfilePath: "Dockerfile",
  watchPatterns: [`/${folder}/**`],
});

export default defineRailway((ctx) => {
  const db = postgres("postgres", { region: REGION });

  const api = service("api", {
    source: source("backend"),
    build: build("backend"),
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
    source: source("backend"),
    build: build("backend"),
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

  return project("lillypad", { resources: [db, api, sync] });
});
