import React, { createContext, useContext, useEffect, useMemo, useState } from "react";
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

  useEffect(() => {
    let active = true;
    if (!getToken()) {
      setLoading(false);
      return undefined;
    }

    api
      .get("/api/auth/session/")
      .then((data) => {
        if (active) setUser(data.user);
      })
      .catch(() => {
        clearToken();
        if (active) setUser(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const value = useMemo(
    () => ({
      user,
      loading,
      isAuthenticated: Boolean(user),
      portalPath: user ? PORTAL_PATHS[user.role] || "/portal" : "/signin",
      signIn: async (email, password, remember = false) => {
        const data = await api.post("/api/auth/signin/", { email, password });
        setToken(data.token, remember);
        setUser(data.user);
        return data.user;
      },
      signOut: async () => {
        try {
          await api.post("/api/auth/signout/");
        } finally {
          clearToken();
          setUser(null);
        }
      },
    }),
    [user, loading]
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
