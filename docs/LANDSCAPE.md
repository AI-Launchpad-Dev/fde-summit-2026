# Take it to work: the landscape behind each idea

**Snapshot: 28 November 2026.** This field moves weekly. Check each link's own page before you rely on a status, and send corrections as a pull request or an issue.

The workshop builds every control by hand on synthetic data, so you can see how it works. This page is the other half: for each idea, what already exists that you can adopt in your organisation. Slides A1 and A2 of the deck are a summary of this page.

**How to read it**

- Items are grouped by the workshop idea they implement, not by vendor. Nothing here is an endorsement or a benchmark; descriptions come from each project's public documentation.
- **Maturity** uses each project's own vocabulary: GA, beta, preview, CNCF graduated or sandbox, draft specification, voluntary guidance, binding law.
- **Does not do** names the gap you still have to close yourself. The recurring one: none of these products gives you transaction-bound approvals, an atomic exposure cap, or the evidence that justifies *your* autonomous limit. Those are yours to build and to prove.

---

## 1. Evidence and the release gate (Q3, Q5)

*Workshop idea: held-out acceptance scenarios, repeated runs, a conservative bound on the failure rate, and a CI check that blocks a release whose granted authority exceeds what the evidence supports.*

| Item | What it gives you | Maturity | Does not do |
|---|---|---|---|
| [Inspect AI](https://inspect.aisi.org.uk/) (UK AI Security Institute) | Python framework for model and agent evaluations: datasets, solvers, scorers, sandboxes, a log viewer, 200+ ready-made evals | Open source | Decide what counts as correct for *your* business; you write the scorer |
| [DeepEval](https://github.com/confident-ai/deepeval) | pytest-style LLM and agent tests, including tool-call checks; fits a CI gate | Open source | Statistical bounds over scenarios; add them yourself (`evidence_gate/evidence.py` shows how) |
| [τ-bench](https://github.com/sierra-research/tau-bench) / [τ²-bench](https://github.com/sierra-research/tau2-bench) (Sierra) | The benchmark that introduced **pass^k**: success on all *k* runs of a task, the reliability metric used in Q5 | Open source, research benchmark | Score releases from different versions as comparable; each release revises tasks |
| [Claude Ship](https://code.claude.com/docs/en/claude-ship) (Anthropic): Code Review, PR Steward, [Claude Approvals](https://code.claude.com/docs/en/approvals-setup) | Agents that review, fix and, under a policy file your team writes, approve GitHub pull requests; the docs start Approvals in observe mode | Code Review GA; PR Steward and Approvals beta (launched 23 Nov 2026) | Approve a *transaction*: approving a pull request is release governance, not runtime authorisation |
| [SciPy `binomtest`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html) | Exact (Clopper–Pearson) binomial confidence intervals, the bound used in Q4 | Stable | Make your scenarios representative; the bound assumes they are |
| [GitHub required status checks](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) | Turn the release gate into a check no one can merge past | GA | Anything beyond pass/fail of the check you write |

Also worth knowing: hosted evaluation platforms that run evals over production traces (LangSmith, Braintrust, Arize AX / open-source Phoenix, Langfuse). OpenAI acquired Promptfoo in March 2026; teams using it with other providers should watch its neutrality.

## 2. A policy enforcement point outside the agent (Q2, Q4)

*Workshop idea: the agent proposes; deterministic, versioned code decides; invariants deny first, then evidence and economics. The delegation-of-authority (DoA) matrix lives here, not in a prompt.*

| Item | What it gives you | Maturity | Does not do |
|---|---|---|---|
| [Open Policy Agent (OPA)](https://www.openpolicyagent.org/) | General-purpose policy engine (Rego); policy as code, tested and versioned | CNCF graduated | Know your exposure ledger; feed it current state |
| [Cedar](https://www.cedarpolicy.com/) | Authorization policy language with analysable, side-effect-free policies | Open source, CNCF sandbox | Same: state such as 24-hour totals must be passed in |
| [Amazon Bedrock AgentCore Policy](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html) | Cedar policies enforced at the AgentCore Gateway, outside agent code, on every tool call; default-deny once attached; natural-language authoring | GA (3 Mar 2026) | Atomic cumulative caps or transaction-bound approvals across systems |

## 3. Governing each tool call (Q2, Q4)

*Workshop idea: every proposed action is checked at the moment it is proposed, with deny and human-approval outcomes and a trace of who acted as whom.*

| Item | What it gives you | Maturity | Does not do |
|---|---|---|---|
| [LangSmith Tool Gateway](https://docs.langchain.com/langsmith/tool-gateway) | Managed layer between agents and MCP servers: stored credentials, caller identity, deny or approval policies per tool call, a trace per call | Public beta (19 Nov 2026) | Evidence-derived limits; you configure the policies |
| [Google semantic governance policies](https://developers.googleblog.com/check-what-your-ai-agents-do-before-they-do-it-with-semantic-governance-policies/) | An LLM judge in Agent Gateway checks each proposed tool call against plain-language rules and the user's original request | Preview | Deterministic enforcement. Google reports AgentDojo attack success falling from 48.7% to 0.9% at a 2.6-point utility cost on its own benchmark run; treat that as the vendor's number and re-measure on your own held-out suite. Put it **in front of** hard invariants, never instead of them |

## 4. Identity, and keeping the token with the executor (Q2)

*Workshop idea: the agent holds no billing credential; only the executor does, with idempotency keys and reconciliation; approvals are bound to the exact transaction and used once.*

| Item | What it gives you | Maturity | Does not do |
|---|---|---|---|
| [Microsoft Entra Agent ID](https://learn.microsoft.com/en-us/entra/agent-id/what-is-microsoft-entra-agent-id) | Agent identities in Entra ID with lifecycle governance, Conditional Access and least-privilege role assignment | Available to Entra customers; some features in preview | Decide which actions an identity may take autonomously |
| [MCP authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) (spec 2026-07-28) | OAuth-based authorization for remote MCP servers, hardened in the July 2026 revision | Specification | Isolate the executor's token: OAuth access by itself still lets whoever holds the token act |
| [NIST NCCoE concept paper on agent identity and authorization](https://csrc.nist.gov/pubs/other/2026/02/05/accelerating-the-adoption-of-software-and-ai-agent/ipd) | How existing identity standards could apply to agents | Draft (Feb 2026) | Implementation guidance yet |
| [Temporal](https://temporal.io/) | Durable workflows: wait for a human approval, retry safely, resume after a crash | Open source | Bind an approval to the transaction; your workflow must check the fingerprint |

## 5. Observe, and keep the right to revoke (Q5)

*Workshop idea: traces with provenance, an operational gate that recomputes the supported limit daily, demotion, and immediate suspension on a critical violation.*

| Item | What it gives you | Maturity | Does not do |
|---|---|---|---|
| [OpenTelemetry GenAI semantic conventions](https://github.com/open-telemetry/semantic-conventions-genai) | Standard span and attribute names for model calls, tool execution and agent runs (the trace format in `fixtures/traces/`) | Development status; moved to its own repository in June 2026 | Stability guarantees; pin the version you emit |
| [Argo Rollouts](https://argoproj.github.io/rollouts/) | Canary and blue-green releases with metric analysis and automatic rollback | CNCF graduated (Argo) | Revoke an agent's *authority*: rolling back software is not the same as lowering what a running agent may do |
| [OWASP Agent Control Standard](https://github.com/GenAI-Security-Project/agent-control-standard) | Specification for runtime hooks and policy enforcement points in agent frameworks, plus an agent bill of materials | v0.1 public preview (Sep 2026) | Run your canary; it is a control interface, not an operations engine |

## 6. Standards and rules to cite in an architecture review

| Reference | Why it matters here | Kind |
|---|---|---|
| [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) | The threat taxonomy for agents that call tools, hold memory and act | Risk guidance (Dec 2025) |
| [OWASP Agent Control Standard](https://genai.owasp.org/agent-control-standard/) | Runtime control, as above | Draft specification |
| [Open Agent Specification](https://github.com/oracle/agent-spec) | Declarative, framework-agnostic agent definitions: one way to make "the version the evidence is about" explicit | Oracle-led open specification, not a ratified standard |
| [NIST AI Agent Standards Initiative](https://www.nist.gov/caisi/ai-agent-standards-initiative) | US programme on agent identity, authorization and interoperable protocols | Government programme (Feb 2026); outputs in draft |
| [Agentic AI Foundation](https://aaif.io/) | Linux Foundation home of MCP, AGENTS.md and goose | Open-source foundation |
| [MeitY India AI Governance Guidelines](https://negd.gov.in/press_release/meity-unveils-india-ai-governance-guidelines-under-indiaai-mission-to-ensure-safe-inclusive-and-responsible-adoption-of-artificial-intelligence-across-sectors/) | India's national framework (Nov 2025): principles, institutions, voluntary measures | Voluntary guidance |
| [RBI FREE-AI committee report](https://rbi.org.in/Scripts/PublicationReportDetails.aspx?ID=1306) | Seven principles and 26 recommendations for AI in the financial sector, including board policy and incident reporting (Aug 2025) | Committee recommendations for regulated entities |
| [EU AI Act](https://eur-lex.europa.eu/eli/reg/2024/1689/oj), amended by the Digital Omnibus on AI (Regulation (EU) 2026/1744, in force 27 Jul 2026) | High-risk obligations now apply from 2 Dec 2027 (stand-alone, Annex III) and 2 Aug 2028 (embedded in regulated products, Annex I). Relevant to GCCs whose systems reach the EU | Binding law where it applies |
| [ISO/IEC 42001](https://www.iso.org/standard/42001) | AI management system standard | Certifiable standard |
| [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) | AI risk management framework | Voluntary framework |

None of this is legal advice; applicability depends on your sector, your customers and your counsel.

**How the workshop's decision record maps onto these:** authority by action class (the DoA matrix), hard invariants enforced outside the model, evidence about the exact version, monitoring with demotion and a kill switch, and an explicit list of what the evidence does not cover. Most of the frameworks above ask for exactly these artefacts.

---

*Maintainers: when you update an entry, change the snapshot date at the top and in slides A1–A2 (`deck/project/slides/appx-*.html`), then re-export the PDF (`scripts/export_deck_pdf.py`).*
