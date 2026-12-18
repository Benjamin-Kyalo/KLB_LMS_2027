import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";

const ToastContext = createContext(null);

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const timers = useRef(new Map());

  const dismiss = useCallback((id) => {
    setToasts((current) => current.filter((item) => item.id !== id));
    const timer = timers.current.get(id);
    if (timer) {
      window.clearTimeout(timer);
      timers.current.delete(id);
    }
  }, []);

  const push = useCallback((message, options = {}) => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    const toast = { id, message, tone: options.tone || "info", duration: options.duration ?? 4500 };
    setToasts((current) => [...current, toast]);
    if (toast.duration > 0) {
      const timer = window.setTimeout(() => dismiss(id), toast.duration);
      timers.current.set(id, timer);
    }
    return id;
  }, [dismiss]);

  useEffect(() => () => timers.current.forEach((timer) => window.clearTimeout(timer)), []);

  const value = useMemo(
    () => ({
      push,
      dismiss,
      success: (message, options) => push(message, { ...options, tone: "success" }),
      error: (message, options) => push(message, { ...options, tone: "error", duration: options?.duration ?? 6500 }),
      info: (message, options) => push(message, { ...options, tone: "info" }),
    }),
    [push, dismiss]
  );

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toast-viewport" aria-live="polite" aria-label="Notifications">
        {toasts.map((toast) => (
          <div key={toast.id} className={`toast toast-${toast.tone}`} role={toast.tone === "error" ? "alert" : "status"}>
            <p>{toast.message}</p>
            <button type="button" className="toast-close" aria-label="Dismiss message" onClick={() => dismiss(toast.id)}>
              ×
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const context = useContext(ToastContext);
  if (!context) throw new Error("useToast must be used inside ToastProvider.");
  return context;
}

export function Skeleton({ lines = 3, height = 14, className = "" }) {
  return (
    <div className={`skeleton-stack ${className}`.trim()} aria-hidden="true">
      {Array.from({ length: lines }).map((_, index) => (
        <span key={index} className="skeleton-line" style={{ height, width: index === lines - 1 && lines > 1 ? "68%" : "100%" }} />
      ))}
    </div>
  );
}

export function LoadingBlock({ label = "Loading…", lines = 4 }) {
  return (
    <div className="loading-block" role="status" aria-live="polite">
      <span className="sr-only">{label}</span>
      <Skeleton lines={lines} />
    </div>
  );
}

export function EmptyState({ title, message, action }) {
  return (
    <div className="empty-state">
      {title ? <h3>{title}</h3> : null}
      {message ? <p>{message}</p> : null}
      {action || null}
    </div>
  );
}

export function ErrorPanel({ title = "Something went wrong", message, onRetry, retryLabel = "Try again", homeTo }) {
  return (
    <div className="error-panel" role="alert">
      <h3>{title}</h3>
      {message ? <p>{message}</p> : null}
      <div className="actions">
        {onRetry ? (
          <button type="button" className="button button-primary" onClick={onRetry}>
            {retryLabel}
          </button>
        ) : null}
        {homeTo ? (
          <Link className="button button-secondary" to={homeTo}>
            Go back
          </Link>
        ) : null}
      </div>
    </div>
  );
}

export function InlineStatus({ tone = "info", message }) {
  if (!message) return null;
  return <p className={`inline-status inline-status-${tone}`} role={tone === "error" ? "alert" : "status"}>{message}</p>;
}
