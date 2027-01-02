# KernelGuard AI --- Event Pipeline Test Cases

**Date:** 2 January 2027

## Purpose

This document defines repeatable tests for the KernelGuard AI event
pipeline. It is a test plan, not a report of tests already passed.
Record actual results and evidence after execution.

## Pipeline

``` text
Simulator / Linux eBPF collector
          -> FastAPI event API
          -> Authentication and validation
          -> SQLite event storage
          -> Rule-based detection
          -> Alert storage
          -> React/Vite dashboard
```

## Test cases

  -----------------------------------------------------------------------------------------------
  ID             Test              Procedure                        Expected       Status
                                                                    result         
  -------------- ----------------- -------------------------------- -------------- --------------
  KG-T01         Backend health    Request `GET /health`            Health         Not run
                                                                    endpoint       
                                                                    responds       
                                                                    successfully   

  KG-T02         Statistics        Request `GET /api/v1/stats`      Valid          Not run
                                                                    statistics     
                                                                    response       

  KG-T03         Events list       Request                          Valid          Not run
                                   `GET /api/v1/events?limit=100`   event-list     
                                                                    response       

  KG-T04         Alerts list       Request                          Valid          Not run
                                   `GET /api/v1/alerts?limit=100`   alert-list     
                                                                    response       

  KG-T05         Invalid           Submit without a valid key,      Request        Not run
                 authentication    where required                   rejected       
                                                                    according to   
                                                                    backend policy 

  KG-T06         Valid ingestion   Submit an event matching the     API accepts    Not run
                                   actual schema with valid         the event      
                                   authentication                                  

  KG-T07         Event retrieval   Query events after ingestion     Submitted      Not run
                                                                    event is       
                                                                    present        

  KG-T08         Rule-based        Submit an event matching an      Expected alert Not run
                 detection         existing detection rule          is created     

  KG-T09         Alert retrieval   Query alerts after detection     Created alert  Not run
                                                                    is present     

  KG-T10         Dashboard data    Refresh dashboard after          Dashboard      Not run
                                   confirmed ingestion              agrees with    
                                                                    backend API    
                                                                    data           

  KG-T11         Alert             Acknowledge an existing test     Alert status   Not run
                 acknowledgement   alert using documented action    changes as     
                                                                    specified      

  KG-T12         Persistence       If persistent storage is         Expected       Not run
                                   configured, restart/redeploy in  records remain 
                                   a controlled test                available      

  KG-T13         Linux eBPF        Run collector on supported Linux Selected       Not run
                                   with BCC and required privileges telemetry is   
                                                                    observed and   
                                                                    forwarded      
  -----------------------------------------------------------------------------------------------

## API checks

Set the deployed backend URL in PowerShell:

``` powershell
$base = "https://YOUR-BACKEND-URL"
Invoke-RestMethod "$base/health"
Invoke-RestMethod "$base/api/v1/stats"
Invoke-RestMethod "$base/api/v1/events?limit=100"
Invoke-RestMethod "$base/api/v1/alerts?limit=100"
```

Use the deployed backend's `/docs` page to inspect the exact event
schema, authentication header, and acknowledgement request format before
sending POST or PATCH requests.

## Event payload validation

Do not assume a payload structure. Verify the actual request model in
backend source code or `/docs`.

Check: - Required fields and exact field names. - Expected data types
and allowed values. - Whether the endpoint accepts one event or an
array. - Whether unknown fields are rejected. - Required content type. -
Required authentication header.

A `400 Bad Request` should be investigated against the request schema. A
`401 Unauthorized` should be investigated against authentication
configuration and the expected header.

## Rule-based detection

An ingested event does not automatically create an alert. It must match
a rule implemented in the current detection engine.

For each test, record the test-event description, the rule exercised,
the event API response, and the alert API response. Do not claim a
command or path triggers an alert until the corresponding rule and
observed result have been verified.

## Evidence log

  --------------------------------------------------------------------------
  Date/time      Test ID        Actual result  Evidence       Pass/Fail
                                / HTTP status  location       
  -------------- -------------- -------------- -------------- --------------
                                                              

                                                              

                                                              

                                                              
  --------------------------------------------------------------------------

## Dashboard consistency checks

If the API returns data but the dashboard does not display it,
inspect: 1. Deployed `VITE_API_URL`. 2. Whether the frontend was
redeployed after environment changes. 3. Backend CORS configuration for
the exact frontend origin. 4. Browser Developer Tools Console and
Network tabs. 5. Frontend endpoint paths and expected JSON field names.
6. Whether fallback/demo values or default counters are being displayed.

Compare dashboard values with actual API responses. Do not present
manually inserted sample numbers as live monitoring data.

## Security and scope

-   Never commit API keys, tokens, passwords, or database credentials.
-   Rotate any credential that has been exposed.
-   Only monitor systems you own or are authorized to monitor.
-   Simulator events are sample telemetry, not proof of kernel-level
    monitoring.
-   Real eBPF collection requires a compatible Linux environment, BCC,
    and sufficient privileges.
-   Detection is rule-based, not machine learning.
-   KernelGuard AI is an educational runtime-monitoring prototype, not a
    production EDR, antivirus, or isolation boundary.

## Completion rule

Mark a test **Passed** only after observing its expected result and
recording evidence. Source-code presence, a running simulator, or a
successful health endpoint alone does not prove that the complete event
pipeline works.
