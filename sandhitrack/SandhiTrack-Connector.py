"""Run on the SandhiTrack laptop when the Vercel demo needs a connection."""
import argparse
import hmac
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(os.environ.get("SANDHITRACK_ROOT", Path(__file__).parent)).resolve()
if not (ROOT / "app.py").is_file():
    raise SystemExit("Set SANDHITRACK_ROOT to the project folder containing app.py.")
sys.path.insert(0, str(ROOT))
import app
import ledger


class ProtectedAPI(app.Handler):
    def dispatch(self, method):
        supplied = self.headers.get("Authorization", "").encode()
        if not hmac.compare_digest(supplied, self.server.authorization):
            return self.respond(403, {"error": "Connection denied."})
        if self.headers.get("Origin") or self.headers.get("Transfer-Encoding"):
            return self.respond(403, {"error": "Server requests only."})
        if not self.path.startswith("/api/"):
            return self.respond(403, {"error": "API requests only."})
        # Authenticate the bridge before normalizing the tunnel's external host.
        self.headers.replace_header("Host", "127.0.0.1")
        super().dispatch(method)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--existing-tunnel-port", type=int, metavar="PORT",
                        help="Restart just the API on an existing cloudflared loopback port.")
    args = parser.parse_args()
    port = args.existing_tunnel_port
    if port is not None and not 1 <= port <= 65535:
        parser.error("Invalid tunnel port.")
    if not os.environ.get("FIELD_ENCRYPTION_KEY"):
        path = ROOT/"local"/"field.key"
        path.parent.mkdir(exist_ok=True)
        if not path.exists():
            with path.open("x",encoding="ascii") as f:
                f.write(secrets.token_hex(32))
        os.environ["FIELD_ENCRYPTION_KEY"] = path.read_text(encoding="ascii").strip()
    import privacy
    privacy.load(privacy.store({"test":True}))
    ledger.initialize()
    key_file = ROOT / "local" / "vercel-bridge.key"
    if not key_file.exists():
        with key_file.open("x", encoding="ascii") as f:
            f.write(secrets.token_urlsafe(32))
    key = key_file.read_text(encoding="ascii").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", key):
        raise SystemExit("The local bridge key is invalid.")

    with ThreadingHTTPServer(("127.0.0.1", port or 0), ProtectedAPI) as server:
        server.authorization = ("Bearer " + key).encode()
        if port:
            print("Serving the existing tunnel on loopback port", port)
            server.serve_forever()
            return
        binary = ROOT / "local" / "cloudflared.exe"
        if not binary.is_file():
            binary = shutil.which("cloudflared")
        if not binary:
            raise SystemExit("Install cloudflared or place it under local/cloudflared.exe.")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        print("Use the https://...trycloudflare.com address below for SANDHI_BACKEND_URL.")
        print("Copy SANDHI_BRIDGE_KEY privately from", key_file)
        print("Keep this window open for the demo. Press Ctrl+C to disconnect.")
        try:
            subprocess.run([str(binary), "tunnel", "--url", f"http://127.0.0.1:{server.server_port}"],
                           check=True, cwd=ROOT)
        except KeyboardInterrupt:
            pass
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
