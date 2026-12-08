import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import { LANGS, pick, t } from "../i18n.js";
import ErrorNote from "./ErrorNote.jsx";

const pct = (x) => (x === null || x === undefined ? null : `${Math.round(x * 100)}%`);

function formatDate(iso, lang) {
  if (!iso) return "";
  try {
    return new Intl.DateTimeFormat(lang === "ta" ? "ta-IN" : "en-IN", { dateStyle: "medium", timeStyle: "short" }).format(
      new Date(iso),
    );
  } catch {
    return iso;
  }
}

function Kpi({ label, value, detail }) {
  return (
    <div className="px-5 py-5 sm:px-6">
      <p className="text-sm font-semibold text-slate">{label}</p>
      <p className="display text-[2.4rem] leading-none mt-2 text-ink">{value}</p>
      {detail && <p className="text-sm text-slate mt-2">{detail}</p>}
    </div>
  );
}

const STATUS_TONE = {
  COMPLETED: "bg-leaf-soft text-leaf",
  REMEDIATION: "bg-sindoor-soft text-sindoor",
  DIAGNOSTIC: "bg-marigold-soft text-ink",
};

export default function TeacherView({ lang }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await api.analytics());
    } catch (e) {
      setError(e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (error) return <ErrorNote lang={lang} error={error} onRetry={load} />;
  if (!data) return <div className="py-24 text-center text-slate" aria-live="polite">…</div>;

  const dash = t(lang, "dash");
  const maxCount = Math.max(1, ...data.top_misconceptions.map((m) => m.count));
  const anyMis = data.top_misconceptions.some((m) => m.count > 0);
  const langLabel = (code) => LANGS.find((l) => l.code === code)?.label ?? code;
  const misLabel = (code) => {
    const m = data.top_misconceptions.find((x) => x.code === code);
    return m ? pick(m, "label", lang) : code;
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 pt-8 pb-20">
      <div className="flex items-end justify-between gap-4 mb-6">
        <h1 className="display text-[2rem] sm:text-[2.4rem] leading-tight">{t(lang, "t.title")}</h1>
        <button type="button" className="btn-quiet border-2 border-rule bg-sheet" onClick={load} disabled={loading}>
          <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" className={loading ? "animate-spin" : ""}>
            <path d="M13.5 8A5.5 5.5 0 1 1 11.9 4.1M13.5 2v3.5H10" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          {t(lang, "t.refresh")}
        </button>
      </div>

      {/* KPI summary: one ruled strip, four readings */}
      <section className="bg-rule border-2 border-rule rounded-[20px] overflow-hidden grid grid-cols-2 lg:grid-cols-4 gap-[2px] [&>*]:bg-sheet">
        <Kpi label={t(lang, "t.kpi.total")} value={data.total_sessions} />
        <Kpi label={t(lang, "t.kpi.completed")} value={data.completed_sessions} />
        <Kpi
          label={t(lang, "t.kpi.accuracy")}
          value={pct(data.average_first_attempt_accuracy) ?? dash}
          detail={data.diagnostic_attempts ? t(lang, "t.kpi.accuracyDetail", { n: data.diagnostic_attempts }) : null}
        />
        <Kpi
          label={t(lang, "t.kpi.recovery")}
          value={pct(data.remediation_recovery_rate) ?? dash}
          detail={
            data.remediation_attempts
              ? t(lang, "t.kpi.recoveryDetail", { p: data.remediation_passed, t: data.remediation_attempts })
              : null
          }
        />
      </section>

      <div className="mt-8 grid lg:grid-cols-[1fr_1.35fr] gap-8 items-start">
        {/* Misconception frequency */}
        <section className="bg-sheet border-2 border-rule rounded-[20px] p-5 sm:p-7" aria-labelledby="mis-title">
          <h2 id="mis-title" className="text-lg font-bold mb-5">{t(lang, "t.mis.title")}</h2>
          {!anyMis && <p className="text-slate mb-4">{t(lang, "t.mis.empty")}</p>}
          <ol className="space-y-4">
            {data.top_misconceptions.map((m) => (
              <li key={m.code}>
                <div className="flex items-baseline justify-between gap-3">
                  <span className={`text-[0.95rem] leading-snug ${m.count ? "font-semibold" : "text-slate"}`}>
                    {pick(m, "label", lang)}
                  </span>
                  <span className="display text-lg tabular-nums">{t(lang, "t.mis.times", { n: m.count })}</span>
                </div>
                <div className="mt-1.5 h-3 rounded-[3px] bg-paper overflow-hidden" aria-hidden="true">
                  <div
                    className="h-full bg-marigold rounded-[3px] transition-[width] duration-500"
                    style={{ width: `${(m.count / maxCount) * 100}%` }}
                  />
                </div>
                <span className="text-xs text-slate narrow">{m.code}</span>
              </li>
            ))}
          </ol>
        </section>

        {/* Recent sessions */}
        <section className="bg-sheet border-2 border-rule rounded-[20px] p-5 sm:p-7" aria-labelledby="recent-title">
          <h2 id="recent-title" className="text-lg font-bold mb-4">{t(lang, "t.recent.title")}</h2>
          {data.recent_sessions.length === 0 ? (
            <p className="text-slate">{t(lang, "t.empty")}</p>
          ) : (
            <div className="overflow-x-auto -mx-5 sm:-mx-7">
              <table className="w-full text-left text-[0.92rem] min-w-[720px]">
                <thead>
                  <tr className="text-slate text-sm border-b-2 border-rule">
                    {["student", "status", "accuracy", "misconceptions", "remediation", "started"].map((c) => (
                      <th key={c} scope="col" className="font-semibold py-2 px-3 first:pl-5 sm:first:pl-7 last:pr-5 sm:last:pr-7">
                        {t(lang, `t.col.${c}`)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-rule">
                  {data.recent_sessions.map((r) => (
                    <tr key={r.session_id} className="align-top">
                      <td className="py-3 px-3 pl-5 sm:pl-7">
                        <span className="font-semibold">{r.student_name}</span>
                        <span className="block text-xs text-slate">{langLabel(r.language)}</span>
                      </td>
                      <td className="py-3 px-3">
                        <span className={`inline-block text-xs font-semibold rounded-full px-2.5 py-0.5 whitespace-nowrap ${STATUS_TONE[r.status]}`}>
                          {t(lang, `status.${r.status}`)}
                        </span>
                      </td>
                      <td className="py-3 px-3 tabular-nums whitespace-nowrap">
                        {r.answered ? `${r.correct_first_attempt}/${r.answered}` : dash}
                      </td>
                      <td className="py-3 px-3 min-w-[13rem]">
                        {r.misconceptions.length ? (
                          <ul className="space-y-0.5">
                            {r.misconceptions.map((c, i) => (
                              <li key={i} className="leading-snug">{misLabel(c)}</li>
                            ))}
                          </ul>
                        ) : (
                          <span className="text-slate">{t(lang, "t.none")}</span>
                        )}
                      </td>
                      <td className="py-3 px-3 tabular-nums whitespace-nowrap">
                        {r.remediation_total ? `${r.remediation_passed}/${r.remediation_total}` : dash}
                      </td>
                      <td className="py-3 px-3 pr-5 sm:pr-7 text-slate whitespace-nowrap">{formatDate(r.created_at, lang)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
