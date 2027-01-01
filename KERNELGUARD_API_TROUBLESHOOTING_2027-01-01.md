# KernelGuard AI --- API Integration Troubleshooting

**Date:** 1 January 2027

## Purpose

This guide documents how to investigate API connectivity,
authentication, event-ingestion, and dashboard-data issues. It does not
claim that any issue has already been fixed.

## Telemetry flow

``` text
Python simulator / Linux eBPF collector
              |
              v
        FastAPI event API
              |
              v
        API-key validation
              |
              v
         Event validation
              |
              v
          SQLite storage
              |
              v
    Rule-based alert detection
              |
              v
        React dashboard
```

## 1. Check backend reachability

In PowerShell, set the deployed backend URL:

``` powershell
$base = "https://YOUR-BACKEND-URL"
Invoke-RestMethod "$base/health"
```

A successful health response confirms that the health endpoint is
reachable. It does not prove that protected event-ingestion requests
work.

## 2. Check API data

``` powershell
Invoke-RestMethod "$base/api/v1/stats"
Invoke-RestMethod "$base/api/v1/events?limit=100"
Invoke-RestMethod "$base/api/v1/alerts?limit=100"
```

Interpret the results: - If events and alerts are zero, verify that an
event was successfully submitted. - If events exist but alerts are zero,
inspect event fields and configured detection rules. - If API counts are
non-zero but the dashboard shows zero, investigate frontend
configuration and response handling.

## 3. Diagnose HTTP 401 Unauthorized

A 401 response commonly indicates missing or invalid authentication.

1.  Confirm the backend reads `KERNELGUARD_API_KEY`, if that is the
    variable used by the deployed code.
2.  Inspect the agent code to identify the exact environment-variable
    name used for its key.
3.  Confirm that the agent and backend have the same secret value.
4.  Confirm that the agent sends the key using the header name expected
    by the backend.
5.  Restart or redeploy services after changing environment variables,
    where required.
6.  Rotate any key previously exposed in chat, screenshots, logs, or a
    public repository.

Never print, commit, or share API keys.

## 4. Diagnose HTTP 400 Bad Request

A 400 response may mean the request body does not match the backend
event schema.

Check: - Whether the endpoint expects one event object or an array. -
Required fields and their data types. - Exact field names. - Whether
extra fields are rejected. - Whether the request uses JSON content type.

Use the running backend's `/docs` page and compare its actual schema
with the simulator payload. Do not assume a request format without
checking the code or API documentation.

## 5. Diagnose connection or URL errors

-   Confirm `API_URL` points to the intended backend.
-   Use the correct URL scheme, normally `https` for a deployed service.
-   Check backend availability and service logs.
-   Inspect simulator output for connection failures.
-   A simulator process starting does not prove that its HTTP requests
    succeeded.

## 6. Diagnose dashboard values remaining at zero

If API counts are non-zero but the dashboard shows zero:

1.  Confirm Vercel `VITE_API_URL` points to the intended backend.
2.  Redeploy the frontend after changing Vite environment variables.
3.  Check CORS configuration for the exact frontend origin.
4.  Inspect browser Developer Tools: Console and Network tabs.
5.  Confirm frontend endpoint paths and expected JSON field names match
    the backend response.
6.  Check whether fallback/demo values are masking API errors.

If both API and dashboard counts are zero, investigate event ingestion
and database storage first.

## 7. Event ingestion versus alert generation

A successfully ingested event does not automatically create an alert. It
must match a rule implemented by the detection engine.

Verify each stage: - The event POST request succeeds. - The event
appears in the events API. - The event matches an existing detection
rule. - The resulting alert appears in the alerts API.

Use a test payload based on an actual configured rule in the source
code.

## 8. Database persistence

Confirm the database path used by the backend code and compare it with
the deployed `DATABASE_PATH` setting, if supported.

For a Render persistent disk, check: - The disk is attached. - The mount
path matches the configured database path. - The backend has permission
to write there. - Records remain available after a controlled restart or
redeployment.

Without persistent storage, SQLite data may not survive instance
replacement or redeployment.

## 9. Troubleshooting record

  Check                           Observed result   Notes
  ------------------------------- ----------------- -------------------------
  Backend health                  Not recorded      
  Statistics endpoint             Not recorded      
  Events endpoint                 Not recorded      
  Alerts endpoint                 Not recorded      
  Agent API URL                   Not recorded      
  Authentication header name      Not recorded      Never record the secret
  Event POST response             Not recorded      
  Event visible through API       Not recorded      
  Matching rule generates alert   Not recorded      
  Dashboard matches API counts    Not recorded      
  Database persistence            Not recorded      

## 10. Security and scope

-   Never commit API keys, tokens, or database credentials.
-   Rotate credentials that may have been exposed.
-   Only monitor systems you own or are authorized to monitor.
-   Simulator telemetry is sample data, not real kernel-level
    monitoring.
-   Real eBPF collection requires a compatible Linux environment, BCC,
    and sufficient privileges.
-   Detection is rule-based, not machine learning.
-   KernelGuard AI is an educational runtime-monitoring prototype, not a
    production EDR, antivirus, or isolation boundary.
