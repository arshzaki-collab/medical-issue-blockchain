import React, { createContext, useContext, useEffect, useState } from "react";
import { authApi } from "../services/api";
import type { TokenResponse, User } from "../types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    role: "DOCTOR" | "PATIENT";
    specialty?: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const persistSession = (data: TokenResponse) => {
    localStorage.setItem("medchain_access_token", data.access_token);
    localStorage.setItem("medchain_refresh_token", data.refresh_token);
    setUser(data.user);
  };

  const refreshUser = async () => {
    const token = localStorage.getItem("medchain_access_token");
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await authApi.me();
      setUser(me);
    } catch {
      localStorage.removeItem("medchain_access_token");
      localStorage.removeItem("medchain_refresh_token");
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email: string, password: string) => {
    const data = await authApi.login(email, password);
    persistSession(data);
  };

  const register = async (payload: {
    email: string;
    password: string;
    full_name: string;
    role: "DOCTOR" | "PATIENT";
    specialty?: string;
  }) => {
    const data = await authApi.register(payload);
    persistSession(data);
  };

  const logout = async () => {
    const rt = localStorage.getItem("medchain_refresh_token");
    if (rt) {
      try {
        await authApi.logout(rt);
      } catch {
        // Best-effort logout
      }
    }
    localStorage.removeItem("medchain_access_token");
    localStorage.removeItem("medchain_refresh_token");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
