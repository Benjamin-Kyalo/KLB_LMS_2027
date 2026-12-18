import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../../api/client";
import { ErrorPanel, InlineStatus } from "../../components/ui/Feedback";

export default function ResetPassword() {
  const [params] = useSearchParams();
  const token = params.get("token") || "";
  const [valid, setValid] = useState(null);
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [message, setMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let active = true;
    if (!token) {
      setValid(false);
      return undefined;
    }
    api
      .get("/api/auth/password-reset/validate/", { token })
      .then((data) => {
        if (active) setValid(Boolean(data.valid));
      })
      .catch(() => {
        if (active) setValid(false);
      });
    return () => {
      active = false;
    };
  }, [token]);

  const onSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setFieldErrors({});
    setMessage("");
    if (!password) {
      setFieldErrors({ new_password: ["Enter a new password."] });
      return;
    }
    if (password !== confirm) {
      setFieldErrors({ confirm_password: ["The passwords do not match."] });
      return;
    }
    setSubmitting(true);
    try {
      const data = await api.post("/api/auth/password-reset/confirm/", {
        token,
        new_password: password,
        confirm_password: confirm,
      });
      setMessage(data.detail || "Your password has been changed.");
      setPassword("");
      setConfirm("");
      setValid(false);
    } catch (requestError) {
      const data = requestError.data;
      if (data && typeof data === "object" && !Array.isArray(data)) {
        const next = {};
        Object.entries(data).forEach(([key, value]) => {
          if (key === "detail") return;
          next[key] = Array.isArray(value) ? value : [String(value)];
        });
        setFieldErrors(next);
        if (data.detail) setError(Array.isArray(data.detail) ? data.detail.join(" ") : String(data.detail));
        else if (!Object.keys(next).length) setError(requestError.message);
      } else {
        setError(requestError.message);
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <h1>Set a new password</h1>
        <p className="auth-intro">Choose a new password for your KLB Learn account.</p>

        {valid === null ? <p className="notice">Checking your reset link…</p> : null}
        {valid === false && !message ? (
          <ErrorPanel
            title="This reset link cannot be used"
            message="The link may be invalid, expired, or already used. Request a new password recovery email."
          />
        ) : null}

        {message ? <InlineStatus tone="success" message={message} /> : null}
        {error ? <p className="form-error" role="alert">{error}</p> : null}

        {valid ? (
          <form className="form" onSubmit={onSubmit} noValidate>
            <label>
              New password
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="new-password"
                required
                aria-invalid={fieldErrors.new_password ? "true" : "false"}
              />
            </label>
            {fieldErrors.new_password ? <p className="field-error" role="alert">{fieldErrors.new_password.join(" ")}</p> : null}
            <label>
              Confirm new password
              <input
                type="password"
                value={confirm}
                onChange={(e) => setConfirm(e.target.value)}
                autoComplete="new-password"
                required
                aria-invalid={fieldErrors.confirm_password ? "true" : "false"}
              />
            </label>
            {fieldErrors.confirm_password ? <p className="field-error" role="alert">{fieldErrors.confirm_password.join(" ")}</p> : null}
            <button className="button button-primary" type="submit" disabled={submitting}>
              {submitting ? "Saving…" : "Change password"}
            </button>
          </form>
        ) : null}

        <p className="auth-meta">
          <Link className="text-link" to="/signin">Back to sign in</Link>
          {"  |  "}
          <Link className="text-link" to="/password-recovery">Request a new link</Link>
        </p>
      </div>
    </div>
  );
}
