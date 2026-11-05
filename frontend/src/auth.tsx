import { createContext, useContext, useEffect, useState } from "react";
import api, { User } from "./api";

type AuthCtx = {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: Record<string, string>) => Promise<User>;
  logout: () => void;
  refresh: () => Promise<void>;
};

const Ctx = createContext<AuthCtx>(null);

function apply(token: string, user: User) {
  localStorage.setItem("fa_token", token);
  localStorage.setItem("fa_user", JSON.stringify(user));
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const raw = localStorage.getItem("fa_user");
    const token = localStorage.getItem("fa_token");
    if (raw && token) {
      try {
        setUser(JSON.parse(raw));
      } catch {
        /* ignore */
      }
      api
        .get("/auth/me")
        .then((r) => {
          setUser(r.data);
          localStorage.setItem("fa_user", JSON.stringify(r.data));
        })
        .catch(() => {
          localStorage.removeItem("fa_token");
          localStorage.removeItem("fa_user");
          setUser(null);
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = async (email: string, password: string) => {
    const { data } = await api.post("/auth/login", { email, password });
    apply(data.token, data.user);
    setUser(data.user);
    return data.user as User;
  };

  const register = async (payload: Record<string, string>) => {
    const { data } = await api.post("/auth/register", payload);
    apply(data.token, data.user);
    setUser(data.user);
    return data.user as User;
  };

  const logout = () => {
    localStorage.removeItem("fa_token");
    localStorage.removeItem("fa_user");
    setUser(null);
  };

  const refresh = async () => {
    const { data } = await api.get("/auth/me");
    setUser(data);
    localStorage.setItem("fa_user", JSON.stringify(data));
  };

  return (
    <Ctx.Provider value={{ user, loading, login, register, logout, refresh }}>
      {children}
    </Ctx.Provider>
  );
}

export function useAuth() {
  return useContext(Ctx);
}
