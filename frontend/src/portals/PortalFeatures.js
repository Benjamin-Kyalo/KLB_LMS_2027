import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, download } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { EmptyState, ErrorPanel, InlineStatus, LoadingBlock, useToast } from "../components/ui/Feedback";
import { useDirtyGuard } from "../hooks/useUnsavedChanges";

function normalise(data) {
  if (Array.isArray(data)) return data;
  if (data && Array.isArray(data.results)) return data.results;
  return [];
}

const stateLabel = (value) =>
  String(value || "")
    .replaceAll("_", " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());

export function NotificationsBell({ refreshKey = 0 }) {
  const [open, setOpen] = useState(false);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const panelRef = useRef(null);
  const unread = data?.unread_count || 0;

  const load = useCallback(() => {
    api
      .get("/api/notifications/")
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    load();
  }, [load, refreshKey]);

  useEffect(() => {
    if (!open) return undefined;
    const close = (event) => {
      if (panelRef.current && !panelRef.current.contains(event.target)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [open]);

  const markAll = async () => {
    setBusy(true);
    try {
      await api.post("/api/notifications/read-all/");
      toast.success("All notifications marked as read.");
      load();
    } catch (e) {
      toast.error(e.message);
    } finally {
      setBusy(false);
    }
  };

  const markOne = async (id) => {
    try {
      await api.post(`/api/notifications/${id}/read/`);
      load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  return (
    <div className="notification-bell" ref={panelRef}>
      <button
        type="button"
        className="icon-button"
        aria-label={`Notifications${unread ? `, ${unread} unread` : ""}`}
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
      >
        <svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
          <path d="M10 21h4" />
        </svg>
        {unread ? <span className="notification-count">{unread}</span> : null}
      </button>
      {open ? (
        <div className="notification-panel" role="region" aria-label="Notifications and actions">
          <div className="notification-panel-head">
            <strong>Notifications</strong>
            <button type="button" className="text-link" disabled={busy || !unread} onClick={markAll}>Mark all read</button>
          </div>
          {error ? <ErrorPanel message={error} onRetry={load} /> : null}
          {!error && !data ? <LoadingBlock lines={3} /> : null}
          {data ? (
            <>
              {data.actions?.length ? (
                <div className="notification-actions">
                  <p className="eyebrow">Action centre</p>
                  {data.actions.map((item) => (
                    <Link key={item.key} to={item.to} onClick={() => setOpen(false)}>{item.label}</Link>
                  ))}
                </div>
              ) : null}
              {data.results?.length ? (
                <ul className="notification-list">
                  {data.results.map((item) => (
                    <li key={item.id} className={item.is_read ? "is-read" : ""}>
                      <button type="button" onClick={() => markOne(item.id)} disabled={item.is_read}>
                        <strong>{item.title}</strong>
                        <span>{item.message}</span>
                      </button>
                      {item.link ? <Link to={item.link} onClick={() => setOpen(false)}>Open</Link> : null}
                    </li>
                  ))}
                </ul>
              ) : (
                <EmptyState title="No notifications" message="New learning and account updates will appear here." />
              )}
            </>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

export function GlobalSearch({ compact = false }) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const toast = useToast();
  const ref = useRef(null);

  useEffect(() => {
    const onKey = (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setOpen(true);
        setTimeout(() => document.getElementById("klb-global-search")?.focus(), 0);
      }
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    let active = true;
    if (!open) return undefined;
    setLoading(true);
    setError("");
    const timer = setTimeout(() => {
      api
        .get("/api/search/", { q: query })
        .then((result) => {
          if (active) setData(result);
        })
        .catch((e) => {
          if (active) setError(e.message);
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }, query ? 200 : 0);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [open, query]);

  const openResult = async (item) => {
    try {
      await api.post("/api/recent-items/", {
        type: item.type,
        id: item.id,
        title: item.title,
        subtitle: item.subtitle,
        link: item.link,
      });
    } catch (e) {
      // Recent item recording is best-effort.
    }
    setOpen(false);
    setQuery("");
    navigate(item.link);
  };

  const clearRecent = async () => {
    try {
      await api.post("/api/recent-items/clear/");
      setData((current) => ({ ...current, recent: [] }));
      toast.success("Recent search history cleared.");
    } catch (e) {
      toast.error(e.message);
    }
  };

  return (
    <div className="global-search" ref={ref}>
      <button
        type="button"
        className={compact ? "icon-button" : "button button-secondary"}
        aria-label="Search KLB Learn (Ctrl+K)"
        onClick={() => {
          setOpen(true);
          setTimeout(() => document.getElementById("klb-global-search")?.focus(), 0);
        }}
      >
        <svg aria-hidden="true" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="11" cy="11" r="7" />
          <path d="m20 20-3.5-3.5" />
        </svg>
        {compact ? null : <kbd>Ctrl K</kbd>}
      </button>
      {open ? (
        <div className="search-modal" role="dialog" aria-modal="true" aria-label="Search KLB Learn">
          <div className="search-modal-head">
            <input
              id="klb-global-search"
              type="search"
              value={query}
              placeholder="Search people, classes, resources, or assignments"
              onChange={(e) => setQuery(e.target.value)}
              autoComplete="off"
            />
            <button type="button" className="button button-secondary" onClick={() => setOpen(false)}>Close</button>
          </div>
          <div className="search-modal-body">
            {loading ? <LoadingBlock lines={3} /> : null}
            {error ? <ErrorPanel message={error} onRetry={() => setQuery((q) => `${q}`)} /> : null}
            {data && !loading && !error ? (
              <>
                {query.length >= 2 ? (
                  <div className="search-results">
                    <p className="eyebrow">Results</p>
                    {data.results.length ? data.results.map((item, index) => (
                      <button type="button" key={`${item.type}-${item.id}-${index}`} onClick={() => openResult(item)}>
                        <span className="search-result-type">{item.section || item.type}</span>
                        <strong>{item.title}</strong>
                        <small>{item.subtitle}</small>
                      </button>
                    )) : <EmptyState title="No matches found" message="Try a different name, title or keyword." />}
                  </div>
                ) : null}
                <div className="search-recent">
                  <div className="section-heading"><p className="eyebrow">Recent</p>{data.recent.length ? <button type="button" className="text-link" onClick={clearRecent}>Clear</button> : null}</div>
                  {data.recent.length ? data.recent.map((item) => (
                    <button type="button" key={item.id} onClick={() => openResult({ ...item, type: item.item_type, id: item.item_id })}>
                      <strong>{item.title}</strong>
                      <small>{item.subtitle}</small>
                    </button>
                  )) : <p className="muted">Items you open will appear here.</p>}
                </div>
              </>
            ) : null}
          </div>
        </div>
      ) : null}
    </div>
  );
}

export function OnboardingBanner() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [dismissed, setDismissed] = useState(false);
  const toast = useToast();

  useEffect(() => {
    let active = true;
    api.get("/api/profile/onboarding/").then((result) => {
      if (active) {
        setData(result);
        setDismissed(Boolean(result.dismissed));
      }
    }).catch(() => {});
    return () => { active = false; };
  }, [user?.id]);

  if (!data || dismissed || data.all_done) return null;

  const dismiss = async () => {
    try {
      await api.post("/api/profile/onboarding/");
      setDismissed(true);
      toast.success("Setup checklist hidden. You can revisit these steps any time.");
    } catch (e) {
      toast.error(e.message);
    }
  };

  return (
    <section className="onboarding-banner" aria-labelledby="onboarding-title">
      <div className="onboarding-head">
        <div>
          <p className="eyebrow">Getting started</p>
          <h2 id="onboarding-title">Complete your setup checklist</h2>
          <p className="muted">{data.completed_steps} of {data.total_steps} steps complete</p>
        </div>
        <button type="button" className="text-link" onClick={dismiss}>Hide checklist</button>
      </div>
      <div className="onboarding-progress"><span style={{ width: `${data.total_steps ? (data.completed_steps / data.total_steps) * 100 : 0}%` }} /></div>
      <ul className="onboarding-steps">
        {data.steps.map((step) => (
          <li key={step.key} className={step.done ? "is-done" : ""}>
            <span aria-hidden="true">{step.done ? "Done" : "Open"}</span>
            <div>
              <Link to={step.to}>{step.label}</Link>
              <p>{step.description}</p>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function AccountProfile() {
  const { user, setUser } = useAuth();
  const toast = useToast();
  const guard = useDirtyGuard();
  const [form, setForm] = useState({ full_name: user?.full_name || "", email: user?.email || "" });
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!user) return;
    setForm({ full_name: user.full_name || "", email: user.email || "" });
  }, [user]);

  const save = async (event) => {
    event.preventDefault();
    setSaving(true);
    setErrors({});
    try {
      const data = await api.patch("/api/profile/", form);
      setUser(data.user);
      guard.markClean();
      toast.success(data.detail);
    } catch (e) {
      if (e.data && typeof e.data === "object" && !Array.isArray(e.data)) {
        const next = {};
        Object.entries(e.data).forEach(([key, value]) => {
          next[key] = Array.isArray(value) ? value : [String(value)];
        });
        setErrors(next);
      }
      toast.error(e.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="portal-panel">
      <div className="portal-page-head"><h2>My profile</h2><p>Update how your name and email address appear in KLB Learn.</p></div>
      <form className="account-form" onSubmit={save} noValidate>
        <div className="profile-summary">
          <div className="profile-avatar" aria-hidden="true">{(user?.full_name || user?.email || "KL").split(" ").map((p) => p[0]).join("").slice(0, 2).toUpperCase()}</div>
          <div><strong>{user?.full_name}</strong><p className="muted">{user?.email}</p></div>
        </div>
        <label>Full name
          <input value={form.full_name} onChange={(e) => { setForm((f) => ({ ...f, full_name: e.target.value })); guard.markDirty(); }} aria-invalid={errors.full_name ? "true" : "false"} />
        </label>
        {errors.full_name ? <p className="field-error" role="alert">{errors.full_name.join(" ")}</p> : null}
        <label>Email address
          <input type="email" value={form.email} onChange={(e) => { setForm((f) => ({ ...f, email: e.target.value })); guard.markDirty(); }} aria-invalid={errors.email ? "true" : "false"} />
        </label>
        {errors.email ? <p className="field-error" role="alert">{errors.email.join(" ")}</p> : null}
        <dl className="detail-list compact-detail-list">
          <div><dt>Role</dt><dd>{user?.role_label || user?.role}</dd></div>
          <div><dt>Institution</dt><dd>{user?.institution_name || "Not assigned"}</dd></div>
        </dl>
        <p className="field-hint">Your role and institution are managed by an administrator and cannot be changed here.</p>
        {guard.dirty ? <InlineStatus tone="warning" message="You have unsaved changes." /> : null}
        <button type="submit" className="button button-primary" disabled={saving}>{saving ? "Saving..." : "Save changes"}</button>
      </form>
      <AccountSecurity />
    </section>
  );
}

function AccountSecurity() {
  const toast = useToast();
  const { signOutEverywhereLocal } = useAuth();
  const [data, setData] = useState(null);
  const [form, setForm] = useState({ current_password: "", new_password: "", confirm_password: "" });
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api.get("/api/account/security/").then(setData).catch((e) => toast.error(e.message));
  }, [toast]);
  useEffect(() => { load(); }, [load]);

  const changePassword = async (event) => {
    event.preventDefault();
    setBusy(true);
    setErrors({});
    try {
      const result = await api.post("/api/account/security/change-password/", form);
      toast.success(result.detail);
      setForm({ current_password: "", new_password: "", confirm_password: "" });
      load();
    } catch (e) {
      if (e.data && typeof e.data === "object" && !Array.isArray(e.data)) {
        const next = {};
        Object.entries(e.data).forEach(([key, value]) => { next[key] = Array.isArray(value) ? value : [String(value)]; });
        setErrors(next);
      }
      toast.error(e.message);
    } finally {
      setBusy(false);
    }
  };

  const revoke = async (id) => {
    try {
      const result = await api.post(`/api/account/security/sessions/${id}/revoke/`);
      toast.success(result.detail);
      if (result.current) signOutEverywhereLocal();
      load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  const signOutAll = async () => {
    if (!window.confirm("Sign out of all devices, including this one?")) return;
    try {
      const result = await api.post("/api/account/security/signout-all/");
      toast.success(result.detail);
      signOutEverywhereLocal();
    } catch (e) {
      toast.error(e.message);
    }
  };

  return (
    <div className="account-security">
      <div className="portal-page-head"><h3>Account security</h3><p>Review where you are signed in and update your password.</p></div>
      <form className="account-form" onSubmit={changePassword} noValidate>
        <label>Current password<input type="password" value={form.current_password} onChange={(e) => setForm((f) => ({ ...f, current_password: e.target.value }))} autoComplete="current-password" /></label>
        {errors.current_password ? <p className="field-error">{errors.current_password.join(" ")}</p> : null}
        <label>New password<input type="password" value={form.new_password} onChange={(e) => setForm((f) => ({ ...f, new_password: e.target.value }))} autoComplete="new-password" /></label>
        {errors.new_password ? <p className="field-error">{errors.new_password.join(" ")}</p> : null}
        <label>Confirm new password<input type="password" value={form.confirm_password} onChange={(e) => setForm((f) => ({ ...f, confirm_password: e.target.value }))} autoComplete="new-password" /></label>
        {errors.confirm_password ? <p className="field-error">{errors.confirm_password.join(" ")}</p> : null}
        <button type="submit" className="button button-secondary" disabled={busy}>{busy ? "Updating..." : "Change password"}</button>
      </form>
      <div className="session-list">
        <div className="section-heading"><h4>Recent sign-ins and active sessions</h4><button type="button" className="button button-secondary" onClick={signOutAll}>Sign out all devices</button></div>
        {!data ? <LoadingBlock lines={2} /> : null}
        {data && (
          data.sessions.length ? data.sessions.map((session) => (
            <div className="session-row" key={session.id}>
              <div><strong>{session.device}{session.current ? " (this device)" : ""}</strong><p className="muted">{session.ip_address || "IP not recorded"}  |  Last seen {new Date(session.last_seen_at).toLocaleString()}</p></div>
              <span className={session.is_active ? "status-pill active" : "status-pill"}>{session.is_active ? "Active" : "Signed out"}</span>
              {session.is_active && !session.current ? <button type="button" className="text-link" onClick={() => revoke(session.id)}>Sign out</button> : null}
            </div>
          )) : <EmptyState title="No sessions recorded" />
        )}
      </div>
    </div>
  );
}
