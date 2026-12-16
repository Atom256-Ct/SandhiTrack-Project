# SandhiTrack

[Live demo](https://sandhitrack-project-sandhitrack.vercel.app/) · [MIT source](https://github.com/Atom256-Ct/SandhiTrack) · [Report](https://sandhitrack-project-sandhitrack.vercel.app/report) · [Benchmark](docs/evaluation.json)

SandhiTrack follows fictional cases from a visit note to reviewed decisions and follow-up. In **New case**, select a main complaint or choose **Other (type your own)**. Existing knee cases keep their original labels. The application, corpus and database work offline. AyurParam runs in a separate process on the same machine.

## Run the web app

From this directory, with Python 3.10 or newer:

```powershell
python -m venv .venv-api
.\.venv-api\Scripts\python.exe -m pip install -r requirements-api.txt
python scripts/download_search.py
.\.venv-api\Scripts\python.exe app.py
```

Open **http://127.0.0.1:8741**. Use `python app.py --port 8740` for the alternative preview port. The UI needs no build step. Missing search weights use BM25 only. The account database lives at `local/workspace.sqlite3`. Each isolated casebook starts with three fictional examples. Restarting preserves it. Set `SANDHITRACK_DB` to a different file for another demo workspace. Open source edition links need internet access.

### Open on Android or iPhone

The casebook can launch from a phone home screen. The laptop serves the casebook and runs AyurParam. See [phone setup](docs/phone-setup.md) for a trusted Wi-Fi demo or an Android USB connection.

### Practitioner sign-in

On the first visit, choose **Create an account** and set a display name, username and password. Returning practitioners can sign in directly. Each account has a separate casebook. The legacy shared database is retained locally. Its unowned additions are not assigned to new accounts. Signed decisions use the authenticated name and username. Sessions expire after eight hours or on sign-out.

### Vercel demo

The hosted site uses the same sign-in, registration and casebook files as the local server. **Anyone with the URL can register for an isolated fictional workspace.** Use synthetic data only. The database, model and API run on the laptop.

Run `.\.venv-api\Scripts\python.exe SandhiTrack-Connector.py` with Cloudflare's `cloudflared` installed or placed in `local/`. Keep it running. Set the Production environment variables `SANDHI_BACKEND_URL` to the printed HTTPS tunnel URL and `SANDHI_BRIDGE_KEY` to the private value in `local/vercel-bridge.key`. A new quick tunnel gets a new URL. Update the URL in Vercel and redeploy whenever it changes.

Edit the client in `web/`. Run `python scripts/package_vercel.py` to regenerate the upload folder and ZIP. The Vercel project watches the main branch of `Atom256-Ct/SandhiTrack-Project`. To refresh that checkout from the main SandhiTrack folder, clone it once into `local/vercel-release`, then run `python scripts/package_vercel.py --release`. Review and push the deployment changes there. The script copies only the public assets, server-side bridge and deployment configuration.

### A five-minute demonstration

1. Open **Visit notes**, select a fictional case and choose **Use sample note**.
2. With a loaded worker, choose **Prepare draft**. Compare each proposed sentence with the original. Correct the finding, plan or rationale. **Reject draft** keeps the proposal off the signed timeline. With the worker offline, **Enter manually** opens the same review form.
3. Choose **Find candidate passages**, inspect an excerpt and its linked edition, and confirm support only if warranted. Leave the citation empty if the source is weak. Check the displayed reviewer and sign.
4. Open **Follow-up**. Record delivered care, the reporting interval, function and pain or a reason for missing data. A suspected adverse event has separate onset, seriousness, association and reviewer-action fields.
5. Open **History** and expand a record. Compare signed and original fields. Record another decision to append a revision. Under **Sources**, try “pain when bending”, an unrelated term and a question about dosing.

## Local model setup

### Drafts from the current note

**Prepare draft** uses a bilingual, constrained AyurParam role classifier with lexical patterns and a global assignment step. It selects at most one source sentence per role, with no reuse. A rule parser copies explicit labels such as `Dosha: Vata` and `Agni: recorded`. The server redacts common identifier patterns before inference. This can miss identifying information. Only use fictional records.

**Use source context for drafting** is optional. It adds up to three exact source excerpts. The **Sources** tab and citation picker search **38** records including 12 supplemental entries for review (`data/passages.json`) with BM25, character n-gram TF-IDF RRF, and optional multilingual E5 small. Exact-span citation verification rejects fabricated IDs. Review each match in its original edition. See [deployment and review](docs/operations.md) and [remote GPU setup](docs/remote-gpu-setup.md) for split-host RTX 4050 setup, recovery, and remaining gates.

The worker uses the official **bharatgenai/AyurParam**, pinned to `b98a2c78ac3c2560c4f88fe5fbb0d95912309d7d`. The publisher requires sign-in and acceptance of its access form. The three weight shards total about 11.4 GB. Allow extra space for dependencies and download staging. The form and authentication belong to the account holder. [Official model and access form](https://huggingface.co/bharatgenai/AyurParam)

**Existing checkpoint.** If you already have the full pinned snapshot, use its folder with `--model-dir`. Keep the model index, all three safetensors shards, tokenizer, configs, custom Python files and notices together. The worker checks the publisher's Git blob IDs for the configuration and model code, then loads from the local folder with offline mode enabled.

**New environment.** Use the commands below on Windows from the project directory. On Linux/macOS use the venv's `bin/python` and `bin/hf` executables. The local project prepared on this laptop already has a `.venv-model` with the model libraries and CPU PyTorch.

```powershell
python -m venv .venv-model
.\.venv-model\Scripts\python -m pip install -r requirements-model.txt
.\.venv-model\Scripts\hf auth login
.\.venv-model\Scripts\python scripts/download_model.py
```

After accepting model access, sign in using a read token in your own terminal. The downloader saves the pinned snapshot in `local/AyurParam` and can reuse completed files after interruption. The model environment and snapshot are excluded from Git.

**GPU option for the 6 GB RTX 4050.** The prepared CPU-only PyTorch build cannot use this GPU. Use a clean GPU environment to keep its CUDA packages together. These commands select a published CUDA 12.6 PyTorch build and bitsandbytes NF4. Check device/driver compatibility and free memory. Actual model load, peak VRAM, latency and accuracy on this card require the authorized weights. [PyTorch packages](https://pytorch.org/get-started/previous-versions/) · [bitsandbytes installation](https://huggingface.co/docs/bitsandbytes/installation)

```powershell
python -m venv .venv-gpu
.\.venv-gpu\Scripts\python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cu126
.\.venv-gpu\Scripts\python -m pip install -r requirements-model.txt bitsandbytes==0.47.0
.\.venv-gpu\Scripts\python -c "import torch; print(torch.cuda.is_available())"
.\.venv-gpu\Scripts\python worker.py --device cuda4
```

**CPU option for a machine with sufficient free RAM.** The CPU path loads FP32 weights (roughly 11.4 GB just for parameters, plus runtime overhead). The inspected laptop had only around 2.4 GiB free system memory. Use the GPU option there.

```powershell
.\.venv-model\Scripts\python worker.py --device cpu
```

Both modes accept `--model-dir "D:\path\to\AyurParam"`. Signing in checks the connection automatically. When the service is offline, the app starts the project’s GPU runtime using the model in `local/AyurParam` or `D:/Ayurparam`. Set `SANDHITRACK_MODEL_DIR` for a different checkpoint folder. An already running worker is reused. The form stays usable while the model loads. The worker listens on `127.0.0.1:8742`. Its health endpoint becomes ready only after loading the checkpoint. A missing or failed worker leaves manual entry available. It never substitutes another model.

## Project map

| File or directory | Responsibility |
|---|---|
| `app.py` | Loopback web server, JSON API, model client and exact-span verification |
| `worker.py`, `scripts/download_model.py` | Offline Transformers worker and pinned checkpoint acquisition |
| `ledger.py`, `demo.py` | SQLite schema, transactions, revisions and synthetic startup data |
| `grounding.py`, `data/passages.json` | Hybrid passage ranking, safety response and edition-level excerpts |
| `web/` | Accessible HTML forms, responsive styles and client-side case navigation |
| `data/SOURCES.md` | Edition provenance, transcription choices, rights and review limits |
| `data/*_cases.json`, `evaluate.py` | Reproducible retrieval, refusal and optional extraction evaluations |
| `tests/` | API/storage integration tests and an optional Chromium workflow test |
| `docs/` | Technical–clinical report in PDF/HTML and machine-readable evaluation results |
| `local/` | Private runtime state and optional weights, excluded from Git |

## Verification

```powershell
python -m unittest discover -s tests -v
python evaluate.py
node --check web/app.js
```

The HTTP tests create temporary databases and use loopback ports. Model-boundary fixtures deliberately return valid, invalid or unavailable responses. To measure real AyurParam extraction, start the worker and run:

```powershell
python evaluate.py --model --output local/model-evaluation.json
```

The RTX 4050 Laptop GPU run covered 50 synthetic notes (40 English, 10 Hindi). The combined classifier and rules matched 131 of 133 expected fields, with 99.2% precision, 98.5% recall and 98.9% F1. Median local latency was 0.372 s and nearest-rank p95 was 0.396 s. A separate 50-note knee template check matched 150/150 fields (p95 0.405 s). These timings exclude model loading and network transit to Vercel. The full model and source lookup results are in [evaluation.json](docs/evaluation.json). The annotated variants share scenarios and are suitable for calibration. Independent reviewer annotation is still needed.

The optional browser smoke test uses Node 18+, Playwright and Chromium. With Playwright available to Node, run `node tests/browser.cjs`. Set `CHROME_PATH` to use an installed Chrome executable. It starts a temporary server and verifies case creation, signed citation, follow-up, adverse-event history, source lookup, safety refusal, persistence and mobile width. Set `SANDHI_REPORT_PDF` to a PDF output path to reprint the report.

## API workflow

| Endpoint | Purpose |
|---|---|
| `POST /api/cases/{id}/consent`, `/export` | Update simulated permissions or download JSON/CSV numeric outcomes |
| `POST /api/cases/{id}/safety`, `/invite`, `/checkin-token` | Screen a draft against monograph/safety rules or issue a single-use check-in link |
| `POST /api/patient-checkin` | Submit a synthetic response with the participant token |
| `GET /api/cases`, `POST /api/cases` (and `/api/v1/cases`) | List or create a fictional case |
| `GET /api/model` | Check the local or remote worker's readiness |
| `POST /api/cases/{id}/extract` (and `/api/v1/ai/extract`) | Create an unsigned source-span + Ayurvedic draft with safety & citation verification |
| `POST /api/v1/ai-proposals/{id}/review`, `POST /api/cases/{id}/reject` | Review (`ACCEPTED`/`EDITED`/`REJECTED`) or reject a pending draft |
| `POST /api/candidates`, `POST /api/lookup`, `GET /api/v1/corpus/verses/{id}` | Find review candidates, perform bounded lookup, or inspect full verse provenance |
| `POST /api/cases/{id}/decisions` (and `/api/v1/cases/{id}/decisions`) | Sign a manual or reviewed draft and snapshot any confirmed citation |
| `POST /api/cases/{id}/followup` (and `/api/v1/.../followups`, `/outcomes`, `/adverse-events`) | Append linked delivery, outcome (WOMAC/KOOS/Lakshana) and adverse-event records |
| `GET /api/cases/{id}/timeline` (and `/api/v1/cases/{id}/timeline`) | Read retained signed events in visit-date order |

## Team & Competition Eligibility

- **Team Leader:** Aryan Dixit (`connectaryandixit@gmail.com`)
- **Ayurveda Clinical Lead (NCISM):** Utkarsh Anil — BAMS, **Javitri Institute of Ayurvedic Medical Sciences & Hospital**
- **Engineering / AI / Systems:** Aryan Dixit, Kartikey
- **Hosted Demo URL:** https://sandhitrack-project-sandhitrack.vercel.app/

The hosted laptop runs the [SandhiTrack backend](https://github.com/Atom256-Ct/SandhiTrack) with the 26-record library. The [reported benchmarks](https://github.com/Atom256-Ct/SandhiTrack/tree/666a06d) predate the updated demo review rules. The 12 additional records in this checkout are supplemental. All rule checks are experimental and intended only for fictional demonstrations.

## Fictional sign-off demonstration

Open a fictional case, select **Sandhigata Vata demo** and choose **Prepare draft**. Check the extracted fields against the note. Review the flags and tick both acknowledgements before selecting **Sign decision**. A hold still prevents signing, even with both boxes checked. The **Safety block demo** illustrates this separate outcome.

Use **Follow-up** to record the pain score, daily function and WOMAC total. Check the linked outcome in **History**. Create a single-use check-in link on **Follow-up**. To demonstrate score exports, open **Case permissions**, enable simulated **Research export** and save the permissions. Use only fictional information. Signing records a demo review and confers no clinical approval.

## Scope and licensing

Use fictional records only. Sign-off is linked to a local account. Self-registration does not verify professional credentials. The app is for documenting a clinician-established condition and inspecting classical language. No patient-specific advice is generated. Attribution of treatment effects, clinical validation, professional credentialing, legal compliance and real research exports are outside the prototype. The report sets out the pilot requirements.

The original code is [MIT licensed](LICENSE). Classical sources are attributed separately in [the source register](data/SOURCES.md). Model weights and publisher code follow the upstream release's license and NOTICE. Review the pinned release's terms for your deployment.

The [live demo](https://sandhitrack-project-sandhitrack.vercel.app/) depends on the host laptop staying online. See the [presentation notes](docs/presentation-notes.md) for measured results, team verification and rehearsal steps.
