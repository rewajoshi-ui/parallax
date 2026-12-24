# Benchmark and findings

## Method
Six unique synthetic request fixtures, five candidate variants, ten repetitions per variant. Each evaluation executes baseline and candidate ASGI HTTP requests, validates status/schema/business invariants, and compares responses. The expected failing fixture IDs were specified independently in the benchmark script. No live traffic was captured.

## Recorded result (local Python 3.12, Dec 24 2026)
| Metric | Result |
| --- | ---: |
| Total fixture evaluations | 300 |
| Unique fixtures | 6 |
| Correctly detected failing evaluations | 150 |
| Correctly accepted passing evaluations | 150 |
| Observed false positives | 0 |
| Observed false negatives | 0 |
| Median six-fixture suite duration | 21.912 ms |
| P95 six-fixture suite duration | 33.291 ms |

The measurements include the twelve in-process HTTP requests, test-client overhead, checks and comparisons in a six-fixture suite, but exclude UI and external network transit. Wall-clock runtime will differ across machines. These are controlled seeded mutations; repeating them does not make 300 unique scenarios nor prove production detection accuracy.

## Failure behavior
- Fixed candidate: 6/6 pass
- Stock regression: 4/6 pass; 2 blocked
- Budget regression: 5/6 pass; 1 blocked
- Missing price field: 0/6 pass
- HTTP 503 outage: 0/6 pass

## Verification boundaries
Python unit and HTTP integration tests passed. The browser was not verified at the time of the initial run because the installed Chromium launcher had no browser binary. A separate browser smoke test is included for a machine with Playwright and Chromium. Never present a browser check as passed until executed successfully.

Reproduce with `python -m parallax.benchmark --repeats 10`.
