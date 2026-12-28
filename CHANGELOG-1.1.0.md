KernelGuard AI 1.1.0 — Frontend and API Upgrade
Educational Linux runtime-monitoring prototype. Version 1.1.0 adds dedicated React Router pages, richer event and analytics APIs, event search/export, alert management, dashboard auto-refresh, and SPA deep-link support.
Status: KernelGuard AI is an educational prototype, not a production EDR or antivirus. A dashboard showing zero counts usually means no event/alert records have been ingested yet, or the frontend is not receiving the expected API data. A healthy API alone does not prove end-to-end monitoring works.

1. What's new in 1.1.0
Frontend
- Dedicated React Router pages: Dashboard, Events, Event Details, Analytics, Alerts, Settings, and About.
- Clickable event rows open /events/:eventId.
- Events page includes search, event-type filters, pagination, and CSV export.
- Alerts page includes severity/status filters and an acknowledge action.
- Dashboard auto-refresh and configurable browser refresh preference.
- Vercel SPA rewrite supports direct navigation and refresh on nested routes.
API
- GET /api/v1/events/{id} returns event details, related process events, and linked alerts.
- GET /api/v1/analytics returns event categories, alert severity, hourly activity, and daily totals.
2. Architecture
Linux host / VM
  -> BCC/eBPF collector
  -> Python agent
  -> FastAPI backend
       -> API-key validation
       -> Rule-based detection
       -> SQLite database
  -> React/Vite dashboard
Deploy the frontend to Vercel, the API to Render or a VM, and run the real collector on a compatible Linux host. eBPF does not run in Vercel serverless functions. Use agent/simulator.py for Windows/macOS development and simulator testing.
3. Technology stack
Component	Technology	Responsibility
Runtime telemetry	BCC/eBPF	Observe selected Linux system calls
Development telemetry	Python simulator	Generate sample events
Agent	Python	Forward telemetry to API
Backend	FastAPI	API and event ingestion
Detection	Python rules	Generate explainable alerts
Storage	SQLite	Store events and alerts
Frontend	React, Vite, React Router	Dashboard and application pages
Deployment	Render and Vercel	Host API and frontend separately
Detection is rule-based, not machine learning.
4. Dashboard routes
Route	Purpose
/	Dashboard overview
/events	Searchable/filterable event explorer
/events/:eventId	Event details, related process events, linked alerts
/analytics	Event categories, alert severity, hourly activity, daily totals
/alerts	Alert filters and acknowledgement
/settings	Browser preferences and API configuration
/about	Project scope and technology stack
5. API reference
Method	Endpoint	Purpose
GET	/health	Backend health
GET	/api/v1/stats	Summary counts
GET	/api/v1/events?limit=100	List events
GET	/api/v1/events/{id}	Event details and related records
GET	/api/v1/analytics	Event and alert aggregates
GET	/api/v1/alerts?limit=100	List alerts
POST	/api/v1/events	Ingest an event
PATCH	/api/v1/alerts/{id}/acknowledge	Acknowledge an alert
Check /docs on the running API for exact request schemas, query parameters, and required headers. Ingestion and acknowledgement may require the configured API key.
6. Local setup
Backend
cd backend
python -m venv .venv
Activate:

Windows PowerShell
.venv\Scripts\Activate.ps1
Linux/macOS
source .venv/bin/activate
Install and run:
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
API docs: http://localhost:8000/docs
Frontend
cd frontend
npm install
Create frontend/.env.local:
VITE_API_URL=http://localhost:8000
Run:
npm run dev
Before production deployment, run:
npm run build
Simulator
cd agent
pip install -r requirements.txt
Windows PowerShell:
$env:API_URL="http://localhost:8000"
python simulator.py
Linux/macOS:
API_URL=http://localhost:8000 python simulator.py
If ingestion requires an API key, configure the agent using the environment-variable name expected by the current agent code. Its key must match the backend's KERNELGUARD_API_KEY. Never commit or publicly share secrets.

