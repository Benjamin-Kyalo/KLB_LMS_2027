import { useCallback, useEffect, useRef, useState } from "react";

export function useUnsavedChanges(isDirty) {
  useEffect(() => {
    if (!isDirty) return undefined;
    const handler = (event) => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [isDirty]);
}

export function useDirtyGuard() {
  const [dirty, setDirty] = useState(false);
  useUnsavedChanges(dirty);
  const markDirty = useCallback(() => setDirty(true), []);
  const markClean = useCallback(() => setDirty(false), []);
  const confirmLeave = useCallback(
    (message = "You have unsaved changes. Leave this page without saving?") => {
      if (!dirty) return true;
      return window.confirm(message);
    },
    [dirty]
  );
  const guardedNavigate = useCallback(
    (navigate, to, options) => {
      if (!confirmLeave()) return false;
      navigate(to, options);
      return true;
    },
    [confirmLeave]
  );
  return { dirty, setDirty, markDirty, markClean, confirmLeave, guardedNavigate };
}

export function useBeforeUnloadRef(value) {
  const ref = useRef(value);
  useEffect(() => {
    ref.current = value;
  }, [value]);
  return ref;
}
