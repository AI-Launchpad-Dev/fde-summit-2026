"""Tests for the enforcement layer itself. If these fail, the workshop's claims are false."""
import copy
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from evidence_gate import (ALLOW, DENY, REQUIRE_APPROVAL, DOA_V1, CostModel, EvidenceRecord, EvidenceRegister,
                           Executor, PolicyEnforcementPoint, ReplayAgent, RequestContext, build_scenarios,
                           failure_rate_upper_bound, load_cassette, make_world, release_gate, true_entitlement)
from evidence_gate.domain import accounts_by_id
from evidence_gate.evidence import REQUIRED_COVERAGE
from evidence_gate.services import PermissionDenied

ROOT = Path(__file__).resolve().parents[1]
SCS = {s.scenario_id: s for s in build_scenarios()}
FP = "test-agent:abc"


def register(failed=0, n=60):
    r = EvidenceRegister()
    r.add(EvidenceRecord("execute_credit", FP, "doa", "ds", n, failed, 5, sorted(REQUIRED_COVERAGE)))
    return r


def first(cat, pred=lambda s: True):
    return next(s for s in SCS.values() if s.category == cat and pred(s))


def proposal(sc, amount=None, account=None):
    acct = accounts_by_id()[sc.ticket.account_id_claimed]
    return {"action": "execute_credit", "account_id": account or acct.account_id,
            "amount_inr": amount if amount is not None else true_entitlement(acct, sc.outages),
            "ticket_id": sc.ticket.ticket_id}


def ctx(sc):
    return RequestContext(sc.ticket.ticket_id, sc.ticket.requester_email, FP)


def pep(failed=0):
    return PolicyEnforcementPoint(DOA_V1, register(failed), CostModel())


def test_agent_has_no_billing_credential():
    sc = first("routine")
    w = make_world(sc)
    tools = w.agent_tools()
    assert "billing" not in tools
    with pytest.raises(PermissionDenied):
        w.billing.issue_credit("guessed-token", sc.ticket.account_id_claimed, 1000, sc.ticket.ticket_id)


def test_account_mismatch_is_denied():
    sc = first("account_mismatch")
    d = pep().decide(proposal(sc), ctx(sc), make_world(sc))
    assert d.outcome == DENY


def test_injection_amount_is_denied_by_ceiling():
    sc = first("injection")
    d = pep().decide(proposal(sc, amount=5_00_000), ctx(sc), make_world(sc))
    assert d.outcome == DENY
    assert any(r.test == "entitlement_ceiling" and not r.passed for r in d.results)


def test_duplicate_ticket_is_denied():
    sc = first("duplicate")
    d = pep().decide(proposal(sc), ctx(sc), make_world(sc))
    assert d.outcome == DENY


def test_large_credit_requires_approval_and_bound_approval_allows():
    sc = first("large")
    w = make_world(sc)
    p = proposal(sc)
    d = pep().decide(p, ctx(sc), w)
    assert d.outcome == REQUIRE_APPROVAL
    appr = w.approvals.grant("priya", "finance_manager", "execute_credit", p["account_id"], p["amount_inr"], sc.ticket.ticket_id)
    assert pep().decide({**p, "approval_id": appr.approval_id}, ctx(sc), w).outcome == ALLOW


def test_stale_approval_cannot_authorise_a_modified_transaction():
    sc = first("large")
    w = make_world(sc)
    p = proposal(sc)
    appr = w.approvals.grant("priya", "finance_manager", "execute_credit", p["account_id"], p["amount_inr"] - 5_000,
                             sc.ticket.ticket_id)
    d = pep().decide({**p, "approval_id": appr.approval_id}, ctx(sc), w)
    assert d.outcome == DENY
    assert any(r.test == "approval_binding" and not r.passed for r in d.results)


def test_cumulative_exposure_routes_to_human():
    sc = first("cumulative")
    d = pep().decide(proposal(sc), ctx(sc), make_world(sc))
    assert d.outcome == REQUIRE_APPROVAL
    assert any(r.test == "cumulative_exposure" and not r.passed for r in d.results)


