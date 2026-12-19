import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "g7_cloud_root_cause_probe.py"
SPEC = importlib.util.spec_from_file_location("g7_cloud_root_cause_probe", SCRIPT)
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
USAGE_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "g7_cloud_usage_probe.py"
USAGE_SPEC = importlib.util.spec_from_file_location("g7_cloud_usage_probe", USAGE_SCRIPT)
usage_probe = importlib.util.module_from_spec(USAGE_SPEC)
USAGE_SPEC.loader.exec_module(usage_probe)


class CloudRootCauseProbeTests(unittest.TestCase):
    def test_thread_discovery_is_scoped_to_current_account_and_workspace(self):
        workspace = "/workspace/current-project"
        params = usage_probe.thread_list_probe_params(workspace)
        self.assertIs(params["currentAccountOnly"], True)
        self.assertEqual(params["cwd"], [workspace])
        self.assertIs(params["useStateDbOnly"], True)

    def test_identifier_projection_never_returns_identifier_values(self):
        values = {
            "CODEX_SESSION_ID": "12345678-1234-1234-1234-123456789abc",
            "CODEX_THREAD_ID": "abcdefab-cdef-abcd-efab-cdefabcdefab",
            "CODEX_ENVIRONMENT_ID": "executor-reference-that-is-not-a-uuid",
        }
        with patch.dict(os.environ, values):
            result = probe.injected_id_shapes()
        serialized = json.dumps(result)
        for value in values.values():
            self.assertNotIn(value, serialized)
        self.assertTrue(result["CODEX_SESSION_ID"]["uuid_like"])
        self.assertTrue(result["CODEX_THREAD_ID"]["uuid_like"])
        self.assertFalse(result["CODEX_ENVIRONMENT_ID"]["uuid_like"])

    def test_local_storage_probe_reports_metadata_without_file_contents(self):
        secret_marker = "DO_NOT_READ_SESSION_CONTENT"
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            (home / "state_5.sqlite").write_text(secret_marker, encoding="utf-8")
            (home / "sessions").mkdir()
            with patch.dict(os.environ, {"CODEX_HOME": directory}):
                result = probe.local_storage_probe()
        serialized = json.dumps(result)
        self.assertNotIn(secret_marker, serialized)
        self.assertTrue(result["state_db"]["exists"])
        self.assertTrue(result["standard_history_dirs"]["sessions"]["exists"])
        self.assertFalse(result["standard_history_dirs"]["threads"]["exists"])


if __name__ == "__main__":
    unittest.main()
