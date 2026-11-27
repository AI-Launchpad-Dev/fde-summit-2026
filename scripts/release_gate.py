"""Release gate: run the HELD-OUT acceptance suite for a candidate agent and decide DEPLOY / RESTRICT / BLOCK.

    python scripts/release_gate.py --candidate cand-B-tool-fix
Exit code 0 = DEPLOY_WITH_CANARY, 2 = RESTRICT, 1 = BLOCK. Writes an evidence record with provenance.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evidence_gate import CostModel, ReplayAgent, build_holdout, inr, load_cassette, release_gate


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", required=True, help="cassette name in fixtures/cassettes (without .json)")
    ap.add_argument("--policy", default=str(ROOT / "fixtures" / "policy" / "doa_v1.json"))
    ap.add_argument("--out", default=str(ROOT / "evidence_record.json"))
    args = ap.parse_args()

    agent = ReplayAgent(load_cassette(ROOT / "fixtures" / "cassettes" / f"{args.candidate}.json"))
    doa = json.loads(Path(args.policy).read_text())
    result = release_gate(agent, build_holdout(), doa, CostModel(), dataset_version="holdout-suite-2026.11")
    Path(args.out).write_text(json.dumps(result, indent=2, ensure_ascii=False))

    print(f"Release decision: {result['decision']}")
    for r in result["reasons"]:
        print(f"  - {r}")
    p = result["provenance"]
    print(f"Evidence about: {p['fingerprint']} | policy {p['policy_version']} | dataset {p['dataset_version']}")
    rel = result["reliability"]
    print(f"pass@1 {rel['pass@1']:.1%}  pass^{rel['k']} {rel['pass^k']:.1%}  "
          f"scenario failures {result['evidence']['n_failed_scenarios']}/{result['evidence']['n_scenarios']} "
          f"(UCB {result['evidence']['p_fail_ucb']:.1%})")
    if "SIMULATED" in p.get("recording", ""):
        print("NOTE: cassette is a simulated recording; this validates the gate, not a real model.")
    sys.exit({"DEPLOY_WITH_CANARY": 0, "RESTRICT": 2, "BLOCK": 1}[result["decision"]])


if __name__ == "__main__":
    main()
