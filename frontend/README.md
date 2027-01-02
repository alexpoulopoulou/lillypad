# Frontend

The React app of Lillypad, built with Vite and TypeScript.

## Run

You need the Node version in `.nvmrc`, and pnpm. Start the [backend](../backend/README.md#run) first. Then, from this folder:

```bash
pnpm install
pnpm dev
```

Then open <http://localhost:5173>. Use `localhost` and not `127.0.0.1`, because the session cookie belongs to one host.

Vite sends every request under `/api` to the backend on port 8000, so the browser sees one site.

### Callback URLs

After signing in, Google sends the browser to the redirect URI. To come back to the frontend, and not to the backend:

1. Add `http://localhost:5173/api/v1/auth/callback` and `http://localhost:5173/api/v1/sheets/callback` to the redirect URIs of the Google client.
2. Add `http://localhost:5173/api/v1/bank/callback` to the redirect URLs of the Enable Banking application.
3. Change both in `backend/.env`, and start the backend again:

   ```bash
   GOOGLE_REDIRECT_URI=http://localhost:5173/api/v1/auth/callback
   ENABLE_BANKING_REDIRECT_URI=http://localhost:5173/api/v1/bank/callback
   ```

## API types

`src/api/schema.d.ts` is made from `backend/openapi.json`, so don't change it by hand. After a change of the API, [write the schema again](../backend/README.md#api-schema), and then run:

```bash
pnpm types
```

## Check

```bash
pnpm types:check
pnpm lint
pnpm format:check
pnpm test
pnpm build
```

`pnpm format` formats the code. `pnpm build` also checks the types.
