# SandhiTrack presentation notes

## Slide 9 · Measured results

AyurParam with deterministic role cues and constrained assignment selected exact sentences from 50 synthetic notes in English (40) and Hindi (10). These calibration notes informed the rules and some share scenarios. The labels have not been independently adjudicated.

| Measure | Observed result |
| --- | ---: |
| Field precision | 131 / 132 (99.2%) |
| Field recall | 131 / 133 (98.5%) |
| Exact-match F1 | 98.9% |
| Median local extraction latency | 372 ms |
| 95th percentile local extraction latency | 396 ms |

The 4-bit worker ran on a GeForce RTX 4050 Laptop GPU. Each time covers one loopback request to an already loaded model and validation of the returned text spans. The 48th of 50 sorted times gives the nearest-rank p95. Model loading, internet transit and practitioner review were outside the timed interval.

A separate [knee template check](../data/knee_cases.json) matched 150/150 fields on 25 English, 15 Hindi and 10 Sanskrit or mixed notes. Median latency was 381 ms and p95 was 405 ms. All 15 scripted review probes raised the expected flag. The notes reuse vocabulary and sentence patterns. Neither run establishes clinical effectiveness.

The separate passage search ranked the expected excerpt first on 34 of 38 positive queries and in the first three on 35 of 38. It returned no results on all four unrelated queries. These figures measure the search index. A practitioner must check every suggested field and citation.

[Per-note timings and predictions](evaluation.json) · [Fictional notes and expected spans](../data/extraction_cases.json)

## Slide 12 and Appendix B · Team eligibility

**Verification pending.** Confirm the registered roster and each person's role before presenting. Record the Ayurveda member's current BAMS, MD (Ayurveda) or PhD (Ayurveda) program and institution. Check the institution's NCISM recognition and the member's active enrollment separately. Keep student IDs and affiliation letters in the private submission materials.

Check the [AyushTech rules](https://techfest.org/competitions/ayushtech) against the demonstrated workflow. The default worker selects note sentences. The optional **Use source context for drafting** setting adds up to three excerpts from hybrid BM25 and E5 search. Both extraction measurements used the default mode with no extra context.

## Slide 14 · Live demo and code

- [Launch the fictional casebook](https://sandhitrack-project-sandhitrack.vercel.app/)
- [Open the MIT-licensed project](https://github.com/Atom256-Ct/SandhiTrack)
- [Inspect the source register](https://github.com/Atom256-Ct/SandhiTrack/blob/main/data/SOURCES.md)
- [Read the technical report](https://sandhitrack-project-sandhitrack.vercel.app/report)

## Before the demo

1. Keep the host laptop awake and online. Check sign-in and **Prepare draft** with a fictional note.
2. If the connector has stopped, run `.\.venv-api\Scripts\python.exe SandhiTrack-Connector.py` from the project folder. Keep that process running. Copy the new HTTPS address into `SANDHI_BACKEND_URL` in Vercel Production and redeploy. Keep the bridge key private.
3. If the venue connection fails, use `.\.venv-api\Scripts\python.exe app.py` and open [the local casebook](http://127.0.0.1:8741/).
4. Demonstrate **New case → Main complaint → Other (type your own)**. Use a fictional concern. Show an unedited draft alongside the source note, then correct any misplaced sentence before signing.