The simulator generates sample telemetry; it does not prove that the Linux eBPF collector is running.
7. Real eBPF collection (Linux only)
Real collection requires a supported Linux kernel, BCC, and appropriate privileges. On Ubuntu, BCC packages are commonly installed with:
sudo apt update
sudo apt install -y bpfcc-tools python3-bpfcc python3-requests
Run from the agent directory:
sudo env API_URL="https://YOUR-API" AGENT_API_KEY="YOUR_KEY" python3 ebpf_collector.py
Replace placeholders with your deployed API URL and a secret matching the backend configuration. Only monitor systems you own or are authorized to monitor. The collector is monitor-only; it does not kill processes or block traffic.
8. Deployment
Render backend
Create a Web Service from GitHub.
- Root Directory: backend
- Build command: pip install -r requirements.txt
- Start command:
uvicorn app.main:app --host 0.0.0.0 --port $PORT
Set the Render environment variable:
KERNELGUARD_API_KEY=<long-random-secret>
For persistent SQLite storage, attach a disk mounted at /var/data and set:
DATABASE_PATH=/var/data/kernelguard.db
Confirm that this database path matches the backend code. Without persistent storage, local database data may be lost during restart, redeploy, or instance replacement.
Vercel frontend
- Root Directory: frontend
- Framework: Vite
- Build command: npm run build
- Output directory: dist
Set:
VITE_API_URL=https://YOUR-API
Configure backend CORS_ORIGINS with the exact deployed frontend origin if the backend uses this setting. Confirm the Vercel SPA rewrite file is included so direct navigation and refresh on nested routes work. Redeploy after changing Vite environment variables.
9. Verification performed for 1.1.0
The following checks were reported as successful for the code changes:
- Python backend modules compiled successfully.
- FastAPI integration test passed for health, ingestion, detection, event detail, analytics, alert listing, and acknowledge.
- Frontend JSX/JavaScript parsed and transpiled successfully using the installed TypeScript parser.
Not verified in that environment
- Vite production build: npm dependency installation did not complete. Run npm install and npm run build locally before deployment.
- Real eBPF collection: requires a supported Linux kernel, BCC, and suitable privileges; not verified.
- Live deployment: requires your Render/Vercel configuration and environment variables; not verified by the checks above.
These automated checks are not proof that the hosted application is fully working. Verify the deployed service separately.
10. Dashboard shows zero values
Zero counts usually mean there are currently no event/alert records, or the frontend is not receiving the expected API data.
1. Open /health on the deployed backend.
2. Open /api/v1/stats and inspect the counts.
3. Check /api/v1/events?limit=100 and /api/v1/alerts?limit=100.
4. Run the simulator or collector and inspect its terminal for connection, authentication, or request errors.
5. Confirm the agent API URL points to the correct backend.
6. Confirm the agent key matches KERNELGUARD_API_KEY. A mismatch can cause 401 Unauthorized.
7. Confirm the backend writes to the intended SQLite database path.
8. Refresh the dashboard after successful event ingestion.
A successful health check only confirms the health endpoint is reachable. Starting the simulator does not prove event POST requests succeeded. An ingested event does not necessarily create an alert; it must match a configured detection rule.

If API counts are non-zero but the dashboard shows zero, check VITE_API_URL, CORS, browser console/network errors, and frontend response handling. If data disappears after restart/redeploy, verify persistent disk and database-path configuration.

Never expose API keys or tokens publicly. Rotate any secret that has been accidentally exposed.
11. Detection scope and limitations
- Detection is rule-based; no ML model is included.
- Rules may flag suspicious process-command indicators such as curl, wget, or encoded shell patterns, and sensitive paths such as /etc/shadow and SSH private keys, depending on the implemented rules.
- Alerts are investigation leads, not proof of compromise.
- Initial telemetry covers selected syscalls such as execve and openat.
- Windows/macOS simulator use does not provide kernel-level telemetry.
- This is an educational prototype, not a certified EDR, antivirus, or isolation boundary.
- Rule-based detection can produce false positives and miss activity outside its coverage.
Secure public deployments with authentication, rate limiting, HTTPS, input validation, and retention controls. Do not expose unauthenticated event ingestion publicly.
12. Verification checklist
Only mark a test complete after observing its result.
- [ ] npm install completes successfully.
- [ ] npm run build completes successfully.
- [ ] Backend health endpoint responds successfully.
- [ ] Statistics and list endpoints return valid responses.
- [ ] Simulator/collector connects to the intended backend.
- [ ] Event ingestion succeeds without 401 or other errors.
- [ ] Submitted event appears in the events API.
- [ ] A rule-matching test event generates an alert.
- [ ] Event detail endpoint returns the selected event and related records.
- [ ] Analytics endpoint returns expected aggregates.
- [ ] Alert acknowledgement updates status.
- [ ] Dashboard displays actual backend data.
- [ ] Direct refresh on nested frontend routes works after deployment.
- [ ] Persistence after restart/redeploy is verified, if configured.
- [ ] Real eBPF collection is tested separately on supported Linux.
13. Project summary
KernelGuard AI 1.1.0 demonstrates an educational runtime-monitoring workflow: collect or simulate selected system activity, forward telemetry to FastAPI, validate ingestion, store events in SQLite, apply explainable rule-based detection, and inspect results in a multi-page React dashboard.

Version 1.1.0 improves frontend navigation, event exploration, analytics, and alert handling. Production build, real eBPF operation, and live deployment still require verification in the target environment.
