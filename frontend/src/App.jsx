import { useCallback, useEffect, useState } from "react";
import { api, ApiError, auth, store } from "./api.js";
import { LANGS, t } from "./i18n.js";
import AuthScreen from "./components/AuthScreen.jsx";
import ErrorNote from "./components/ErrorNote.jsx";
import { Segmented } from "./components/FormBits.jsx";
import StudentView from "./components/StudentView.jsx";
import TeacherView from "./components/TeacherView.jsx";

function Wordmark() {
  return (
    <span className="flex items-center gap-2.5">
      <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
        <rect width="32" height="32" rx="7" fill="var(--color-ink)" />
        <rect x="6" y="9" width="20" height="5" rx="1.5" fill="var(--color-marigold)" />
        <rect x="6" y="18" width="9" height="5" rx="1.5" fill="var(--color-marigold)" />
        <rect x="17" y="18" width="9" height="5" rx="1.5" fill="none" stroke="var(--color-marigold)" strokeWidth="1.5" />
      </svg>
      <span className="display text-[1.05rem] sm:text-[1.3rem] tracking-tight">FractionPulse</span>
    </span>
  );
}

export default function App() {
  const [lang, setLang] = useState(() => (store.get("fractionpulse.lang") === "ta" ? "ta" : "en"));
  const [view, setView] = useState(() => (store.get("fractionpulse.view") === "teacher" ? "teacher" : "student"));
  // checking | signedOut | signedIn | error
  const [account, setAccount] = useState({ status: auth.hasToken() ? "checking" : "signedOut", user: null });
  const [bootError, setBootError] = useState(null);

  useEffect(() => {
    document.documentElement.lang = lang;
    store.set("fractionpulse.lang", lang);
  }, [lang]);
  useEffect(() => store.set("fractionpulse.view", view), [view]);

  const signOutLocally = useCallback(() => {
    auth.setToken(null);
    setAccount({ status: "signedOut", user: null });
    setView("student");
  }, []);

  const checkSignIn = useCallback(async () => {
    if (!auth.hasToken()) return setAccount({ status: "signedOut", user: null });
    setAccount({ status: "checking", user: null });
    try {
      const { user } = await api.me();
      setAccount({ status: "signedIn", user });
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) signOutLocally();
      else {
        setBootError(e);
        setAccount({ status: "error", user: null });
      }
    }
  }, [signOutLocally]);

  useEffect(() => {
    auth.onUnauthorized(signOutLocally); // expired/revoked token anywhere -> back to sign-in
    checkSignIn();
  }, [checkSignIn, signOutLocally]);

  const logout = async () => {
    try {
      await api.logout();
    } catch {
      /* the token is discarded locally either way */
    }
    signOutLocally();
  };

  const user = account.user;
  const isTeacher = user?.role === "teacher";
  const activeView = isTeacher ? view : "student";

  return (
    <div className="min-h-screen">
      <header className="sm:sticky top-0 z-10 bg-paper/90 backdrop-blur border-b-2 border-rule">
        <nav className="max-w-6xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center gap-x-4 gap-y-3 justify-between">
          <Wordmark />
          {isTeacher && (
            <div className="order-3 md:order-2 w-full md:w-auto">
              <Segmented
                label={t(lang, "nav.view")}
                value={activeView}
                onChange={setView}
                options={[
                  { value: "student", label: t(lang, "nav.student") },
                  { value: "teacher", label: t(lang, "nav.teacher") },
                ]}
              />
            </div>
          )}
          <div className="order-2 md:order-3 flex items-center gap-2 sm:gap-3">
            <Segmented
              label={t(lang, "nav.language")}
              value={lang}
              onChange={setLang}
              options={LANGS.map((l) => ({ value: l.code, label: l.label, lang: l.code }))}
            />
            {user && (
              <div className="flex items-center gap-1 sm:gap-2">
                <span
                  className="hidden lg:block text-sm text-slate max-w-[12rem] truncate"
                  title={t(lang, "nav.signedInAs", { name: user.display_name })}
                >
                  {user.display_name}
                </span>
                <button type="button" className="btn-quiet border-2 border-rule bg-sheet text-sm py-1.5" onClick={logout}>
                  <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
                    <path d="M6 2.5H3.5v11H6M10.5 5l3 3-3 3M13.5 8H6.5" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                  {t(lang, "nav.logout")}
                </button>
              </div>
            )}
          </div>
        </nav>
      </header>

      <main>
        {account.status === "checking" && <div className="py-24 text-center text-slate" aria-live="polite">…</div>}
        {account.status === "error" && <ErrorNote lang={lang} error={bootError} onRetry={checkSignIn} />}
        {account.status === "signedOut" && (
          <AuthScreen lang={lang} onSignedIn={(u) => setAccount({ status: "signedIn", user: u })} />
        )}
        {account.status === "signedIn" && (
          <>
            {/* Student view stays mounted so switching views never loses an in-progress answer. */}
            <div hidden={activeView !== "student"}>
              <StudentView key={user.id} lang={lang} user={user} />
            </div>
            {activeView === "teacher" && <TeacherView lang={lang} />}
          </>
        )}
      </main>
    </div>
  );
}
