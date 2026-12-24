import unittest

from app.detection import evaluate_event


class TestKernelGuardDetection(unittest.TestCase):

    def test_suspicious_encoded_command(self):
        event = {
            "event_type": "process_exec",
            "comm": "bash",
            "details": "base64 --decode payload"
        }

        findings = evaluate_event(event)

        self.assertTrue(findings)
        self.assertEqual(
            findings[0]["rule_name"],
            "Suspicious Command Obfuscation"
        )

    def test_reverse_shell_pattern(self):
        event = {
            "event_type": "process_exec",
            "comm": "bash",
            "details": "bash -i"
        }

        findings = evaluate_event(event)

        self.assertTrue(findings)
        self.assertEqual(findings[0]["severity"], "high")

    def test_download_utility(self):
        event = {
            "event_type": "process_exec",
            "comm": "curl",
            "details": "curl https://example.com/file"
        }

        findings = evaluate_event(event)

        self.assertTrue(findings)
        self.assertEqual(
            findings[0]["rule_name"],
            "Command Line Download Utility"
        )

    def test_permission_change(self):
        event = {
            "event_type": "process_exec",
            "comm": "chmod",
            "details": "chmod 777 test.sh"
        }

        findings = evaluate_event(event)

        self.assertTrue(findings)

    def test_sensitive_file_access(self):
        event = {
            "event_type": "file_open",
            "comm": "cat",
            "details": "/etc/shadow"
        }

        findings = evaluate_event(event)

        self.assertTrue(findings)
        self.assertEqual(findings[0]["severity"], "high")

    def test_normal_process(self):
        event = {
            "event_type": "process_exec",
            "comm": "python",
            "details": "python app.py"
        }

        findings = evaluate_event(event)

        self.assertEqual(findings, [])

    def test_normal_file_access(self):
        event = {
            "event_type": "file_open",
            "comm": "cat",
            "details": "/home/user/notes.txt"
        }

        findings = evaluate_event(event)

        self.assertEqual(findings, [])

    def test_unknown_event(self):
        event = {
            "event_type": "other",
            "comm": "unknown",
            "details": "normal activity"
        }

        findings = evaluate_event(event)

        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
