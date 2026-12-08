"""Deterministic misconception state machine + summaries + analytics.

States: DIAGNOSTIC -> (wrong) REMEDIATION -> DIAGNOSTIC ... -> COMPLETED
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from . import content
from .models import Attempt, StudySession, utcnow

DIAGNOSTIC = "DIAGNOSTIC"
REMEDIATION = "REMEDIATION"
COMPLETED = "COMPLETED"


class AnswerError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def iso(dt) -> str | None:
    return dt.isoformat(timespec="seconds") + "Z" if dt else None


# ---------------------------------------------------------------------------
# Session views
# ---------------------------------------------------------------------------


def _active_question(s: StudySession) -> dict[str, Any] | None:
    if s.status == DIAGNOSTIC:
        return content.DIAGNOSTIC_QUESTIONS[s.current_index]
    if s.status == REMEDIATION:
        return content.REMEDIATION_QUESTIONS[s.pending_misconception]
    return None


def progress(s: StudySession) -> dict[str, Any]:
    total = content.TOTAL_DIAGNOSTIC
    done = min(s.current_index, total)
    return {
        "completed": done,
        "total": total,
        "current_number": min(done + 1, total),
        "stage": s.status,
        "percent": round(done / total * 100),
    }


def current_question(s: StudySession) -> dict[str, Any] | None:
    q = _active_question(s)
    return content.public_question(q, s.status, s.current_index) if q else None


def _fraction_bar(role: str, value: list[int] | None) -> dict[str, Any] | None:
    if not value:
        return None
    return {
        "role": role,
        "numerator": value[0],
        "denominator": value[1],
        "label_en": content.BAR_LABELS[role]["en"],
        "label_ta": content.BAR_LABELS[role]["ta"],
    }


def visual_hint(question: dict[str, Any], selected: dict[str, Any], is_correct: bool) -> dict[str, Any]:
    right = content.correct_option(question)
    bars = []
    if not is_correct:
        bar = _fraction_bar("selected", selected.get("value"))
        if bar:
            bars.append(bar)
    bars.append(_fraction_bar("correct", right["value"]))
    return {"kind": "fraction_bars", "bars": [b for b in bars if b]}


def remediation_context(s: StudySession) -> dict[str, Any] | None:
    """Rebuild the feedback that sent the student into remediation (for reloads)."""
    if s.status != REMEDIATION:
        return None
    last = next((a for a in reversed(s.attempts) if a.stage == DIAGNOSTIC), None)
    if last is None:
        return None
    q = content.get_question(last.question_id)
    opt = content.find_option(q, last.selected_option_id)
    fb = _diagnostic_feedback(q, opt, False)
    return {
        "question_id": q["id"],
        "triggered_misconception": content.misconception_labels(last.misconception_code),
        "feedback_en": fb["en"],
        "feedback_ta": fb["ta"],
        "visual_hint": visual_hint(q, opt, False),
    }


def serialize_session(s: StudySession) -> dict[str, Any]:
    return {
        "session_id": s.id,
        "student_name": s.student_name,
        "language": s.language,
        "status": s.status,
        "progress": progress(s),
        "current_question": current_question(s),
        "remediation_context": remediation_context(s),
        "summary": build_summary(s) if s.status == COMPLETED else None,
        "created_at": iso(s.created_at),
    }


# ---------------------------------------------------------------------------
# Answer handling
# ---------------------------------------------------------------------------


def _diagnostic_feedback(q, opt, is_correct: bool) -> dict[str, str]:
    # The verdict itself travels as `is_correct`; the text explains the maths.
    if is_correct:
        return {"en": q["explain_en"], "ta": q["explain_ta"]}
    m = content.MISCONCEPTIONS[opt["misconception"]]
    return {
        "en": f"{m['feedback_en']} {q['explain_en']}",
        "ta": f"{m['feedback_ta']} {q['explain_ta']}",
    }


def submit_answer(db: Session, s: StudySession, question_id: str, option_id: str) -> dict[str, Any]:
    if s.status == COMPLETED:
        raise AnswerError(409, "This session is already completed.")

    q = _active_question(s)
    if question_id != q["id"]:
        raise AnswerError(409, f"question_id does not match the current question ({q['id']}).")
    opt = content.find_option(q, option_id)
    if opt is None:
        raise AnswerError(422, f"Unknown option_id '{option_id}' for question {q['id']}.")

    is_correct = bool(opt["correct"])
    answered_stage = s.status
    triggered = None

    if s.status == DIAGNOSTIC:
        code = None if is_correct else opt["misconception"]
        db.add(
            Attempt(
                session_id=s.id,
                question_id=q["id"],
                stage=DIAGNOSTIC,
                selected_option_id=opt["id"],
                is_correct=is_correct,
                misconception_code=code,
            )
        )
        fb = _diagnostic_feedback(q, opt, is_correct)
        if is_correct:
            s.current_index += 1
            if s.current_index >= content.TOTAL_DIAGNOSTIC:
                s.status = COMPLETED
                s.completed_at = utcnow()
        else:
            s.status = REMEDIATION
            s.pending_misconception = code
            triggered = content.misconception_labels(code)
    else:  # REMEDIATION
        code = s.pending_misconception
        db.add(
            Attempt(
                session_id=s.id,
                question_id=q["id"],
                stage=REMEDIATION,
                selected_option_id=opt["id"],
                is_correct=is_correct,
                misconception_code=code,
                remediation_passed=is_correct,
            )
        )
        fb = {"en": q["explain_en"], "ta": q["explain_ta"]}
        s.pending_misconception = None
        s.current_index += 1
        if s.current_index >= content.TOTAL_DIAGNOSTIC:
            s.status = COMPLETED
            s.completed_at = utcnow()
        else:
            s.status = DIAGNOSTIC

    s.updated_at = utcnow()
    db.commit()
    db.refresh(s)

    return {
        "answered_stage": answered_stage,
        "is_correct": is_correct,
        "remediation_passed": is_correct if answered_stage == REMEDIATION else None,
        "triggered_misconception": triggered,
        "feedback_en": fb["en"],
        "feedback_ta": fb["ta"],
        "visual_hint": visual_hint(q, opt, is_correct),
        "status": s.status,
        "progress": progress(s),
        "next_question": current_question(s),
        "summary": build_summary(s) if s.status == COMPLETED else None,
    }


# ---------------------------------------------------------------------------
# End-of-session summary
# ---------------------------------------------------------------------------


def build_summary(s: StudySession) -> dict[str, Any]:
    diag = {a.question_id: a for a in s.attempts if a.stage == DIAGNOSTIC}
    rem = [a for a in s.attempts if a.stage == REMEDIATION]
    rem_by_code = {a.misconception_code: a for a in rem}

    items, mastered, diagnosed, seen = [], [], [], set()
    for q in content.DIAGNOSTIC_QUESTIONS:
        a = diag.get(q["id"])
        if a is None:
            continue
        r = rem_by_code.get(a.misconception_code) if not a.is_correct else None
        items.append(
            {
                "question_id": q["id"],
                "skill_en": q["skill_en"],
                "skill_ta": q["skill_ta"],
                "is_correct": a.is_correct,
                "misconception": content.misconception_labels(a.misconception_code)
                if a.misconception_code
                else None,
                "remediation_passed": r.remediation_passed if r else None,
            }
        )
        if a.is_correct:
            mastered.append({"question_id": q["id"], "skill_en": q["skill_en"], "skill_ta": q["skill_ta"]})
        elif a.misconception_code not in seen:
            seen.add(a.misconception_code)
            diagnosed.append(content.misconception_labels(a.misconception_code))

    outcomes = []
    for a in rem:
        rq = content.get_question(a.question_id)
        outcomes.append(
            {
                **content.misconception_labels(a.misconception_code),
                "question_id": a.question_id,
                "skill_en": rq["skill_en"],
                "skill_ta": rq["skill_ta"],
                "passed": bool(a.remediation_passed),
            }
        )

    correct = sum(1 for a in diag.values() if a.is_correct)
    answered = len(diag)
    return {
        "student_name": s.student_name,
        "correct_first_attempt": correct,
        "answered": answered,
        "total": content.TOTAL_DIAGNOSTIC,
        "first_attempt_accuracy": round(correct / answered, 4) if answered else None,
        "items": items,
        "mastered_skills": mastered,
        "diagnosed_misconceptions": diagnosed,
        "remediation_outcomes": outcomes,
        "completed_at": iso(s.completed_at),
    }


# ---------------------------------------------------------------------------
# A student's own history
# ---------------------------------------------------------------------------


def user_sessions(db: Session, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(StudySession)
        .where(StudySession.user_id == user_id)
        .order_by(StudySession.created_at.desc(), StudySession.id)
        .limit(limit)
    ).all()
    out = []
    for s in rows:
        d = [a for a in s.attempts if a.stage == DIAGNOSTIC]
        r = [a for a in s.attempts if a.stage == REMEDIATION]
        correct = sum(1 for a in d if a.is_correct)
        out.append(
            {
                "session_id": s.id,
                "language": s.language,
                "status": s.status,
                "progress": progress(s),
                "answered": len(d),
                "correct_first_attempt": correct,
                "first_attempt_accuracy": round(correct / len(d), 4) if d else None,
                "misconceptions": [
                    content.misconception_labels(a.misconception_code) for a in d if a.misconception_code
                ],
                "remediation_passed": sum(1 for a in r if a.remediation_passed),
                "remediation_total": len(r),
                "created_at": iso(s.created_at),
                "completed_at": iso(s.completed_at),
            }
        )
    return out


# ---------------------------------------------------------------------------
# Teacher analytics
# ---------------------------------------------------------------------------


def analytics_summary(db: Session, recent_limit: int = 12) -> dict[str, Any]:
    total_sessions = db.scalar(select(func.count(StudySession.id))) or 0
    completed_sessions = (
        db.scalar(select(func.count(StudySession.id)).where(StudySession.status == COMPLETED)) or 0
    )

    # Per-session first-attempt (diagnostic) accuracy, averaged across sessions.
    per_session = db.execute(
        select(
            Attempt.session_id,
            func.count(Attempt.id),
            func.sum(case((Attempt.is_correct.is_(True), 1), else_=0)),
        )
        .where(Attempt.stage == DIAGNOSTIC)
        .group_by(Attempt.session_id)
    ).all()
    accuracies = {sid: (int(c or 0) / n) for sid, n, c in per_session if n}
    avg_acc = round(sum(accuracies.values()) / len(accuracies), 4) if accuracies else None

    rem_total = db.scalar(select(func.count(Attempt.id)).where(Attempt.stage == REMEDIATION)) or 0
    rem_passed = (
        db.scalar(
            select(func.count(Attempt.id)).where(
                Attempt.stage == REMEDIATION, Attempt.remediation_passed.is_(True)
            )
        )
        or 0
    )
    diag_total = db.scalar(select(func.count(Attempt.id)).where(Attempt.stage == DIAGNOSTIC)) or 0

    counts = dict(
        db.execute(
            select(Attempt.misconception_code, func.count(Attempt.id))
            .where(Attempt.stage == DIAGNOSTIC, Attempt.misconception_code.is_not(None))
            .group_by(Attempt.misconception_code)
        ).all()
    )
    triggered_total = sum(counts.values())
    order = {c: i for i, c in enumerate(content.MISCONCEPTION_CODES)}
    ranked = sorted(content.MISCONCEPTION_CODES, key=lambda c: (-counts.get(c, 0), order[c]))
    top = [
        {
            **content.misconception_labels(c),
            "count": counts.get(c, 0),
            "share": round(counts.get(c, 0) / triggered_total, 4) if triggered_total else 0.0,
        }
        for c in ranked
    ]

    recent = db.scalars(
        select(StudySession).order_by(StudySession.created_at.desc(), StudySession.id).limit(recent_limit)
    ).all()
    rows = []
    for s in recent:
        d = [a for a in s.attempts if a.stage == DIAGNOSTIC]
        r = [a for a in s.attempts if a.stage == REMEDIATION]
        rows.append(
            {
                "session_id": s.id,
                "student_name": s.student_name,
                "language": s.language,
                "status": s.status,
                "answered": len(d),
                "correct_first_attempt": sum(1 for a in d if a.is_correct),
                "first_attempt_accuracy": round(accuracies[s.id], 4) if s.id in accuracies else None,
                "misconceptions": [a.misconception_code for a in d if a.misconception_code],
                "remediation_passed": sum(1 for a in r if a.remediation_passed),
                "remediation_total": len(r),
                "created_at": iso(s.created_at),
            }
        )

    return {
        "total_sessions": total_sessions,
        "completed_sessions": completed_sessions,
        "diagnostic_attempts": diag_total,
        "average_first_attempt_accuracy": avg_acc,
        "remediation_attempts": rem_total,
        "remediation_passed": rem_passed,
        "remediation_recovery_rate": round(rem_passed / rem_total, 4) if rem_total else None,
        "top_misconceptions": top,
        "recent_sessions": rows,
    }
