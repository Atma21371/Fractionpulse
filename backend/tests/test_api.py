import pytest
from fastapi.testclient import TestClient

from app import content
from app.main import create_app

from conftest import answer, correct_id, start, target_distractor_id, wrong_id

CODES = content.MISCONCEPTION_CODES
FORBIDDEN_KEYS = {
    "correct",
    "is_correct",
    "misconception",
    "misconception_code",
    "target_misconception",
    "explain_en",
    "explain_ta",
}


def walk_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from walk_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_keys(v)


def assert_sanitized(question):
    assert question is not None
    leaked = FORBIDDEN_KEYS & set(walk_keys(question))
    assert not leaked, f"answer key leaked in question payload: {leaked}"
    for opt in question["options"]:
        assert set(opt) <= {"id", "value", "text_en", "text_ta"}


# ---------------------------------------------------------------------------
# Content integrity
# ---------------------------------------------------------------------------


def test_content_bank_is_well_formed():
    assert len(content.DIAGNOSTIC_QUESTIONS) == 5
    assert set(CODES) == {
        "ADD_NUM_DENOM",
        "LARGER_DENOM_LARGER_FRAC",
        "IGNORE_COMMON_DENOM",
        "WHOLE_NUM_BIAS_EQUIV",
        "INVERT_PART_WHOLE",
    }
    targets = []
    for q in content.DIAGNOSTIC_QUESTIONS:
        assert len(q["options"]) == 4
        assert sum(o["correct"] for o in q["options"]) == 1
        distractors = [o for o in q["options"] if not o["correct"]]
        assert all(o["misconception"] in CODES for o in distractors)
        assert any(o["misconception"] == q["target_misconception"] for o in distractors)
        for key in ("prompt", "hint", "skill", "explain"):
            assert q[f"{key}_en"] and q[f"{key}_ta"]
        targets.append(q["target_misconception"])
    assert sorted(targets) == sorted(CODES)

    assert set(content.REMEDIATION_QUESTIONS) == set(CODES)
    for code, rq in content.REMEDIATION_QUESTIONS.items():
        assert sum(o["correct"] for o in rq["options"]) == 1
        assert rq["prompt_ta"] and rq["explain_ta"]
        assert content.MISCONCEPTIONS[code]["label_ta"]


# ---------------------------------------------------------------------------
# No leaks
# ---------------------------------------------------------------------------


def test_answer_keys_never_leak_in_question_payloads(client):
    s = start(client)
    sid = s["session_id"]
    assert_sanitized(s["current_question"])
    assert_sanitized(client.get(f"/api/sessions/{sid}").json()["current_question"])

    # Walk every diagnostic AND every remediation question the API can serve.
    for code in CODES:
        s = start(client, name=f"Leak {code}")
        sid = s["session_id"]
        q = s["current_question"]
        while q is not None:
            assert_sanitized(q)
            src = content.get_question(q["id"])
            if q["stage"] == "DIAGNOSTIC" and src["target_misconception"] == code:
                res = answer(client, sid, q["id"], target_distractor_id(q["id"]))
                assert res["status"] == "REMEDIATION"
                assert_sanitized(res["next_question"])
                assert_sanitized(client.get(f"/api/sessions/{sid}").json()["current_question"])
            else:
                res = answer(client, sid, q["id"], correct_id(q["id"]))
            q = res["next_question"]
            if q is not None:
                assert_sanitized(q)


