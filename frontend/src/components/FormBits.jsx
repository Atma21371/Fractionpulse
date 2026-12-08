import { useId, useState } from "react";
import { t } from "../i18n.js";

const inputClass =
  "w-full bg-sheet border-2 rounded-xl px-4 py-2.5 text-[1.02rem] text-ink placeholder:text-slate/70 focus:outline-none focus:border-ink";

/** Label + input + optional hint + optional error, wired for screen readers. */
export function Field({ label, hint, error, children, className = "" }) {
  const id = useId();
  const hintId = `${id}-hint`;
  const errId = `${id}-err`;
  const describedBy = [hint && hintId, error && errId].filter(Boolean).join(" ") || undefined;
  return (
    <div className={className}>
      <label htmlFor={id} className="block text-sm font-semibold mb-1.5">
        {label}
      </label>
      {children({ id, describedBy, invalid: Boolean(error), className: `${inputClass} ${error ? "border-sindoor" : "border-rule"}` })}
      {hint && !error && (
        <p id={hintId} className="mt-1.5 text-sm text-slate">
          {hint}
        </p>
      )}
      {error && (
        <div id={errId} className="mt-1.5 text-sm text-sindoor" role="alert">
          {error}
        </div>
      )}
    </div>
  );
}

export function TextInput({ field, ...props }) {
  return (
    <input
      id={field.id}
      aria-describedby={field.describedBy}
      aria-invalid={field.invalid || undefined}
      className={field.className}
      {...props}
    />
  );
}

/** Password input with a show/hide toggle so students can check what they typed. */
export function PasswordInput({ field, lang, ...props }) {
  const [visible, setVisible] = useState(false);
  return (
    <div className="relative">
      <input
        id={field.id}
        type={visible ? "text" : "password"}
        aria-describedby={field.describedBy}
        aria-invalid={field.invalid || undefined}
        className={`${field.className} pr-14`}
        autoCapitalize="off"
        autoCorrect="off"
        spellCheck={false}
        {...props}
      />
      <button
        type="button"
        onClick={() => setVisible((v) => !v)}
        aria-pressed={visible}
        aria-controls={field.id}
        aria-label={visible ? t(lang, "auth.hide") : t(lang, "auth.show")}
        title={visible ? t(lang, "auth.hide") : t(lang, "auth.show")}
        className="absolute right-1.5 top-1/2 -translate-y-1/2 grid place-items-center size-10 rounded-lg text-ink-soft hover:bg-ink/[0.07]"
      >
        {visible ? <EyeOffIcon /> : <EyeIcon />}
      </button>
    </div>
  );
}

function EyeIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
      <circle cx="12" cy="12" r="3.2" fill="var(--color-marigold)" stroke="currentColor" strokeWidth="1.8" />
    </svg>
  );
}

function EyeOffIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
      <circle cx="12" cy="12" r="3.2" fill="none" stroke="currentColor" strokeWidth="1.8" />
      <path d="M4 20L20 4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}

export function Segmented({ label, value, options, onChange, size = "md" }) {
  return (
    <div role="group" aria-label={label} className="inline-flex rounded-xl bg-ink/[0.07] p-1">
      {options.map((o) => {
        const active = o.value === value;
        return (
          <button
            key={o.value}
            type="button"
            aria-pressed={active}
            onClick={() => onChange(o.value)}
            lang={o.lang}
            className={[
              size === "lg" ? "px-4 py-2 text-[0.95rem]" : "px-2.5 sm:px-3.5 py-1.5 text-sm",
              "rounded-[9px] font-semibold whitespace-nowrap transition-colors",
              active ? "bg-ink text-sheet" : "text-ink hover:bg-ink/[0.07]",
            ].join(" ")}
          >
            {o.label}
          </button>
        );
      })}
    </div>
  );
}
