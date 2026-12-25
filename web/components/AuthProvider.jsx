"use client";
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api";

const Ctx = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(undefined); // undefined = cargando, null = sin sesión
  const refresh = useCallback(async () => {
    try { setUser(await api("/auth/me")); } catch { setUser(null); }
  }, []);
  useEffect(() => { refresh(); }, [refresh]);
  const login = async (email, password) => {
    const r = await api("/auth/login", { method: "POST", body: { email, password } });
    setUser(r.user);
    return r.user;
  };
  const logout = async () => { try { await api("/auth/logout", { method: "POST" }); } finally { setUser(null); } };
  return <Ctx.Provider value={{ user, login, logout, refresh }}>{children}</Ctx.Provider>;
}

export const useAuth = () => useContext(Ctx);
