import { useState } from "react";
import { api, API_BASE, auth } from "../api.js";
import { errorMessage, t } from "../i18n.js";
import { Field, PasswordInput, Segmented, TextInput } from "./FormBits.jsx";
import SixthsSum from "./SixthsSum.jsx";

const msg = (lang, code) => errorMessage(lang, { code }, API_BASE);

function passwordProblem(pw) {
  if (pw.length < 8 || pw.length > 128) return "PASSWORD_LENGTH";
  if (!/[A-Za-z]/.test(pw) || !/\d/.test(pw)) return "PASSWORD_WEAK";
  return null;
}

function FormError({ lang, error }) {
  if (!error) return null;
  return (
    <p role="alert" className="rounded-xl bg-sindoor-soft text-sindoor px-4 py-3 text-[0.95rem]">
      {typeof error === "string" ? msg(lang, error) : errorMessage(lang, error, API_BASE)}
    </p>
  );
}

/* ------------------------------------------------------------------ */

function SignInForm({ lang, initialIdentifier, notice, onSignedIn, onForgot }) {
  const [identifier, setIdentifier] = useState(initialIdentifier);
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    if (!identifier.trim()) return setError("IDENTIFIER_REQUIRED");
    if (!password) return setError("INVALID_CREDENTIALS");
    setBusy(true);
    setError(null);
    try {
      const { token, user } = await api.login(identifier.trim(), password);
      auth.setToken(token);
      onSignedIn(user);
    } catch (err) {
      setError(err);
      setPassword("");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-5" noValidate>
      {notice && (
        <p role="status" className="rounded-xl bg-leaf-soft text-leaf px-4 py-3 text-[0.95rem] font-semibold">
          {t(lang, notice)}
        </p>
      )}
      <Field label={t(lang, "auth.identifier")}>
        {(f) => (
          <TextInput
            field={f}
            value={identifier}
            onChange={(e) => setIdentifier(e.target.value)}
            autoComplete="username"
            inputMode="email"
            autoCapitalize="off"
          />
        )}
      </Field>
      <Field label={t(lang, "auth.password")}>
        {(f) => (
          <PasswordInput field={f} lang={lang} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
        )}
      </Field>
      <FormError lang={lang} error={error} />
      <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
        <button type="button" className="btn-quiet -ml-3 text-ink-soft underline underline-offset-4" onClick={() => onForgot(identifier)}>
          {t(lang, "auth.forgotLink")}
        </button>
        <button type="submit" className="btn-primary min-w-40" disabled={busy}>
          {busy ? t(lang, "auth.signingIn") : t(lang, "auth.signinBtn")}
        </button>
      </div>
    </form>
  );
}

/* ------------------------------------------------------------------ */

