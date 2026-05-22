import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { api, getToken, setToken } from "./api";
import type { User } from "./types";

interface AuthState {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string, mfaCode?: string) => Promise<{ mfaRequired: boolean }>;
  logout: () => void;
}

const AuthContext = createContext<AuthState | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      if (getToken()) {
        try {
          setUser(await api.get<User>("/api/auth/me"));
        } catch {
          setToken(null);
        }
      }
      setLoading(false);
    })();
  }, []);

  async function login(email: string, password: string, mfaCode?: string) {
    const res = await api.post<{
      access_token: string;
      mfa_required: boolean;
      user: User;
    }>("/api/auth/login", { email, password, mfa_code: mfaCode });
    if (res.mfa_required) return { mfaRequired: true };
    setToken(res.access_token);
    setUser(res.user);
    return { mfaRequired: false };
  }

  function logout() {
    api.post("/api/auth/logout").catch(() => undefined);
    setToken(null);
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}

export const isBuyerSide = (role?: string) =>
  !!role && ["ADMIN", "ECM", "BUYER_REP", "IO", "IE"].includes(role);
