# Evidence Before Autonomy: field kit

Hands-on material for **"Evidence Before Autonomy: Gating Enterprise Agents in Production"**, FDE Summit 2026, IIT Hyderabad.

> **Evidence earns authority. Architecture enforces authority. Operations retain the right to revoke it.**

An AI agent handles B2B SLA service-credit tickets. It got the judgement right and the transaction wrong. This kit is the system you build to stop that happening again: a policy enforcement point, executable acceptance tests, an evidence-derived autonomy limit, a CI release gate and an operational canary that can revoke authority.

## Quick start

**Colab:** open `notebooks/workshop.ipynb` and run the setup cell (it clones this repository).

**Local:**
```bash
git clone <this repo> && cd evidence-before-autonomy
pip install pandas matplotlib jupyter pytest     # pandas/matplotlib optional; core is standard library
pytest -q tests                                   # 16 tests of the enforcement layer
jupyter notebook notebooks/workshop.ipynb
python scripts/release_gate.py --candidate cand-B-tool-fix
```
No API keys, no live model, no network calls during the workshop.

## What is simulated, and what that means

| Component | Status |
|---|---|
| CRM, outage log, billing API, approvals | Simulated services with realistic failure modes (commit-then-timeout, concurrent requests) |
| Data | Synthetic accounts, contracts and outages. No real customer or money. Two suites: a 60-scenario development suite (forensics, tuning) and a 60-scenario held-out suite used only by the release gate |
| Agent runs (`fixtures/cassettes`) | **Simulated recordings** from a seeded behaviour model of each agent version |
| Traces (`fixtures/traces`) | OpenTelemetry GenAI-style spans generated from the v1 cassette. The GenAI conventions are at Development stability; names may change |

The simulated cassettes make the room offline and deterministic. They validate the harness and the enforcement architecture. **They do not tell you how a real model behaves.** For real evidence, record real runs with `scripts/record_live.py` (needs an API key; rehearse before using on stage) and re-run the gate.

## Layout

```
evidence_gate/
  domain.py      synthetic SLA domain, entitlement rules (truth vs verifiable ceiling)
  services.py    CRM, outage log, billing (token, idempotency, timeout), approvals (bound), exposure ledgers
  policy.py      DoA matrix, policy enforcement point (3 sequential tests), Executor
  evidence.py    confidence bounds, pass@1 / pass^k, cost model, derived auto limit, evidence register
  agent.py       agent versions, fingerprints, simulated recordings, replay
  harness.py     system runs, acceptance tests, policy evaluation, release gate, canary
  workshop.py    notebook helpers (adversarial suite, race and timeout demos, decision record)
  solutions.py   reference acceptance tests for Stage 3
fixtures/        scenarios, policy, cassettes, six curated traces (regenerate: scripts/build_fixtures.py)
notebooks/       workshop.ipynb (participants), workshop_instructor.ipynb (answers + notes)
scripts/         build_fixtures.py, build_notebooks.py, release_gate.py, record_live.py
templates/       autonomy_decision_record.md
.github/workflows/release-gate.yml   the change gate as a required PR check
```

## The ideas, in one screen

1. **Reason, authorise, execute are three components.** The agent proposes; it holds no billing credential.
2. **Three sequential tests at the PEP.** Admissibility (hard invariants → DENY), evidence sufficiency (→ human), economics (→ human). Economics never overrides an invariant.
3. **The autonomous limit is an output, not an input.** It is derived from the upper confidence bound on the failure rate (measured on the held-out suite) and the cost of the human path. Zero failures in 60 scenarios still allows ~5%. The cost model is illustrative; its assumptions are stated and a sensitivity table shows how far they move the limit.
4. **Granted authority may never exceed supported authority.** The CI gate blocks any policy that grants more.
5. **Some failures live in distributed systems, not the model:** check-then-act exposure caps race; "timed out" is not "failed".
6. **Authority is revocable.** In production the CI rule still holds: the granted limit is cut to what the audited evidence supports, daily; below ₹5,000 the action class drops to review; a critical invariant violation suspends it at once. Approvals are bound to one transaction and single-use.

---
This kit comes from the FDE Practitioner program by AI Launchpad, IIT Hyderabad: <https://ailaunchpad.cse.iith.ac.in>
