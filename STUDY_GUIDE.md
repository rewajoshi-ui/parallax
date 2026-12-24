# Rewa's interview guide

## Explain the problem in one sentence
Parallax catches backend regressions that can return HTTP 200 and valid JSON but violate real business rules.

## Dry run by hand
Budget ₹100. A costs ₹90 and takes 3 days. B costs ₹90 and takes 1 day. C costs ₹70 but is out of stock. D costs ₹110. Eliminate C and D; choose B since price ties and delivery is faster. An intentional bug skips the stock check and therefore chooses C. Both versions return HTTP 200, but the choice is wrong. This is a controlled failure rather than a production outage.

## Concepts to know
- **API:** a contract for sending a request and receiving a response.
- **Regression:** behavior that was correct and becomes wrong after a change.
- **Fixture:** reproducible input, saved as JSON. Same fixture tests both versions.
- **Baseline and candidate:** old known version and proposed version.
- **Schema:** rules about response fields and their types.
- **Invariant:** a rule the business should never violate, such as "selected seller must have stock."
- **Diff:** a list of meaningful differences between response bodies.
- **Release gate:** a rule that stops a release when a critical check fails; non-zero exit codes let CI fail automatically.
- **False positive/negative:** flagging a correct result or failing to detect an incorrect one. Our scripted oracle specifies which fixture/variant should fail, but six fixed fixtures do not represent all possible bugs.
- **TestClient:** runs requests through the FastAPI ASGI application in-process. No external HTTP network; status and request validation still happen.
- **Tradeoff:** strict diff catches unexpected changes but can block intentional changes. Only explicitly non-semantic trace fields are ignored.

## Trace the code
Start at `parallax/web.py` → `replay()` in `engine.py` → `execute()` → `market.py` → response comparison and `business_violations()` → gate → browser UI. The CLI uses the same engine. The frontend sends a JSON request and renders the actual result.

## Practice questions
1. Why is C incorrect even though HTTP is 200?
2. Why ignore trace_id, but not price?
3. What if a candidate adds a new required field? What if it is intentionally added?
4. How is the fixed release different from a malicious or failing baseline?
5. Why is the benchmark 300 evaluations but only six unique input scenarios?
6. How would you expand the system safely to real backend services?
7. What would you change if a request caused a payment? (Never replay real money movements; use isolated environments and synthetic fixtures.)

## Honest project description
I developed Parallax with AI assistance and studied the architecture, tests, and failure cases. It compares synthetic marketplace API versions and uses schema and business invariants to detect regressions. I tested the seeded suite and can demonstrate a valid HTTP 200 response that is incorrect in business terms. The result does not claim production-grade traffic replay.
