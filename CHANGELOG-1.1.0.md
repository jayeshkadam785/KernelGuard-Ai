# KernelGuard 1.1.0 — Frontend and API upgrade

## Added
- Dedicated React Router pages: Dashboard, Events, Event Details, Analytics, Alerts, Settings, and About.
- Clickable event rows that open `/events/:eventId`.
- Event detail API: `GET /api/v1/events/{id}` with related process events and linked alerts.
- Analytics API: `GET /api/v1/analytics` with event categories, alert severity, hourly activity, and daily totals.
- Search, event-type filters, pagination, and CSV export on Events.
- Severity/status filters and acknowledge action on Alerts.
- Dashboard auto-refresh and configurable browser refresh preference.
- Vercel SPA rewrite for direct page refresh/deep links.

## Verification performed
- Python backend modules compile successfully.
- FastAPI integration test passed for health, ingestion, detection, event detail, analytics, alert listing, and acknowledge.
- Frontend JSX/JavaScript parsed and transpiled successfully using the installed TypeScript parser.

## Not verified in this environment
- Vite production build: npm dependency installation did not complete in this environment, so run `npm install` and `npm run build` locally before deployment.
- Real eBPF collection: requires a supported Linux kernel, BCC, and suitable privileges.
- Live deployment: requires your own Render/Vercel configuration and environment variables.
