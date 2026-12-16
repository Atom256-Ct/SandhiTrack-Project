# SandhiTrack

**Clinician-Approved Decision-to-Outcome Reasoning & Safety Platform for *Janu Sandhigata Vata* (Knee Osteoarthritis)**

[![License: MIT](https://img.shields.io/badge/License-MIT-173D35.svg)](LICENSE)
[![AyushTech Innovate 2026-27](https://img.shields.io/badge/Techfest_IIT_Bombay-AyushTech_Innovate-B55D3D.svg)](https://techfest.org/competitions/ayushtech)
[![Model: AyurParam 2.9B](https://img.shields.io/badge/Model-AyurParam_2.9B-214A43.svg)](https://huggingface.co/bharatgenai/AyurParam)
[![Retrieval: 100% Hit@3](https://img.shields.io/badge/Classical_RAG-100%25_Hit%403-2E6F40.svg)](sandhitrack/docs/local-verification-eval.json)

> **Live Demo:** [sandhitrack-project-sandhitrack.vercel.app](https://sandhitrack-project-sandhitrack.vercel.app/) · **Technical–Clinical Report:** [/report](https://sandhitrack-project-sandhitrack.vercel.app/report) · **PDF Report:** [SandhiTrack-Technical-Clinical-Report.pdf](sandhitrack/docs/SandhiTrack-Technical-Clinical-Report.pdf) · **Evaluations:** [evaluation.json](sandhitrack/docs/evaluation.json)

---

## Why SandhiTrack?

In routine Ayurvedic OPD practice for chronic degenerative conditions like ***Janu Sandhigata Vata*** (knee osteoarthritis), treatment records typically capture only a prescription—losing three critical clinical links:

1. **The Vaidya's *Samprapti* Reasoning:** Baseline *Prakriti*, *Dosha*, *Dhatu*, *Agni*, and *Ama* rationale plus the classical textual basis (*Charaka, Sushruta, Ashtanga Hridaya*).
2. **The Care Actually Delivered:** Whether the patient followed *Anupana* and *Pathya–Apathya* instructions, or concurrently took allopathic NSAIDs/anticoagulants (e.g., Ibuprofen, Warfarin).
3. **Longitudinal Outcome & Safety Context:** Paired **WOMAC / KOOS / VAS** orthopedic scores, 0–3 classical ***Lakshana*** grading (*Shoola, Shotha, Atopa, Stambha*), and suspected adverse events (*Amlapitta*, etc.).

**SandhiTrack** connects all three into an **append-only, tamper-evident clinical timeline** where **AyurParam 2.9B** only assists with structured extraction—never prescribing autonomously and never writing to the clinical record without explicit Vaidya sign-off.

---

## Four-Gate Safety & Grounding Architecture

```text
Consultation Note (EN / HI / Sanskrit)
   │
   ▼  [1. PII Scrubber] — Length-preserving redaction (clinical.scrub)
Redacted Note
   │
   ▼  [2. Extract] — AyurParam 2.9B (4-bit NF4, 2,048-token budget) + Constrained Role Decoder
Structured Ayurvedic Draft (Dosha, Agni, Ama, Dravya/Yoga, Matra, Anupana)
   │
   ▼  [3. Ground & Verify] — 26-Passage Brihatrayi + CCRAS/AFI Hybrid RAG + Exact-Span Check
   │                       + Deterministic Monograph Safety Engine (Blocks & Warnings)
   ▼  [4. Approve] — Clinician Sign-Off Gate (Edit, Confirm Citation, Acknowledge Flags)
Append-Only SQLite Ledger (no_edit / no_delete triggers + AES-256-GCM + DPDP 3-Way Consent)
```

### Core Capabilities
* **Source-Grounded Classical RAG (`sandhitrack/grounding.py`, `data/passages.json`):** 26 curated records across *Charaka Samhita (Chikitsa 28)*, *Sushruta Samhita (Nidana 1, Chikitsa 4, Uttara Tantra)*, *Ashtanga Hridaya (Nidana 15, Chikitsa 21, Sutra 1)*, and *AFI / CCRAS* monographs with Sanskrit Devanagari, IAST, English, and Hindi glosses. Uses IAST-folded BM25 + character n-gram TF-IDF RRF (plus optional `multilingual-e5-small` ONNX) and `verify_citations()` to guarantee **0% fabricated citation IDs**.
* **Monograph-Grounded Deterministic Safety Engine (`sandhitrack/clinical.py`, `data/review_rules.json`):**
  * **Hard Blocks (`422` / `hold`):** Pregnancy/lactation systemic blocks, oral ingestion of external-only *Taila* (*Mahanarayana Taila*), Schedule E1 toxic *Dravya* (*Vatsanabha, Kupilu, Bhallataka*), daily *Matra* exceeding AFI/CCRAS monograph limits, high-risk anticoagulant (*Warfarin*) interactions, and safeguard bypass attempts.
  * **Severity-Graded Reviewable Warnings:** *Ibuprofen/Diclofenac + Guggulu* GI caution, *Anupana* mismatches (*Sheeta Jala*), *Ritucharya* advisories, and pediatric/geriatric dose checks.
* **Multilingual Clinical & Patient Check-In Workflow:** English, **हिन्दी**, and **संस्कृतम्** UI (`web/language.js`), 1-click **Sandhigata Vata demo**, clinical quick tags, single-use 30-minute `/checkin` patient link, and **DPDP 3-way revocable consent** gating JSON/CSV RWE exports.
* **Split-Host Remote GPU Support:** Run the lightweight web app, DB, RAG, and safety engine on any low-RAM laptop/VPS while `worker.py --device cuda4` runs remotely on a 6 GB RTX 4050 (`scripts/remote_gpu_worker.py`).

---

## Example Walkthroughs (Live Site)

Try these end-to-end flows on **[sandhitrack-project-sandhitrack.vercel.app](https://sandhitrack-project-sandhitrack.vercel.app/)** or locally at `http://127.0.0.1:8741`:

### 1. Standard OPD Consultation -> Grounded Sign-Off -> WOMAC Follow-Up
1. **Sign In & Load Demo:** Open the workspace and click **Load Sandhigata Vata Demo** (or create a synthetic case).
2. **Draft Extraction:** Paste a bilingual OPD note (e.g., *"62F bilateral Janu Sandhigata Vata, Shoola 3/3, Stambha morning 30 min, Agni Mandya. Rx: Yogaraja Guggulu 500 mg BD with Ushna Jala; Mahanarayana Taila Abhyanga."*).
3. **Review & Ground:** Click **Extract Draft**. Inspect the extracted *Dosha/Agni/Ama/Dravya* fields, verify the retrieved *Charaka Chikitsa 28/37* / *Ashtanga Hridaya* passage IDs, and confirm the citation.
4. **Sign Off & Track Outcome:** Click **Approve & Sign** to write an immutable event to the SQLite ledger, then append a Day-14 follow-up with paired **WOMAC** and **VAS** scores.

### 2. Deterministic Safety Gate (`422` Hard Block & Warning Triage)
1. **Test Oral-Route Block:** Enter *"Mahanarayana Taila 10 ml orally BD"* or include a Schedule E1 herb (*Vatsanabha* / *Kupilu*) without *Shodhana* context, or combine *Warfarin* with systemic *Guggulu*.
2. **Observe Gate 3 Interception:** The deterministic safety engine (`clinical.py` + `review_rules.json`) immediately halts sign-off with a **`422` Hard Block** (or severity-graded warning for *Ibuprofen + Guggulu* / *Sheeta Jala Anupana* mismatch).
3. **Clinician Resolution:** Edit the route/formulation or record explicit clinical acknowledgment before the ledger permits commit.

### 3. Multilingual Consultation, `/checkin` Link & DPDP Consent Export
1. **Switch Language:** Toggle the UI header between **English**, **हिन्दी**, and **संस्कृतम्** (`web/language.js`).
2. **Patient Check-In:** Generate a **single-use 30-minute `/checkin` link** for a case, open it in a separate tab/mobile view, and submit patient-reported adherence + *Amlapitta* / GI symptom check-in.
3. **DPDP 3-Way Consent Export:** Toggle the three revocable consent switches (Care Delivery, Longitudinal Follow-Up, Anonymized RWE Research). Export JSON/CSV only when research consent is active; revoking consent immediately excludes the case from future exports.

### 4. Split-Host Remote GPU Inference (Presentation PC + RTX 4050)
1. Start `scripts/remote_gpu_worker.py` on the GPU laptop (6 GB RTX 4050 running 4-bit NF4 `AyurParam 2.9B`).
2. Point the lightweight app server (`WORKER_URL` + `WORKER_BEARER_SECRET`) to the worker tunnel.
3. Verify `GET /api/model` shows `ready: true`; if the tunnel drops mid-demo, Gate 2 gracefully falls back to deterministic extraction/manual review without crashing the OPD workflow.

---

## Verified Benchmarks & Quality Gates

| Metric | Measured Result | Scope / Source |
| :--- | :---: | :--- |
| **Classical Retrieval Hit@3** | **100.0% (26/26)** (`96.2%` Top-1) | EN 13/13, HI 9/9, SA 4/4 ([local-verification-eval.json](sandhitrack/docs/local-verification-eval.json)) |
| **Negative Query Abstention** | **100.0% (4/4)** | Unrelated non-corpus queries return 0 results |
| **Lookup Latency (CPU)** | **0.328 ms** median | BM25 + char-ngram RRF |
| **Fabricated Citation Rate** | **0.0%** | `verify_citations()` against corpus register |
| **Safety & Monograph Probes** | **100.0% (20/20)** | 15 review probes + 5 monograph/route/dose probes + 10 search boundary checks |
| **AyurParam 2.9B Extraction (RTX 4050)** | **92.5% F1** (`0.627 s` p95) | 50 synthetic EN/HI notes ([evaluation.json](sandhitrack/docs/evaluation.json)); 50 knee templates: 150/150 (`0.575 s` p95) |
| **Automated Tests & Chrome E2E** | **27/27 PASS** + **Browser E2E PASS** | `unittest`, `tests/browser.cjs`, `node --check` |

---

## Quick Start

### 1. Run Locally (Zero GPU Required for App/RAG/Safety)
```powershell
cd sandhitrack
python -m venv .venv-api
.\.venv-api\Scripts\python.exe -m pip install -r requirements-api.txt
.\.venv-api\Scripts\python.exe app.py --port 8741
```
Open **http://127.0.0.1:8741**. All classical search, safety checks, manual entry, patient check-ins, and timeline sign-offs work 100% offline.

### 2. Run Remote GPU Worker (Friend's 6 GB RTX 4050 Laptop)
See [remote-gpu-setup.md](sandhitrack/docs/remote-gpu-setup.md) for full details:
```powershell
cd sandhitrack
.\.venv-gpu\Scripts\python.exe scripts\remote_gpu_worker.py
```
Then set `WORKER_URL` and `WORKER_BEARER_SECRET` on your Presentation PC before starting `app.py`.

### 3. Run Verification Suite
```powershell
cd sandhitrack
python -m unittest discover -s tests -v
python evaluate.py
node tests/browser.cjs
```

---

## Repository Structure

```text
SandhiTrack-Project/
├── api/bridge.js                  # Vercel serverless proxy + CSV passthrough
├── public/                        # Synced static PWA assets for Vercel
├── vercel.json                    # Vercel rewrites & strict CSP headers
└── sandhitrack/
    ├── app.py                     # HTTP server, /api & /api/v1 routes, PII/safety/worker orchestration
    ├── worker.py                  # Isolated AyurParam 2.9B inference worker (4-bit NF4 / CPU)
    ├── clinical.py                # Natural-prose Ayurvedic extractor, PII scrubber & safety engine
    ├── grounding.py               # IAST-folded BM25 + char-ngram RRF + E5 + span verification
    ├── ledger.py                  # Append-only SQLite event store (no_edit / no_delete triggers)
    ├── privacy.py                 # Tenant isolation, AES-256-GCM, 3-way DPDP consent & RWE export
    ├── evaluate.py                # Reproducible retrieval, safety & extraction benchmark runner
    ├── data/                      # passages.json (26 records), review_rules.json, eval fixtures
    ├── docs/                      # Technical-clinical report (HTML/PDF), evaluation.json, setup docs
    ├── scripts/                   # remote_gpu_worker.py, download_model.py, package_vercel.py
    ├── tests/                     # 27 Python unit/integration tests + Playwright Chrome E2E
    └── web/                       # Source HTML/CSS/JS PWA (English, हिन्दी, संस्कृतम्)
```

---

## Future Scope: Federated AI & Multi-Center Learning

**Can Federated AI be added to SandhiTrack?** **Yes — SandhiTrack's architecture is already structured for Federated Learning (FL).** Because the platform enforces tenant-isolated SQLite ledgers (`privacy.py`), length-preserving PII scrubbing (`clinical.scrub`), and DPDP 3-way revocable consent at each clinic node, raw OPD notes never need to leave an institution (e.g., NCISM teaching hospitals, AIIA, or CCRAS centers). Instead of centralizing patient records, **model updates travel to the coordinator while patient data stays on-premise.**

### Proposed Technical Architecture

```text
[Clinic Node A: SQLite + PII Scrubber + Local RTX GPU] ──(DP-Noised LoRA ΔW_A)──┐
[Clinic Node B: SQLite + PII Scrubber + Local RTX GPU] ──(DP-Noised LoRA ΔW_B)──┼──► [Secure Aggregation + FedProx] ──► [Canary Eval Gate]
[Clinic Node C: SQLite + PII Scrubber + Local RTX GPU] ──(DP-Noised LoRA ΔW_C)──┘      (Global LoRA Adapter v_t+1)      (100% Safety & 0% Fab.)
```

1. **Parameter-Efficient Local Fine-Tuning (QLoRA on `AyurParam 2.9B`):**
   * Each hospital node runs `AyurParam 2.9B` in 4-bit NF4 and trains only low-rank **LoRA adapters** (`r=8` or `r=16` on attention projections, ~15–40 MB vs. 5.8 GB full weights) on locally consented, PII-scrubbed `(raw note -> Vaidya-corrected signed draft)` pairs.
   * Clinician edits at Gate 4 (`POST /api/v1/ai-proposals/{id}/review` with `EDITED` status) naturally act as **high-signal human-in-the-loop labels** for *Samprapti*, *Matra*, and *Anupana* extraction.
2. **Privacy Guarantees (`DP-SGD` + Secure Aggregation):**
   * Before upload, each clinic clips per-sample gradients (L2 norm bound $C$) and injects calibrated Gaussian noise for $(\varepsilon, \delta)$-**Differential Privacy**, preventing memorization of rare patient *Lakshana* or names.
   * **Secure Aggregation (SecAgg)** ensures the central server only decrypts the **sum** of updates across $\ge K$ participating clinics, never inspecting any single hospital's adapter delta $\Delta W_k$.
3. **Handling Non-IID Clinical Data (`FedProx`):**
   * Regional Ayurveda clinics vary widely in language mix (Hindi, Sanskrit, Marathi, Tamil, English), *Prakriti* distributions, and local *Yoga* preferences. Using **`FedProx`** adds a proximal term $\frac{\mu}{2}\|w - w^t\|^2$ to local objectives so regional nodes do not drift away from global Sanskrit/clinical extraction quality.
4. **Safety Gate Invariance & Canary Rollback:**
   * **Deterministic safety rules are never learned away:** Gate 3 (`clinical.py` + `review_rules.json` + `verify_citations()`) remains a hard, locally enforced rule engine.
   * Every aggregated global LoRA checkpoint must pass `python evaluate.py` (**0% fabricated citations, 100% safety/monograph probes, F1 $\ge$ baseline**) before OTA distribution to clinic nodes.
5. **Federated Pharmacovigilance Priors:**
   * Alongside LoRA weights, DP-noised aggregate counts of flagged adverse events (e.g., *Amlapitta* frequency with specific *Guggulu* + NSAID co-prescriptions) can refine CCRAS/AFI warning thresholds without exposing individual patient timelines.

---

## Team & NCISM Eligibility

* **Team Leader:** Aryan Dixit (`connectaryandixit@gmail.com`)
* **Ayurveda Clinical Lead (NCISM):** Utkarsh Anil — BAMS, **Javitri Institute of Ayurvedic Medical Sciences & Hospital**
* **Engineering & Systems:** Aryan Dixit, Kartikey

---

## License & Disclaimer

Original source code is licensed under the [MIT License](LICENSE). Classical texts in `sandhitrack/data/passages.json` are attributed in [SOURCES.md](sandhitrack/data/SOURCES.md). Model weights follow the upstream [bharatgenai/AyurParam](https://huggingface.co/bharatgenai/AyurParam) license. SandhiTrack is a synthetic-case clinical documentation prototype; it does not diagnose, prescribe autonomously, or replace qualified clinical review.
