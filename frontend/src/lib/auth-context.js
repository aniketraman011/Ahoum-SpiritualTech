"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiRequest, refreshAccessToken, setAccessToken } from "./api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [authConfig, setAuthConfig] = useState({
    google_oauth_enabled: false,
    razorpay_enabled: false,
    razorpay_key_id: "",
    payment_mode: "razorpay",
    mock_payments_enabled: false,
  });
  const [loading, setLoading] = useState(true);

  const hydrate = useCallback(async () => {
    setLoading(true);
    try {
      const [configRes, refreshRes] = await Promise.allSettled([
        apiRequest("/auth/config/", { auth: false }, false),
        refreshAccessToken(),
      ]);

      if (configRes.status === "fulfilled" && configRes.value) {
        setAuthConfig(configRes.value);
      }
      if (refreshRes.status === "fulfilled" && refreshRes.value?.user) {
        setUser(refreshRes.value.user);
      } else {
        setUser(null);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    hydrate();
  }, [hydrate]);

  const applyAuthSession = useCallback((access, userData) => {
    if (access) setAccessToken(access);
    setUser(userData || null);
  }, []);

  const refreshProfile = useCallback(async () => {
    const profile = await apiRequest("/profile/");
    setUser(profile);
    return profile;
  }, []);

  const logout = useCallback(async () => {
    try {
      await apiRequest("/auth/logout/", { method: "POST", auth: false }, false);
    } catch {
      // Clear local state regardless of network errors
    } finally {
      setAccessToken(null);
      setUser(null);
    }
  }, []);

  const value = {
    user,
    loading,
    authConfig,
    isAuthenticated: Boolean(user),
    isCreator: user?.role === "CREATOR",
    applyAuthSession,
    refreshProfile,
    refreshSession: refreshAccessToken,
    logout,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider.");
  return ctx;
}
