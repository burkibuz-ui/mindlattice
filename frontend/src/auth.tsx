import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, setAuth } from "./api";
import type { AuthUser, TokenResponse } from "./types";

const TOKEN_KEY = "mindlattice.token";

interface AuthContextValue {
  user: AuthUser | null;
  ready: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

function readToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

function writeToken(value: string | null) {
  try {
    if (value) localStorage.setItem(TOKEN_KEY, value);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // no storage: user has to sign in again after a reload
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [ready, setReady] = useState(false);

  const logout = useCallback(() => {
    writeToken(null);
    setAuth(null);
    setUser(null);
  }, []);

  // restore the session on page load
  useEffect(() => {
    const saved = readToken();
    setAuth(saved, logout);
    if (!saved) {
      setReady(true);
      return;
    }
    api.me().then(setUser).catch(logout).finally(() => setReady(true));
  }, [logout]);

  const accept = useCallback((response: TokenResponse) => {
    writeToken(response.access_token);
    setAuth(response.access_token);
    setUser(response.user);
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    accept(await api.login(email, password));
  }, [accept]);

  const register = useCallback(async (name: string, email: string, password: string) => {
    accept(await api.register(name, email, password));
  }, [accept]);

  return (
    <AuthContext.Provider value={{ user, ready, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside <AuthProvider>");
  return value;
}
