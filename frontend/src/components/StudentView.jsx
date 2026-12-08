import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError, store } from "../api.js";
import { pick, t } from "../i18n.js";
import { Fraction, MathText } from "./Fraction.jsx";
import FractionBars from "./FractionBars.jsx";
import PartsFigure from "./PartsFigure.jsx";
import ProgressStrip from "./ProgressStrip.jsx";
import MasteryCard from "./MasteryCard.jsx";
import StudentHome from "./StudentHome.jsx";
import ErrorNote from "./ErrorNote.jsx";

function sessionFromResult(prev, res) {
  return {
    ...prev,
    status: res.status,
    progress: res.progress,
    current_question: res.next_question,
    summary: res.summary,
  };
}

export default function StudentView({ lang, user }) {
  // Remembers which of *this account's* sessions is open, so a reload lands back in it.
  const activeKey = `fractionpulse.active.${user.id}`;
  const [phase, setPhase] = useState("loading"); // loading | home | quiz | error
  const [sessions, setSessions] = useState([]);
  const [session, setSession] = useState(null);
  const [remCtx, setRemCtx] = useState(null);
  const [result, setResult] = useState(null);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const headingRef = useRef(null);

  const applySession = (data) => {
    store.set(activeKey, data.session_id);
    setSession(data);
    setRemCtx(data.remediation_context ?? null);
    setResult(null);
    setSelected(null);
    setError(null);
    setPhase("quiz");
  };

  const loadHome = useCallback(async () => {
    setPhase("loading");
    setError(null);
    try {
      const data = await api.mySessions();
      setSessions(data.sessions);
      setPhase("home");
    } catch (e) {
      setError(e);
      setPhase("error");
    }
  }, []);

  const openSession = useCallback(
    async (id) => {
      setPhase("loading");
      try {
        applySession(await api.getSession(id));
      } catch (e) {
        store.remove(activeKey);
        if (e instanceof ApiError && e.status === 404) return loadHome();
        setError(e);
        setPhase("error");
      }
    },
    [activeKey, loadHome],
  );

  useEffect(() => {
    const active = store.get(activeKey);
    if (active) openSession(active);
    else loadHome();
  }, [activeKey, openSession, loadHome]);

  const startSession = async () => {
    setBusy(true);
    setError(null);
    try {
      applySession(await api.createSession(lang));
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    const q = session?.current_question;
    if (!q || !selected || busy) return;
    setBusy(true);
    setError(null);
    try {
      setResult(await api.answer(session.session_id, q.id, selected));
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        await openSession(session.session_id); // another tab moved the session on; resync
      } else {
        setError(err);
      }
    } finally {
      setBusy(false);
    }
  };

  const advance = () => {
    const res = result;
    if (res.triggered_misconception) {
      setRemCtx({
        triggered_misconception: res.triggered_misconception,
        feedback_en: res.feedback_en,
        feedback_ta: res.feedback_ta,
        visual_hint: res.visual_hint,
      });
    } else if (res.answered_stage === "REMEDIATION") {
      setRemCtx(null);
    }
    setSession((s) => sessionFromResult(s, res));
    setResult(null);
    setSelected(null);
    requestAnimationFrame(() => headingRef.current?.focus());
  };

  const goHome = () => {
    store.remove(activeKey);
    setSession(null);
    setRemCtx(null);
    setResult(null);
    setSelected(null);
    loadHome();
  };

  if (phase === "loading") {
    return <div className="py-24 text-center text-slate" aria-live="polite">…</div>;
  }
  if (phase === "error") {
    return <ErrorNote lang={lang} error={error} onRetry={loadHome} />;
  }
  if (phase === "home") {
    return <StudentHome lang={lang} user={user} sessions={sessions} busy={busy} error={error} onStart={startSession} onOpen={openSession} />;
  }

  const q = session.current_question;
  const completed = session.status === "COMPLETED" && !result;

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 pb-20">
      <div className="pt-4">
        <button type="button" className="btn-quiet -ml-3 text-sm" onClick={goHome}>
          <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
            <path d="M10 3L5 8l5 5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          {t(lang, "home.back")}
        </button>
      </div>
      <div className="pt-3 pb-8">
        <ProgressStrip progress={session.progress} lang={lang} remediation={q?.stage === "REMEDIATION"} />
      </div>

      {completed ? (
        <MasteryCard summary={session.summary} lang={lang} onRestart={startSession} onBack={goHome} busy={busy} />
      ) : (
        q && (
          <QuestionCard
            key={q.id}
            q={q}
            lang={lang}
            remCtx={q.stage === "REMEDIATION" ? remCtx : null}
            selected={selected}
            onSelect={setSelected}
            onSubmit={submit}
            busy={busy}
            result={result}
            onContinue={advance}
            headingRef={headingRef}
            error={error}
          />
        )
      )}
    </div>
  );
}

