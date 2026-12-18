import React, { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { authCopy } from "../../data/copy";
import { PORTAL_PATHS, useAuth } from "../../context/AuthContext";

export default function SignIn() {
  const { user, signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (user) {
    return <Navigate to={PORTAL_PATHS[user.role] || "/portal"} replace />;
  }

  const onSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const signedInUser = await signIn(email, password, remember);
      navigate(PORTAL_PATHS[signedInUser.role] || "/portal", {
        replace: true,
        state: location.state,
      });
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-shell">
      <aside className="auth-story" aria-label="KLB Learn introduction">
        <p className="eyebrow">One learning workspace</p>
        <h2>Access learning, teaching and progress.</h2>
        <p>Use the account provided by your institution to open the role-specific KLB Learn workspace.</p>
      </aside>
      <div className="auth-card">
        <h1>{authCopy.signInHeading}</h1>
        <p className="auth-intro">{authCopy.signInIntro}</p>

        {error ? (
          <p className="notice is-error" role="alert">
            {error}
          </p>
        ) : null}

        <form className="form-stack" onSubmit={onSubmit}>
          <label htmlFor="signin-email">{authCopy.usernameLabel}</label>
          <input
            id="signin-email"
            name="email"
            type="email"
            autoComplete="username"
            placeholder={authCopy.usernamePlaceholder}
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />

          <label htmlFor="signin-password">{authCopy.passwordLabel}</label>
          <input
            id="signin-password"
            name="password"
            type="password"
            autoComplete="current-password"
            placeholder={authCopy.passwordPlaceholder}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />

          <label className="checkbox-row" htmlFor="signin-remember">
            <input
              id="signin-remember"
              name="remember"
              type="checkbox"
              checked={remember}
              onChange={(event) => setRemember(event.target.checked)}
            />
            {authCopy.rememberMe}
          </label>

          <button className="button button-primary" type="submit" disabled={submitting}>
            {submitting ? "Signing in…" : authCopy.signInButton}
          </button>
        </form>

        <p className="auth-meta">
          <Link to="/password-recovery">{authCopy.forgotPassword}</Link>
        </p>
        <p className="auth-meta">{authCopy.noAccount}</p>
      </div>
    </div>
  );
}