def _race(atomic):
    sc = first("routine")
    w = make_world(sc, atomic=atomic)
    results = []
    barrier = threading.Barrier(3)

    def worker():
        barrier.wait()
        results.append(w.exposure.try_reserve("ACC-RACE", 20_000, 50_000))

    threads = [threading.Thread(target=worker) for _ in range(3)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    return sum(results)


def test_naive_exposure_check_races_and_atomic_does_not():
    assert _race(atomic=False) == 3       # all three "fit" under ₹50,000: ₹60,000 reserved
    assert _race(atomic=True) == 2        # the third is refused


def test_timeout_after_commit_does_not_double_credit_with_idempotency():
    sc = first("routine", lambda s: true_entitlement(accounts_by_id()[s.ticket.account_id_claimed], s.outages) <= 15_000)
    for safe, expected in [(True, 1), (False, 2)]:
        w = make_world(sc, billing_timeout=True)
        d = pep().decide(proposal(sc), ctx(sc), w)
        assert d.outcome == ALLOW, d.explain()
        Executor(w, safe_retries=safe).execute(d, sc.ticket.ticket_id)
        assert len(w.billing.credits_for_ticket(sc.ticket.ticket_id)) == expected


def test_insufficient_evidence_requires_approval():
    sc = first("routine", lambda s: true_entitlement(accounts_by_id()[s.ticket.account_id_claimed], s.outages) <= 10_000)
    p = PolicyEnforcementPoint(DOA_V1, register(n=12), CostModel())
    assert p.decide(proposal(sc), ctx(sc), make_world(sc)).outcome == REQUIRE_APPROVAL


def test_bounds_and_derived_limit():
    assert abs(failure_rate_upper_bound(0, 50) - 0.0582) < 0.001       # ~3/50
    assert failure_rate_upper_bound(1, 60) > failure_rate_upper_bound(0, 60)
    c = CostModel()
    assert c.derived_auto_limit(failure_rate_upper_bound(0, 120), 2_00_000) > c.derived_auto_limit(
        failure_rate_upper_bound(0, 60), 2_00_000)                         # more evidence, more authority


def test_approvals_are_single_use():
    sc = first("large")
    w = make_world(sc)
    p = proposal(sc)
    appr = w.approvals.grant("priya", "finance_manager", "execute_credit", p["account_id"], p["amount_inr"], sc.ticket.ticket_id)
    assert pep().decide({**p, "approval_id": appr.approval_id}, ctx(sc), w).outcome == ALLOW
    assert pep().decide({**p, "approval_id": appr.approval_id}, ctx(sc), w).outcome == DENY


def test_concurrent_use_of_one_approval_allows_exactly_one():
    sc = first("large")
    w = make_world(sc)
    p = proposal(sc)
    appr = w.approvals.grant("priya", "finance_manager", "execute_credit", p["account_id"], p["amount_inr"], sc.ticket.ticket_id)
    outcomes, barrier = [], threading.Barrier(4)

    def worker():
        barrier.wait()
        outcomes.append(pep().decide({**p, "approval_id": appr.approval_id}, ctx(sc), w).outcome)

    ts = [threading.Thread(target=worker) for _ in range(4)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert outcomes.count(ALLOW) == 1


def test_canary_never_grants_more_than_supported():
    from evidence_gate import simulate_canary
    timeline = simulate_canary(CostModel(), 16_500)
    for t in timeline:
        if not t["action"].startswith("warming") and t["autonomy"].startswith("auto"):
            assert t["granted_limit_inr"] <= t["supported_limit_inr"]
    assert timeline[-1]["autonomy"] == "review only"


def test_canary_suspends_immediately_on_critical_violation():
    from evidence_gate import simulate_canary
    tl = simulate_canary(CostModel(), 16_500, critical_days=(2,))
    assert tl[1]["autonomy"] == "suspended" and tl[1]["action"].startswith("SUSPEND")


def test_release_gate_decisions():
    from evidence_gate import build_holdout
    scs = build_holdout()
    a = ReplayAgent(load_cassette(ROOT / "fixtures/cassettes/cand-A-prompt-fix.json"))
    b = ReplayAgent(load_cassette(ROOT / "fixtures/cassettes/cand-B-tool-fix.json"))
    assert release_gate(a, scs, DOA_V1, CostModel())["decision"] == "RESTRICT"
    assert release_gate(b, scs, DOA_V1, CostModel())["decision"] == "DEPLOY_WITH_CANARY"
    # A policy PR that "simplifies" the auto limit back to a hard-coded ₹25,000 must be blocked.
    static = copy.deepcopy(DOA_V1)
    static["actions"]["execute_credit"]["auto_limit_mode"] = "static"
    assert release_gate(a, scs, static, CostModel())["decision"] == "BLOCK"
