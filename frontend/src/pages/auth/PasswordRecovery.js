import React, { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import { authCopy } from "../../data/copy";
import { InlineStatus } from "../../components/ui/Feedback";

export default function PasswordRecovery() {
  const [identifier, setIdentifier] = useState("");
  const [message, setMessage] = useState("");
  const [deliveryConfigured, setDeliveryConfigured] = useState(null);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setMessage("");
    setDeliveryConfigured(null);
    setSubmitting(true);
    try {
      const data = await api.post("/api/auth/password-recovery/", { identifier });
      setMessage(data.detail);
      setDeliveryConfigured(typeof data.delivery_configured === "boolean" ? data.delivery_configured : null);
    } catch (requestError) {
      setError(requestError.message);
      if (requestError.data && typeof requestError.data.delivery_configured === "boolean") {
        setDeliveryConfigured(requestError.data.delivery_configured);
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-shell">
      <aside className="auth-story" aria-label="Account recovery">
        <p className="eyebrow">Account support</p>
        <h2>Recover access securely.</h2>
        <p>Recovery links are delivered only when email delivery is configured for this learning platform.</p>
      </aside>
      <div className="auth-card">
        <h1>{authCopy.recoveryHeading}</h1>
        <p className="auth-intro">{authCopy.recoveryText}</p>

        {error ? <p className="form-error" role="alert">{error}</p> : null}
        {message ? <InlineStatus tone={deliveryConfigured === false ? "warning" : "info"} message={message} /> : null}
        {deliveryConfigured === false ? (
          <p className="auth-meta">If you need help now, contact your school or institution administrator. Email delivery can be enabled only after approved SMTP settings are configured.</p>
        ) : null}

        <form className="form" onSubmit={onSubmit} noValidate>
          <label>
            Email address
            <input
              type="email"
              value={identifier}
              onChange={(event) => setIdentifier(event.target.value)}
              autoComplete="username email"
              required
              aria-describedby="recovery-help"
            />
          </label>
          <p id="recovery-help" className="field-hint">Enter the email address used for your account.</p>
          <button className="button button-primary" type="submit" disabled={submitting}>
            {submitting ? "Please wait..." : "Request recovery"}
          </button>
        </form>
        <p className="auth-meta">
          <Link className="text-link" to="/signin">Back to sign in</Link>
        </p>
      </div>
    </div>
  );
}
