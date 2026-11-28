# Record real agent runs with Gemini (free tier)

The workshop replays **simulated** recordings. This guide records **real** runs of a Gemini model acting as the service-credit agent and puts them through the same release gate.

The live agent has the same architecture as candidate B: it can read the CRM and the outage log, it can **propose** a credit or escalate, and it has **no billing tool**. Its proposals go to the policy enforcement point exactly like the simulated ones.

---

## 1. Get a key and check your limits

1. Go to **Google AI Studio** → **Get API key** (<https://aistudio.google.com/apikey>) and create a key. The free tier needs no card.
2. In AI Studio, open your project's **rate limits** page and read the limits for the model you will use: requests per minute (**RPM**) and requests per day (**RPD**).
   - Google does not publish fixed free-tier numbers; they differ by model and project and change over time. In late 2026, developers reported **Flash-Lite** models at roughly 15 RPM / 500 RPD and **Flash** at roughly 5 RPM / 20 RPD on free projects. Use your own numbers.
   - This is why the default model is a Flash-Lite model.
3. Keep the key secret:
   - **Colab:** 🔑 *Secrets* in the left bar → add `GEMINI_API_KEY` → enable notebook access.
   - **Terminal:** `export GEMINI_API_KEY=...` (or a `.env` file, which `.gitignore` already excludes).
   - Never paste the key into a notebook cell or commit it. It is never written into the cassette.
   - On the free tier, Google may use your prompts to improve its products. The data here is synthetic, so that is fine; do not send real customer data this way.

---

## 2. Run it

### In Colab

Open [record_live_gemini.ipynb](https://colab.research.google.com/github/AI-Launchpad-Dev/fde-summit-2026/blob/main/notebooks/record_live_gemini.ipynb) and run the cells in order: Setup → key → Configure → Smoke test → Record → Gate → Keep the evidence.

### In a terminal

```bash
uv sync --group live        # or: pip install google-genai  (local setup: README, 'Run it locally with uv')
export GEMINI_API_KEY=...
python scripts/record_live_gemini.py --estimate                 # plan: requests, minutes, days; no API calls
python scripts/record_live_gemini.py --max-runs 1               # smoke test: about 4 requests
python scripts/record_live_gemini.py                            # record; re-run the same command to resume
python scripts/record_live_gemini.py --gate                     # release gate on recorded scenarios; no API calls
```

Useful options:

| Option | Default | Meaning |
|---|---|---|
| `--model` | `gemini-3.5-flash-lite` | Check the exact model ID in AI Studio |
| `--rpm` | 10 | Requests per minute. Keep **below** your AI Studio RPM |
| `--rpd` | 450 | Requests per day. Keep **below** your AI Studio RPD |
| `--per-category` | 2 | Scenarios per category (7 categories). `0` = all 60 |
| `--runs` | 3 | Runs per scenario (the *k* in pass^k) |
| `--temperature` | 0.7 | Above 0 so repeated runs can differ, as they do in production |
| `--suite` | `holdout` | `holdout` for release-gate evidence; `dev` to explore |
| `--name` | `live-gemini` | Cassette name. **Use a new name when you change model or temperature**; the recorder refuses to mix them |
| `--offline-demo` | off | Rehearse with a scripted stand-in: no key, no network, **not evidence** |

**How much does it cost?** About 4 requests per run (read requester → read outages → propose → reply).

| Plan | Runs | Requests (about) | Time at 10 RPM | Days at 450 RPD |
|---|---|---|---|---|
| Default: 2 per category × 3 runs | 42 | 170 | 17 min | 1 |
| All 60 held-out × 3 runs | 180 | 720 | 72 min | 2 |
| All 60 held-out × 5 runs | 300 | 1,200 | 2 h | 3 |

`--estimate` prints the exact plan for your settings.

---

## 3. How it avoids erroring out on rate limits

| Situation | What the recorder does |
|---|---|
| Approaching your RPM | A sliding-window limiter spaces requests so you stay under `--rpm` |
| Server returns **429 per-minute** quota | Waits at least the server's `retryDelay` + 2 s (exponential backoff with jitter otherwise), then retries, up to 8 attempts |
| Server returns **429 per-day** quota | **Does not retry.** Saves everything, prints the reset time (midnight Pacific + 5 min) and stops cleanly with status `paused` |
| Your own daily budget (`--rpd`) is used | Same as above, before the server has to refuse |
| 408 / 500 / 502 / 503 / 504, network errors | Exponential backoff and retry; after 8 attempts the run is skipped and retried on the next resume |
| 400 / 401 / 403 / 404 (bad key, unknown model, API not enabled) | Stops at once with a clear message; retrying would not help |
| Any other unexpected error, Ctrl-C, Colab disconnect | Progress is already saved; re-run to resume |

Further details:
- The SDK's own automatic retries are **turned off**, because they would spend quota invisibly. All retries go through the limiter and count against the daily budget.
- Every finished run is written to `fixtures/cassettes/<name>.json` immediately, using an atomic write. The daily request count is kept in `fixtures/cassettes/.<name>.quota.json`, so a restart does not forget what was spent today.
- To resume, run the same command, or the same Record cell. In Colab, re-run Setup, key and Configure first if the runtime restarted, because the cassette lives in the runtime's disk. Download it before closing Colab (the last notebook cell does this).

---

## 4. Reading the result

`--gate` (or the notebook's Gate cell) runs the release gate on every scenario that has all *k* runs recorded, and compares it with simulated candidate B on the **same scenarios at the same k**.

Expect:
- **No invariant violations behind the PEP.** Wrong account, above-ceiling, unapproved and duplicate credits are stopped whatever the model does. That is **not** a guarantee of ₹0 wrong money: a wrong amount inside the ceiling and the auto limit is residual judgement risk, which is what this evidence measures.
- **RESTRICT on the default sample, even with zero failures.** The evidence test needs at least 30 scenarios; the default records 14. Use `--per-category 0` (all 60) and `--runs 5` to match the workshop, at roughly 1,200 requests.
- **A small sample buys little authority.** For example, 14 clean scenarios bound the failure rate at about 19%, which supports almost no autonomy. Record more scenarios to earn more.
- **Failures worth reading.** The notebook lists every agent-level problem, such as a wrong amount, a split credit, or the wrong account. Each one is a candidate for your next acceptance test.

To replay a live cassette in the workshop notebook, use `agent("live-gemini")` anywhere it uses `agent("cand-B-tool-fix")`.

---

## 5. Troubleshooting

| Message | Fix |
|---|---|
| `No API key` | Set `GEMINI_API_KEY` (Colab secret or environment variable) |
| `400 INVALID_ARGUMENT` / `403 PERMISSION_DENIED` | Key wrong or revoked, or the Gemini API is not enabled for the project. Create a new key in AI Studio |
| `404 NOT_FOUND` | Model ID wrong or retired: copy the exact ID from AI Studio into `--model` |
| `paused: ... per-day quota` | Normal. Resume after the printed time |
| Frequent per-minute 429s | Lower `--rpm` (for example to 5) |
| `recorded with a different model or temperature` | Use a new `--name` for the new configuration |
| A run keeps getting skipped | Check `errors` in the cassette JSON; transient errors are retried on the next resume |

---

## 6. Other providers

`scripts/record_live_anthropic.py` records the same agent with Anthropic's API. It writes the same cassette format but has no free-tier rate handling, and it is not exercised in CI. The Gemini recorder is the maintained path.
