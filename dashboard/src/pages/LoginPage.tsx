import { useState, type FormEvent } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { Globe2, LogIn } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useLocale } from "../context/LocaleContext";
import { ApiClientError } from "../lib/api";
import BrandMark from "../components/BrandMark";
import HelixArtwork from "../components/HelixArtwork";

export default function LoginPage() {
  const { user, login } = useAuth();
  const { t, toggle } = useLocale();
  const location = useLocation();
  const from = (location.state as { from?: { pathname: string } })?.from?.pathname ?? "/";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  if (user) return <Navigate to={from} replace />;
  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try { await login(email, password); }
    catch (err) { setError(err instanceof ApiClientError ? err.message : t("loadError")); }
    finally { setSubmitting(false); }
  }
  return <main className="login-shell">
    <div className="login-card">
      <div className="login-art" aria-hidden="true"><div className="hero-grid"/><HelixArtwork/></div>
      <div className="login-content">
        <div className="login-brand">
          <BrandMark/><strong dir="ltr">MYGEN</strong>
          <button type="button" className="language-toggle" onClick={toggle} aria-label={t("language")}><Globe2 size={17}/>{t("language")}</button>
        </div>
        <h1>{t("loginTitle")}</h1><p className="login-desc">{t("loginDesc")}</p>
        <form onSubmit={handleSubmit} className="login-form">
          <label>{t("email")}<input type="email" autoComplete="username" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="admin@mygen.local" dir="ltr"/></label>
          <label>{t("password")}<input type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)} dir="ltr"/></label>
          {error && <p className="error-banner" role="alert">{error}</p>}
          <button type="submit" className="primary-action" disabled={submitting}><LogIn size={18}/>{submitting?t("signingIn"):t("signIn")}</button>
        </form>
        {document.querySelector('meta[name="mygen-demo"]') && <div className="demo-credentials"><strong>{t("demoLogin")}</strong><span dir="ltr">admin@mygen.local / admin123</span></div>}
      </div>
    </div>
  </main>;
}
