# Remote RTX 4050 GPU Setup Guide (Friend's Laptop -> Presentation PC / Cloud)

Use this guide when **your friend's RTX 4050 (6 GB VRAM) laptop** stays home and serves **only** the stateless `AyurParam 2.9B` worker (`worker.py`), while **your Presentation PC (or Cloud VPS)** runs `app.py`, the SQLite ledger, hybrid RAG, and deterministic safety engine.

---

## 1. One-Time Setup on Friend's RTX 4050 Laptop

1. **Power & Always-On Settings (Windows 11):**
   - Control Panel / Settings -> Power & Battery -> **Plugged in**:
     - Screen turn off: **Never** (or 15 min)
     - Sleep: **Never**
     - Hibernate: **Never**
     - Lid close action (Control Panel -> Power Options -> Choose what closing the lid does): **Do nothing** (when plugged in).
   - Keep the laptop plugged into AC power on a flat, well-ventilated surface.

2. **Install GPU Environment & Pinned AyurParam Checkpoint:**
   ```powershell
   cd <repo>\sandhitrack
   python -m venv .venv-gpu
   .\.venv-gpu\Scripts\python.exe -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cu126
   .\.venv-gpu\Scripts\python.exe -m pip install -r requirements-model.txt bitsandbytes==0.47.0
   .\.venv-gpu\Scripts\hf.exe auth login
   .\.venv-gpu\Scripts\python.exe scripts/download_model.py
   ```

3. **Install `cloudflared`:**
   - Place `cloudflared.exe` in `sandhitrack\local\cloudflared.exe` (or install globally via `winget install Cloudflare.cloudflared`).
   - *(Recommended for Hackathon Finals)* Create a **Cloudflare Named Tunnel** pointing `https://worker.<yourdomain>` -> `http://127.0.0.1:8742` so the URL never changes on restart.

---

## 2. Launch the Remote GPU Worker (One Command)

On the friend's laptop:
```powershell
cd <repo>\sandhitrack
.\.venv-gpu\Scripts\python.exe scripts/remote_gpu_worker.py
```
*(Or pass `--tunnel-name sandhi-worker` if using a Named Tunnel.)*

This script automatically:
1. Generates/reuses a 32+ character `WORKER_BEARER_SECRET` in `local/worker.key`.
2. Loads `bharatgenai/AyurParam` in 4-bit NF4 on the RTX 4050 and runs a CUDA warmup pass so the very first request is `< 1s`.
3. Prints `WORKER_BEARER_SECRET` and starts `cloudflared` (printing your `https://...` URL).

---

## 3. Connect Your Presentation PC (or Cloud VPS)

On your Presentation PC (`7.75 GB RAM`, no GPU needed):
```powershell
cd <repo>\sandhitrack
$env:WORKER_URL="https://<your-worker-tunnel-host>"
$env:WORKER_BEARER_SECRET="<paste-secret-from-friend-laptop>"
$env:WORKER_TIMEOUT="10"
python app.py --port 8741
```
Open **http://127.0.0.1:8741** — the **Prepare draft** button will light up green (`ready: true`) while all DB, corpus, safety checks, and UI edits stay 100% under your local control!

### Live Demo Failover Options
1. **Tunnel drops:** Restart `remote_gpu_worker.py` via Tailscale / RustDesk / OpenSSH on the friend's laptop, OR flip `WORKER_URL` to a standby Cloud GPU (RunPod / Modal / Lightning AI).
2. **Vercel Hobby 10s timeout:** Use your direct `SandhiTrack-Connector.py` or Presentation PC `http://127.0.0.1:8741` tab; set `ALLOWED_HOSTS` + `TRUST_PROXY_PROTO=1` if exposing `app.py` directly over HTTPS.
3. **Complete network loss:** Click **Enter manually** — all Ayurvedic fields, *Brihatrayi* citation search, deterministic safety rules, WOMAC/*Lakshana* follow-up, and timeline sign-off continue working 100% offline.
