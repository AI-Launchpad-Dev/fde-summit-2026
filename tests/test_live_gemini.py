"""Tests for the Gemini recorder WITHOUT a network or an API key: a fake client stands in for Gemini."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

genai = pytest.importorskip("google.genai")
from google.genai import errors, types

from evidence_gate.domain import accounts_by_id, true_entitlement, build_holdout
from evidence_gate.live_gemini import (DailyQuotaExhausted, FatalConfigError, GeminiRecorder, RateLimiter,
                                       RecorderConfig, RetryPolicy, TransientFailure, call_with_retries,
                                       recorded_scenarios)

BY_ID = {s.scenario_id: s for s in build_holdout()}


class FakeClock:
    def __init__(self):
        self.t = 0.0
        self.slept = []

    def clock(self):
        return self.t

    def sleep(self, s):
        self.slept.append(s)
        self.t += s


def err(code, status, details):
    return errors.APIError(code, {"error": {"code": code, "status": status, "message": status, "details": details}})


PER_MINUTE_429 = lambda: err(429, "RESOURCE_EXHAUSTED", [
    {"@type": "type.googleapis.com/google.rpc.QuotaFailure",
     "violations": [{"quotaMetric": "generativelanguage.googleapis.com/generate_content_free_tier_requests",
                     "quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier"}]},
    {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "7s"}])
PER_DAY_429 = lambda: err(429, "RESOURCE_EXHAUSTED", [
    {"@type": "type.googleapis.com/google.rpc.QuotaFailure",
     "violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}])


def limiter(rpm=100, rpd=1000, fc=None, day="2026-12-10"):
    fc = fc or FakeClock()
    return RateLimiter(rpm, rpd, clock=fc.clock, sleep=fc.sleep, today=lambda: day, log=lambda *_: None), fc


def test_limiter_spaces_requests_to_rpm():
    lim, fc = limiter(rpm=2)
    for _ in range(3):
        lim.acquire()
    assert sum(fc.slept) >= 59.9          # the third request waited for the window


def test_limiter_enforces_daily_budget():
    lim, _ = limiter(rpd=3)
    for _ in range(3):
        lim.acquire()
    with pytest.raises(DailyQuotaExhausted):
        lim.acquire()


def test_per_minute_429_is_waited_out_honouring_retry_delay():
    lim, fc = limiter()
    calls = iter([PER_MINUTE_429(), PER_MINUTE_429(), "ok"])

    def fn():
        v = next(calls)
        if isinstance(v, Exception):
            raise v
        return v

    assert call_with_retries(fn, lim, RetryPolicy(base_delay=1), sleep=fc.sleep, log=lambda *_: None) == "ok"
    assert all(s >= 9 for s in fc.slept)  # retryDelay 7s + 2s margin


def test_per_day_429_pauses_instead_of_retrying():
    lim, fc = limiter()
    def fn():
        raise PER_DAY_429()
    with pytest.raises(DailyQuotaExhausted):
        call_with_retries(fn, lim, sleep=fc.sleep, log=lambda *_: None)
    assert lim.remaining_today() == 0


def test_persistent_503_becomes_transient_failure_not_a_crash():
    lim, fc = limiter()
    def fn():
        raise err(503, "UNAVAILABLE", [])
    with pytest.raises(TransientFailure):
        call_with_retries(fn, lim, RetryPolicy(max_attempts=3, base_delay=1), sleep=fc.sleep, log=lambda *_: None)


def test_bad_key_is_fatal_and_not_retried():
    lim, fc = limiter()
    n = []
    def fn():
        n.append(1)
        raise err(400, "INVALID_ARGUMENT", [])
    with pytest.raises(FatalConfigError):
        call_with_retries(fn, lim, sleep=fc.sleep, log=lambda *_: None)
    assert len(n) == 1


from evidence_gate.live_gemini import OfflineDemoClient as FakeClient


def test_recorder_pauses_on_daily_quota_and_resumes_next_day(tmp_path):
    cfg = RecorderConfig(per_category=1, runs=2, rpm=1000, rpd=10_000, out_dir=str(tmp_path), name="t")
    fc = FakeClock()
    rec = GeminiRecorder(cfg, client=FakeClient(fail_daily_after=12, flaky_every=5), sleep=fc.sleep,
                         clock=fc.clock, today=lambda: "2026-12-10", log=lambda *_: None)
    st = rec.record()
    assert st["status"].startswith("paused") and 0 < st["recorded_this_session"] < st["runs_total"]
    saved = json.loads((tmp_path / "t.json").read_text())
    assert saved["complete"] is False and saved["runs"]

    rec2 = GeminiRecorder(cfg, client=FakeClient(flaky_every=7), sleep=fc.sleep, clock=fc.clock,
                          today=lambda: "2026-12-11", log=lambda *_: None)
    st2 = rec2.record()
    assert st2["status"] == "complete" and st2["runs_left"] == 0

    from evidence_gate import ReplayAgent, release_gate, DOA_V1, CostModel
    cas = json.loads((tmp_path / "t.json").read_text())
    scs = recorded_scenarios(cas, build_holdout())
    assert len(scs) == 7
    gate = release_gate(ReplayAgent(cas), scs, DOA_V1, CostModel())
    assert gate["evidence"]["n_failed_scenarios"] == 0
    assert gate["decision"] == "RESTRICT"     # 7 clean scenarios do not buy authority


def test_recorder_refuses_to_mix_models(tmp_path):
    cfg = RecorderConfig(per_category=1, runs=1, out_dir=str(tmp_path), name="m")
    GeminiRecorder(cfg, client=FakeClient(), log=lambda *_: None).record(max_runs=1)
    cfg2 = RecorderConfig(per_category=1, runs=1, out_dir=str(tmp_path), name="m", model="other-model")
    with pytest.raises(FatalConfigError):
        GeminiRecorder(cfg2, client=FakeClient(), log=lambda *_: None)
