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
Python unit and HTTP integration tests passed locally. The initial local Chromium launcher lacked the browser binary, but on December 24, 2026, both `validate` and `browser-smoke` passed in [GitHub Actions run #3](https://github.com/rewajoshi-ui/parallax/actions/runs/51547109347) (commit `7cc2c978ecb954176a150dcc685585c5f9c79a3f`). The browser log confirms successful end-to-end checks for a blocked release, fixed release, report export, fixture selection, and no horizontal overflow at a 390 px mobile viewport. Custom fixture import is covered through backend API integration tests, not a separate browser interaction test. This verifies the controlled demo, not production deployment.

Reproduce with `python -m parallax.benchmark --repeats 10`.
