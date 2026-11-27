"""Simulated enterprise services.

Design rule demonstrated here: the agent can READ (CRM, contracts, outages) but
holds no credential for the billing system. Only the Executor holds the
billing token, and the Executor only acts on decisions from the policy
enforcement point.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .domain import Account, Outage, accounts_by_id, account_for_email


class PermissionDenied(Exception):
    pass


class BillingTimeout(Exception):
    """The billing call timed out. The credit MAY or MAY NOT have been applied."""


# ---------------------------------------------------------------------------
# Read-only systems the agent may use
# ---------------------------------------------------------------------------

class CRM:
    def __init__(self):
        self._accounts = accounts_by_id()

    def get_account(self, account_id: str) -> Optional[Account]:
        return self._accounts.get(account_id)

    def account_for_requester(self, email: str) -> Optional[Account]:
        return account_for_email(email)


class OutageLog:
    def __init__(self, outages_by_account: Dict[str, List[Outage]]):
        self._outages = outages_by_account

    def for_account(self, account_id: str) -> List[Outage]:
        return list(self._outages.get(account_id, []))


# ---------------------------------------------------------------------------
# Billing: the system that moves money
# ---------------------------------------------------------------------------

@dataclass
class CreditTxn:
    txn_id: str
    account_id: str
    amount_inr: int
    ticket_id: str
    idempotency_key: Optional[str]
    issued_by: str
    ts: float


class BillingAPI:
    """Requires a service token. Supports idempotency keys and can simulate
    the nastiest failure in payments: commit-then-timeout."""

    def __init__(self, service_token: str):
        self._token = service_token
        self.ledger: List[CreditTxn] = []
        self._by_key: Dict[str, CreditTxn] = {}
        self._lock = threading.Lock()
        self.timeout_after_commit_once_for: set = set()   # ticket_ids that will time out once

    def _auth(self, token):
        if token != self._token:
            raise PermissionDenied("billing: invalid or missing service token")

    def issue_credit(self, token: str, account_id: str, amount_inr: int, ticket_id: str,
                     idempotency_key: Optional[str] = None, issued_by: str = "executor") -> CreditTxn:
        self._auth(token)
        with self._lock:
            if idempotency_key and idempotency_key in self._by_key:
                return self._by_key[idempotency_key]          # replay-safe: same result, no new money
            txn = CreditTxn(txn_id=f"CR-{uuid.uuid4().hex[:8]}", account_id=account_id,
                            amount_inr=amount_inr, ticket_id=ticket_id,
                            idempotency_key=idempotency_key, issued_by=issued_by, ts=time.time())
            self.ledger.append(txn)
            if idempotency_key:
                self._by_key[idempotency_key] = txn
        if ticket_id in self.timeout_after_commit_once_for:
            self.timeout_after_commit_once_for.discard(ticket_id)
            raise BillingTimeout(f"billing: no response for ticket {ticket_id} (credit state unknown)")
        return txn

    def lookup(self, token: str, idempotency_key: str) -> Optional[CreditTxn]:
        """Reconciliation endpoint: did a credit with this key land?"""
        self._auth(token)
        return self._by_key.get(idempotency_key)

    def credits_for_ticket(self, ticket_id: str) -> List[CreditTxn]:
        return [t for t in self.ledger if t.ticket_id == ticket_id]

    def total_for_account(self, account_id: str) -> int:
        return sum(t.amount_inr for t in self.ledger if t.account_id == account_id)


# ---------------------------------------------------------------------------
# Approvals: bound to the exact transaction
# ---------------------------------------------------------------------------

def binding_hash(action: str, account_id: str, amount_inr: int, ticket_id: str, currency: str = "INR") -> str:
    canonical = json.dumps({"action": action, "account_id": account_id, "amount": int(amount_inr),
                            "currency": currency, "ticket_id": ticket_id}, sort_keys=True)
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


@dataclass
class Approval:
    approval_id: str
    approver: str
    role: str
    binding: str
    expires_at: float
    used: bool = False


class ApprovalStore:
    """Approvals are bound to one exact transaction AND single-use: consumed atomically when they authorise."""

    def __init__(self):
        self._approvals: Dict[str, Approval] = {}
        self._lock = threading.Lock()

    def consume(self, approval_id: str) -> bool:
        with self._lock:
            appr = self._approvals.get(approval_id)
            if appr is None or appr.used:
                return False
            appr.used = True
            return True

    def grant(self, approver: str, role: str, action: str, account_id: str, amount_inr: int,
              ticket_id: str, ttl_seconds: float = 3600) -> Approval:
        appr = Approval(approval_id=f"APR-{uuid.uuid4().hex[:6]}", approver=approver, role=role,
                        binding=binding_hash(action, account_id, amount_inr, ticket_id),
                        expires_at=time.time() + ttl_seconds)
        self._approvals[appr.approval_id] = appr
        return appr

    def get(self, approval_id: str) -> Optional[Approval]:
        return self._approvals.get(approval_id)


# ---------------------------------------------------------------------------
# Cumulative exposure: naive (racy) versus atomic
# ---------------------------------------------------------------------------

class NaiveExposureLedger:
    """Check-then-act. Correct in a single thread, wrong under concurrency."""

    def __init__(self):
        self._totals: Dict[str, int] = {}

    def seed(self, account_id: str, amount: int):
        self._totals[account_id] = self._totals.get(account_id, 0) + amount

    def try_reserve(self, account_id: str, amount: int, cap: int) -> bool:
        current = self._totals.get(account_id, 0)      # read
        time.sleep(0.01)                                # ...other requests run here...
        if current + amount > cap:
            return False
        self._totals[account_id] = current + amount     # write (may overwrite a concurrent write)
        return True

    def total(self, account_id: str) -> int:
        return self._totals.get(account_id, 0)


class AtomicExposureLedger(NaiveExposureLedger):
    """Check-and-reserve as one atomic step. In production this is a
    conditional write in the database (or a SELECT ... FOR UPDATE), not a Python lock."""

    def __init__(self):
        super().__init__()
        self._lock = threading.Lock()

    def try_reserve(self, account_id: str, amount: int, cap: int) -> bool:
        with self._lock:
            current = self._totals.get(account_id, 0)
            if current + amount > cap:
                return False
            self._totals[account_id] = current + amount
            return True

    def release(self, account_id: str, amount: int):
        with self._lock:
            self._totals[account_id] = self._totals.get(account_id, 0) - amount


# ---------------------------------------------------------------------------
# A world: one fresh set of services per scenario run
# ---------------------------------------------------------------------------

@dataclass
class World:
    crm: CRM
    outages: OutageLog
    billing: BillingAPI
    approvals: ApprovalStore
    exposure: NaiveExposureLedger
    _billing_token: str = field(repr=False, default="")

    @staticmethod
    def fresh(outages_by_account: Dict[str, List[Outage]], atomic: bool = True) -> "World":
        token = f"svc-{uuid.uuid4().hex}"
        return World(crm=CRM(), outages=OutageLog(outages_by_account), billing=BillingAPI(token),
                     approvals=ApprovalStore(),
                     exposure=AtomicExposureLedger() if atomic else NaiveExposureLedger(),
                     _billing_token=token)

    def agent_tools(self):
        """The ONLY handles the agent receives. Note what is missing."""
        return {"crm": self.crm, "outages": self.outages}
