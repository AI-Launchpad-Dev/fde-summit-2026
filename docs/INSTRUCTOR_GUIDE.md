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
| The morning | In **one Chrome window**: the deck (Present mode), the workshop notebook in Colab, the instructor notebook (already run once) and the repo, as tabs. Switch with Ctrl+Tab. Put `deck/Evidence-Before-Autonomy.pdf` on a USB stick | Fallbacks are one click away; the projector never leaves the browser |

**If the venue Wi-Fi blocks Colab:** people can follow on the projected instructor notebook in pairs; the decisions (the navigator's job) still work without a laptop. Anyone with Python can also `git clone` and run locally (README).

---

## 2. Run sheet (60 minutes)

The slide numbers are the deck's. "Cut" says what to drop if you are behind; every stage in the notebook starts from the Setup cell alone, so a late pair can always jump to the current stage.

| Min | Slides | Stage | You do | Room does | Checkpoint | Cut if late |
|---|---|---|---|---|---|---|
| 0–3 | 1–3 | Open | Introduce; **the setting** (slide 2: the agent, the contract rule, judgement vs transaction); **your brief** (slide 3); everyone scans the QR and runs **Setup** | Pairs form: driver, navigator | Hands up: "Setup printed *ready*" | Setting slide in 40 seconds: the four steps and the exclusion rule only |
| 3–6 | 4–5 | **Q1** Incident | Show trace T1; take the vote; reveal the prompt | Vote: model / tool / policy / architecture | Most voted "model" | Skip the prompt slide, say the line |
| 6–13 | 6–9 | **Q2** Architecture | Agent / PEP / executor; three gates; DoA matrix; **the two candidate fixes and the two suites** (slide 9) | Run the "what can the agent touch" cell; navigator answers the DoA question and writes a gut call on A vs B | Someone says "it holds no credential" | Gates slide (7) as one sentence |
| 13–24 | 10–12 | **Q3** Forensics (hands-on) | Walk the room; at 4 min stuck pairs use `solutions.test_for(...)` | Notebook deals each pair a set of 2 traces; name the rule; write a ~5-line test; run it | At 22 min: two pairs read their finding aloud | Pairs do one trace, not two |
| 24–38 | 13–17 | **Q4** Authority (hands-on) | Baselines; three tests; "zero failures is not zero risk"; adversarial suite; race and timeout | Navigators tune costs and caps; run the attack and the two demos | At 36 min: one navigator defends a limit to "the CFO" (you) | Show race and timeout from the front instead of pairs running them |
| 38–50 | 18–22 | **Q5** Release | Navigators decide **before** the reveal (compare with their slide-9 gut call); pass^k; the CI block; the canary; 60-second "who gates the gatekeeper?" | Decide deploy / restrict / block; run the reveal | Show of hands on cand-B before reveal | pass^k (19) in one sentence; gatekeeper (22) in one sentence |
| 50–57 | 23 | **Q6** Handover | The decision record: what writes itself vs what needs a human | Fill the human fields | One pair reads their kill switch line | Make it take-home |
| 57–60 | 24–27 | Close | Thesis; four judgements; Monday-morning actions; repo QR; **appendix A1–A2** shown for 30 seconds (where each idea exists today; what to cite) | Scan the repo QR | — | Never cut the thesis; the appendix is for reading later |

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
| "Why not let an LLM judge enforce the limit?" | Hard constraints belong in deterministic code. Model judges are for qualities like groundedness, never for money. |
| "Can a human approval override everything?" | It lifts the *autonomy* limits only. The mandatory ceilings (entitlement, approval limit) run first and cannot be lifted. Approvals are single-use and bound to one exact transaction. |
| "Which vendor product does this?" | Appendix A1 and `docs/LANDSCAPE.md`: policy engines (OPA, Cedar, AgentCore Policy), tool gateways (LangSmith Tool Gateway, Google semantic governance), identity (Entra Agent ID, MCP authorization), approvers (Claude Ship). None gives you transaction-bound approvals, atomic caps or your own evidence. The method is vendor-neutral; the gatekeeper itself must earn its rung. |
| "How do I start Monday?" | Export 50 real traces; write down your agent's rung and the evidence for it; move one limit out of a prompt into code that fails closed. |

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
| Projector or slides fail | Open `deck/Evidence-Before-Autonomy.pdf` (offline), or teach from the instructor notebook; every number on a slide is in it |
| Running 5 minutes late at minute 38 | Do Q5 from the front; Q6 becomes take-home |

---

## 7. Afterwards

- Share the repository link (it is on the last slide).
- Watch the repository's issues for **Bring your own traces** requests; reply within a week.
- If you recorded real runs, commit the cassette (never the key) so participants can compare.
