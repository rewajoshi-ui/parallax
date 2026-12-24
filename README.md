# Parallax — API Regression & Release Safety Engine

**[Try the live interactive demo](https://parallax-rewa-demo.onrender.com/)** · Hosted on Render's free web service. The first visit after inactivity may take about a minute to wake up. Choose Stock regression and then Fixed release to see the same six requests produce a blocked and passing release gate. Use synthetic test data only.

**Same request. Different reality.** A local developer tool for finding breaking changes that ordinary HTTP status checks can miss. It replays identical sanitized synthetic marketplace requests against a stable FastAPI service and a candidate version, validates both results, and blocks releases when a meaningful change is detected.

The demonstration is intentionally bounded to a synthetic marketplace; it is not a production traffic recorder, network proxy or production deployment gate.

## Run locally (Windows / Anaconda Prompt)

Extract the ZIP or clone the repository. Open Anaconda Prompt in the project folder (the folder containing `requirements.txt`), then run:

```bat
conda create -n parallax python=3.12 -y
conda activate parallax
python -m pip install -r requirements.txt
python -m uvicorn parallax.web:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 in Chrome. No keys, accounts, external API calls or database required. Stop the server with Ctrl+C.

## Demo in 60 seconds

1. Leave **Stock regression** selected and click **Run replay**.
2. Open the first fixture: both services returned HTTP 200, yet the candidate chose seller C, which was out of stock. The correct choice was B. Parallax flags the business rule, field-level difference and release gate.
3. Select **Fixed release** and run again. All six cases pass; a synthetic trace ID changes but is ignored.
4. Try the schema, budget and outage regressions. Export a JSON report using **Export report**.
5. Optional: import your own synthetic fixtures (copy the format of `fixtures/marketplace.json`). The CLI accepts the same format. The UI only accepts files up to 1 MB; the backend validates request bodies.

## Command-line and CI usage

```sh
python -m parallax.cli --candidate stock-bug --report broken.json
python -m parallax.cli --candidate fixed --report fixed.json
python -m unittest discover -s tests -v
python -m parallax.benchmark --repeats 10 --output benchmark.json
```

A successful release returns exit code 0. A blocked candidate returns 1. A malformed CLI usage returns 2. CI checks that the fixed release passes and that the intentionally broken release fails. Replace the candidate selection with your own development release when adapting this controlled example.

## Evidence

- Six distinct synthetic fixtures cover stock, no affordable seller, tie-breaks, empty inventory, and budget boundaries.
- Five candidates (one valid, four deliberately flawed), repeated ten times, gave 300 fixture evaluations, not 300 independent scenarios.
- In the recorded local test, all 150 expected failures were detected and all 150 expected passes were accepted. The results describe these scripted cases only.
- See [BENCHMARKS.md](BENCHMARKS.md) and [ARCHITECTURE.md](ARCHITECTURE.md).
- Browser verification status is documented in BENCHMARKS.md. The Python HTTP test does not establish a browser interaction passed.

## Project structure

- `parallax/market.py`: two isolated synthetic API instances, one stable and one selectable candidate.
- `parallax/engine.py`: HTTP replay, JSON schema, semantic/business checks, recursive diff and gate.
- `parallax/fixtures.py`: validates fixture structure and seller IDs; local demo data only.
- `parallax/web.py`: serves the UI and runs the actual replay engine.
- `parallax/static/`: responsive, vanilla JavaScript client.
- `fixtures/`: example requests.
- `tests/`: unit and API integration tests.
- `parallax/benchmark.py`: reproducible seeded-case evaluation.
- `.github/workflows/ci.yml`: automated tests and gate behavior.

### Optional browser smoke test
```sh
python -m pip install playwright
python -m playwright install chromium
python scripts/browser_smoke.py
```
CI includes a browser smoke job, separate from the backend tests.
