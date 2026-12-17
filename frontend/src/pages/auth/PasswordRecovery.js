import React, { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import { authCopy } from "../../data/copy";

export default function PasswordRecovery() {
  const [identifier, setIdentifier] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setMessage("");
    setSubmitting(true);
    try {
      const data = await api.post("/api/auth/password-recovery/", { identifier });
      setMessage(data.detail);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <h1>{authCopy.recoveryHeading}</h1>
        <p className="auth-intro">{authCopy.recoveryText}</p>

        {error ? (
          <p className="notice is-error" role="alert">
            {error}
          </p>
        ) : null}
        {message ? (
          <p className="notice is-success" role="status">
            {message}
          </p>
        ) : null}

        <form className="form-stack" onSubmit={onSubmit}>
          <label htmlFor="recovery-identifier">{authCopy.usernameLabel}</label>
          <input
            id="recovery-identifier"
            name="identifier"
            type="text"
            autoComplete="username"
            placeholder={authCopy.usernamePlaceholder}
            value={identifier}
            onChange={(event) => setIdentifier(event.target.value)}
            required
          />
          <button className="button button-primary" type="submit" disabled={submitting}>
            {submitting ? "Sending…" : authCopy.sendInstructions}
          </button>
        </form>

        <p className="auth-meta">
          <Link to="/signin">{authCopy.backToSignIn}</Link>
        </p>
      </div>
    </div>
  );
}
