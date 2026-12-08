import { API_BASE } from "../api.js";
import { errorMessage, t } from "../i18n.js";

export default function ErrorNote({ lang, error, onRetry, inline = false }) {
  const msg = errorMessage(lang, error, API_BASE);
  return (
    <div
      role="alert"
      className={inline ? "mt-4 text-sindoor text-sm" : "max-w-xl mt-16 mx-4 sm:mx-auto bg-sheet border-2 border-sindoor/50 rounded-[20px] p-6"}
    >
      <p className={inline ? "" : "text-ink"}>{msg}</p>
      {onRetry && (
        <button type="button" className="btn-primary mt-4" onClick={onRetry}>
          {t(lang, "err.retry")}
        </button>
      )}
    </div>
  );
}
