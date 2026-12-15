# Running the fictional casebook

## Rehearsal

Use the Python environment in the [README](../README.md). Run `python scripts/download_search.py` once to verify and cache [multilingual E5 small](https://huggingface.co/Xenova/multilingual-e5-small) locally. Search falls back to BM25 when the model is absent. With a warm worker, run `python evaluate.py --model --output local/rehearsal.json`. Compare both sets against [the measured runs](evaluation.json). The language menu covers English, Hindi and Sanskrit labels, the complaint list, check-ins, prompts and review messages. Saved notes, source transcriptions, edition titles and identifiers retain their original wording. Have the translations reviewed before a clinical pilot.

## Hosting and recovery

The hosted demo uses a Vercel bridge, an authenticated loopback connector and a separate GPU process. The connector authenticates the bridge before normalizing the tunnel host. It never serves the app's static files. Keep the laptop online and awake. Verify the demo with an invented note before presenting.

- A stopped GPU leaves manual entry available. A worker timeout ends extraction after seven seconds. The Vercel bridge has a nine-second extraction timeout. A stopped API or tunnel interrupts the hosted casebook.
- To replace a lost temporary tunnel run `.\.venv-api\Scripts\python.exe SandhiTrack-Connector.py` from the project, then set the new HTTPS address in Vercel Production under `SANDHI_BACKEND_URL` and redeploy. Keep `SANDHI_BRIDGE_KEY` private. With an existing managed tunnel, route it to the same loopback port passed to `--existing-tunnel-port`.
- To work offline run `.\.venv-api\Scripts\python.exe app.py` and visit [the laptop](http://127.0.0.1:8741/). Use the same key and database. Keep private backups of the entire local folder. The original shared database remains separate from each new account's seeded casebook.
- For a split deployment set `WORKER_URL` on the API to an HTTPS origin and `WORKER_BEARER_SECRET` on both services to the same independent random secret of at least 32 characters. Without an environment secret the local worker creates `local/worker.key`. Never expose the raw casebook server or transfer keys in URLs.
- For a separate manual or remote-worker instance, provide a private `FIELD_ENCRYPTION_KEY` (32 random bytes in hex) through the environment and run `docker compose up --build`. The loopback port is 8741. The named volume holds a separate database. Optionally run `docker compose exec casebook python scripts/download_search.py` and restart the casebook. The image excludes local secrets and weights.

## Review gates

- A practitioner session can only open its own casebook. A participant link only accepts one response within 30 minutes. Consent changes invalidate it. The export includes numeric outcomes only. These are simulated permissions. Revocation stops new actions and preserves existing records. It cannot retrieve files already exported.
- The connector uses AES-256-GCM for new event and proposal payloads, visit retries and proposal notes. Case metadata, audit entries, account information and legacy files remain outside this encryption. Protect the device and the local key. A clean standalone app without a key uses unencrypted demo storage.
- The [review flags](../data/review_rules.json) require independent clinical approval. Detected formulations and doses trigger a hold. No dose limits, compatibility lists or seasonal prescribing instructions have been approved. Keyword matches can be wrong. Background reading includes [NCCIH on ashwagandha](https://www.nccih.nih.gov/health/ashwagandha) and [NHS on warfarin](https://www.nhs.uk/medicines/warfarin/).
- Scores are clinician-entered totals or grades. No full instrument is reproduced. Clinical entailment, source coverage, translations, measure rights, professional credentials and two-reviewer adjudication remain open. The CCRAS item is an index heading. The corpus does not yet contain verified AFI monographs.
- Any real pilot needs a separate clinical, privacy, security and ethics review. No always-on service, cloud GPU, remote-desktop software or machine power-policy changes are provisioned here.
