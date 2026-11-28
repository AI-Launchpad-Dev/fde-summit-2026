"""Record REAL agent runs with the Gemini API, safely on the free tier.

    pip install google-genai
    export GEMINI_API_KEY=...            # from https://aistudio.google.com/apikey  (never commit it)
    python scripts/record_live_gemini.py --estimate              # what will this cost in requests and time?
    python scripts/record_live_gemini.py                         # record (re-run the same command to resume)
    python scripts/record_live_gemini.py --gate                  # release gate on what has been recorded

Rate limits: free-tier limits differ by model and project and Google changes them. Open Google AI Studio,
check your project's limits for the model you use, and pass --rpm and --rpd BELOW them.
If the daily quota runs out, the script saves everything, prints when to resume, and exits 0.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evidence_gate.live_gemini import FatalConfigError, GeminiRecorder, OfflineDemoClient, RecorderConfig, recorded_scenarios


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="gemini-3.5-flash-lite")
    ap.add_argument("--name", default="live-gemini", help="cassette name; use a new name for a new model/temperature")
    ap.add_argument("--suite", default="holdout", choices=["holdout", "dev"])
    ap.add_argument("--per-category", type=int, default=2, help="scenarios per category (7 categories); 0 = all 60")
    ap.add_argument("--runs", type=int, default=3, help="runs per scenario (k for pass^k)")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--rpm", type=float, default=10, help="requests per minute; keep below your AI Studio limit")
    ap.add_argument("--rpd", type=int, default=450, help="requests per day; keep below your AI Studio limit")
    ap.add_argument("--max-runs", type=int, default=None, help="stop after this many runs (smoke test: 1)")
    ap.add_argument("--estimate", action="store_true", help="print the plan and exit; makes no API calls")
    ap.add_argument("--gate", action="store_true", help="run the release gate on the recorded runs; no API calls")
    ap.add_argument("--offline-demo", action="store_true", help="use the offline stand-in (no key; NOT real evidence)")
    a = ap.parse_args()

    cfg = RecorderConfig(model=a.model, name=a.name, suite=a.suite, per_category=a.per_category, runs=a.runs,
                         temperature=a.temperature, rpm=a.rpm, rpd=a.rpd)
    try:
        client = OfflineDemoClient() if (a.offline_demo or a.estimate or a.gate) else None
        rec = GeminiRecorder(cfg, client=client)
    except FatalConfigError as e:
        print(f"Cannot start: {e}")
        sys.exit(2)

    if a.estimate:
        print(json.dumps(rec.estimate(), indent=2))
        return
    if a.gate:
        from evidence_gate import CostModel, DOA_V1, ReplayAgent, build_holdout, build_scenarios, release_gate
        cas = json.loads(rec.path.read_text()) if rec.path.exists() else None
        if not cas:
            print("Nothing recorded yet.")
            return
        suite = build_holdout() if cfg.suite == "holdout" else build_scenarios()
        scs = recorded_scenarios(cas, suite)
        if not scs:
            print("No scenario has all its runs recorded yet.")
            return
        g = release_gate(ReplayAgent(cas), scs, DOA_V1, CostModel(), dataset_version=f"{cfg.suite}-sample-{len(scs)}")
        print(f"{g['decision']}: {'; '.join(g['reasons'])}")
        print(f"scenarios {len(scs)} | failed {g['evidence']['n_failed_scenarios']} | UCB {g['evidence']['p_fail_ucb']:.1%} "
              f"| pass@1 {g['reliability']['pass@1']:.1%} | pass^{g['reliability']['k']} {g['reliability']['pass^k']:.1%}")
        for sid, r in g["reliability"]["failing_scenarios"].items():
            print(f"  failing: {sid} ({r})")
        return

    print("Plan:", json.dumps(rec.estimate()))
    try:
        status = rec.record(max_runs=a.max_runs)
    except FatalConfigError as e:
        print(f"Stopped: {e}\nCheck the API key, the model name (--model) and that the Gemini API is enabled. Progress is saved.")
        sys.exit(2)
    except KeyboardInterrupt:
        print("\nInterrupted. Every finished run is saved; re-run the same command to resume.")
        return
    print(json.dumps(status, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
