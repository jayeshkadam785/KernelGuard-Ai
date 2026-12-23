# KernelGuard — eBPF-Powered Runtime Security Sandbox

Educational Linux runtime monitoring project. A BCC/eBPF collector observes selected `execve` and `openat` syscalls, a Python agent forwards telemetry to FastAPI, Python rules generate explainable alerts, SQLite stores records, and a React dashboard displays them.

## Architecture
Linux host/VM (eBPF collector) -> FastAPI backend + SQLite -> React/Vite multi-page dashboard (React Router) (Vercel).

**Important:** eBPF needs a supported Linux kernel and privileges. It cannot run on Vercel serverless. Deploy the frontend to Vercel, the API to Render or a VM, and the collector on a Linux host. Use `agent/simulator.py` for Windows/macOS development.

## Local setup
Backend:
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

Frontend (React Router multi-page app):
```bash
cd frontend
npm install
```
Create `frontend/.env.local` containing `VITE_API_URL=http://localhost:8000`, then run `npm run dev`.

Simulator (second terminal):
```bash
cd agent
pip install -r requirements.txt
# Windows PowerShell:
$env:API_URL="http://localhost:8000"; python simulator.py
# Linux/macOS:
API_URL=http://localhost:8000 python simulator.py
```

## Real eBPF mode (Linux only)
Install BCC using your distribution's package manager. On Ubuntu, commonly:
```bash
sudo apt update
sudo apt install -y bpfcc-tools python3-bpfcc python3-requests
```
Then:
```bash
cd agent
sudo env API_URL="https://YOUR-API" AGENT_API_KEY="YOUR_KEY" python3 ebpf_collector.py
```
Only monitor systems you own or are authorized to monitor. The collector is monitor-only; it does not kill processes or block traffic.

## Render backend deployment
Create a Web Service from GitHub, set Root Directory to `backend`, use Docker (or Python build `pip install -r requirements.txt` and start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`). Set `KERNELGUARD_API_KEY` to a long random secret. For persistent SQLite, mount a disk at `/var/data` and set `DATABASE_PATH=/var/data/kernelguard.db`; otherwise local data may be lost on restart/redeploy.

## Vercel frontend deployment
Import the GitHub repository, set Root Directory to `frontend`, framework Vite, build `npm run build`, output `dist`. Add `VITE_API_URL` with the deployed API URL. Set backend `CORS_ORIGINS` to your Vercel domain.

## Frontend pages
- `/` Dashboard overview
- `/events` searchable and filterable event explorer; click a row for `/events/:id`
- `/analytics` event-category, severity and hourly analytics
- `/alerts` severity/status filters and acknowledge workflow
- `/settings` browser preferences and API configuration
- `/about` project scope and technology stack

## API
- `GET /health`
- `GET /api/v1/stats`
- `GET /api/v1/events?limit=100`
- `GET /api/v1/events/{id}` (event details + related events + linked alerts)
- `GET /api/v1/analytics` (event and alert aggregates for analytics page)
- `GET /api/v1/alerts?limit=100`
- `POST /api/v1/events`
- `PATCH /api/v1/alerts/{id}/acknowledge`

## Detection
Rules flag suspicious process command indicators (`curl`, `wget`, encoded shell patterns, etc.) and sensitive file paths such as `/etc/shadow` and SSH private keys. Alerts are investigation leads, not proof of compromise.

## Limitations
This is a prototype, not a certified EDR or isolation boundary. Initial telemetry covers only selected syscalls. Secure public deployments with authentication, rate limiting, HTTPS, and retention controls. Never expose unauthenticated ingestion publicly.
