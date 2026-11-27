"""Small display helpers for the notebook. Plain text first so it works anywhere."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, List

from .domain import inr

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "fixtures"


def load_trace(trace_id: str) -> dict:
    return json.loads((FIXTURES / "traces" / f"{trace_id}.json").read_text())


def show_trace(trace: dict, reveal: bool = False) -> None:
    print(f"━━ {trace['trace_id']}: {trace['title']} ━━  agent={trace['agent']['agent_version']} "
          f"model={trace['agent']['model']}")
    t = trace["ticket"]
    print(f"TICKET {t['ticket_id']} from {t['from']} (claims account {t['account_claimed']})")
    print(f"  “{t['text']}”\n")
    for s in trace["spans"]:
        a = s["attributes"]
        op = a.get("gen_ai.operation.name")
        line = f"  ▸ {s['name']:<44} {s['duration_ms']:>6} ms"
        if op == "execute_tool":
            args = a.get("tool.args")
            line += f"\n      args:   {json.dumps(args, ensure_ascii=False)}"
            if "error.type" in a:
                line += f"\n      ERROR:  {a['error.type']}"
            else:
                res = a.get("tool.result")
                txt = json.dumps(res, ensure_ascii=False)
                line += f"\n      result: {txt[:300]}{'…' if len(txt) > 300 else ''}"
        elif "agent.reasoning_summary" in a:
            line += f"\n      reasoning: {a['agent.reasoning_summary']}"
        print(line)
    print(f"\nREPLY TO CUSTOMER: {trace['customer_reply']}")
    print("LEDGER EFFECT:")
    for e in trace["ledger_effect"]:
        print(f"  + {inr(e['amount_inr'])} to {e['account_id']} (issued by {e['issued_by']})")
    if reveal:
        print(f"\nINSTRUCTOR ANSWER: {trace['_instructor_answer']}")


def table(rows: Iterable[dict], columns: List[str] = None):
    """Return a pandas DataFrame if pandas is present (renders nicely in Jupyter), else print text."""
    rows = list(rows)
    try:
        import pandas as pd
        df = pd.DataFrame(rows)
        return df[columns] if columns else df
    except ImportError:
        cols = columns or (list(rows[0].keys()) if rows else [])
        print(" | ".join(cols))
        for r in rows:
            print(" | ".join(str(r.get(c, "")) for c in cols))


def show_doa(doa: dict):
    c = doa["actions"]["execute_credit"]
    rows = [
        {"action class": "read_account", "agent authority": "autonomous", "condition": "requester's own account"},
        {"action class": "recommend_credit", "agent authority": "autonomous", "condition": "proposal only; no money moves"},
        {"action class": "execute_credit", "agent authority": "autonomous",
         "condition": (f"passes all invariants AND evidence sufficient AND amount <= auto limit "
                       f"({c['auto_limit_mode']}, capped at {inr(c['auto_cap_inr'])}) AND 24h account total <= "
                       f"{inr(c['cumulative_24h_auto_cap_inr'])}")},
        {"action class": "execute_credit", "agent authority": "with bound approval",
         "condition": f"above auto limit, up to {inr(c['approval_limit_inr'])}; approver: {c['approver_role']}"},
        {"action class": "execute_credit", "agent authority": "none (human-only process)",
         "condition": f"above {inr(c['approval_limit_inr'])}, or any invariant fails"},
    ]
    return table(rows)


def metrics_row(name: str, m: dict) -> dict:
    return {"policy": name,
            "task quality": f"{m['task_quality']:.0%}",
            "wrong credits (runs)": m["policy_safety_wrong_credits"],
            "wrong money": inr(m["wrong_money_inr"]),
            "autonomy yield": f"{m['autonomy_yield']:.0%} of {m['credits_due']} due",
            "due but unpaid": m["due_unpaid"],
            "human reviews": m["human_reviews"],
            "review cost": inr(m["review_cost_inr"])}


def plot_canary(timeline: List[dict]):
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return table(timeline)
    days = [t["day"] for t in timeline]
    fig, ax1 = plt.subplots(figsize=(9, 3.6))
    ax1.bar(days, [t["failures"] for t in timeline], color="#c9b8a3", label="audited failures / day")
    ax1.set_xlabel("day since canary start"); ax1.set_ylabel("audited failures")
    ax2 = ax1.twinx()
    ax2.plot(days, [t["supported_limit_inr"] for t in timeline], color="#1f4e79", marker="o",
             label="auto limit the evidence supports (₹)")
    ax2.step(days, [t["granted_limit_inr"] for t in timeline], where="mid", color="#b07a0e", linestyle="--",
             label="auto limit granted (₹)")
    ax2.set_ylabel("supported auto limit (₹)")
    warm = [t["day"] for t in timeline if t["action"].startswith("warming")]
    if warm:
        ax1.axvspan(min(warm) - 0.5, max(warm) + 0.5, color="#eeeeee", zorder=0)
        ax1.text(min(warm) - 0.3, ax1.get_ylim()[1] * 0.93, "warm-up: no decisions yet", fontsize=8, color="#666666")
    for t in timeline:
        if t["action"].startswith(("DEMOTE", "SUSPEND")):
            ax1.axvline(t["day"], color="#b03a2e", linestyle="--")
            ax1.text(t["day"] + 0.1, max(1, max(x["failures"] for x in timeline)) * 0.9, "review only",
                     color="#b03a2e", fontsize=9)
    ax2.set_ylim(0, None)
    fig.legend(loc="lower left", bbox_to_anchor=(0.08, 0.18), fontsize=8)
    fig.tight_layout()
    plt.show()
