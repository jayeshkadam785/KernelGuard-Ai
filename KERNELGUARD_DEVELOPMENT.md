# KernelGuard AI --- Development Update

**Date:** 30 December 2026

## Work completed today

-   Prepared an updated project README draft.
-   Documented the KernelGuard AI architecture and telemetry flow: Linux
    host/VM → BCC/eBPF collector → Python agent → FastAPI backend →
    SQLite → React/Vite dashboard.
-   Added local setup instructions for the backend, frontend, and
    simulator.
-   Documented the Linux-only requirements for real eBPF collection.
-   Added Render backend and Vercel frontend deployment guidance.
-   Documented the main API endpoints and dashboard routes.
-   Explained the current rule-based detection approach and its
    limitations.
-   Added troubleshooting guidance for dashboards displaying zero events
    or alerts.
-   Added a verification checklist to distinguish implemented components
    from tests that still need evidence.

## Current project scope

KernelGuard AI is an educational runtime-monitoring prototype. It uses
selected `execve` and `openat` telemetry, a Python agent, FastAPI,
SQLite, rule-based detection, and a React/Vite dashboard.

Detection is rule-based; machine learning is not part of the current
implementation.

## Verification still required

The following items must only be marked complete after observing
successful results:

-   Successful authenticated event ingestion.
-   Confirmation that submitted events appear in the events API and
    database.
-   Confirmation that a rule-matching event generates an alert.
-   Confirmation that the alert appears in the alerts API.
-   Confirmation that the dashboard displays actual backend data.
-   Alert acknowledgement test.
-   Database persistence test after restart/redeployment, if persistent
    storage is configured.
-   Real eBPF collection test on a compatible Linux host.

## Important notes

-   A healthy `/health` endpoint confirms API reachability, not
    end-to-end monitoring.
-   Running the simulator does not prove that event POST requests
    succeeded.
-   Simulator telemetry is for development/testing and is not real
    kernel telemetry.
-   Real eBPF collection requires a compatible Linux environment, BCC,
    and sufficient privileges.
-   KernelGuard AI is an educational prototype, not a production EDR,
    antivirus, or system isolation boundary.
-   Never commit API keys, tokens, or other secrets. Rotate any secret
    that has been exposed.

## Next development focus

Continue end-to-end verification of the telemetry pipeline, resolve any
API authentication or ingestion errors, and confirm that real API data
is reflected in the dashboard.
