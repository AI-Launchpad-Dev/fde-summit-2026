# Evidence Before Autonomy: Gating Enterprise Agents in Production

Hands-on workshop and field kit, **FDE Summit 2026, IIT Hyderabad**.

> **Evidence earns authority. Architecture enforces authority. Operations retain the right to revoke it.**

[![Open the workshop in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/AI-Launchpad-Dev/fde-summit-2026/blob/main/notebooks/workshop.ipynb)
&nbsp; Workshop notebook &nbsp;·&nbsp;
[![Record real runs with Gemini](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/AI-Launchpad-Dev/fde-summit-2026/blob/main/notebooks/record_live_gemini.ipynb)
&nbsp; Record real agent runs (free Gemini key)

---

## What this is

An AI agent handles B2B SLA service-credit tickets. Last month it got the **judgement** right and the **transaction** wrong: it issued ₹1,20,000 without the finance approval its own prompt demanded. In 60 minutes, in pairs, you build the system that stops that happening again:

| Stage | Question | What you do |
|---|---|---|
| Q1 | The agent was right. The transaction was wrong. What failed? | Read the incident trace; vote |
| Q2 | Where does intelligence end and authority begin? | Agent proposes, policy engine authorises, executor executes |
| Q3 | What evidence would change your decision? | Turn production traces into executable acceptance tests |
| Q4 | How much autonomy has the agent actually earned? | Tune a policy; derive the autonomous limit from evidence and costs; attack it |
| Q5 | Would you deploy this agent tonight? | Held-out release gate, pass^k, a CI gate, a canary that revokes authority |
| Q6 | What does the FDE leave behind? | Fill the one-page autonomy decision record |

Everything runs **offline** on synthetic data and **simulated** agent recordings, so the room is deterministic and needs no API key. To get real evidence, record a real model with your own free Gemini key ([guide](docs/LIVE_RECORDING_GEMINI.md)).

---

## For participants: start here (2 minutes)

1. Click **Open the workshop in Colab** above (or scan the QR code on the slide). Sign in with any Google account.
2. Run the first cell, **Setup**. It clones this repository into Colab; wait for `Field kit v1.x ready`.
3. Sit in pairs. The **driver** runs cells and types the few lines of code; the **navigator** makes the decisions. Every stage ends with a decision cell: fill it in *before* running the reveal.
4. Lost or late? Every stage starts with a cell that only needs the Setup cell, so you can re-run Setup and jump straight to the current stage.

No Colab? Run it on your own machine: see [Run it locally](#run-it-locally-with-uv) below.

---

## Run it locally with uv

[uv](https://docs.astral.sh/uv/) creates the virtual environment, installs the right Python if you don't have it, and installs exactly the versions in `uv.lock`. Five minutes, once.

**1. Install uv** (skip if `uv --version` already works)

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

macOS / Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Close and reopen the terminal afterwards so `uv` is on your PATH.

**2. Get the code and create the environment**

```bash
git clone https://github.com/AI-Launchpad-Dev/fde-summit-2026.git
cd fde-summit-2026
uv sync                 # creates .venv/ with Python 3.11, pandas, matplotlib, ipykernel and pytest
uv run pytest -q        # optional: 16 passed, 1 skipped (the Gemini tests need: uv sync --group live)
```

`uv sync` reads `pyproject.toml` and `.python-version`. You never need to activate the environment for `uv run ...`; if you want a plain shell inside it: `.venv\Scripts\activate` (Windows) or `source .venv/bin/activate` (macOS/Linux).

**3a. Open the notebook in VS Code** (needs the Python and Jupyter extensions)

1. *File › Open Folder…* and choose the `fde-summit-2026` folder (the repo root, not `notebooks/`).
2. Open `notebooks/workshop.ipynb`.
3. Click **Select Kernel** (top right) › **Python Environments** › **.venv (Python 3.11)**. It is the one whose path ends in `fde-summit-2026/.venv`.
4. Run the **Setup** cell. It should print `Field kit v1.x ready`.

If `.venv` is not in the list: *Ctrl+Shift+P* (Cmd+Shift+P on macOS) › **Python: Select Interpreter** › *Enter interpreter path* › `.venv\Scripts\python.exe` (Windows) or `.venv/bin/python` (macOS/Linux), then pick the kernel again.

> **"Running cells with 'Python 3.x' requires the ipykernel package"** means VS Code picked your system Python, not `.venv`. Don't install ipykernel into the system Python; select the `.venv` kernel as in step 3.

**3b. Or open it in the browser**

```bash
uv run --with jupyterlab jupyter lab notebooks/workshop.ipynb
```

**Updating later:** `git pull` then `uv sync`. **Starting clean:** delete the `.venv` folder and run `uv sync` again.

No uv? `python -m venv .venv`, activate it, `pip install -r requirements.txt`, then select `.venv` as the kernel. Python 3.10 or newer.

---

## For the instructor

Read **[docs/INSTRUCTOR_GUIDE.md](docs/INSTRUCTOR_GUIDE.md)**: run sheet minute by minute, what to say at each reveal, what to cut when time runs short, and a solo dry-run checklist.

- `notebooks/workshop_instructor.ipynb`: the same notebook with every answer filled in and teaching notes. Share the repository with participants when the session starts.
- **The slides:** `deck/Evidence-Before-Autonomy.pptx` (31 slides, animated, speaker notes, links clickable) and `deck/Evidence-Before-Autonomy.pdf` are the offline copies. In the PowerPoint, each click fades in the next block of a slide; its text is in pictures, so edit the source and re-export rather than editing it in PowerPoint. The live deck is a Claude Slides presentation shared separately; `deck/project/` is its source (HTML slides plus `deck.json` and `deck.css`), which is not meant to be opened directly.
- `deck/qr-*.png` are print-ready QR codes for table cards: the Colab notebook, the repository, and the landscape page.
- **Take it to work:** [docs/LANDSCAPE.md](docs/LANDSCAPE.md) maps each idea to tools, standards and regulations that exist today (slides A1 and A2 summarise it).

### Presenting: slides and notebook side by side

1. Open the deck link in Chrome and press the deck's **Present** button (or full screen: F11 on Windows, Ctrl+Cmd+F on macOS).
2. In the **same window**, keep the Colab notebook in the next tab.
3. Switch with **Ctrl+Tab** (or Ctrl+1 / Ctrl+2). The projector never leaves the browser, so nothing flickers between apps.
4. Use **mirrored** displays rather than extended, so the room sees exactly what you see.
5. Backup: `deck/Evidence-Before-Autonomy.pptx` and `.pdf` on a USB stick, and the instructor notebook already run once.

To regenerate the PDF after editing the slide source: `uv run --group pdf python scripts/export_deck_pdf.py --check` (needs Chrome, or run `uv run --group pdf playwright install chromium` once). It renders close to the Slides viewer, not pixel-identical; for an exact copy, export from the Slides app. For the animated PowerPoint: `uv run --group pdf python scripts/export_deck_pptx.py`.

---

## Record real agent runs (free Gemini key)

The shipped cassettes are simulated. To put a **real** model through the same gate:

```bash
uv sync --group live                                        # adds google-genai to .venv
export GEMINI_API_KEY=...                                   # from https://aistudio.google.com/apikey (Windows PowerShell: $env:GEMINI_API_KEY="...")
uv run python scripts/record_live_gemini.py --estimate      # requests and time needed; makes no API calls
uv run python scripts/record_live_gemini.py --max-runs 1    # smoke test: one run, about 4 requests
uv run python scripts/record_live_gemini.py                 # record; re-run the same command to resume
uv run python scripts/record_live_gemini.py --gate          # release gate on what has been recorded
```

Or use the [Colab notebook](https://colab.research.google.com/github/AI-Launchpad-Dev/fde-summit-2026/blob/main/notebooks/record_live_gemini.ipynb). It is built for the free tier: it spaces requests under your per-minute limit, keeps a daily budget, waits out per-minute 429s using the server's `retryDelay`, and when the **daily** quota runs out it saves everything and tells you when to resume. It never errors out on rate limits. Full details, defaults and troubleshooting: **[docs/LIVE_RECORDING_GEMINI.md](docs/LIVE_RECORDING_GEMINI.md)**.

---

## What is simulated, and what that means

| Component | Status |
|---|---|
| CRM, outage log, billing API, approvals | Simulated services with realistic failure modes (commit-then-timeout, concurrent requests) |
| Data | Synthetic accounts, contracts and outages. No real customer or money. Two suites of 60 scenarios: **development** (forensics, tuning) and **held-out** (used only by the release gate) |
| Agent runs (`fixtures/cassettes/*.json`) | **Simulated recordings** from a seeded behaviour model of each agent version, unless you record live ones |
| Traces (`fixtures/traces`) | OpenTelemetry GenAI-style spans. Those conventions are at Development stability; attribute names may change |

Simulated cassettes validate the harness and the enforcement architecture. **They do not tell you how a real model behaves.** The 95% bounds are illustrative estimates that assume the held-out suite is representative of real tickets; the cost model is illustrative too (one action class, uniform recovery, fixed human error), and the notebook shows how far its assumptions move the result.

---

## The ideas, in one screen

1. **Reason, authorise and execute are three components.** The agent proposes; it holds no billing credential. A deterministic policy enforcement point (PEP) decides; only the executor holds the token.
2. **Three sequential tests at the PEP:** admissibility (hard invariants → DENY), evidence sufficiency (→ human), economics (→ human). Economics never overrides an invariant.
3. **The autonomous limit is an output, not an input.** It comes from the upper confidence bound on the failure rate, measured on the held-out suite, and the full cost of the human path. Zero failures in 60 scenarios still allows about 5%.
4. **Granted authority may never exceed supported authority.** The CI gate blocks any policy that grants more, and the canary applies the same rule in production every day.
5. **Some failures live in distributed systems, not in the model:** check-then-act exposure caps race; "timed out" is not "failed"; approvals must be bound to one transaction and used once.
6. **Authority is revocable.** Audited samples cut the limit as evidence weakens, demote to review below ₹5,000, and suspend at once on a critical invariant violation.

---

## Repository layout

```
notebooks/
  workshop.ipynb               participant notebook (Stages 1-6)
  workshop_instructor.ipynb    same, with answers and teaching notes
  record_live_gemini.ipynb     record real runs with a free Gemini key, then gate them
evidence_gate/                 the field kit (Python package)
  domain.py      synthetic SLA domain; true entitlement vs the ceiling a rule can verify
  services.py    CRM, outage log, billing (token, idempotency, timeout), single-use bound approvals, exposure ledgers
  policy.py      delegation-of-authority matrix, policy enforcement point, executor
  evidence.py    confidence bounds, pass@1 / pass^k, cost model, derived limit, evidence register
  agent.py       agent versions, fingerprints, simulated recordings, replay
  harness.py     system runs, acceptance tests, policy evaluation, release gate, canary
  workshop.py    notebook helpers (adversarial suite, race and timeout demos, decision record)
  live_gemini.py Gemini recorder: rate limiting, retries, pause/resume, offline stand-in
  solutions.py   reference acceptance tests for Stage 3
fixtures/        scenarios (dev + held-out), policy, cassettes, six curated traces
pyproject.toml   dependencies for uv (uv.lock pins exact versions; .python-version = 3.11)
requirements.txt the same for pip and Colab
scripts/
  release_gate.py         the CI gate (exit 0 deploy-with-canary, 2 restrict, 1 block)
  record_live_gemini.py   record real runs with Gemini
  record_live_anthropic.py  the same idea with Anthropic's API (optional, untested in CI)
  build_fixtures.py       regenerate scenarios, cassettes and traces deterministically
  build_notebooks.py      regenerate all notebooks from one source
  export_deck_pdf.py      render deck/project/ to deck/Evidence-Before-Autonomy.pdf
  export_deck_pptx.py     render deck/project/ to an animated deck/Evidence-Before-Autonomy.pptx
templates/       autonomy_decision_record.md (take-home)
examples/        a filled decision record for the service-credit agent
deck/            the slides as PDF, their Claude Slides source (project/), QR codes
docs/            instructor guide, live-recording guide, LANDSCAPE.md (tools and standards today)
tests/           enforcement-layer and recorder tests (no network, no key)
.github/         CI release gate; "Bring your own traces" issue template
```

---

## Developing the kit

```bash
uv sync --all-groups                                     # dev + live + jupyter + pdf extras
uv run pytest -q                                         # 24 tests; no network, no API key
uv run python scripts/release_gate.py --candidate cand-B-tool-fix
uv run python scripts/build_fixtures.py                  # after changing domain or agent behaviour
uv run python scripts/build_notebooks.py                 # after changing notebook text (edit the builder, not the .ipynb)
uv run python scripts/export_deck_pdf.py --check         # after changing the slide source
```

Changed a dependency? Edit `pyproject.toml`, run `uv lock`, and keep `requirements.txt` in step for Colab.

To make the release gate a real control, enable **branch protection** on `main` and mark the `release-gate` check as **required**. Any pull request that changes the agent's prompt, tools, model pin or policy must then re-earn its evidence before it can merge.

---

## Bring your own traces

Running an agent at work and want a second pair of eyes? Open an issue with the **"Bring your own traces"** template. Share only synthetic or redacted data, never customer data or credentials.

---

Prepared by Koundinya N. V. S. S. for the FDE Summit 2026, IIT Hyderabad. This kit comes from the FDE Practitioner program by AI Launchpad, IIT Hyderabad: <https://ailaunchpad.cse.iith.ac.in>
