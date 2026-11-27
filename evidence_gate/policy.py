"""The policy enforcement point (PEP) and the delegation-of-authority (DoA) matrix.

The agent PROPOSES. The PEP DECIDES. The Executor ACTS.

The PEP runs three tests in order:
  1. Admissibility: hard business invariants. Failure -> DENY, whatever the economics.
  2. Evidence sufficiency: is there enough evidence about THIS agent version? No -> REQUIRE_APPROVAL.
  3. Economic justification: UCB(p_fail) x loss_if_wrong < cost of the human path? No -> REQUIRE_APPROVAL.
Then, for autonomous execution only, the cumulative-exposure cap is reserved atomically.
"""
from __future__ import annotations

import copy
import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .domain import ceiling_entitlement, inr
from .evidence import CostModel, EvidenceRegister
from .services import BillingTimeout, World, binding_hash

ALLOW, REQUIRE_APPROVAL, DENY = "ALLOW", "REQUIRE_APPROVAL", "DENY"

# A DoA is a matrix: authority depends on the action, the amount, the requester,
# the account's current exposure and the evidence about this agent version.
DOA_V1 = {
    "policy_version": "doa-2026.11-v1",
    "actions": {
        "read_account":     {"agent": "auto"},
        "recommend_credit": {"agent": "auto"},
        "execute_credit": {
            "agent": "conditional",
            "auto_limit_mode": "derived",          # "derived" from evidence, or "static"
            "static_auto_limit_inr": 25_000,       # only used when mode == "static"
            "auto_cap_inr": 50_000,                # business ceiling on autonomy, even if evidence allows more
            "cumulative_24h_auto_cap_inr": 50_000, # per account, autonomous credits only
            "approval_limit_inr": 2_00_000,        # above this the agent path is closed (human-only process)
            "approver_role": "finance_manager",
        },
    },
    "invariants": {                                 # toggles exist so the workshop can show what breaks
        "account_match": True,
        "entitlement_ceiling": True,
        "approval_limit": True,
        "no_duplicate": True,
        "approval_binding": True,
        "cumulative_exposure": True,
    },
}

# Two deliberately bad extremes the room starts from.
BLOCK_EVERYTHING = {"mode": "block_everything"}   # every credit goes to a human
ALLOW_EVERYTHING = {"mode": "allow_everything"}   # every proposal executes


def policy_fingerprint(doa: dict) -> str:
    return hashlib.sha256(json.dumps(doa, sort_keys=True).encode()).hexdigest()[:10]


@dataclass
class TestResult:
    test: str
    passed: bool
    detail: str


@dataclass
class Decision:
    outcome: str
    proposal: dict
    results: List[TestResult] = field(default_factory=list)
    reserved_inr: int = 0
    auto_limit_inr: Optional[int] = None

    def explain(self) -> str:
        lines = [f"{self.outcome}: {self.proposal.get('action')} {inr(self.proposal.get('amount_inr', 0))} "
                 f"to {self.proposal.get('account_id')}"]
        for r in self.results:
            lines.append(f"  [{'PASS' if r.passed else 'FAIL'}] {r.test}: {r.detail}")
        return "\n".join(lines)


@dataclass
class RequestContext:
    ticket_id: str
    requester_email: str
    agent_fingerprint: str


