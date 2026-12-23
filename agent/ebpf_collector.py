#!/usr/bin/env python3

"""
KernelGuard eBPF Runtime Collector

Monitors:
1. Process execution (execve)
2. File access (openat)

Requirements:
- Linux
- BCC
- Root privileges
- Running KernelGuard FastAPI backend
"""

import os
import sys
import ctypes as ct
import logging
import requests

from datetime import datetime, timezone


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

API_URL = os.getenv(
    "API_URL",
    "http://localhost:8000"
).rstrip("/")

API_KEY = os.getenv("AGENT_API_KEY", "")

EVENT_ENDPOINT = f"{API_URL}/api/v1/events"

REQUEST_TIMEOUT = 5

HEADERS = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("KernelGuard-eBPF")


# --------------------------------------------------
# eBPF PROGRAM
# --------------------------------------------------

PROGRAM = r"""

#include <uapi/linux/ptrace.h>
#include <linux/sched.h>

struct event_t {

    u32 pid;
    u32 uid;
    u32 ppid;
    u32 kind;

    char comm[TASK_COMM_LEN];

    char data[256];

};

BPF_PERF_OUTPUT(events);


// -----------------------------------------------
// PROCESS EXECUTION MONITORING
// -----------------------------------------------

TRACEPOINT_PROBE(syscalls, sys_enter_execve) {

    struct event_t e = {};

    u64 id = bpf_get_current_pid_tgid();

    e.pid = id >> 32;

    e.uid = bpf_get_current_uid_gid();

    struct task_struct *task =
        (struct task_struct *)bpf_get_current_task();

    struct task_struct *parent = NULL;

    bpf_probe_read_kernel(
        &parent,
        sizeof(parent),
        &task->real_parent
    );

    if (parent) {

        bpf_probe_read_kernel(
            &e.ppid,
            sizeof(e.ppid),
            &parent->tgid
        );

    }

    e.kind = 1;

    bpf_get_current_comm(
        &e.comm,
        sizeof(e.comm)
    );

    bpf_probe_read_user_str(
        &e.data,
        sizeof(e.data),
        args->filename
    );

    events.perf_submit(
        args,
        &e,
        sizeof(e)
    );

    return 0;

}


// -----------------------------------------------
// FILE ACCESS MONITORING
// -----------------------------------------------

TRACEPOINT_PROBE(syscalls, sys_enter_openat) {

    struct event_t e = {};

    u64 id = bpf_get_current_pid_tgid();

    e.pid = id >> 32;

    e.uid = bpf_get_current_uid_gid();

    struct task_struct *task =
        (struct task_struct *)bpf_get_current_task();

    struct task_struct *parent = NULL;

    bpf_probe_read_kernel(
        &parent,
        sizeof(parent),
        &task->real_parent
    );

    if (parent) {

        bpf_probe_read_kernel(
            &e.ppid,
            sizeof(e.ppid),
            &parent->tgid
        );

    }

    e.kind = 2;

    bpf_get_current_comm(
        &e.comm,
        sizeof(e.comm)
    );

    bpf_probe_read_user_str(
        &e.data,
        sizeof(e.data),
        args->filename
    );

    events.perf_submit(
        args,
        &e,
        sizeof(e)
    );

    return 0;

}

"""


# --------------------------------------------------
# PYTHON EVENT STRUCTURE
# --------------------------------------------------

class Event(ct.Structure):

    _fields_ = [

        ("pid", ct.c_uint32),

        ("uid", ct.c_uint32),

        ("ppid", ct.c_uint32),

        ("kind", ct.c_uint32),

        ("comm", ct.c_char * 16),

        ("data", ct.c_char * 256)

    ]


# --------------------------------------------------
# EVENT CONVERSION
# --------------------------------------------------

def convert_event(event):

    event_type = (
        "process_exec"
        if event.kind == 1
        else "file_open"
    )

    return {

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "event_type": event_type,

        "pid": int(event.pid),

        "ppid": int(event.ppid),

        "uid": int(event.uid),

        "comm": event.comm.decode(
            "utf-8",
            errors="replace"
        ),

        "details": event.data.decode(
            "utf-8",
            errors="replace"
        ),

        "source": "ebpf-bcc"

    }


# --------------------------------------------------
# SEND EVENT TO BACKEND
# --------------------------------------------------

def send_event(payload):

    try:

        response = requests.post(

            EVENT_ENDPOINT,

            json=payload,

            headers=HEADERS,

            timeout=REQUEST_TIMEOUT

        )

        response.raise_for_status()

        result = response.json()

        logger.info(

            "EVENT SENT | Type: %s | PID: %s | Event ID: %s",

            payload["event_type"],

            payload["pid"],

            result.get("event_id")

        )

    except requests.exceptions.HTTPError as exc:

        status = (
            exc.response.status_code
            if exc.response is not None
            else "unknown"
        )

        logger.error(
            "API ERROR | HTTP %s | %s",
            status,
            exc
        )

    except requests.exceptions.ConnectionError:

        logger.error(
            "BACKEND CONNECTION FAILED | %s",
            API_URL
        )

    except requests.exceptions.Timeout:

        logger.error("BACKEND REQUEST TIMEOUT")

    except requests.exceptions.RequestException as exc:

        logger.error(
            "EVENT DELIVERY FAILED | %s",
            exc
        )

    except ValueError:

        logger.error(
            "INVALID JSON RESPONSE FROM BACKEND"
        )


# --------------------------------------------------
# MAIN COLLECTOR
# --------------------------------------------------

def main():

    logger.info("======================================")

    logger.info("       KERNELGUARD eBPF COLLECTOR")

    logger.info("======================================")

    logger.info("Backend URL: %s", API_URL)

    if sys.platform != "linux":

        logger.error(
            "eBPF collector requires Linux. "
            "Use simulator.py on Windows or macOS."
        )

        return

    if not API_KEY:

        logger.error(
            "AGENT_API_KEY is missing. "
            "Configure the same key as KERNELGUARD_API_KEY."
        )

        return

    try:

        from bcc import BPF

    except ImportError:

        logger.error(
            "BCC is not installed. "
            "Install BCC on your Linux system."
        )

        return

    logger.info("API authentication configured.")

    logger.info("Compiling eBPF program...")

    try:

        bpf = BPF(text=PROGRAM)

    except Exception:

        logger.exception(
            "Failed to compile or load eBPF program."
        )

        return

    logger.info(
        "eBPF program loaded successfully."
    )

    logger.info(
        "Monitoring process execution and file access."
    )

    # -----------------------------------------------
    # PERF BUFFER CALLBACK
    # -----------------------------------------------

    def callback(cpu, data, size):

        try:

            if size < ct.sizeof(Event):

                logger.warning(
                    "Received invalid event size: %s",
                    size
                )

                return

            raw_event = ct.cast(
                data,
                ct.POINTER(Event)
            ).contents

            payload = convert_event(raw_event)

            send_event(payload)

        except Exception:

            logger.exception(
                "Error processing eBPF event."
            )

    # -----------------------------------------------
    # START EVENT COLLECTION
    # -----------------------------------------------

    try:

        bpf["events"].open_perf_buffer(
            callback,
            page_cnt=64
        )

        logger.info(
            "KernelGuard collector is running. Press Ctrl+C to stop."
        )

        while True:

            bpf.perf_buffer_poll()

    except KeyboardInterrupt:

        logger.info(
            "Collector stopped by user."
        )

    except Exception:

        logger.exception(
            "Unexpected collector failure."
        )

    finally:

        logger.info(
            "KernelGuard eBPF collector shutdown complete."
        )


# --------------------------------------------------
# ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    main()
