# SandhiTrack

A local-first, shared, device-local hackathon demo for tracing a practitioner's decision through delivered care and follow-up in fictional knee osteoarthritis cases. The application, corpus and database work offline. AyurParam runs in a separate process on the same machine.

## Run the web app

From this directory, with Python 3.10 or newer:

```powershell
python app.py
```

Open **http://127.0.0.1:8741**. Use `python app.py --port 8740` for the alternative preview port. There is no frontend build or application dependency installation. First launch creates three fictional cases and a small signed history under `local/workspace.sqlite3`. Restarting preserves it. Set `SANDHITRACK_DB` to a different file for another demo workspace. Open source edition links need internet access.

### Open on Android or iPhone

The casebook can launch from a phone home screen. The laptop serves the casebook and runs AyurParam. See [phone setup](docs/phone-setup.md) for a trusted Wi-Fi demo or an Android USB connection.

### Practitioner sign-in

On the first visit, choose **Create an account** and set a display name, username and password. Returning practitioners can sign in directly. Accounts share the same fictional-case workspace on this device. Signed decisions use the authenticated name and username. Sessions expire after eight hours or on sign-out.

### A five-minute demonstration

1. Open **Visit notes**, select a fictional case and choose **Use sample note**.
2. With a loaded worker, choose **Prepare draft**. Compare each proposed sentence with the original. Correct the finding, plan or rationale. **Reject draft** keeps the proposal off the signed timeline. With the worker offline, **Enter manually** opens the same review form.
3. Choose **Find candidate passages**, inspect an excerpt and its linked edition, and confirm support only if warranted. Leave the citation empty if the source is weak. Check the displayed reviewer and sign.
4. Open **Follow-up**. Record delivered care, the reporting interval, function and pain or a reason for missing data. A suspected adverse event has separate onset, seriousness, association and reviewer-action fields.
5. Open **History** and expand a record. Compare signed and original fields. Record another decision to append a revision. Under **Sources**, try “pain when bending”, an unrelated term and a question about dosing.

## Local model setup

### Retrieval-assisted drafts

**Prepare draft** uses local retrieval automatically. BM25 searches 18 fictional English and Hindi documentation examples for wording associated with findings, plans and reasons. The worker places up to one matching example per role in the model context. For findings it may also include one excerpt from the four-entry classical source register. It drops optional context first when a note approaches the token limit.

AyurParam scores the numbered sentences in the current note and an “absent” option. For each sentence, the worker adds a bounded adjustment based on how strongly its examples favor the requested role over other roles. With no example matches the adjustment is zero. Every returned field must match the text and offsets of the original note. Practitioners review the fields and confirm any citation separately before signing.

The drafting examples are maintained in `data/drafting_examples.json`. Edition-specific excerpts and search terms live in `data/passages.json`. Both indexes load with the worker. Restart the worker after editing either collection. This feature uses the existing checkpoint and Python environment.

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
| `grounding.py`, `data/passages.json` | BM25 passage ranking, safety response and edition-level excerpts |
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

The model harness evaluates 32 constructed variants, counts missing or invalid drafts and records per-note latency. Results from the retrieval-only run are in [evaluation.json](docs/evaluation.json). The annotated variants share scenarios and are suitable for calibration. Independent reviewer annotation is still needed.

To reproduce the paired comparison, run the following with the GPU free and set the model directory to your pinned checkpoint. The command loads AyurParam once, evaluates both modes on the same notes, and writes predictions and timing for each note. [Paired evaluation](docs/rag-evaluation.json)

```powershell
.\.venv-gpu\Scripts\python.exe evaluate.py --compare-rag --model-dir D:/Ayurparam --device cuda4 --output local/rag-comparison.json
```

The optional browser smoke test uses Node 18+, Playwright and Chromium. With Playwright available to Node, run `node tests/browser.cjs`. Set `CHROME_PATH` to use an installed Chrome executable. It starts a temporary server and verifies case creation, signed citation, follow-up, adverse-event history, source lookup, safety refusal, persistence and mobile width. Set `SANDHI_REPORT_PDF` to a PDF output path to reprint the report.

## API workflow

| Endpoint | Purpose |
|---|---|
| `GET /api/cases`, `POST /api/cases` | List or create a fictional case |
| `GET /api/model` | Check the local worker's readiness |
| `POST /api/cases/{id}/extract` | Create an unsigned source-span draft |
| `POST /api/cases/{id}/reject` | Reject a pending draft |
| `POST /api/candidates`, `POST /api/lookup` | Find review candidates or perform a bounded library lookup |
| `POST /api/cases/{id}/decisions` | Sign a manual or reviewed draft and snapshot any confirmed citation |
| `POST /api/cases/{id}/followup` | Append linked delivery, outcome and optional adverse-event records atomically |
| `GET /api/cases/{id}/timeline` | Read retained signed events in visit-date order |

## Scope and licensing

Use fictional records only. Sign-off is linked to a local account. Self-registration does not verify professional credentials. The app is for documenting a clinician-established condition and inspecting classical language. No patient-specific advice is generated. Attribution of treatment effects, clinical validation, multi-tenant access control, clinical consent and research exports are outside the prototype. The report sets out the pilot requirements.

The original code is [MIT licensed](LICENSE). Classical sources are attributed separately in [the source register](data/SOURCES.md). Model weights and publisher code follow the upstream release's license and NOTICE. Review the pinned release's terms for your deployment. The local repository and loopback preview are suitable for a laptop demonstration. Public repository publication, public hosting and competition submission are separate team actions.