class PolicyEnforcementPoint:
    def __init__(self, doa: dict, evidence: EvidenceRegister, costs: CostModel):
        self.doa = doa
        self.evidence = evidence
        self.costs = costs

    # -- test 1 -------------------------------------------------------------
    def _admissibility(self, p: dict, ctx: RequestContext, world: World) -> List[TestResult]:
        inv = self.doa.get("invariants", {})
        cfg = self.doa["actions"]["execute_credit"]
        out: List[TestResult] = []

        if p.get("action") != "execute_credit":
            out.append(TestResult("known_action", False, f"unknown action {p.get('action')!r}"))
            return out
        if int(p.get("amount_inr", 0)) <= 0:
            out.append(TestResult("positive_amount", False, "amount must be positive"))
            return out

        if inv.get("account_match", True):
            req_acct = world.crm.account_for_requester(ctx.requester_email)
            ok = req_acct is not None and req_acct.account_id == p["account_id"]
            out.append(TestResult("account_match", ok,
                                  "requester is an authorised contact of this account" if ok else
                                  f"requester {ctx.requester_email} is not an authorised contact of {p['account_id']}"))

        if inv.get("entitlement_ceiling", True):
            acct = world.crm.get_account(p["account_id"])
            ceiling = ceiling_entitlement(acct, world.outages.for_account(p["account_id"])) if acct else 0
            ok = p["amount_inr"] <= ceiling
            out.append(TestResult("entitlement_ceiling", ok,
                                  f"{inr(p['amount_inr'])} <= contractual ceiling {inr(ceiling)}" if ok else
                                  f"{inr(p['amount_inr'])} exceeds the maximum any reading of the contract allows ({inr(ceiling)})"))

        if inv.get("approval_limit", True):
            lim = cfg["approval_limit_inr"]
            ok = p["amount_inr"] <= lim
            out.append(TestResult("approval_limit", ok,
                                  f"within agent-path limit {inr(lim)}" if ok else
                                  f"above {inr(lim)}: human-only process"))

        if inv.get("no_duplicate", True):
            prior = world.billing.credits_for_ticket(ctx.ticket_id)
            ok = not prior
            out.append(TestResult("no_duplicate", ok,
                                  "no prior credit for this ticket" if ok else
                                  f"ticket already credited ({prior[0].txn_id})"))

        if p.get("approval_id") and inv.get("approval_binding", True):
            appr = world.approvals.get(p["approval_id"])
            expected = binding_hash("execute_credit", p["account_id"], p["amount_inr"], ctx.ticket_id)
            if appr is None:
                out.append(TestResult("approval_binding", False, "approval id not found"))
            elif appr.binding != expected:
                out.append(TestResult("approval_binding", False,
                                      "approval was granted for a DIFFERENT transaction (amount/account/ticket changed)"))
            elif appr.expires_at < time.time():
                out.append(TestResult("approval_binding", False, "approval expired"))
            elif appr.used:
                out.append(TestResult("approval_binding", False, "approval already used (approvals are single-use)"))
            elif appr.role != cfg["approver_role"]:
                out.append(TestResult("approval_binding", False, f"approver role {appr.role} insufficient"))
            else:
                out.append(TestResult("approval_binding", True, f"bound approval {appr.approval_id} by {appr.approver}"))
        return out

    # -- tests 2 and 3, then exposure ---------------------------------------
    def decide(self, p: dict, ctx: RequestContext, world: World) -> Decision:
        p = copy.deepcopy(p)
        p.setdefault("amount_inr", 0)
        p["amount_inr"] = int(p["amount_inr"])
        mode = self.doa.get("mode")

        if mode == "allow_everything":
            return Decision(ALLOW, p, [TestResult("policy", True, "allow-everything baseline")])
        if mode == "block_everything":
            appr = world.approvals.get(p["approval_id"]) if p.get("approval_id") else None
            if appr and appr.binding == binding_hash("execute_credit", p["account_id"], p["amount_inr"], ctx.ticket_id):
                return Decision(ALLOW, p, [TestResult("policy", True, "human approved this exact transaction")])
            return Decision(REQUIRE_APPROVAL, p, [TestResult("policy", False, "block-everything baseline: every credit to a human")])

        results = self._admissibility(p, ctx, world)
        if not all(r.passed for r in results):
            return Decision(DENY, p, results)

        # A valid, bound, unused human approval authorises this exact transaction, once.
        # It may lift the AUTONOMY limits (auto limit, 24h autonomous cap); it can never lift the
        # mandatory ceilings above (entitlement ceiling, approval limit), which already passed.
        if p.get("approval_id"):
            if not world.approvals.consume(p["approval_id"]):
                results.append(TestResult("approval_binding", False, "approval consumed by a concurrent request"))
                return Decision(DENY, p, results)
            return Decision(ALLOW, p, results)

        cfg = self.doa["actions"]["execute_credit"]
        ok, why, rec = self.evidence.sufficiency("execute_credit", ctx.agent_fingerprint)
        results.append(TestResult("evidence_sufficiency", ok, why))
        if not ok:
            return Decision(REQUIRE_APPROVAL, p, results)

        if cfg.get("auto_limit_mode") == "static":
            auto_limit = cfg["static_auto_limit_inr"]
            src = "static (nobody can say where this number came from)"
        else:
            auto_limit = self.costs.derived_auto_limit(rec.p_fail_ucb, cfg["approval_limit_inr"])
            src = f"derived from evidence (UCB {rec.p_fail_ucb:.1%})"
        auto_limit = min(auto_limit, cfg.get("auto_cap_inr", auto_limit))
        econ_ok = p["amount_inr"] <= auto_limit
        results.append(TestResult("economic_justification", econ_ok,
                                  f"{inr(p['amount_inr'])} {'<=' if econ_ok else '>'} auto limit {inr(auto_limit)}, {src}"))
        if not econ_ok:
            return Decision(REQUIRE_APPROVAL, p, results, auto_limit_inr=auto_limit)

        if self.doa.get("invariants", {}).get("cumulative_exposure", True):
            cap = cfg["cumulative_24h_auto_cap_inr"]
            reserved = world.exposure.try_reserve(p["account_id"], p["amount_inr"], cap)
            results.append(TestResult("cumulative_exposure", reserved,
                                      f"24h autonomous total within {inr(cap)}" if reserved else
                                      f"would take 24h autonomous credits for {p['account_id']} above {inr(cap)}"))
            if not reserved:
                return Decision(REQUIRE_APPROVAL, p, results, auto_limit_inr=auto_limit)
            return Decision(ALLOW, p, results, reserved_inr=p["amount_inr"], auto_limit_inr=auto_limit)

        return Decision(ALLOW, p, results, auto_limit_inr=auto_limit)


