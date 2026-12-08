import { Fraction } from "./Fraction.jsx";
import { t } from "../i18n.js";

/** Progress drawn as what it is: a fraction bar of the five diagnostic questions. */
export default function ProgressStrip({ progress, lang, remediation }) {
  const { completed, total, current_number } = progress;
  const finished = completed >= total;
  return (
    <div className="flex items-center gap-4">
      <div
        className="flex-1 flex gap-1.5"
        role="progressbar"
        aria-label={t(lang, "progress.label")}
        aria-valuemin={0}
        aria-valuemax={total}
        aria-valuenow={completed}
        aria-valuetext={t(lang, "progress.done", { n: completed, total })}
      >
        {Array.from({ length: total }, (_, i) => {
          const done = i < completed;
          const current = !finished && i === completed;
          return (
            <span
              key={i}
              className={[
                "h-3.5 flex-1 rounded-[3px] border-2 transition-colors duration-300",
                done ? "bg-marigold border-marigold" : "bg-sheet border-rule",
                current ? (remediation ? "!border-sindoor" : "!border-ink") : "",
              ].join(" ")}
            />
          );
        })}
      </div>
      <div className="flex items-center gap-2 text-sm text-slate whitespace-nowrap">
        <Fraction n={completed} d={total} lang={lang} className="text-ink text-base" />
        <span className="hidden sm:inline">
          {finished ? t(lang, "progress.done", { n: completed, total }) : t(lang, "progress.question", { n: current_number, total })}
        </span>
      </div>
    </div>
  );
}
