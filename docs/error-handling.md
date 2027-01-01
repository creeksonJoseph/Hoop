# Error Handling & Sentry Monitoring

Hooop uses separate Sentry projects for its browser frontend and FastAPI backend.

## 1. Sentry projects

| Service | Sentry project | DSN configuration |
|---|---|---|
| Frontend | `hooop` | Existing DSN is hardcoded in `frontend/src/main.jsx` |
| Backend | `hoop-backend` | Render environment variable `SENTRY_DSN` |

The frontend DSN configuration is intentionally unchanged. **Do not add or configure `VITE_SENTRY_DSN`** unless the frontend code is deliberately changed to read it. The current frontend SDK continues sending events to the existing hardcoded DSN.

The backend reads `SENTRY_DSN` from the Render service environment. Set it to the DSN belonging to the separate `hoop-backend` Sentry project. Do not reuse the frontend DSN.

Both SDKs attach an `app.component` tag (`frontend` or `backend`) and an `app.name` tag (`hooop`). The frontend uses Sentry's `initialScope` option; the backend sets these tags with `sentry_sdk.set_tag()` immediately after `sentry_sdk.init()`. The Python SDK does not accept `initial_scope` as an initialization option.

## 2. Frontend monitoring

The Sentry SDK is initialized in `frontend/src/main.jsx` with the existing frontend project DSN. It captures browser-side unhandled exceptions and React render errors through the Sentry error boundary.

The frontend currently uses:
- Production tracing sample rate: 10%.
- Development tracing sample rate: 100%.
- Session replay sample rate: 10%.
- Error replay sample rate: 100%.
- Text masking and media blocking for replay.
- Default PII collection disabled.

No Vercel Sentry DSN environment variable is required by the current implementation. If the hardcoded DSN is ever changed to an environment-based configuration, update this document and the frontend code together.

## 3. Backend monitoring

The FastAPI Sentry SDK is initialized in `backend/api/errors.py` only when `config.SENTRY_DSN` is non-empty. `config.SENTRY_DSN` is read from the backend environment.

Configure Render's `SENTRY_DSN` with the DSN for the `hoop-backend` project, then redeploy/restart the backend service for the environment change to take effect.

After initialization, the backend sets these tags using the supported Python SDK API:
- `app.component: backend`
- `app.name: hooop`
- `environment: production`

The backend uses a 100% transaction trace sample rate and 100% profile session sample rate. Review these rates against Sentry quota and cost before changing them.

## 4. Error reporting policy

- **Expected 4xx errors:** Validation, authentication, not-found, and other client errors are returned as structured JSON and are not intended to create Sentry issues.
- **5xx application/HTTP errors:** The registered exception handlers explicitly send these exceptions to Sentry.
- **Unhandled exceptions:** The catch-all handler logs and captures the exception, then returns a safe generic 500 response.
- **Frontend runtime errors:** Browser exceptions and React render failures are captured by the frontend SDK.
- **Handled API responses:** An API error response does not automatically become a frontend runtime exception. Backend server errors should be reported by the backend SDK.

## 5. Verification

After deployment:

1. Confirm the frontend is still reporting to the existing `hooop` project and events have the `app.component: frontend` tag.
2. Confirm Render's `SENTRY_DSN` points to the separate `hoop-backend` project.
3. If a deliberate test is appropriate, call the existing `/api/sentry-debug` route to generate a test 500 and confirm it appears in `hoop-backend` with `app.component: backend`.
4. Confirm alert routing is configured independently in each Sentry project.

The debug route deliberately raises an exception. Use it only for controlled verification, not as a health check.

## 6. Relevant environment variables

| Variable | Where | Purpose |
|---|---|---|
| `SENTRY_DSN` | Render backend | DSN for the separate backend Sentry project |
| `DATABASE_URL` | Render backend | PostgreSQL connection |
| `FRONTEND_URL` | Render backend | Allowed frontend origin for CORS |
| `VITE_API_URL` | Vercel frontend | Backend API base URL |

The frontend Sentry DSN is currently hardcoded in `frontend/src/main.jsx`. There is no active `VITE_SENTRY_DSN` configuration in the frontend code.

Sentry source-map upload configuration is not documented here because it is not established by the current application code/configuration. If source-map uploads are added, document the actual build integration and keep any auth token in a server-side build secret, never in a `VITE_*` variable.
