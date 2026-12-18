import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, clearToken, getToken, setToken } from "../api/client";

const AuthContext = createContext(null);

export const PORTAL_PATHS = {
  admin: "/portal/admin",
  school_admin: "/portal/school",
  teacher: "/portal/teacher",
  learner: "/portal/learner",
  parent: "/portal/parent",
};

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sessionExpiry, setSessionExpiry] = useState(null);

  const applySignedOut = useCallback(() => {
    clearToken();
    setUser(null);
    setSessionExpiry(null);
  }, []);

  const refreshProfile = useCallback(async () => {
    const data = await api.get("/api/profile/");
    setUser(data);
    return data;
  }, []);

  useEffect(() => {
    let active = true;
    const token = getToken();
    if (!token) {
      setLoading(false);
      return undefined;
    }

    api
      .get("/api/auth/session/")
      .then((data) => {
        if (!active) return;
        setUser(data.user);
        setSessionExpiry(data.session?.expires_at || null);
      })
      .catch(() => {
        if (active) applySignedOut();
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [applySignedOut]);

  useEffect(() => {
    const onUnauthorized = () => {
      applySignedOut();
    };
    window.addEventListener("klb:unauthorized", onUnauthorized);
    return () => window.removeEventListener("klb:unauthorized", onUnauthorized);
  }, [applySignedOut]);

  const value = useMemo(
    () => ({
      user,
      setUser,
      loading,
      sessionExpiry,
      isAuthenticated: Boolean(user),
      portalPath: user ? PORTAL_PATHS[user.role] || "/portal" : "/signin",
      refreshProfile,
      signIn: async (email, password, remember = false) => {
        const data = await api.post("/api/auth/signin/", { email, password, remember });
        setToken(data.token, remember);
        setUser(data.user);
        setSessionExpiry(data.expires_at || null);
        return data.user;
      },
      signOut: async () => {
        try {
          await api.post("/api/auth/signout/");
        } catch (error) {
          // Local sign-out still proceeds so the browser does not keep a dead session.
        } finally {
          applySignedOut();
        }
      },
      signOutEverywhereLocal: applySignedOut,
    }),
    [user, loading, sessionExpiry, refreshProfile, applySignedOut]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider.");
  }
  return context;
}

