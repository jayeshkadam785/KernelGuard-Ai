import os, random, time, requests
from datetime import datetime, timezone
API=os.getenv("API_URL","http://localhost:8000").rstrip("/")
KEY=os.getenv("AGENT_API_KEY","")
HEADERS={"X-API-Key":KEY} if KEY else {}
SAMPLES=[("process_exec","python3","python3 worker.py",1201),("file_open","cat","/etc/hostname",1202),
 ("file_open","python3","/etc/shadow",1203),("process_exec","curl","curl https://example.invalid/demo.sh",1204),
 ("file_open","ssh","/home/demo/.ssh/id_rsa",1205)]
print("KernelGuard simulator running. Ctrl+C to stop.")
while True:
    kind,comm,details,pid=random.choice(SAMPLES)
    payload={"timestamp":datetime.now(timezone.utc).isoformat(),"event_type":kind,"pid":pid,"ppid":1,
      "uid":os.getuid() if hasattr(os,"getuid") else 1000,"comm":comm,"details":details,"source":"simulator"}
    try:
        response=requests.post(API+"/api/v1/events",json=payload,headers=HEADERS,timeout=8)
        response.raise_for_status(); print("[sent]",kind,comm,details)
    except requests.RequestException as exc: print("[error]",exc)
    time.sleep(2)