function SignUpForm({ lang, onSignedIn, onSignInInstead }) {
  const [form, setForm] = useState({ name: "", email: "", mobile: "", password: "", confirm: "", role: "student", teacherCode: "" });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target?.value ?? e }));

  const validate = () => {
    const e = {};
    if (!form.name.trim()) e.name = "NAME_REQUIRED";
    if (!form.email.trim() && !form.mobile.trim()) e.email = "CONTACT_REQUIRED";
    const pw = passwordProblem(form.password);
    if (pw) e.password = pw;
    else if (form.password !== form.confirm) e.confirm = "PASSWORD_MISMATCH";
    return e;
  };

  const submit = async (ev) => {
    ev.preventDefault();
    const e = validate();
    setErrors(e);
    setFormError(null);
    if (Object.keys(e).length) return;
    setBusy(true);
    try {
      const { token, user } = await api.register({
        display_name: form.name.trim(),
        email: form.email.trim() || null,
        mobile: form.mobile.trim() || null,
        password: form.password,
        role: form.role,
        teacher_code: form.role === "teacher" ? form.teacherCode.trim() || null : null,
      });
      auth.setToken(token);
      onSignedIn(user);
    } catch (err) {
      const fieldMap = { display_name: "name", email: "email", mobile: "mobile", password: "password", teacher_code: "teacherCode" };
      if (err.field && fieldMap[err.field]) setErrors({ [fieldMap[err.field]]: err.code });
      else setFormError(err);
    } finally {
      setBusy(false);
    }
  };

  const existsError = (key, code) =>
    errors[key] === code ? (
      <span>
        {msg(lang, code)}{" "}
        <button
          type="button"
          className="font-semibold underline underline-offset-2"
          onClick={() => onSignInInstead(key === "email" ? form.email.trim() : form.mobile.trim())}
        >
          {t(lang, "auth.signinInstead")}
        </button>
      </span>
    ) : errors[key] ? (
      msg(lang, errors[key])
    ) : null;

  return (
    <form onSubmit={submit} className="space-y-5" noValidate>
      <Field label={t(lang, "auth.name")} error={errors.name && msg(lang, errors.name)}>
        {(f) => <TextInput field={f} value={form.name} onChange={set("name")} autoComplete="name" maxLength={60} />}
      </Field>

      <div className="grid sm:grid-cols-2 gap-5">
        <Field label={t(lang, "auth.email")} error={existsError("email", "EMAIL_EXISTS")}>
          {(f) => (
            <TextInput field={f} type="email" value={form.email} onChange={set("email")} autoComplete="email" autoCapitalize="off" maxLength={254} />
          )}
        </Field>
        <Field label={t(lang, "auth.mobile")} error={existsError("mobile", "MOBILE_EXISTS")}>
          {(f) => <TextInput field={f} type="tel" value={form.mobile} onChange={set("mobile")} autoComplete="tel" inputMode="tel" maxLength={24} />}
        </Field>
      </div>
      <p className="-mt-2 text-sm text-slate">{t(lang, "auth.contactNote")}</p>

      <Field label={t(lang, "auth.password")} hint={t(lang, "auth.passwordRule")} error={errors.password && msg(lang, errors.password)}>
        {(f) => <PasswordInput field={f} lang={lang} value={form.password} onChange={set("password")} autoComplete="new-password" />}
      </Field>
      <Field label={t(lang, "auth.confirm")} error={errors.confirm && msg(lang, errors.confirm)}>
        {(f) => <PasswordInput field={f} lang={lang} value={form.confirm} onChange={set("confirm")} autoComplete="new-password" />}
      </Field>

      <div>
        <p className="text-sm font-semibold mb-1.5">{t(lang, "auth.role")}</p>
        <Segmented
          label={t(lang, "auth.role")}
          value={form.role}
          onChange={(v) => setForm((f) => ({ ...f, role: v }))}
          size="lg"
          options={[
            { value: "student", label: t(lang, "role.student") },
            { value: "teacher", label: t(lang, "role.teacher") },
          ]}
        />
      </div>
      {form.role === "teacher" && (
        <Field label={t(lang, "auth.teacherCode")} hint={t(lang, "auth.teacherCodeNote")} error={errors.teacherCode && msg(lang, errors.teacherCode)}>
          {(f) => <TextInput field={f} value={form.teacherCode} onChange={set("teacherCode")} autoComplete="off" maxLength={100} />}
        </Field>
      )}

      <FormError lang={lang} error={formError} />
      <div className="flex justify-end pt-1">
        <button type="submit" className="btn-primary min-w-44" disabled={busy}>
          {busy ? t(lang, "auth.creating") : t(lang, "auth.signupBtn")}
        </button>
      </div>
    </form>
  );
}

/* ------------------------------------------------------------------ */

