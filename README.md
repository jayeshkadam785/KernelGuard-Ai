KernelGuard AI --- eBPF-Powered Runtime Security Sandbox
Educational Linux runtime-monitoring prototype. A BCC/eBPF collector
observes selected execve and openat syscalls, a Python agent
forwards telemetry to FastAPI, Python rules generate explainable alerts,
SQLite stores records, and a React/Vite dashboard displays them.
Status: This is an educational prototype, not a production EDR or
antivirus. A dashboard showing zero counts usually means no
event/alert records have been ingested yet, or the frontend is not
receiving the expected API data. A healthy API alone does not prove
end-to-end monitoring works.

Architecture
Linux host / VM
  -> BCC/eBPF collector
  -> Python agent
  -> FastAPI backend
       -> API-key validation
       -> Rule-based detection
       -> SQLite database
  -> React/Vite dashboard
Deploy the frontend to Vercel, the API to Render or a VM, and run the
real collector on a compatible Linux host. eBPF does not run in Vercel
serverless functions. Use agent/simulator.py for Windows/macOS
development and simulator-based testing.
Requirements
- Python compatible with the project's dependencies
- Node.js and npm for the frontend
- Git
- For real eBPF: supported Linux kernel, BCC, and sufficient
  privileges
- A reachable backend URL
Local setup
Backend
cd backend
python -m venv .venv
Windows PowerShell:
.venv\Scripts\Activate.ps1
Linux/macOS:
source .venv/bin/activate
Install and run:
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
API documentation: http://localhost:8000/docs
Frontend
In another terminal:
cd frontend
npm install
Create frontend/.env.local:
VITE_API_URL=http://localhost:8000
Run:
npm run dev
Simulator (Windows/macOS/Linux)
In another terminal:
cd agent
pip install -r requirements.txt
Windows PowerShell:
$env:API_URL="http://localhost:8000"
python simulator.py
Linux/macOS:
API_URL=http://localhost:8000 python simulator.py
If ingestion is protected by an API key, configure the agent using the
environment-variable name expected by the current agent code. Its key
must match the backend's KERNELGUARD_API_KEY. Never commit or publicly
share secrets.

The simulator generates sample telemetry; it is not proof that the Linux
eBPF collector is running.
Real eBPF mode (Linux only)
On Ubuntu, BCC packages are commonly installed with:
sudo apt update
sudo apt install -y bpfcc-tools python3-bpfcc python3-requests
Run from agent:
sudo env API_URL="https://YOUR-API" AGENT_API_KEY="YOUR_KEY" python3 ebpf_collector.py
Replace placeholders with the deployed API URL and a secret matching the
backend configuration. Only monitor systems you own or are authorized to
monitor. The collector is monitor-only; it does not kill processes or
block traffic.
Render backend deployment
Create a Web Service from GitHub.
- Root Directory: backend
- Build command: pip install -r requirements.txt
- Start command: uvicorn app.main:app --host 0.0.0.0 --port $PORT
Alternatively, use the repository's Docker configuration if it is
present and correctly configured.

Set:
KERNELGUARD_API_KEY=<long-random-secret>
For persistent SQLite storage, attach a persistent disk mounted at
/var/data and set:
DATABASE_PATH=/var/data/kernelguard.db
Confirm the database path expected by the backend code. Without
persistent storage, local database data may be lost on restart,
redeploy, or instance replacement.
Vercel frontend deployment
- Root Directory: frontend
- Framework: Vite
- Build command: npm run build
- Output directory: dist
Set:
VITE_API_URL=https://YOUR-API
Configure backend CORS_ORIGINS with the exact Vercel origin if the
backend uses this setting. Redeploy after changing Vite environment
variables.
Dashboard pages
  Route           Purpose
  /             Dashboard overview
/events       Searchable/filterable event explorer
/events/:id   Event details and related records
/analytics    Event-category, severity, and hourly analytics
/alerts       Alert filters and acknowledgement
/settings     Browser preferences and API configuration
/about        Project scope and technology stack
API endpoints
  Method                  Endpoint                            Purpose
  GET                     /health                           Backend health

  GET                     /api/v1/stats                     Summary counts

  GET                     /api/v1/events?limit=100          List events

  GET                     /api/v1/events/{id}               Event details, related
events, linked alerts

  GET                     /api/v1/analytics                 Event and alert
aggregates

  GET                     /api/v1/alerts?limit=100          List alerts

  POST                    /api/v1/events                    Ingest event
PATCH                   /api/v1/alerts/{id}/acknowledge   Acknowledge alert
Check /docs for exact request schemas and required headers. Ingestion
and acknowledgement may require the configured API key.
Detection
The current implementation is rule-based, not machine learning.
Rules can flag suspicious process-command indicators (such as curl,
wget, and encoded shell patterns) and sensitive paths such as
/etc/shadow and SSH private keys. Alerts are investigation leads, not
proof of compromise.
Troubleshooting: dashboard shows zero values
1. Open /health on the deployed backend and confirm it responds
   successfully.
2. Open /api/v1/stats and inspect the returned counts.
3. If counts are zero, inspect /api/v1/events?limit=100 and
   /api/v1/alerts?limit=100.
4. Run the simulator or collector and inspect its terminal output for
   connection, authentication, or request errors.
5. Confirm the agent's API URL points to the correct backend.
6. Confirm the agent key matches KERNELGUARD_API_KEY. A mismatch can
   cause 401 Unauthorized.
7. Confirm the backend writes to the intended SQLite database path.
8. Refresh the dashboard after successful ingestion.
Important distinctions:
- A successful /health response only confirms the health endpoint is
  reachable.
- A simulator starting does not prove its event POST requests
  succeeded.
- An event in the database does not necessarily create an alert; it
  must match a detection rule.
- If events exist but alerts are zero, inspect event fields and
  configured rules.
- If API counts are non-zero but the dashboard shows zero, check
  VITE_API_URL, CORS, browser console/network errors, and frontend
  response handling.
- If data disappears after restart/redeploy, verify persistent-disk
  and database-path configuration.
Never share API keys or tokens in screenshots, source code, or public
repositories. Rotate any secret that has been exposed.
Verification checklist
Only mark a test passed after observing its result.
- [ ] Backend health endpoint responds successfully.
- [ ] Statistics and list endpoints return valid responses.
- [ ] Simulator/collector connects to the intended backend.
- [ ] Event ingestion succeeds (not 401 or another error).
- [ ] Submitted event appears in the events API.
- [ ] A rule-matching test event generates an alert.
- [ ] Alert appears in the alerts API.
- [ ] Dashboard displays actual backend data.
- [ ] Alert acknowledgement updates its status.
- [ ] Persistence after restart/redeploy is verified, if configured.
- [ ] Real eBPF collection is tested separately on supported Linux.
Limitations and security
- Educational prototype; not a certified EDR, antivirus, or isolation
  boundary.
- Initial telemetry covers selected syscalls (execve and openat).
- Real eBPF requires compatible Linux kernel support, BCC, and
  privileges.
- Windows/macOS simulator use does not provide kernel-level telemetry.
- Rule-based detection can produce false positives and miss activity
  outside its coverage.
- Secure public deployments with authentication, rate limiting, HTTPS,
  input validation, and retention controls.
- Do not expose unauthenticated event ingestion publicly.
- Protect API keys and database data.
Project scope summary
KernelGuard AI demonstrates a runtime-monitoring pipeline: collect or
simulate selected system activity, forward telemetry to FastAPI,
validate ingestion, store events in SQLite, apply explainable rules, and
display events/statistics/analytics/alerts in React. It is intended for
learning and demonstration, not as the sole security control for a real
system.