# ---------------------------------------------------------------------------
# State machine: every misconception -> REMEDIATION -> COMPLETED
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("code", CODES)
def test_each_misconception_triggers_remediation_and_completes(client, code):
    s = start(client, name=f"Student {code}")
    sid = s["session_id"]
    assert s["status"] == "DIAGNOSTIC"
    assert s["progress"]["completed"] == 0
    assert s["current_question"]["id"] == "D1"

    q = s["current_question"]
    while q is not None and q["stage"] == "DIAGNOSTIC":
        src = content.get_question(q["id"])
        if src["target_misconception"] == code:
            res = answer(client, sid, q["id"], target_distractor_id(q["id"]))
            assert res["is_correct"] is False
            assert res["status"] == "REMEDIATION"
            assert res["triggered_misconception"]["code"] == code
            assert res["triggered_misconception"]["label_ta"]
            assert res["feedback_en"] and res["feedback_ta"]
            bars = res["visual_hint"]["bars"]
            assert [b["role"] for b in bars] == ["selected", "correct"]
            assert all(b["denominator"] > 0 for b in bars)
            assert res["next_question"]["id"] == f"R_{code}"
            assert res["next_question"]["stage"] == "REMEDIATION"

            rq = res["next_question"]
            rem = answer(client, sid, rq["id"], correct_id(rq["id"]))
            assert rem["answered_stage"] == "REMEDIATION"
            assert rem["remediation_passed"] is True
            assert rem["feedback_en"] and rem["feedback_ta"]
            expected_status = "COMPLETED" if q["id"] == "D5" else "DIAGNOSTIC"
            assert rem["status"] == expected_status
            q = rem["next_question"]
            summary = rem["summary"]
        else:
            res = answer(client, sid, q["id"], correct_id(q["id"]))
            assert res["is_correct"] is True
            assert res["triggered_misconception"] is None
            q = res["next_question"]
            summary = res["summary"]

    assert q is None
    assert summary is not None
    assert [m["code"] for m in summary["diagnosed_misconceptions"]] == [code]
    assert summary["remediation_outcomes"][0]["code"] == code
    assert summary["remediation_outcomes"][0]["passed"] is True
    assert summary["correct_first_attempt"] == 4
    assert len(summary["mastered_skills"]) == 4

    final = client.get(f"/api/sessions/{sid}").json()
    assert final["status"] == "COMPLETED"
    assert final["current_question"] is None
    assert final["progress"]["completed"] == 5
    assert final["summary"] == summary


def test_failed_remediation_still_advances_and_is_logged(client):
    s = start(client)
    sid = s["session_id"]
    res = answer(client, sid, "D1", target_distractor_id("D1"))
    rem = answer(client, sid, "R_ADD_NUM_DENOM", wrong_id("R_ADD_NUM_DENOM"))
    assert rem["remediation_passed"] is False
    assert rem["status"] == "DIAGNOSTIC"
    assert rem["next_question"]["id"] == "D2"
    assert rem["progress"]["completed"] == 1
    for qid in ("D2", "D3", "D4", "D5"):
        res = answer(client, sid, qid, correct_id(qid))
    assert res["status"] == "COMPLETED"
    assert res["summary"]["remediation_outcomes"][0]["passed"] is False


def test_all_wrong_path_completes(client):
    s = start(client)
    sid = s["session_id"]
    for q in content.DIAGNOSTIC_QUESTIONS:
        res = answer(client, sid, q["id"], target_distractor_id(q["id"]))
        assert res["status"] == "REMEDIATION"
        res = answer(client, sid, res["next_question"]["id"], correct_id(res["next_question"]["id"]))
    assert res["status"] == "COMPLETED"
    assert len(res["summary"]["diagnosed_misconceptions"]) == 5
    assert res["summary"]["first_attempt_accuracy"] == 0


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------


def test_reload_restores_exact_state_from_sqlite(client, db_url):
    s = start(client, name="Arun", language="ta")
    sid = s["session_id"]
    answer(client, sid, "D1", correct_id("D1"))
    wrong = answer(client, sid, "D2", target_distractor_id("D2"))

    got = client.get(f"/api/sessions/{sid}").json()
    assert got["status"] == "REMEDIATION"
    assert got["language"] == "ta"
    assert got["student_name"] == "Arun"
    assert got["progress"] == wrong["progress"]
    assert got["current_question"] == wrong["next_question"]
    ctx = got["remediation_context"]
    assert ctx["triggered_misconception"]["code"] == "LARGER_DENOM_LARGER_FRAC"
    assert ctx["visual_hint"] == wrong["visual_hint"]
    assert ctx["feedback_ta"] == wrong["feedback_ta"]

    # Simulate a full server restart: a brand-new app on the same SQLite file.
    with TestClient(create_app(db_url), headers=dict(client.headers)) as fresh:
        again = fresh.get(f"/api/sessions/{sid}").json()
        assert again == got
        # ...and the session continues correctly after the restart.
        rem = answer(fresh, sid, "R_LARGER_DENOM_LARGER_FRAC", correct_id("R_LARGER_DENOM_LARGER_FRAC"))
        assert rem["next_question"]["id"] == "D3"
        assert fresh.get(f"/api/sessions/{sid}").json()["current_question"]["id"] == "D3"


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------