/* ------------------------------------------------------------------------ */

function QuestionCard({ q, lang, remCtx, selected, onSelect, onSubmit, busy, result, onContinue, headingRef, error }) {
  const [showHint, setShowHint] = useState(false);
  const isRem = q.stage === "REMEDIATION";
  const locked = !!result;
  const correctBar = result?.visual_hint?.bars?.find((b) => b.role === "correct");
  const isCorrectOption = (o) =>
    correctBar && o.value && o.value[0] === correctBar.numerator && o.value[1] === correctBar.denominator;

  return (
    <section
      className={[
        "bg-sheet rounded-[20px] border-2 px-5 py-6 sm:px-9 sm:py-8",
        isRem ? "border-sindoor/60" : "border-rule",
      ].join(" ")}
      aria-labelledby="q-heading"
    >
      {isRem && (
        <div className="mb-6">
          <span className="inline-flex items-center gap-2 rounded-full bg-ink text-sheet pl-2 pr-3.5 py-1 text-sm font-semibold">
            <RemediationIcon />
            {t(lang, "q.remediationBadge")}
          </span>
          <p className="mt-3 text-slate text-[0.95rem] max-w-[60ch]">{t(lang, "q.remediationIntro")}</p>
          {remCtx && (
            <div className="mt-4 border-l-4 border-sindoor pl-4">
              <p className="text-sm text-slate">{t(lang, "q.ideaToFix")}</p>
              <p className="font-semibold">{pick(remCtx.triggered_misconception, "label", lang)}</p>
              <details className="mt-2 group">
                <summary className="text-sm font-semibold text-ink-soft cursor-pointer select-none w-fit rounded">
                  {t(lang, "q.reviewBars")}
                </summary>
                <FractionBars hint={remCtx.visual_hint} lang={lang} />
              </details>
            </div>
          )}
        </div>
      )}

      <p className="text-sm font-semibold text-slate narrow">{pick(q, "skill", lang)}</p>
      <h2
        id="q-heading"
        ref={headingRef}
        tabIndex={-1}
        className="mt-1 text-[1.55rem] sm:text-[1.85rem] leading-snug font-semibold text-ink outline-none max-w-[34ch]"
        style={{ fontStretch: "104%" }}
      >
        <MathText text={pick(q, "prompt", lang)} lang={lang} fracClassName="frac-sm" />
      </h2>

      {q.figure && <PartsFigure parts={q.figure.parts} shaded={q.figure.shaded} lang={lang} />}

      <form onSubmit={onSubmit} className="mt-6">
        <fieldset disabled={locked || busy}>
          <legend className="sr-only">{t(lang, "q.options")}</legend>
          <div className={`grid gap-3 ${q.options.length === 3 ? "grid-cols-1 sm:grid-cols-3" : "grid-cols-2"}`}>
            {q.options.map((o) => {
              const chosen = selected === o.id;
              let state = "idle";
              if (locked && chosen) state = result.is_correct ? "right" : "wrong";
              else if (locked && isCorrectOption(o)) state = "answer";
              else if (chosen) state = "chosen";
              return (
                <OptionTile key={o.id} q={q} o={o} lang={lang} state={state} checked={chosen} onSelect={onSelect} />
              );
            })}
          </div>
        </fieldset>

        {!locked && (
          <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
            <button type="button" className="btn-quiet" aria-expanded={showHint} onClick={() => setShowHint((v) => !v)}>
              <BulbIcon />
              {showHint ? t(lang, "q.hintHide") : t(lang, "q.hintShow")}
            </button>
            <button type="submit" className="btn-primary min-w-44" disabled={!selected || busy}>
              {busy ? t(lang, "q.checking") : t(lang, "q.check")}
            </button>
          </div>
        )}
        {!locked && showHint && (
          <p className="mt-3 rounded-xl bg-marigold-soft px-4 py-3 text-[0.97rem] max-w-[62ch]">
            <MathText text={pick(q, "hint", lang)} lang={lang} fracClassName="frac-sm" />
          </p>
        )}
        {error && !locked && <ErrorNote lang={lang} error={error} inline />}
      </form>

      {result && <FeedbackPanel result={result} lang={lang} onContinue={onContinue} />}
    </section>
  );
}

