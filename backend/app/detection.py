import re


# --------------------------------------------------
# PROCESS EXECUTION DETECTION RULES
# --------------------------------------------------

PROCESS_RULES = [
    {
        "indicators": [
            "base64 -d",
            "base64 --decode",
            "powershell -enc",
            "powershell -encodedcommand",
        ],
        "severity": "high",
        "rule_name": "Suspicious Command Obfuscation",
        "description": (
            "Process command contains encoded or obfuscated "
            "execution indicators. Investigate the command."
        ),
    },
    {
        "indicators": [
            "/dev/tcp/",
            "nc -e",
            "ncat -e",
            "bash -i",
        ],
        "severity": "high",
        "rule_name": "Potential Reverse Shell",
        "description": (
            "Process command contains a pattern commonly "
            "associated with interactive remote shells."
        ),
    },
    {
        "indicators": [
            "curl ",
            "wget ",
        ],
        "severity": "medium",
        "rule_name": "Command Line Download Utility",
        "description": (
            "Process command uses a command-line download utility. "
            "Verify the destination and execution context."
        ),
    },
    {
        "indicators": [
            "chmod +x",
            "chmod 777",
        ],
        "severity": "medium",
        "rule_name": "Suspicious Permission Change",
        "description": (
            "Process command changes file permissions. "
            "Verify whether this action is expected."
        ),
    },
]


# --------------------------------------------------
# SENSITIVE FILE ACCESS RULES
# --------------------------------------------------

SENSITIVE_PATHS = [
    "/etc/shadow",
    "/etc/sudoers",
    "/etc/passwd",
    "/root/.ssh",
    "/.ssh/id_rsa",
    "/.ssh/id_ed25519",
]


# --------------------------------------------------
# HELPER FUNCTION
# --------------------------------------------------

def normalize(value):
    return str(value or "").strip().lower()


# --------------------------------------------------
# MAIN DETECTION ENGINE
# --------------------------------------------------

def evaluate_event(event):

    findings = []

    event_type = normalize(event.get("event_type"))
    comm = normalize(event.get("comm"))
    details = normalize(event.get("details"))

    # ----------------------------------------------
    # PROCESS EXECUTION DETECTION
    # ----------------------------------------------

    if event_type == "process_exec":

        command = f"{comm} {details}"

        for rule in PROCESS_RULES:

            matched = next(
                (
                    indicator
                    for indicator in rule["indicators"]
                    if indicator in command
                ),
                None,
            )

            if matched:

                findings.append({
                    "severity": rule["severity"],
                    "rule_name": rule["rule_name"],
                    "description": (
                        f"{rule['description']} "
                        f"Matched indicator: {matched!r}."
                    ),
                })

    # ----------------------------------------------
    # SENSITIVE FILE ACCESS DETECTION
    # ----------------------------------------------

    elif event_type == "file_open":

        matched_path = next(
            (
                path
                for path in SENSITIVE_PATHS
                if path in details
            ),
            None,
        )

        if matched_path:

            findings.append({
                "severity": "high",
                "rule_name": "Sensitive File Access",
                "description": (
                    f"Access references sensitive system path "
                    f"{matched_path!r}. Verify whether this access "
                    "was authorized."
                ),
            })

    return findings
