import { Camera } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import api, { User } from "../api";
import { useAuth } from "../auth";

function goDash(nav: ReturnType<typeof useNavigate>, u: User) {
  nav(u.role === "admin" ? "/admin" : u.role === "photographer" ? "/dashboard" : "/conta");
}

export function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      const u = await login(email, password);
      goDash(nav, u);
    } catch (ex: any) {
      const detail = ex?.response?.data?.detail || "";
      if (String(detail).includes("Defina sua senha")) {
        nav(`/definir-senha?email=${encodeURIComponent(email)}`);
        return;
      }
      setErr("Credenciais invalidas");
    }
  };

  return (
    <AuthShell title="Entrar">
      <form onSubmit={submit} className="space-y-3">
        {err && <div className="rounded-xl bg-red-500/20 px-3 py-2 text-sm text-red-300">{err}</div>}
        <input className="input" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
        <input className="input" type="password" placeholder="Senha" value={password} onChange={(e) => setPassword(e.target.value)} />
        <button className="btn-primary w-full">Entrar</button>
      </form>
      <p className="mt-4 text-center text-sm text-white/50">
        Novo por aqui? <Link to="/cadastro" className="text-flame-400">Criar conta</Link>
      </p>
    </AuthShell>
  );
}

export function SetupPassword() {
  const nav = useNavigate();
  const [sp] = useSearchParams();
  const [email, setEmail] = useState(sp.get("email") || "al92252935@gmail.com");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [err, setErr] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    if (password !== confirm) {
      setErr("As senhas nao conferem");
      return;
    }
    try {
      const { data } = await api.post("/auth/setup-password", {
        email,
        password,
        name: name || undefined,
      });
      localStorage.setItem("fa_token", data.token);
      localStorage.setItem("fa_user", JSON.stringify(data.user));
      window.location.href = "/admin";
    } catch (ex: any) {
      setErr(ex?.response?.data?.detail || "Nao foi possivel definir a senha");
    }
  };

  return (
    <AuthShell title="Criar senha">
      <p className="mb-4 text-sm text-white/60">
        Conta admin: defina sua senha para acessar o painel.
      </p>
      <form onSubmit={submit} className="space-y-3">
        {err && <div className="rounded-xl bg-red-500/20 px-3 py-2 text-sm text-red-300">{err}</div>}
        <input className="input" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
        <input className="input" placeholder="Seu nome" value={name} onChange={(e) => setName(e.target.value)} />
        <input className="input" type="password" placeholder="Nova senha (min 6)" value={password} onChange={(e) => setPassword(e.target.value)} />
        <input className="input" type="password" placeholder="Confirmar senha" value={confirm} onChange={(e) => setConfirm(e.target.value)} />
        <button className="btn-primary w-full">Salvar senha e entrar</button>
      </form>
    </AuthShell>
  );
}

export function Register() {
  const { register } = useAuth();
  const nav = useNavigate();
  const [sp] = useSearchParams();
  const [role, setRole] = useState(sp.get("role") === "photographer" ? "photographer" : "buyer");
  const [form, setForm] = useState({ name: "", email: "", password: "", city: "", sport_focus: "" });
  const [err, setErr] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      const u = await register({ ...form, role });
      goDash(nav, u);
    } catch (ex: any) {
      setErr(ex?.response?.data?.detail || "Nao foi possivel cadastrar");
    }
  };

  return (
    <AuthShell title="Criar conta">
      <div className="mb-4 grid grid-cols-2 gap-2">
        <button type="button" className={role === "buyer" ? "btn-primary" : "btn-ghost"} onClick={() => setRole("buyer")}>
          Comprador
        </button>
        <button type="button" className={role === "photographer" ? "btn-primary" : "btn-ghost"} onClick={() => setRole("photographer")}>
          Fotografo
        </button>
      </div>
      <form onSubmit={submit} className="space-y-3">
        {err && <div className="rounded-xl bg-red-500/20 px-3 py-2 text-sm text-red-300">{err}</div>}
        <input className="input" placeholder="Nome" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
        <input className="input" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <input className="input" type="password" placeholder="Senha (min 6)" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <input className="input" placeholder="Cidade" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
        {role === "photographer" && (
          <input className="input" placeholder="Modalidade principal" value={form.sport_focus} onChange={(e) => setForm({ ...form, sport_focus: e.target.value })} />
        )}
        <button className="btn-primary w-full">Cadastrar</button>
      </form>
      <p className="mt-3 text-center text-sm text-white/50">
        Ja tem conta? <Link to="/login" className="text-flame-400">Entrar</Link>
      </p>
    </AuthShell>
  );
}

function AuthShell({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="mx-auto grid min-h-[70vh] max-w-md place-items-center px-4 py-16">
      <div className="w-full rounded-3xl border border-white/10 bg-ink-800 p-8">
        <div className="mb-6 flex items-center gap-2">
          <span className="grid h-9 w-9 place-items-center rounded-lg bg-flame-500">
            <Camera size={16} />
          </span>
          <div className="font-display text-3xl">{title.toUpperCase()}</div>
        </div>
        {children}
      </div>
    </div>
  );
}
