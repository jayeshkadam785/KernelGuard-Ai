def evaluate_event(event):
    text = f"{event.get('comm','')} {event.get('details','')}".lower()
    findings = []
    if event["event_type"] == "process_exec":
        indicator = next((x for x in ["base64 -d", "--decode", "curl ", "wget ", "chmod +x", "/dev/tcp/", "nc -e"] if x in text), None)
        if indicator:
            findings.append({"severity":"high" if indicator in ["/dev/tcp/","nc -e"] else "medium",
              "rule_name":"Suspicious Command Pattern",
              "description":f"Command contains indicator {indicator!r}; investigate process context."})
    if event["event_type"] == "file_open":
        path = event.get("details","").lower()
        sensitive = next((x for x in ["/etc/shadow","/etc/sudoers","/root/.ssh","/.ssh/id_rsa"] if x in path), None)
        if sensitive:
            findings.append({"severity":"high","rule_name":"Sensitive File Access",
              "description":f"Access references sensitive path {sensitive!r}; verify whether expected."})
    return findings
