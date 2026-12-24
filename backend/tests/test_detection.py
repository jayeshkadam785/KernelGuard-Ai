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

        self.assertEqual(findings[0]["severity"], "high")

    def test_download_utility(self):
        event = {
            "event_type": "process_exec",
            "comm": "curl",
            "details": "curl https://example.com/file"
        }

        self.assertTrue(evaluate_event(event))

    def test_permission_change(self):
        event = {
            "event_type": "process_exec",
            "comm": "chmod",
            "details": "chmod 777 test.sh"
        }

        self.assertTrue(evaluate_event(event))

    def test_sensitive_system_file(self):
        event = {
            "event_type": "file_open",
            "comm": "cat",
            "details": "/etc/shadow"
        }

        findings = evaluate_event(event)

        self.assertEqual(findings[0]["severity"], "high")

    def test_home_directory_ssh_private_key(self):
        event = {
            "event_type": "file_open",
            "comm": "ssh",
            "details": "/home/demo/.ssh/id_rsa"
        }

        findings = evaluate_event(event)

        self.assertTrue(findings)
        self.assertEqual(
            findings[0]["rule_name"],
            "Sensitive File Access"
        )

    def test_ed25519_private_key(self):
        event = {
            "event_type": "file_open",
            "comm": "cat",
            "details": "/home/user/.ssh/id_ed25519"
        }

        self.assertTrue(evaluate_event(event))

    def test_normal_process(self):
        event = {
            "event_type": "process_exec",
            "comm": "python",
            "details": "python app.py"
        }

        self.assertEqual(evaluate_event(event), [])

    def test_normal_file_access(self):
        event = {
            "event_type": "file_open",
            "comm": "cat",
            "details": "/home/user/notes.txt"
        }

        self.assertEqual(evaluate_event(event), [])

    def test_unknown_event(self):
        event = {
            "event_type": "other",
            "comm": "unknown",
            "details": "normal activity"
        }

        self.assertEqual(evaluate_event(event), [])


if __name__ == "__main__":
    unittest.main()
