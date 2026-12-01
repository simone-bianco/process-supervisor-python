import contextlib
import io
import json
import os
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

from py_laravel_supervisor.cli import main


class CliDoctorTest(unittest.TestCase):
    def test_doctor_projects_nested_job_capability(self) -> None:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            exit_code = main(["doctor"])
        payload = json.loads(stdout.getvalue())

        self.assertTrue(payload["windows_first_v1"])
        self.assertEqual(
            "Windows 10 / Windows Server 2016",
            payload["minimum_windows_contract"],
        )
        if os.name == "nt":
            self.assertEqual(0, exit_code)
            self.assertTrue(payload["ok"])
            self.assertTrue(payload["nested_job_list_supported"])
        else:
            self.assertEqual(2, exit_code)
            self.assertFalse(payload["ok"])
            self.assertFalse(payload["nested_job_list_supported"])


    def test_unsupported_platform_refuses_every_runtime_command_before_effects(self) -> None:
        commands = ("apply-desired", "disable-gate", "ensure-running", "shutdown", "recover", "status", "resident")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "absent-runtime"
            for command in commands:
                with self.subTest(command=command):
                    args = [command, "--runtime-root", str(root), "--installation-id", "fixture"]
                    if command == "resident":
                        args += ["--incarnation", "i", "--attempt-id", "a", "--ready-nonce", "n", "--anchor-job-name", "anchor"]
                    output = io.StringIO()
                    with patch("py_laravel_supervisor.cli._windows_runtime_supported", return_value=False), \
                         patch("py_laravel_supervisor.cli.SupervisorControl") as control, \
                         patch("py_laravel_supervisor.cli.SupervisorResident") as resident, \
                         patch("py_laravel_supervisor.cli._read_json_stdin") as stdin, \
                         contextlib.redirect_stdout(output):
                        self.assertEqual(2, main(args))
                    self.assertEqual("UNSUPPORTED_PLATFORM", json.loads(output.getvalue())["error"]["code"])
                    self.assertNotIn(str(root), output.getvalue())
                    control.assert_not_called()
                    resident.assert_not_called()
                    stdin.assert_not_called()
                    self.assertFalse(root.exists())


if __name__ == "__main__":
    unittest.main()