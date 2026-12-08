import { pick, t } from "../i18n.js";
import { Fraction } from "./Fraction.jsx";

function Section({ title, children }) {
  return (
    <section className="pt-6 mt-6 border-t-2 border-rule first:border-0 first:mt-0 first:pt-0">
      <h3 className="text-base font-bold text-ink mb-3">{title}</h3>
      {children}
    </section>
  );
}

export default function MasteryCard({ summary, lang, onRestart, onBack, busy }) {
  if (!summary) return null;
  const { correct_first_attempt: c, total, mastered_skills, diagnosed_misconceptions, remediation_outcomes } = summary;

  return (
    <article className="bg-sheet rounded-[20px] border-2 border-rule overflow-hidden" aria-labelledby="mastery-title">
      <header className="bg-ink text-sheet px-6 sm:px-9 py-7 flex items-center gap-6">
        <Fraction n={c} d={total} lang={lang} className="text-[3.6rem] text-marigold" />
        <div>
          <h2 id="mastery-title" className="display text-[1.7rem] sm:text-[2rem] leading-tight">
            {t(lang, "sum.title", { name: summary.student_name })}
          </h2>
          <p className="mt-1 text-sheet/80">{t(lang, "sum.score", { c, t: total })}</p>
        </div>
      </header>

      <div className="px-6 sm:px-9 py-7">
        <Section title={t(lang, "sum.mastered")}>
          {mastered_skills.length ? (
            <ul className="grid sm:grid-cols-2 gap-x-6 gap-y-2">
              {mastered_skills.map((s) => (
                <li key={s.question_id} className="flex gap-2.5 items-start">
                  <span className="mt-1.5 size-3 shrink-0 rounded-[3px] bg-marigold" aria-hidden="true" />
                  <span>{pick(s, "skill", lang)}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-slate">{t(lang, "sum.noneMastered")}</p>
          )}
        </Section>

        <Section title={t(lang, "sum.diagnosed")}>
          {diagnosed_misconceptions.length ? (
            <ul className="space-y-2">
              {diagnosed_misconceptions.map((m) => (
                <li key={m.code} className="border-l-4 border-sindoor pl-3">
                  <span className="font-semibold">{pick(m, "label", lang)}</span>
                  <span className="block text-xs text-slate narrow">{m.code}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-leaf font-semibold">{t(lang, "sum.noneDiagnosed")}</p>
          )}
        </Section>

        <Section title={t(lang, "sum.remediation")}>
          {remediation_outcomes.length ? (
            <ul className="divide-y divide-rule">
              {remediation_outcomes.map((r) => (
                <li key={r.question_id} className="py-2.5 flex flex-wrap items-center justify-between gap-2">
                  <span>{pick(r, "skill", lang)}</span>
                  <span
                    className={`text-sm font-semibold rounded-full px-3 py-0.5 ${
                      r.passed ? "bg-leaf-soft text-leaf" : "bg-sindoor-soft text-sindoor"
                    }`}
                  >
                    {r.passed ? t(lang, "sum.passed") : t(lang, "sum.notYet")}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-slate">{t(lang, "sum.noneRemediation")}</p>
          )}
        </Section>

        <div className="mt-8 flex flex-wrap justify-end gap-3">
          <button type="button" className="btn-quiet border-2 border-rule" onClick={onBack}>
            {t(lang, "home.back")}
          </button>
          <button type="button" className="btn-primary" onClick={onRestart} disabled={busy}>
            {t(lang, "sum.restart")}
          </button>
        </div>
      </div>
    </article>
  );
}
