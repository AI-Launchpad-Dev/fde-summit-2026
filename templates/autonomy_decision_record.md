# Autonomy Decision Record

*One page. Written by the deploying team, owned by the client. Re-issued whenever the model, prompt, tools, policy or evaluation dataset changes.*

| Field | Entry |
|---|---|
| Agent and version (fingerprint) | |
| Model, prompt hash, tool schema | |
| Policy version | |
| Evaluation dataset version | |
| Date, and who decided | |

## 1. Authority by action class

| Action class | Agent authority | Condition | Evidence that earned it |
|---|---|---|---|
| | autonomous / with bound approval / none | | n scenarios, failures, upper bound |

## 2. Hard invariants (enforced outside the model; never traded for economics)
- [ ] ...

## 3. Evidence
- Scenarios: __ (categories covered: __)
- Scenario failures: __ (a scenario fails if any of k = __ runs fails)
- Upper bound on failure rate (95%): __
- pass@1 __ / pass^k __ (note any correlated failures)
- What this evidence does NOT cover: __

## 4. Economics (applied only after sections 2 and 3 pass)
- Loss if wrong: __ x (1 - recovery) + overhead __
- Human path: review __ + delay __ + human error __
- Autonomous limit the evidence supports: __ ; limit granted: __ (granted must be <= supported)

## 5. Release decision
- [ ] Deploy with canary  [ ] Restrict (propose-only)  [ ] Block
- Conditions attached:

## 6. Operating and revoking authority
- Monitoring signal and sample: __
- Demotion trigger: __
- Kill switch: who, how, time to effect: __
- Runbook for "billing outcome unknown": __

## 7. What the client owns after the FDE leaves
- [ ] Acceptance suite and how to extend it from incidents
- [ ] Policy-as-code and its change process
- [ ] This record, re-issued on every change
