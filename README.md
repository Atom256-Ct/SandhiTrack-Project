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

## Team & NCISM Eligibility

* **Team Leader:** Aryan Dixit (`connectaryandixit@gmail.com`)
* **Ayurveda Clinical Lead (NCISM):** Utkarsh Anil — BAMS, **Javitri Institute of Ayurvedic Medical Sciences & Hospital**
* **Engineering & Systems:** Aryan Dixit, Kartikey

---

## License & Disclaimer

Original source code is licensed under the [MIT License](LICENSE). Classical texts in `sandhitrack/data/passages.json` are attributed in [SOURCES.md](sandhitrack/data/SOURCES.md). Model weights follow the upstream [bharatgenai/AyurParam](https://huggingface.co/bharatgenai/AyurParam) license. SandhiTrack is a synthetic-case clinical documentation prototype; it does not diagnose, prescribe autonomously, or replace qualified clinical review.
