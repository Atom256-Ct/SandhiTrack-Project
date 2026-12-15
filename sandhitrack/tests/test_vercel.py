import os
import runpy
import secrets
import shutil
import subprocess
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import ledger

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("node"), "Node is needed to run the Vercel bridge")
class VercelRegistration(unittest.TestCase):
    def test_demo_account_lifecycle(self):
        handler = runpy.run_path(str(ROOT / "SandhiTrack-Connector.py"))["ProtectedAPI"]
        with tempfile.TemporaryDirectory() as tmp, patch.object(ledger, "DB", Path(tmp) / "test.db"):
            ledger.initialize()
            with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
                key = secrets.token_urlsafe(32)
                server.authorization = ("Bearer " + key).encode()
                threading.Thread(target=server.serve_forever, daemon=True).start()
                try:
                    subprocess.run(
                        ["node", "tests/vercel.cjs"], cwd=ROOT, check=True, timeout=30,
                        env=dict(os.environ, SANDHI_BRIDGE_KEY=key, SANDHI_BACKEND_URL="https://demo.test",
                                 TEST_PORT=str(server.server_port)),
                    )
                finally:
                    server.shutdown()
