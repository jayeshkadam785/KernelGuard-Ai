# KernelGuard AI --- End-to-End Verification Guide

**Date:** 31 December 2026

This guide provides a repeatable procedure for checking the KernelGuard
AI telemetry pipeline. Mark a test as passed only after observing its
result.

## 1. Verification flow

``` text
Simulator or Linux eBPF collector
            |
            v
      FastAPI event API
            |
            v
     API-key validation
            |
            v
      SQLite event storage
            |
            v
   Rule-based detection engine
            |
            v
       SQLite alerts
            |
            v
      React dashboard
```

## 2. Check backend availability

In PowerShell, set the deployed backend URL:

``` powershell
$base = "https://YOUR-BACKEND-URL"
Invoke-RestMethod "$base/health"
```

A successful health response confirms that the health endpoint is
reachable. It does not prove that event ingestion or detection works.

## 3. Check API data

``` powershell
Invoke-RestMethod "$base/api/v1/stats"
Invoke-RestMethod "$base/api/v1/events?limit=100"
Invoke-RestMethod "$base/api/v1/alerts?limit=100"
```

Record the returned values. If counts are zero, continue with the
simulator or collector checks.

## 4. Check simulator execution

From the repository's `agent` directory:

``` powershell
pip install -r requirements.txt
$env:API_URL = "https://YOUR-BACKEND-URL"
python simulator.py
```

Inspect the terminal output. A running process alone is not proof of
successful ingestion. Confirm that event POST requests succeed and that
no authentication, connection, or validation errors are reported.

If the backend requires an API key, configure the environment variable
expected by the current agent code. Its value must match the backend's
`KERNELGUARD_API_KEY`. Never paste the key into source code, commit
history, screenshots, or public chat.

## 5. Confirm event ingestion

After a successful simulator request, query the events endpoint again:

``` powershell
Invoke-RestMethod "$base/api/v1/events?limit=100"
```

Confirm that the submitted event appears in the response. If it does
not, inspect simulator output, backend logs, request schema, API URL,
and authentication configuration.

## 6. Confirm alert generation

An ingested event does not automatically create an alert. It must match
a rule implemented by the detection engine.

Use a test event that matches an existing configured rule. Do not assume
a command or path triggers an alert without checking the actual rule
implementation.

After submitting the rule-matching event, query:

``` powershell
Invoke-RestMethod "$base/api/v1/alerts?limit=100"
```

Confirm that the expected alert appears and corresponds to the submitted
event.

## 7. Confirm dashboard data

Refresh the dashboard after confirming the API responses. Compare
dashboard values with `/api/v1/stats` and the event/alert list
endpoints.

If the API returns non-zero counts but the dashboard remains at zero,
inspect:

-   `VITE_API_URL` in the deployed frontend environment.
-   Whether the frontend was redeployed after environment-variable
    changes.
-   Backend CORS configuration.
-   Browser developer tools: Console and Network tabs.
-   Frontend API response parsing and error handling.
-   Whether the dashboard is showing fallback/demo data.

## 8. Verify alert acknowledgement

Use the alert acknowledgement action exposed by the dashboard or API
documentation. Check the exact request schema and authentication
requirements at `/docs`.

After acknowledgement, query the alerts endpoint again and confirm that
the alert status changed as expected.

## 9. Verify database persistence

If persistent storage is configured, confirm that the backend uses the
intended database path. For Render, verify the persistent disk mount and
`DATABASE_PATH` environment variable against the actual backend code.

After a controlled restart or redeployment, query the event and alert
endpoints again. Mark persistence as verified only if the expected
records remain available.

## 10. Verify real eBPF collection separately

Real eBPF collection must be tested on a compatible Linux host with the
required kernel support, BCC packages, and privileges.

The Windows/macOS simulator sends sample telemetry; it does not
demonstrate kernel-level collection. Record the Linux environment and
collector output when performing this test.

## 11. Test record

Fill in the result after each test. Do not mark a test as passed based
only on source-code presence or a healthy API response.

  Test                                     Result             Evidence / notes
  ---------------------------------------- ------------------ ------------------
  Backend health                           Not yet verified   
  Statistics endpoint                      Not yet verified   
  Events endpoint                          Not yet verified   
  Alerts endpoint                          Not yet verified   
  Simulator connects to intended backend   Not yet verified   
  Authenticated event ingestion            Not yet verified   
  Event appears in API/database            Not yet verified   
  Rule-matching event creates alert        Not yet verified   
  Alert appears in API                     Not yet verified   
  Dashboard shows actual API data          Not yet verified   
  Alert acknowledgement                    Not yet verified   
  Persistence after restart                Not yet verified   
  Real Linux eBPF collection               Not yet verified   

## 12. Security and scope reminders

-   Do not publish API keys, access tokens, or database credentials.
-   Rotate any credential that has been exposed.
-   Only monitor systems you own or are authorized to monitor.
-   The collector is monitor-only; it does not block traffic or
    terminate processes.
-   KernelGuard AI is an educational runtime-monitoring prototype, not a
    production EDR, antivirus, or isolation boundary.
-   Detection is rule-based, not machine learning.
