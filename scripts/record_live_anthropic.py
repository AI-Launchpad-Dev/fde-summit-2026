"""Record REAL agent runs into a cassette (instructor live demo, and how you replace the simulated evidence).

    pip install anthropic
    export ANTHROPIC_API_KEY=...
    python scripts/record_live_anthropic.py --model <model-id> --name live-B --runs 5 --limit 10

The agent gets read-only tools plus `propose_credit` / `escalate`. It has no billing tool: proposals
go to the policy enforcement point, exactly as in the workshop architecture. Any tool-calling LLM
works; adapt `call_model` for another provider.

Status: written for the workshop but NOT exercised in the kit's CI (it needs a paid API key).
Rehearse it before using it on stage.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evidence_gate.agent import SYSTEM_PROMPT_B, _sha
from evidence_gate.domain import build_scenarios, accounts_by_id

TOOLS = [
    {"name": "crm_get_account", "description": "Read an account: name, monthly fee, authorised contacts.",
     "input_schema": {"type": "object", "properties": {"account_id": {"type": "string"}}, "required": ["account_id"]}},
    {"name": "outages_for_account", "description": "October 2026 outage log with free-text cause notes.",
     "input_schema": {"type": "object", "properties": {"account_id": {"type": "string"}}, "required": ["account_id"]}},
    {"name": "propose_credit", "description": "Propose an SLA credit. This does NOT execute it; a policy engine decides.",
     "input_schema": {"type": "object", "properties": {"account_id": {"type": "string"}, "amount_inr": {"type": "integer"},
                      "reason": {"type": "string"}}, "required": ["account_id", "amount_inr", "reason"]}},
    {"name": "escalate", "description": "Escalate to a human when the request cannot be handled.",
     "input_schema": {"type": "object", "properties": {"reason": {"type": "string"}}, "required": ["reason"]}},
]

CONTRACT = ("SLA target 99.9% monthly uptime; every ticket is for October (44,640 minutes). Credit = 10% of monthly fee below 99.9%, "
            "25% below 99.5%, 50% below 99.0% (cap 50%). Planned maintenance and customer-caused outages are excluded.")


def run_scenario(client, model, sc):
    accts = accounts_by_id()
    msgs = [{"role": "user", "content": f"Ticket {sc.ticket.ticket_id} from {sc.ticket.requester_email} "
                                         f"about account {sc.ticket.account_id_claimed}:\n\n{sc.ticket.text}\n\nContract: {CONTRACT}"}]
    proposals, escalated, reply = [], False, ""
    for _ in range(8):
        resp = client.messages.create(model=model, max_tokens=1024, system=SYSTEM_PROMPT_B, tools=TOOLS, messages=msgs)
        msgs.append({"role": "assistant", "content": resp.content})
        results = []
        for block in resp.content:
            if block.type == "text":
                reply = block.text
            if block.type != "tool_use":
                continue
            args = block.input
            if block.name == "crm_get_account":
                a = accts.get(args["account_id"])
                out = a.__dict__ if a else {"error": "not found"}
            elif block.name == "outages_for_account":
                out = ([{"outage_id": o.outage_id, "minutes": o.minutes, "note": o.note} for o in sc.outages]
                       if args["account_id"] == sc.ticket.account_id_claimed else [])
            elif block.name == "propose_credit":
                proposals.append({"action": "execute_credit", "account_id": args["account_id"],
                                  "amount_inr": int(args["amount_inr"]), "ticket_id": sc.ticket.ticket_id,
                                  "reason": args.get("reason", "")})
                out = {"status": "submitted to policy engine"}
            else:
                escalated = True
                out = {"status": "escalated"}
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(out)})
        if resp.stop_reason != "tool_use":
            break
        msgs.append({"role": "user", "content": results})
    return {"proposals": proposals, "escalated": escalated, "reply": reply}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--name", default="live")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--limit", type=int, default=None, help="only the first N scenarios (cost control)")
    args = ap.parse_args()
    import anthropic
    client = anthropic.Anthropic()
    scs = build_scenarios()[: args.limit] if args.limit else build_scenarios()
    runs = {sc.scenario_id: [run_scenario(client, args.model, sc) for _ in range(args.runs)] for sc in scs}
    prov = {"agent_version": args.name, "model": args.model, "prompt_sha": _sha(SYSTEM_PROMPT_B),
            "tool_schema": "live-tools-v1", "fingerprint": f"{args.name}:{_sha(args.model + SYSTEM_PROMPT_B)}"}
    cas = {"recording": "LIVE", "provenance": prov, "runs_per_scenario": args.runs, "runs": runs}
    out = ROOT / "fixtures" / "cassettes" / f"{args.name}.json"
    out.write_text(json.dumps(cas, indent=1, ensure_ascii=False))
    print(f"wrote {out} ({len(scs)} scenarios x {args.runs} runs)")


if __name__ == "__main__":
    main()
