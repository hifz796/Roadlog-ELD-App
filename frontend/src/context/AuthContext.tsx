import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import { api, setTokens, clearTokens, extractErrorMessage } from "../lib/api";
import type { User } from "../lib/types";

interface SignupPayload {
  username: string;
  email: string;
  password: string;
  first_name?: string;
  last_name?: string;
}

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  loginWithGoogle: (credential: string) => Promise<void>;
  signup: (payload: SignupPayload) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  async function fetchMe() {
    try {
      const { data } = await api.get<User>("/auth/me/");
      setUser(data);
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const hasToken = !!localStorage.getItem("access_token");
    if (hasToken) fetchMe();
    else setLoading(false);
  }, []);

  async function login(username: string, password: string) {
    try {
      const { data } = await api.post("/auth/login/", { username, password });
      setTokens(data.access, data.refresh);
      setUser(data.user);
    } catch (err) {
      throw new Error(extractErrorMessage(err));
    }
  }

  async function loginWithGoogle(credential: string) {
    try {
      const { data } = await api.post("/auth/google/", { credential });
      setTokens(data.access, data.refresh);
      setUser(data.user);
    } catch (err) {
      throw new Error(extractErrorMessage(err));
    }
  }

  async function signup(payload: SignupPayload) {
    try {
      await api.post("/auth/signup/", { ...payload, role: "driver" });
      await login(payload.username, payload.password);
    } catch (err) {
      throw new Error(extractErrorMessage(err));
    }
  }

  function logout() {
    clearTokens();
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, loginWithGoogle, signup, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