function OptionTile({ q, o, lang, state, checked, onSelect }) {
  const styles = {
    idle: "border-rule hover:border-ink-soft",
    chosen: "border-ink bg-marigold-soft",
    right: "border-leaf bg-leaf-soft",
    wrong: "border-sindoor bg-sindoor-soft",
    answer: "border-leaf border-dashed",
  }[state];
  const isText = !o.value;
  return (
    <label
      className={[
        "relative flex items-center justify-center min-h-28 rounded-[14px] border-2 px-3 py-4 cursor-pointer",
        "has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-marigold has-[:focus-visible]:outline-offset-2",
        "has-[:disabled]:cursor-default transition-colors",
        styles,
      ].join(" ")}
    >
      <input
        type="radio"
        name={`q-${q.id}`}
        value={o.id}
        checked={checked}
        onChange={() => onSelect(o.id)}
        className="sr-only"
      />
      <span className="absolute left-3 top-2 text-xs font-semibold text-slate narrow" aria-hidden="true">
        {o.id}
      </span>
      {isText ? (
        <span className="text-lg font-semibold text-center leading-snug">{pick(o, "text", lang)}</span>
      ) : (
        <Fraction n={o.value[0]} d={o.value[1]} lang={lang} className="text-[2.6rem] text-ink" />
      )}
      {(state === "right" || state === "wrong") && (
        <span className="absolute right-3 top-2 text-xs font-semibold narrow">{t(lang, "q.yourChoice")}</span>
      )}
    </label>
  );
}

function FeedbackPanel({ result, lang, onContinue }) {
  const isRem = result.answered_stage === "REMEDIATION";
  const ok = result.is_correct;
  const verdict = isRem ? t(lang, ok ? "fb.fixed" : "fb.notFixed") : t(lang, ok ? "fb.correct" : "fb.wrong");
  const nextLabel =
    result.status === "REMEDIATION" ? t(lang, "fb.toRemediation") : result.status === "COMPLETED" ? t(lang, "fb.results") : t(lang, "fb.next");
  const btnRef = useRef(null);
  useEffect(() => {
    btnRef.current?.focus({ preventScroll: true });
    btnRef.current?.closest("[data-feedback]")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, []);

  return (
    <div data-feedback className="mt-7 pt-6 border-t-2 border-dashed border-rule" role="status" aria-live="polite">
      <div className="flex items-center gap-3">
        <span
          className={`grid place-items-center size-9 rounded-full ${ok ? "bg-leaf" : "bg-sindoor"} text-sheet`}
          aria-hidden="true"
        >
          {ok ? <TickIcon /> : <CrossIcon />}
        </span>
        <p className={`display text-2xl ${ok ? "text-leaf" : "text-sindoor"}`}>{verdict}</p>
      </div>

      {result.triggered_misconception && (
        <p className="mt-4 text-sm">
          <span className="text-slate">{t(lang, "q.ideaToFix")}: </span>
          <span className="font-semibold">{pick(result.triggered_misconception, "label", lang)}</span>
        </p>
      )}

      <p className="mt-3 text-[1.02rem] max-w-[62ch] leading-relaxed">
        <MathText text={pick(result, "feedback", lang)} lang={lang} fracClassName="frac-sm" />
      </p>

      <FractionBars hint={result.visual_hint} lang={lang} title={t(lang, "fb.barsTitle")} />

      <div className="mt-7 flex justify-end">
        <button ref={btnRef} type="button" className="btn-primary min-w-52" onClick={onContinue}>
          {nextLabel}
        </button>
      </div>
    </div>
  );
}

/* Small inline icons --------------------------------------------------- */

function RemediationIcon() {
  return (
    <svg width="20" height="12" viewBox="0 0 20 12" aria-hidden="true">
      <rect x="0.75" y="0.75" width="18.5" height="10.5" rx="2" fill="none" stroke="currentColor" strokeWidth="1.5" />
      <rect x="2.5" y="2.5" width="7" height="7" rx="1" fill="var(--color-marigold)" />
    </svg>
  );
}
function TickIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
      <path d="M3.5 9.5l3.5 3.5 7.5-8" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
function CrossIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
      <path d="M4 4l8 8M12 4l-8 8" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" />
    </svg>
  );
}
function BulbIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
      <path d="M9 2a5 5 0 0 0-3 9v2h6v-2a5 5 0 0 0-3-9z" fill="var(--color-marigold)" stroke="currentColor" strokeWidth="1.4" />
      <path d="M7 15.5h4" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  );
}
