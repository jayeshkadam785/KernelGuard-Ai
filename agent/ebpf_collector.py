#!/usr/bin/env python3
# Linux-only BCC collector. Observes execve and openat tracepoints.
import os, ctypes as ct, requests
from datetime import datetime, timezone
from bcc import BPF
API=os.getenv("API_URL","http://localhost:8000").rstrip("/")
KEY=os.getenv("AGENT_API_KEY","")
HEADERS={"X-API-Key":KEY} if KEY else {}
PROGRAM=r'''
#include <uapi/linux/ptrace.h>
#include <linux/sched.h>
struct event_t { u32 pid; u32 uid; u32 ppid; u32 kind; char comm[TASK_COMM_LEN]; char data[256]; };
BPF_PERF_OUTPUT(events);
TRACEPOINT_PROBE(syscalls, sys_enter_execve) {
 struct event_t e={}; u64 id=bpf_get_current_pid_tgid(); e.pid=id>>32; e.uid=bpf_get_current_uid_gid();
 struct task_struct *t=(struct task_struct *)bpf_get_current_task(); struct task_struct *p=NULL;
 bpf_probe_read_kernel(&p,sizeof(p),&t->real_parent); if(p) bpf_probe_read_kernel(&e.ppid,sizeof(e.ppid),&p->tgid);
 e.kind=1; bpf_get_current_comm(&e.comm,sizeof(e.comm)); bpf_probe_read_user_str(&e.data,sizeof(e.data),args->filename);
 events.perf_submit(args,&e,sizeof(e)); return 0;
}
TRACEPOINT_PROBE(syscalls, sys_enter_openat) {
 struct event_t e={}; u64 id=bpf_get_current_pid_tgid(); e.pid=id>>32; e.uid=bpf_get_current_uid_gid();
 struct task_struct *t=(struct task_struct *)bpf_get_current_task(); struct task_struct *p=NULL;
 bpf_probe_read_kernel(&p,sizeof(p),&t->real_parent); if(p) bpf_probe_read_kernel(&e.ppid,sizeof(e.ppid),&p->tgid);
 e.kind=2; bpf_get_current_comm(&e.comm,sizeof(e.comm)); bpf_probe_read_user_str(&e.data,sizeof(e.data),args->filename);
 events.perf_submit(args,&e,sizeof(e)); return 0;
}
'''
class Event(ct.Structure):
    _fields_=[("pid",ct.c_uint32),("uid",ct.c_uint32),("ppid",ct.c_uint32),("kind",ct.c_uint32),("comm",ct.c_char*16),("data",ct.c_char*256)]
def main():
    print("Starting eBPF collector: Linux + BCC + privileges required.")
    b=BPF(text=PROGRAM)
    def callback(cpu,data,size):
        e=ct.cast(data,ct.POINTER(Event)).contents
        kind="process_exec" if e.kind==1 else "file_open"
        payload={"timestamp":datetime.now(timezone.utc).isoformat(),"event_type":kind,"pid":int(e.pid),"ppid":int(e.ppid),
          "uid":int(e.uid),"comm":e.comm.decode(errors="replace"),"details":e.data.decode(errors="replace"),"source":"ebpf-bcc"}
        try:
            r=requests.post(API+"/api/v1/events",json=payload,headers=HEADERS,timeout=3); r.raise_for_status()
            print("[event]",kind,payload["pid"],payload["comm"],payload["details"])
        except requests.RequestException as exc: print("[send-error]",exc)
    b["events"].open_perf_buffer(callback)
    try:
        while True: b.perf_buffer_poll()
    except KeyboardInterrupt: print("Collector stopped.")
if __name__=="__main__": main()
