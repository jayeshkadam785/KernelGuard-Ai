import re


# ==========================================
# PROCESS EXECUTION DETECTION RULES
# ==========================================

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
        "description": "Process command contains encoded or obfuscated execution indicators.",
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
        "description": "Process command contains patterns associated with interactive remote shells.",
    },
    {
        "indicators": [
            "curl ",
            "wget ",
        ],
        "severity": "medium",
        "rule_name": "Command Line Download Utility",
        "description": "Process uses a command-line download utility.",
    },
    {
        "indicators": [
            "chmod +x",
            "chmod 777",
        ],
        "severity": "medium",
        "rule_name": "Suspicious Permission Change",
        "description": "Process changes file permissions.",
    },
]


# ==========================================
# SENSITIVE FILE DETECTION
# ==========================================

SENSITIVE_PATHS = [
    "/etc/shadow",
    "/etc/sudoers",
    "/etc/passwd",
    "/root/.ssh",
]

SSH_PRIVATE_KEY_PATTERN = re.compile(
    r"(?:^|/)\.ssh/(?:id_rsa|id_ed25519|id_ecdsa|id_dsa)(?:$|[/.])"
)


# ==========================================
# HELPER
# ==========================================

def normalize(value):
    return str(value or "").strip().lower()


# ==========================================
# MAIN DETECTION ENGINE
# ==========================================

def evaluate_event(event):

    findings = []

    event_type = normalize(event.get("event_type"))
    comm = normalize(event.get("comm"))
    details = normalize(event.get("details"))

    # --------------------------------------
    # PROCESS EXECUTION
    # --------------------------------------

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

    # --------------------------------------
    # FILE ACCESS
    # --------------------------------------

    elif event_type == "file_open":

        matched_path = next(
            (
                path
                for path in SENSITIVE_PATHS
                if path in details
            ),
            None,
        )

        ssh_match = SSH_PRIVATE_KEY_PATTERN.search(details)

        if matched_path or ssh_match:

            detected_path = matched_path or ssh_match.group(0)

            findings.append({
                "severity": "high",
                "rule_name": "Sensitive File Access",
                "description": (
                    f"Access references sensitive file or path "
                    f"{detected_path!r}. Verify whether this access "
                    "was authorized."
                ),
            })

    return findings
