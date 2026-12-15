"""For Compose with the published port restricted to the host loopback."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
import ledger
import privacy

if __name__ == "__main__":
    privacy.load(privacy.store({"test":True}))
    ledger.initialize()
    server = app.ThreadingHTTPServer(("0.0.0.0",8741),app.Handler)
    server.serve_forever()
