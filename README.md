# KernelGuard AI
### eBPF-Powered Runtime Security Sandbox

KernelGuard AI is an educational Linux runtime-monitoring prototype. A BCC/eBPF collector observes selected `execve` and `openat` system calls. A Python agent forwards telemetry to a FastAPI backend, Python-based detection rules generate explainable security alerts, SQLite stores records, and a React/Vite dashboard displays monitoring data.

**Project Status:** Educational prototype — not a production EDR, antivirus, or system isolation solution.

> A dashboard showing zero counts usually means no event or alert records have been ingested yet, or the frontend is not receiving the expected API data. A healthy API alone does not prove end-to-end monitoring works.

---

## 1. Architecture

```text
Linux Host / VM
      |
      v
BCC / eBPF Collector
      |
      v
Python Agent
      |
      v
FastAPI Backend
      |
      +---- API Key Validation
      |
      +---- Rule-Based Detection Engine
      |
      v
SQLite Database
      |
      v
React / Vite Dashboard
```

### Deployment Architecture

- Frontend: Vercel
- Backend: Render or Linux VM
- Real eBPF collector: Compatible Linux host
- Simulator: Windows, macOS, or Linux development environment

**Important:** eBPF does not run inside Vercel serverless functions. Use `agent/simulator.py` for Windows/macOS development and simulator-based testing.

---

## 2. Technologies Used

| Component | Technology |
|---|---|
| Programming Language | Python |
| Kernel Monitoring | eBPF / BCC |
| Backend | FastAPI |
| Database | SQLite |
| Frontend | React |
| Build Tool | Vite |
| API Communication | HTTP / REST |
| Detection | Rule-Based Detection |
| Deployment | Render and Vercel |

---

## 3. Requirements

- Python compatible with project dependencies
- Node.js and npm
- Git
- Reachable backend URL
- For real eBPF monitoring:
  - Supported Linux kernel
  - BCC installation
  - Sufficient privileges

---

## 4. Local Installation and Setup

### A. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it.

**Windows PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the backend:

```bash
uvicorn app.main:app --reload --port 8000
```

API documentation:

```text
http://localhost:8000/docs
```

