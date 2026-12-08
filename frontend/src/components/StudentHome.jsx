import { pick, t } from "../i18n.js";
import ErrorNote from "./ErrorNote.jsx";
import { Fraction } from "./Fraction.jsx";
import ProgressStrip from "./ProgressStrip.jsx";
import SixthsSum from "./SixthsSum.jsx";

function formatDate(iso, lang) {
  try {
    return new Intl.DateTimeFormat(lang === "ta" ? "ta-IN" : "en-IN", { dateStyle: "medium", timeStyle: "short" }).format(new Date(iso));
  } catch {
    return iso;
  }
}

const STATUS_TONE = {
  COMPLETED: "bg-leaf-soft text-leaf",
  REMEDIATION: "bg-sindoor-soft text-sindoor",
  DIAGNOSTIC: "bg-marigold-soft text-ink",
};

export default function StudentHome({ lang, user, sessions, busy, error, onStart, onOpen }) {
  const active = sessions.find((s) => s.status !== "COMPLETED");

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-10 sm:py-14">
      <div className="grid lg:grid-cols-[1.15fr_1fr] gap-10 lg:gap-16 items-center">
        <div>
          <h1 className="display text-[2.2rem] sm:text-[3rem] leading-[1.08] text-ink">{t(lang, "home.greeting", { name: user.display_name })}</h1>
          <p className="mt-4 text-lg text-slate max-w-[46ch]">{t(lang, "home.body")}</p>
          <button type="button" className="btn-primary mt-8 text-[1.05rem] px-6 py-3" onClick={onStart} disabled={busy}>
            {busy ? t(lang, "start.starting") : t(lang, "home.start")}
          </button>
          {error && <ErrorNote lang={lang} error={error} inline />}

          {active && (
            <div className="mt-8 bg-sheet border-2 border-ink rounded-[20px] p-5 sm:p-6 max-w-xl">
              <p className="font-bold">{t(lang, "home.continueTitle")}</p>
              <div className="mt-3">
                <ProgressStrip progress={active.progress} lang={lang} remediation={active.status === "REMEDIATION"} />
              </div>
              <div className="mt-4 flex justify-end">
                <button type="button" className="btn-primary" onClick={() => onOpen(active.session_id)}>
                  {t(lang, "home.continue")}
                </button>
              </div>
            </div>
          )}
        </div>
        <div className="hidden lg:block bg-sheet border-2 border-rule rounded-[24px] p-9">
          <SixthsSum lang={lang} />
        </div>
      </div>

      <section className="mt-14" aria-labelledby="history-title">
        <h2 id="history-title" className="text-xl font-bold mb-4">{t(lang, "home.history")}</h2>
        {sessions.length === 0 ? (
          <p className="text-slate bg-sheet border-2 border-dashed border-rule rounded-[16px] px-5 py-6">{t(lang, "home.empty")}</p>
        ) : (
          <ul className="bg-sheet border-2 border-rule rounded-[20px] divide-y-2 divide-rule">
            {sessions.map((s) => {
              const done = s.status === "COMPLETED";
              return (
                <li key={s.session_id} className="px-5 sm:px-7 py-4 flex flex-wrap items-center gap-x-6 gap-y-3">
                  <Fraction n={s.correct_first_attempt} d={done ? s.progress.total : Math.max(s.answered, 1)} lang={lang} className="text-2xl w-9 text-ink" />
                  <div className="flex-1 min-w-[12rem]">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={`text-xs font-semibold rounded-full px-2.5 py-0.5 ${STATUS_TONE[s.status]}`}>{t(lang, `status.${s.status}`)}</span>
                      <span className="text-sm text-slate">{formatDate(s.created_at, lang)}</span>
                    </div>
                    <p className="mt-1 text-[0.95rem]">
                      {done
                        ? t(lang, "home.score", { c: s.correct_first_attempt, t: s.progress.total })
                        : t(lang, "progress.question", { n: s.progress.current_number, total: s.progress.total })}
                    </p>
                    {s.misconceptions.length > 0 && (
                      <p className="mt-0.5 text-sm text-slate">{s.misconceptions.map((m) => pick(m, "label", lang)).join("; ")}</p>
                    )}
                  </div>
                  <button type="button" className="btn-quiet border-2 border-rule" onClick={() => onOpen(s.session_id)}>
                    {done ? t(lang, "home.view") : t(lang, "home.continue")}
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </section>
    </div>
  );
}
