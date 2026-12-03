"use client";
import React, { createContext, useContext, useState, useEffect, useCallback, ReactNode } from "react";
import { auth as authApi, clearTokens, isLoggedIn } from "@/app/lib/api";

interface User {
  id: string;
  email: string;
  full_name: string | null;
  is_active: boolean;
  is_admin: boolean;
  created_at: string;
}

interface AuthContextType {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

function isProtectedPath(pathname: string): boolean {
  return pathname === "/dashboard" || pathname.startsWith("/dashboard/");
}

function isAuthPath(pathname: string): boolean {
  return pathname === "/login" || pathname === "/register";
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    if (!isLoggedIn()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await authApi.me();
      setUser(me);
    } catch {
      setUser(null);
      clearTokens();
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  // Keep auth state synchronized across browser Back/Forward cache (bfcache) and tabs
  useEffect(() => {
    const syncAuthOnNavigation = () => {
      const hasToken = isLoggedIn();
      const pathname = window.location.pathname;

      if (!hasToken) {
        setUser(null);
        setLoading(false);
        if (isProtectedPath(pathname)) {
          window.location.replace("/login");
        }
        return;
      }

      if (isAuthPath(pathname)) {
        window.location.replace("/dashboard");
        return;
      }

      refreshUser();
    };

    const handlePageShow = (event: PageTransitionEvent) => {
      if (event.persisted || !isLoggedIn()) {
        syncAuthOnNavigation();
      }
    };

    const handleStorage = (event: StorageEvent) => {
      if (event.key === "jp_access_token" || event.key === null) {
        syncAuthOnNavigation();
      }
    };

    window.addEventListener("pageshow", handlePageShow);
    window.addEventListener("storage", handleStorage);
    return () => {
      window.removeEventListener("pageshow", handlePageShow);
      window.removeEventListener("storage", handleStorage);
    };
  }, [refreshUser]);

  const login = async (email: string, password: string) => {
    await authApi.login({ email, password });
    await refreshUser();
  };

  const register = async (email: string, password: string, fullName: string) => {
    await authApi.register({ email, password, full_name: fullName });
    await authApi.login({ email, password });
    await refreshUser();
  };

  const logout = () => {
    clearTokens();
    setUser(null);
    window.location.replace("/login");
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
