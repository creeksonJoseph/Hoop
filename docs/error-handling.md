# Error Handling & Sentry Monitoring

Hooop uses separate Sentry projects for its browser frontend and FastAPI backend. This keeps issues, alerts, releases, and ownership clear.

## 1. Project separation

Create or use two Sentry projects in the same organization:

| Service | Sentry project | Configuration |
|---|---|---|
| Frontend | `hooop` | Vercel build variable `VITE_SENTRY_DSN` |
| Backend | `hoop-backend` | Render service variable `SENTRY_DSN` |

**The two variables must contain DSNs from different Sentry projects.** Do not copy the frontend DSN into Render. DSNs are public project identifiers, but keep the Sentry auth token used for source-map uploads secret.

Both SDKs also attach an `app.component` tag (`frontend` or `backend`) so events remain identifiable if they are ever viewed together.

## 2. Frontend setup (Vercel)

Set `VITE_SENTRY_DSN` in the Vercel project environment variables to the DSN for the `hooop` frontend project, for every environment where frontend monitoring is wanted. Redeploy after changing it because Vite embeds `VITE_*` variables at build time.

The frontend SDK captures browser-side unhandled exceptions and React errors through the Sentry error boundary. It does not automatically turn every handled API response into a frontend exception.

## 3. Backend setup (Render)

Set `SENTRY_DSN` in the Render backend service environment variables to the DSN for the separate `hoop-backend` project. Restart/redeploy the service after changing it.

The FastAPI SDK captures unhandled exceptions and explicit 5xx application/HTTP exceptions. Expected 4xx validation, authentication, and user errors are filtered out to avoid alert noise.

## 4. Verification

After both deployments:

1. Open the deployed frontend and trigger a browser-side test exception in a controlled test session. Confirm it appears in the `hooop` project with `app.component: frontend`.
2. Call the backend's existing `/api/sentry-debug` route only when you are ready to create a deliberate test 500. Confirm it appears in `hoop-backend` with `app.component: backend`.
3. Confirm each project has its own alert routing.

Do not leave the debug route publicly accessible as a routine health check.

## 5. Error policy

- **4xx client errors:** Return standardized JSON and do not create Sentry issues.
- **5xx server errors:** Capture the exception in the backend project with request context and stack trace.
- **Frontend runtime errors:** Capture browser exceptions and React render failures in the frontend project.
- **API failures:** A handled API 4xx/5xx response is not automatically a frontend runtime error. The backend is responsible for reporting server exceptions; the frontend should only report a separate browser-side failure when one actually occurs.

## 6. Environment variables

| Variable | Where | Purpose |
|---|---|---|
| `VITE_SENTRY_DSN` | Vercel frontend | Frontend Sentry project DSN |
| `SENTRY_DSN` | Render backend | Backend Sentry project DSN |
| `SENTRY_AUTH_TOKEN` | Vercel build environment | Optional/required for Sentry source-map upload; never expose with a `VITE_` prefix |
| `VITE_API_URL` | Vercel frontend | Backend API base URL |
| `DATABASE_URL` | Render backend | PostgreSQL connection |