function ForgotForm({ lang, initialIdentifier, onDone, onBack }) {
  const [step, setStep] = useState("request");
  const [identifier, setIdentifier] = useState(initialIdentifier);
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const request = async (e) => {
    e?.preventDefault();
    if (!identifier.trim()) return setErrors({ identifier: "IDENTIFIER_REQUIRED" });
    setErrors({});
    setError(null);
    setBusy(true);
    try {
      await api.forgotPassword(identifier.trim());
      setStep("reset");
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  const reset = async (e) => {
    e.preventDefault();
    const errs = {};
    if (!/^\d{6}$/.test(code.trim())) errs.code = "CODE_FORMAT";
    const pw = passwordProblem(password);
    if (pw) errs.password = pw;
    else if (password !== confirm) errs.confirm = "PASSWORD_MISMATCH";
    setErrors(errs);
    setError(null);
    if (Object.keys(errs).length) return;
    setBusy(true);
    try {
      await api.resetPassword(identifier.trim(), code.trim(), password);
      onDone(identifier.trim());
    } catch (err) {
      if (err.field === "password") setErrors({ password: err.code });
      else setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <h2 className="display text-[1.6rem] leading-tight">{t(lang, "forgot.title")}</h2>
      {step === "request" ? (
        <form onSubmit={request} className="mt-4 space-y-5" noValidate>
          <p className="text-slate">{t(lang, "forgot.body")}</p>
          <Field label={t(lang, "auth.identifier")} error={errors.identifier && msg(lang, errors.identifier)}>
            {(f) => (
              <TextInput field={f} value={identifier} onChange={(e) => setIdentifier(e.target.value)} autoComplete="username" autoCapitalize="off" />
            )}
          </Field>
          <FormError lang={lang} error={error} />
          <div className="flex flex-wrap items-center justify-between gap-3">
            <button type="button" className="btn-quiet -ml-3" onClick={() => onBack(identifier)}>
              {t(lang, "forgot.back")}
            </button>
            <button type="submit" className="btn-primary min-w-44" disabled={busy}>
              {busy ? t(lang, "forgot.sending") : t(lang, "forgot.send")}
            </button>
          </div>
        </form>
      ) : (
        <form onSubmit={reset} className="mt-4 space-y-5" noValidate>
          <div role="status" className="rounded-xl bg-marigold-soft px-4 py-3">
            <p>{t(lang, "forgot.sent", { id: identifier.trim() })}</p>
            <p className="mt-1 text-sm text-slate">{t(lang, "forgot.localNote")}</p>
          </div>
          <Field label={t(lang, "forgot.code")} error={errors.code && msg(lang, errors.code)}>
            {(f) => (
              <TextInput
                field={f}
                value={code}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={6}
                className={`${f.className} tracking-[0.4em] text-xl font-semibold max-w-52`}
              />
            )}
          </Field>
          <Field label={t(lang, "forgot.newPassword")} hint={t(lang, "auth.passwordRule")} error={errors.password && msg(lang, errors.password)}>
            {(f) => <PasswordInput field={f} lang={lang} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" />}
          </Field>
          <Field label={t(lang, "auth.confirm")} error={errors.confirm && msg(lang, errors.confirm)}>
            {(f) => <PasswordInput field={f} lang={lang} value={confirm} onChange={(e) => setConfirm(e.target.value)} autoComplete="new-password" />}
          </Field>
          <FormError lang={lang} error={error} />
          <div className="flex flex-wrap items-center justify-between gap-3">
            <button type="button" className="btn-quiet -ml-3" onClick={() => request()} disabled={busy}>
              {t(lang, "forgot.resend")}
            </button>
            <button type="submit" className="btn-primary min-w-44" disabled={busy}>
              {busy ? t(lang, "forgot.resetting") : t(lang, "forgot.reset")}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */

export default function AuthScreen({ lang, onSignedIn }) {
  const [mode, setMode] = useState("signin");
  const [identifier, setIdentifier] = useState("");
  const [notice, setNotice] = useState(null);

  const goSignIn = (id = "", note = null) => {
    setIdentifier(id);
    setNotice(note);
    setMode("signin");
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-10 sm:py-14 grid lg:grid-cols-[1fr_1fr] gap-10 lg:gap-16 items-start">
      <div>
        <h1 className="display text-[2.1rem] sm:text-[2.8rem] leading-[1.08] text-ink max-w-[16ch]">{t(lang, "start.title")}</h1>
        <p className="mt-4 text-lg text-slate max-w-[46ch]">{t(lang, "auth.intro")}</p>
        <div className="hidden lg:block mt-10 bg-sheet border-2 border-rule rounded-[24px] p-8">
          <SixthsSum lang={lang} />
        </div>
      </div>

      <section className="bg-sheet border-2 border-rule rounded-[20px] p-6 sm:p-8" aria-label={t(lang, "auth.modes")}>
        {mode === "forgot" ? (
          <ForgotForm
            key="forgot"
            lang={lang}
            initialIdentifier={identifier}
            onBack={(id) => goSignIn(id)}
            onDone={(id) => goSignIn(id, "forgot.done")}
          />
        ) : (
          <>
            <div className="mb-6">
              <Segmented
                label={t(lang, "auth.modes")}
                value={mode}
                size="lg"
                onChange={(m) => {
                  setNotice(null);
                  setMode(m);
                }}
                options={[
                  { value: "signin", label: t(lang, "auth.tabSignin") },
                  { value: "signup", label: t(lang, "auth.tabSignup") },
                ]}
              />
            </div>
            {mode === "signin" ? (
              <SignInForm
                key={`signin-${identifier}`}
                lang={lang}
                initialIdentifier={identifier}
                notice={notice}
                onSignedIn={onSignedIn}
                onForgot={(id) => {
                  setIdentifier(id);
                  setMode("forgot");
                }}
              />
            ) : (
              <SignUpForm lang={lang} onSignedIn={onSignedIn} onSignInInstead={(id) => goSignIn(id)} />
            )}
          </>
        )}
      </section>
    </div>
  );
}
