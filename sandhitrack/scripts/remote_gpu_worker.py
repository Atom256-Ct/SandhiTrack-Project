"""One-command launcher for the friend's remote RTX 4050 GPU laptop running ONLY worker.py + cloudflared."""
import argparse
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker import DEFAULT_MODEL, worker_secret  # noqa: E402


def wait_for_health(secret, timeout_s=120):
    req = urllib.request.Request("http://127.0.0.1:8742/health", headers={"Authorization": f"Bearer {secret}"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with opener.open(req, timeout=2) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(1.5)
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=Path(os.environ.get("SANDHITRACK_MODEL_DIR", DEFAULT_MODEL)))
    parser.add_argument("--device", choices=["cuda4", "cpu"], default="cuda4")
    parser.add_argument("--tunnel-name", help="Optional Cloudflare Named Tunnel (recommended for fixed URL).")
    parser.add_argument("--no-tunnel", action="store_true", help="Run only worker.py without launching cloudflared.")
    args = parser.parse_args()

    if not (args.model_dir / "config.json").is_file():
        raise SystemExit(f"AyurParam checkpoint missing at {args.model_dir}. Run scripts/download_model.py first.")

    secret = worker_secret(create=True)
    gpu_python = ROOT / ".venv-gpu" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    py = str(gpu_python if gpu_python.is_file() else Path(sys.executable))

    env = dict(os.environ, WORKER_BEARER_SECRET=secret)
    print(f"[1/3] Starting AyurParam worker ({args.device}) using {py}...")
    worker_proc = subprocess.Popen(
        [py, str(ROOT / "worker.py"), "--model-dir", str(args.model_dir.resolve()), "--device", args.device],
        cwd=ROOT, env=env,
    )
    try:
        print("[2/3] Waiting for AyurParam model load + warmup on http://127.0.0.1:8742/health ...")
        if not wait_for_health(secret):
            raise SystemExit("Worker did not become healthy within 120s.")
        print("\n=== COPY THESE TO YOUR PRESENTATION PC / APP HOST ===")
        print(f"WORKER_BEARER_SECRET={secret}")
        if args.no_tunnel:
            print("WORKER_URL=http://127.0.0.1:8742")
            worker_proc.wait()
            return

        binary = ROOT / "local" / ("cloudflared.exe" if os.name == "nt" else "cloudflared")
        if not binary.is_file():
            found = shutil.which("cloudflared")
            binary = Path(found) if found else None
        if not binary:
            raise SystemExit("Install cloudflared or place it at local/cloudflared.exe.")

        if args.tunnel_name:
            print(f"[3/3] Starting Cloudflare Named Tunnel '{args.tunnel_name}' -> http://127.0.0.1:8742 ...")
            cmd = [str(binary), "tunnel", "run", args.tunnel_name]
        else:
            print("[3/3] Starting Cloudflare Quick Tunnel -> http://127.0.0.1:8742 (use the printed https://...trycloudflare.com URL as WORKER_URL)...")
            cmd = [str(binary), "tunnel", "--url", "http://127.0.0.1:8742"]
        subprocess.run(cmd, check=True, cwd=ROOT)
    except KeyboardInterrupt:
        pass
    finally:
        if worker_proc.poll() is None:
            worker_proc.terminate()
            worker_proc.wait(timeout=10)


if __name__ == "__main__":
    main()