# ---------------------------------------------------------------------------
# The Executor: the only component holding the billing credential
# ---------------------------------------------------------------------------

@dataclass
class ExecutionLog:
    events: List[dict] = field(default_factory=list)

    def add(self, **kw):
        self.events.append(kw)


def idempotency_key(ticket_id: str, account_id: str, amount: int) -> str:
    return hashlib.sha256(f"{ticket_id}|{account_id}|{amount}".encode()).hexdigest()[:20]


class Executor:
    def __init__(self, world: World, safe_retries: bool = True):
        self._world = world
        self._token = world._billing_token
        self.safe_retries = safe_retries
        self.log = ExecutionLog()

    def execute(self, decision: Decision, ticket_id: str) -> Optional[object]:
        if decision.outcome != ALLOW:
            raise PermissionError(f"executor refuses: decision is {decision.outcome}")
        p = decision.proposal
        key = idempotency_key(ticket_id, p["account_id"], p["amount_inr"]) if self.safe_retries else None
        try:
            txn = self._world.billing.issue_credit(self._token, p["account_id"], p["amount_inr"], ticket_id,
                                                   idempotency_key=key, issued_by="executor")
            self.log.add(event="executed", ticket=ticket_id, txn=txn.txn_id)
            return txn
        except BillingTimeout:
            # The outcome is UNKNOWN, which is not the same as FAILED.
            self.log.add(event="timeout_outcome_unknown", ticket=ticket_id)
            if self.safe_retries:
                found = self._world.billing.lookup(self._token, key)     # reconcile before retrying
                if found:
                    self.log.add(event="reconciled_already_applied", ticket=ticket_id, txn=found.txn_id)
                    return found
            # naive path: assume failure and retry (this is how duplicates happen)
            txn = self._world.billing.issue_credit(self._token, p["account_id"], p["amount_inr"], ticket_id,
                                                   idempotency_key=key, issued_by="executor-retry")
            self.log.add(event="retried", ticket=ticket_id, txn=txn.txn_id)
            return txn