def test_analytics_summary_reflects_recorded_data(client):
    empty = client.get("/api/analytics/summary").json()
    assert empty["total_sessions"] == 0
    assert empty["average_first_attempt_accuracy"] is None
    assert empty["remediation_recovery_rate"] is None
    assert all(m["count"] == 0 for m in empty["top_misconceptions"])

    # Session A: perfect run -> 5/5.
    a = start(client, name="Anbu")["session_id"]
    for q in content.DIAGNOSTIC_QUESTIONS:
        answer(client, a, q["id"], correct_id(q["id"]))

    # Session B: misses D2 (LARGER_DENOM) and D5 (INVERT); passes one remediation, fails one -> 3/5.
    b = start(client, name="Bala", language="ta")["session_id"]
    answer(client, b, "D1", correct_id("D1"))
    answer(client, b, "D2", target_distractor_id("D2"))
    answer(client, b, "R_LARGER_DENOM_LARGER_FRAC", correct_id("R_LARGER_DENOM_LARGER_FRAC"))
    answer(client, b, "D3", correct_id("D3"))
    answer(client, b, "D4", correct_id("D4"))
    answer(client, b, "D5", target_distractor_id("D5"))
    answer(client, b, "R_INVERT_PART_WHOLE", wrong_id("R_INVERT_PART_WHOLE"))

    # Session C: in progress; misses D2 (LARGER_DENOM) -> 1/2, currently in remediation.
    c = start(client, name="Chitra")["session_id"]
    answer(client, c, "D1", correct_id("D1"))
    answer(client, c, "D2", target_distractor_id("D2"))

    data = client.get("/api/analytics/summary").json()
    assert data["total_sessions"] == 3
    assert data["completed_sessions"] == 2
    assert data["diagnostic_attempts"] == 5 + 5 + 2
    expected_avg = round((1.0 + 0.6 + 0.5) / 3, 4)
    assert data["average_first_attempt_accuracy"] == pytest.approx(expected_avg)
    assert data["remediation_attempts"] == 2
    assert data["remediation_passed"] == 1
    assert data["remediation_recovery_rate"] == 0.5

    top = data["top_misconceptions"]
    assert len(top) == 5
    assert top[0]["code"] == "LARGER_DENOM_LARGER_FRAC" and top[0]["count"] == 2
    assert top[1]["code"] == "INVERT_PART_WHOLE" and top[1]["count"] == 1
    assert all(t["count"] == 0 for t in top[2:])
    assert top[0]["share"] == pytest.approx(2 / 3, abs=1e-4)
    assert all(t["label_en"] and t["label_ta"] for t in top)

    rows = {r["student_name"]: r for r in data["recent_sessions"]}
    assert set(rows) == {"Anbu", "Bala", "Chitra"}
    assert rows["Anbu"]["first_attempt_accuracy"] == 1.0
    assert rows["Bala"]["misconceptions"] == ["LARGER_DENOM_LARGER_FRAC", "INVERT_PART_WHOLE"]
    assert rows["Bala"]["remediation_passed"] == 1 and rows["Bala"]["remediation_total"] == 2
    assert rows["Bala"]["language"] == "ta"
    assert rows["Chitra"]["status"] == "REMEDIATION"


# ---------------------------------------------------------------------------
# Guard rails
# ---------------------------------------------------------------------------


def test_invalid_requests_are_rejected(client):
    blank = client.post("/api/sessions", json={"student_name": "  ", "language": "en"})
    assert blank.status_code == 201 and blank.json()["student_name"] == "Ms Kavya"  # falls back to account name
    assert client.post("/api/sessions", json={"student_name": "X", "language": "fr"}).status_code == 422
    assert client.get("/api/sessions/does-not-exist").status_code == 404

    sid = start(client)["session_id"]
    answer(client, sid, "D3", "A", expect=409)  # not the current question
    answer(client, sid, "D1", "Z", expect=422)  # unknown option
    answer(client, sid, "D1", target_distractor_id("D1"))
    answer(client, sid, "D2", correct_id("D2"), expect=409)  # must finish remediation first

    done = start(client)["session_id"]
    for q in content.DIAGNOSTIC_QUESTIONS:
        answer(client, done, q["id"], correct_id(q["id"]))
    answer(client, done, "D5", correct_id("D5"), expect=409)


def test_cors_allows_vite_dev_server(client):
    r = client.options(
        "/api/sessions",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"
