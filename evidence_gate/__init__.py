"""evidence_gate: the field kit for "Evidence Before Autonomy: Gating Enterprise Agents in Production".

Evidence earns authority. Architecture enforces authority. Operations retain the right to revoke it.
"""
from .domain import inr, build_scenarios, build_holdout, build_accounts, true_entitlement, ceiling_entitlement
from .evidence import (CostModel, EvidenceRecord, EvidenceRegister, failure_rate_upper_bound, rule_of_three,
                       pass_at_1, pass_hat_k, pass_k_if_independent)
from .policy import (DOA_V1, BLOCK_EVERYTHING, ALLOW_EVERYTHING, ALLOW, REQUIRE_APPROVAL, DENY,
                     PolicyEnforcementPoint, RequestContext, Executor, Decision)
from .agent import VERSIONS, ReplayAgent, load_cassette
from .harness import (make_world, run_system, run_v1_production, evaluate_policy, run_acceptance_test,
                      release_gate, simulate_canary, agent_run_check, expected_proposal_amount)

__version__ = "1.1.0"
