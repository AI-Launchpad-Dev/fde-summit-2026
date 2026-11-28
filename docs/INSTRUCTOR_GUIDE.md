# Instructor guide

Workshop: **Evidence Before Autonomy: Gating Enterprise Agents in Production** · 60 minutes · pairs · laptops.

Use this guide with `notebooks/workshop_instructor.ipynb` (every answer filled in, with teaching notes) and the slide deck (speaker notes on every slide).

---

## 1. Before the day

| When | Do this | Why |
|---|---|---|
| A week before | Open the [workshop notebook in Colab](https://colab.research.google.com/github/AI-Launchpad-Dev/fde-summit-2026/blob/main/notebooks/workshop.ipynb) from a **different Google account** than your own, and run every cell | Confirms the public repo, the clone and the notebook work for a stranger |
| A week before | Do the **solo timed dry run** (section 5) | You will not have a group rehearsal; this replaces it |
| Two days before | Ask the organisers for: tables (not theatre rows), power strips, Wi-Fi that allows `colab.research.google.com` and `github.com` | Colab needs both |
| Two days before | Print the QR codes in `deck/qr-colab-workshop.png` on table cards (one per table) | People scan faster from a card than from a far slide |
| Optional | Record real model runs with a free Gemini key (`docs/LIVE_RECORDING_GEMINI.md`) | Lets you answer "but what does a real model do?" with your own numbers |
| The morning | In **one Chrome window**: the deck (Present mode), the workshop notebook in Colab, the instructor notebook (already run once) and the repo, as tabs. Switch with Ctrl+Tab. Put `deck/Evidence-Before-Autonomy.pptx` (animated) and `.pdf` on a USB stick | Fallbacks are one click away; the projector never leaves the browser |

**If the venue Wi-Fi blocks Colab:** people can follow on the projected instructor notebook in pairs; the decisions (the navigator's job) still work without a laptop. Anyone with Python can also `git clone` and run locally (README).

**Know these cold before the day** (each is in the speaker notes of the slide named):
- Entitlement vs authorisation (slide 5): the contract decides what is owed; the policy decides who may issue it.
- Invariant vs evaluation, and residual judgement risk (slides 14–15): rules bound the blast radius; evidence governs the judgement inside the bound.
- How ₹16,500 is derived (slide 18): (p_U − p_human)(0.6A + 5,000) < ₹1,000 with p_U = 7.66%.
- What Clopper–Pearson and pass^k assume (slides 19, 23): independent, representative scenarios.
- Atomic reservations and idempotency (slide 21).
- Rollback vs demotion (slide 25): rollback changes the software; demotion changes the authority.
- The uptime convention: the slides use October's calendar month (44,640 minutes), so 99.10%. The kit's code uses a 30-day month (43,200 minutes), so the notebook prints 99.07%. Same tier, same credit; if someone spots it, say so.

---

## 2. Run sheet (60 minutes)

The slide numbers are the deck's. "Cut" says what to drop if you are behind; every stage in the notebook starts from the Setup cell alone, so a late pair can always jump to the current stage.

| Min | Slides | Stage | You do | Room does | Checkpoint | Cut if late |
|---|---|---|---|---|---|---|
| 0–4 | 1–5 | Open | Introduce; **the big picture** (slide 2: three problems, the agent is only the vehicle); **your brief** (3); everyone scans the QR and runs **Setup**; **what the agent does** (4); **the contract vs the policy** (5: entitlement ≠ authorisation) | Pairs form: driver, navigator | Hands up: "Setup printed *ready*" | Slides 4–5 in one minute together: the loop, the exclusion rule, the ₹25,000 policy |
| 4–7 | 6–7 | **Q1** Incident | Charminar Media Labs: walk the judgement card, then the authority bars; take the vote; reveal with the prompt-vs-control table | Vote: model / tool / policy / architecture | Most voted "model" | Skip the table on slide 7, say the statement |
| 7–13 | 8–11 | **Q2** Architecture | Agent / PEP / executor; three gates (Monday, Tuesday, Friday); DoA matrix; **the two candidate fixes and the two suites** (11) | Run the "what can the agent touch" cell; navigator answers the DoA question and writes a gut call on A vs B | Someone says "it holds no credential" | Gates slide (9) as one sentence |
| 13–24 | 12–15 | **Q3** Forensics (hands-on) | Walk the room; at 4 min stuck pairs use `solutions.test_for(...)` | Notebook deals each pair a set of 2 traces; name the rule; write a ~5-line test; run it | At 22 min: two pairs read their finding aloud | Pairs do one trace, not two |
| 24–38 | 16–21 | **Q4** Authority (hands-on) | Baselines; three tests; **where ₹16,500 comes from** (18); "zero failures is not zero risk"; adversarial suite; race and timeout | Navigators tune costs and caps; run the attack and the two demos | At 36 min: one navigator defends a limit to "the CFO" (you) | Derivation (18) in one sentence; show race and timeout from the front |
| 38–50 | 22–26 | **Q5** Release | Navigators decide **before** the reveal (compare with their slide-11 gut call); pass^k; the CI block; the canary (demotion is not rollback); 60-second "who gates the gatekeeper?" | Decide deploy / restrict / block; run the reveal | Show of hands on cand-B before reveal | pass^k (23) in one sentence; gatekeeper (26) in one sentence |
| 50–57 | 27 | **Q6** Handover | The decision record: what writes itself vs what needs a human | Fill the human fields | One pair reads their kill switch line | Make it take-home |
| 57–60 | 28–31 | Close | Thesis (the same three sentences as slide 2, now a method); four judgements; Monday-morning actions; repo QR; **appendix A1–A2** for 30 seconds | Scan the repo QR | — | Never cut the thesis; the appendix is for reading later |

**Never cut:** the incident reveal, the trust boundary, the three tests, evidence-derived authority, operational demotion, the closing thesis. **Compress first:** the statistics, the candidate comparison, the gatekeeper provocation. **Demonstrate instead of hands-on:** race and timeout. **Reference only:** the appendix.

**45-minute version:** merge Q1 into Q2 (3 min), Stage 3 with one trace per pair (8 min), Q5 shown from the front (8 min), Q6 as take-home.

---

## 3. What each reveal should land

- **Q1:** the model's *judgement* was correct (₹1,20,000 is the true entitlement). The failure is that it could *execute*. "A limit in the prompt is a suggestion; a limit in the policy enforcement point is a control."
- **Q2:** authority is a matrix (action × amount × requester × exposure × evidence), not a ladder. The agent holds no billing credential.
- **Q3:** T3, T4, T5 pass for candidate B *because of the architecture*, not because the agent improved: they are invariants. T6 (an over-credit inside the contractual ceiling) cannot be caught by any runtime rule: that residual judgement risk is what evidence governs. T2 is healthy; recognising that is part of forensics.
- **Q4:** the autonomous limit is an **output** of evidence and costs. 60 clean scenarios bound the failure rate at about 5%, not 0%. "Unknown is not failed." A cap that is checked, then written, is not a cap.
- **Q5:** both candidates move ₹0 of wrong money behind the PEP; what differs is how much authority each has earned. A hard-coded ₹25,000 looks better on the dev suite and is still blocked: granted may never exceed supported. In production the same rule runs daily.
- **Q6:** if you can't fill section 3 (evidence), the agent has not earned section 1 (authority).

---

## 4. Questions you will get

| Question | Short answer |
|---|---|
| "These are simulated runs. Why trust the numbers?" | Don't: they validate the architecture, not a model. That is why the kit records real runs (`record_live_gemini`), and why every evidence record names its recording type. |
| "Clopper–Pearson on a curated suite?" | It is an illustrative bound and assumes the suite is representative of real tickets. That assumption belongs in the decision record's "not covered" field. |
| "Can an LLM judge be the policy engine?" | It can give a semantic risk signal or help interpret an ambiguous request. Mandatory financial and authorisation invariants stay deterministic and independently enforced. |
| "Can a human approval override everything?" | It lifts the *autonomy* limits only. The mandatory ceilings (entitlement, approval limit) run first and cannot be lifted. Approvals are single-use and bound to one exact transaction. |
| "Which vendor product does this?" | Appendix A1 and `docs/LANDSCAPE.md`: policy engines (OPA, Cedar, AgentCore Policy), tool gateways (LangSmith Tool Gateway, Google semantic governance), identity (Entra Agent ID, MCP authorization), approvers (Claude Ship). None gives you transaction-bound approvals, atomic caps or your own evidence. The method is vendor-neutral; the gatekeeper itself must earn its level of authority. |
| "Why use an agent at all? Why not a deterministic workflow?" | Use deterministic software wherever the decision is fully specifiable. The agent earns its place interpreting free-text outage notes and customer context. Calculation, authorisation and execution stay deterministic. |
| "Won't a more capable model fix this?" | It may improve judgement. It does not give you credential isolation, concurrency safety, authorisation or idempotency, and it is still probabilistic. |
| "Are 60 synthetic scenarios enough for production?" | No. They illustrate the method and validate the control architecture. Production authority needs representative real data, risk-based coverage, real candidate runs and explicit acceptance of residual uncertainty. |
| "Why Clopper–Pearson, not Wilson or Bayesian?" | Exact one-sided bounds are conservative and easy to explain at small n. Other estimators are fine; none removes the need for representative sampling. |
| "Doesn't the PEP add latency and a single point of failure?" | Yes, it is another dependency. Design for availability, policy caching and latency, and fail closed for consequential actions when authorisation cannot be established. |
| "What if a human approves the wrong amount?" | Bound approvals guarantee the approved transaction is the one executed, not that the human judged well. The cost model already counts residual human error. |
| "What if the provider silently changes the model?" | The evidence may no longer apply. Pin model versions where possible, record provenance, monitor, and re-run the gate on any meaningful change. |
| "Why not just roll back when drift appears?" | Rollback may not help when the world changed, not the code. Restricting authority keeps the agent useful for low-risk work while the action class is investigated. |
| "Does the PEP guarantee no wrong money?" | No. It guarantees the invariants it enforces. A wrong amount inside the ceiling and the auto limit is residual risk, governed by evidence and monitoring. The ₹0 in the simulated results is an observation for those fixtures, not a promise. |
| "How do I start Monday?" | Export 50 real traces; write down your agent's level of authority and the evidence for it; move one limit out of a prompt into code that fails closed. |

---

## 5. Solo timed dry run (replaces a group rehearsal)

You cannot rehearse with a group, so rehearse alone, twice, with a timer.

1. **Run 1, as a participant (about 50 min).** Open `workshop.ipynb` in Colab from a second account. Do every stage as a driver *and* navigator, typing the Stage 3 test yourself without looking at the solution. Note the clock at each checkpoint in the run sheet. Participants are roughly **1.5× slower** than a prepared instructor: if any stage takes you more than two-thirds of its slot, apply that stage's "Cut if late" now, not on the day.
2. **Run 2, as the instructor (60 min).** Present from the deck with the instructor notebook beside it, speaking the speaker notes aloud, with a timer visible. Mark every slide where you ran over.
3. **Fix before the day:** move any overrunning explanation into the speaker notes, and decide your personal cut list in advance.
4. **If you can borrow two people for one hour** (a colleague, a TA), give them only the QR code and say nothing for the first three minutes. Where they hesitate is where the room will.

---

## 6. During the session: recovering

| Problem | Recovery |
|---|---|
| Colab is slow to start | Talk through Q1 while it starts; nobody needs code until Q2 |
| A pair is lost mid-stage | "Re-run Setup, then jump to the stage we are on": every stage is self-contained |
| A pair's Stage 3 test errors | `my_test = solutions.test_for(TRACE)` and move on |
| Projector or slides fail | Open `deck/Evidence-Before-Autonomy.pptx` in PowerPoint (offline, animated: each click reveals the next block, the cover builds by itself) or the `.pdf`, or teach from the instructor notebook; every number on a slide is in it |
| Running 5 minutes late at minute 38 | Do Q5 from the front; Q6 becomes take-home |

---

## 7. Afterwards

- Share the repository link (it is on the last slide).
- Watch the repository's issues for **Bring your own traces** requests; reply within a week.
- If you recorded real runs, commit the cassette (never the key) so participants can compare.