### B. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
VITE_API_URL=http://localhost:8000
```

Start the frontend:

```bash
npm run dev
```

### C. Simulator Setup

Open another terminal:

```bash
cd agent
pip install -r requirements.txt
```

**Windows PowerShell:**

```powershell
$env:API_URL="http://localhost:8000"
python simulator.py
```

**Linux/macOS:**

```bash
API_URL=http://localhost:8000 python simulator.py
```

If ingestion requires an API key, configure the agent using the environment-variable name expected by the current agent code. Its key must match the backend's `KERNELGUARD_API_KEY`.

Never commit or publicly share API keys.

**Note:** The simulator generates sample telemetry. It does not prove that the real Linux eBPF collector is running.

---

## 5. Real eBPF Monitoring (Linux Only)

On Ubuntu, BCC packages can commonly be installed using:

```bash
sudo apt update
sudo apt install -y bpfcc-tools python3-bpfcc python3-requests
```

Run the collector from the agent directory:

```bash
sudo env API_URL="https://YOUR-API" AGENT_API_KEY="YOUR_KEY" python3 ebpf_collector.py
```

Replace the placeholders with the deployed backend URL and a secret matching the backend configuration.

Only monitor systems you own or are authorized to monitor.

The collector is monitor-only. It does not kill processes or block network traffic.

---

## 6. Render Backend Deployment

Create a Web Service using the GitHub repository.

Configure:

| Setting | Value |
|---|---|
| Root Directory | `backend` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |

Alternatively, use the repository's Docker configuration if present and correctly configured.

### Environment Variables

Set:

```env
KERNELGUARD_API_KEY=<long-random-secret>
```

### Persistent SQLite Storage

For persistent storage, attach a Render persistent disk mounted at:

```text
/var/data
```

Set:

```env
DATABASE_PATH=/var/data/kernelguard.db
```

Confirm that the backend code actually reads `DATABASE_PATH`.

Without persistent storage, SQLite data may be lost after restarts, redeployments, or instance replacements.

---

## 7. Vercel Frontend Deployment

Import the GitHub repository into Vercel.

Configure:

| Setting | Value |
|---|---|
| Root Directory | `frontend` |
| Framework | Vite |
| Build Command | `npm run build` |
| Output Directory | `dist` |

Set the environment variable:

```env
VITE_API_URL=https://YOUR-API
```

If the backend uses `CORS_ORIGINS`, configure the exact Vercel frontend origin.

Redeploy after changing Vite environment variables.

---

## 8. Dashboard Pages

| Route | Purpose |
|---|---|
| `/` | Dashboard overview |
| `/events` | Searchable and filterable event explorer |
| `/events/:id` | Event details and related records |
| `/analytics` | Event-category, severity, and hourly analytics |
| `/alerts` | Alert filters and acknowledgement |
| `/settings` | Browser preferences and API configuration |
| `/about` | Project scope and technology stack |

---

## 9. Backend API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Backend health |
| GET | `/api/v1/stats` | Summary counts |
| GET | `/api/v1/events?limit=100` | List events |
| GET | `/api/v1/events/{id}` | Event details and related records |
| GET | `/api/v1/analytics` | Event and alert aggregates |
| GET | `/api/v1/alerts?limit=100` | List alerts |
| POST | `/api/v1/events` | Ingest event |
| PATCH | `/api/v1/alerts/{id}/acknowledge` | Acknowledge alert |

Check `/docs` for exact request schemas and required headers.

Event ingestion and acknowledgement may require the configured API key.

---

## 10. Detection Engine

KernelGuard AI currently uses **rule-based detection, not machine learning**.

The detection engine can identify suspicious indicators such as:

### Process Execution
- Suspicious command indicators such as `curl` and `wget`.
- Encoded shell command patterns.
- Unusual command execution patterns covered by configured rules.

### Sensitive File Access
- `/etc/shadow`
- SSH private-key paths.
- Other sensitive paths covered by configured rules.

The detection engine generates explainable alerts based on configured rules.

**Important:** An alert is an investigation lead, not proof of compromise. Rule-based detection may produce false positives and may miss activity outside its coverage.

---

## 11. Troubleshooting: Dashboard Shows Zero Values

If the dashboard displays zero events or alerts, follow these steps.

1. Open `/health` on the deployed backend and confirm it responds successfully.
2. Open `/api/v1/stats` and inspect the returned counts.
3. If counts are zero, inspect:
   - `/api/v1/events?limit=100`
   - `/api/v1/alerts?limit=100`
4. Run the simulator or collector and inspect terminal output for connection, authentication, or request errors.
5. Confirm the agent's API URL points to the correct backend.
6. Confirm the agent API key matches `KERNELGUARD_API_KEY`. A mismatch can cause HTTP 401 Unauthorized.
7. Confirm the backend writes to the intended SQLite database path.
8. Refresh the dashboard after successful ingestion.

### Important Diagnostic Differences

- A successful `/health` response only confirms that the health endpoint is reachable.
- A simulator starting does not prove that its event POST requests succeeded.
- An event in the database does not necessarily create an alert. It must match a detection rule.
- If events exist but alerts are zero, inspect event fields and configured detection rules.
- If API counts are non-zero but the dashboard shows zero, check `VITE_API_URL`, CORS, browser console/network errors, and frontend response handling.
- If data disappears after restart or redeployment, verify persistent disk and database-path configuration.

---

## 12. Verification Checklist

Only mark a test as passed after observing its actual result.

- [ ] Backend health endpoint responds successfully.
- [ ] Statistics and list endpoints return valid responses.
- [ ] Simulator/collector connects to the intended backend.
- [ ] Event ingestion succeeds without HTTP 401 or other errors.
- [ ] Submitted event appears in the events API.
- [ ] A rule-matching test event generates an alert.
- [ ] Alert appears in the alerts API.
- [ ] Dashboard displays actual backend data.
- [ ] Alert acknowledgement updates its status.
- [ ] Persistence after restart/redeployment is verified, if configured.
- [ ] Real eBPF collection is tested separately on supported Linux.

---

## 13. Limitations and Security

- Educational prototype, not a certified EDR, antivirus, or isolation boundary.
- Initial telemetry covers selected system calls (`execve` and `openat`).
- Real eBPF monitoring requires compatible Linux kernel support, BCC, and sufficient privileges.
- Windows/macOS simulator use does not provide kernel-level telemetry.
- Rule-based detection can produce false positives and miss activity outside its coverage.
- Secure public deployments using authentication, rate limiting, HTTPS, input validation, and retention controls.
- Do not expose unauthenticated event ingestion publicly.
- Protect API keys and database records.
- Rotate any secret that has been exposed.

---

## 14. Project Scope Summary

KernelGuard AI demonstrates an educational runtime-monitoring pipeline:

1. Collect or simulate selected system activity.
2. Forward telemetry to a FastAPI backend.
3. Validate incoming requests.
4. Store events in SQLite.
5. Apply explainable rule-based detection.
6. Generate security alerts.
7. Display events, statistics, analytics, and alerts through a React dashboard.

The project demonstrates Python development, backend API integration, database management, Linux runtime monitoring concepts, rule-based security detection, and frontend visualization.

**Final Scope:** KernelGuard AI is intended for learning, experimentation, and demonstration. It should not be used as the sole security control for a real system.
