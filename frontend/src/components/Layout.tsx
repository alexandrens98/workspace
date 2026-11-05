import { Camera, Menu, Search, ShoppingBag, User as UserIcon, X } from "lucide-react";
import { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

export default function Layout() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const nav = useNavigate();

  const dash =
    user?.role === "admin"
      ? "/admin"
      : user?.role === "photographer"
        ? "/dashboard"
        : "/conta";

  return (
    <div className="min-h-screen bg-ink-950">
      <header className="sticky top-0 z-40 border-b border-white/10 bg-ink-950/80 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center gap-4 px-4 py-3">
          <Link to="/" className="flex items-center gap-2 shrink-0">
            <span className="grid h-9 w-9 place-items-center rounded-lg bg-flame-500">
              <Camera size={18} />
            </span>
            <span className="font-display text-2xl tracking-wide">
              FOTO<span className="text-flame-500">ARENA</span>
            </span>
          </Link>
          <form
            className="hidden flex-1 md:flex"
            onSubmit={(e) => {
              e.preventDefault();
              nav(`/explorar?q=${encodeURIComponent(q)}`);
            }}
          >
            <div className="relative w-full">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-white/40" size={16} />
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Buscar evento, time, modalidade, local..."
                className="w-full rounded-xl border border-white/10 bg-ink-800 py-2.5 pl-10 pr-4 text-sm outline-none focus:border-flame-500"
              />
            </div>
          </form>
          <nav className="hidden items-center gap-5 text-sm text-white/70 lg:flex">
            <NavLink to="/explorar" className="hover:text-white">
              Explorar
            </NavLink>
            <NavLink to="/fotografos" className="hover:text-white">
              Fotografos
            </NavLink>
            <NavLink to="/encontrar-me" className="hover:text-white">
              Encontre-me
            </NavLink>
            {!user && (
              <NavLink to="/para-fotografos" className="hover:text-white">
                Vender fotos
              </NavLink>
            )}
          </nav>
          <div className="ml-auto flex items-center gap-2">
            {user ? (
              <>
                <Link to={dash} className="btn-ghost !px-3 !py-2 text-xs">
                  <UserIcon size={14} /> {user.name.split(" ")[0]}
                </Link>
                <button onClick={logout} className="text-xs text-white/50 hover:text-white">
                  Sair
                </button>
              </>
            ) : (
              <>
                <Link to="/login" className="btn-ghost !py-2 text-xs">
                  Entrar
                </Link>
                <Link to="/cadastro" className="btn-primary !py-2 text-xs">
                  Cadastrar
                </Link>
              </>
            )}
            <button className="lg:hidden" onClick={() => setOpen((v) => !v)}>
              {open ? <X /> : <Menu />}
            </button>
          </div>
        </div>
        {open && (
          <div className="space-y-2 border-t border-white/10 px-4 py-3 lg:hidden">
            {["/explorar", "/fotografos", "/encontrar-me", ...(!user ? ["/para-fotografos"] : [])].map((p) => (
              <Link
                key={p}
                to={p}
                onClick={() => setOpen(false)}
                className="block py-2 text-sm text-white/80"
              >
                {{
                  "/explorar": "Explorar",
                  "/fotografos": "Fotografos",
                  "/encontrar-me": "Encontre-me",
                  "/para-fotografos": "Vender fotos",
                }[p]}
              </Link>
            ))}
          </div>
        )}
      </header>
      <Outlet />
      <footer className="mt-20 border-t border-white/10 bg-ink-900">
        <div className="mx-auto grid max-w-7xl gap-8 px-4 py-12 md:grid-cols-4">
          <div>
            <div className="font-display text-2xl">
              FOTO<span className="text-flame-500">ARENA</span>
            </div>
            <p className="mt-3 text-sm text-white/50">
              O marketplace de fotos esportivas do Brasil. Conectamos fotografos a atletas, pais e
              clubes.
            </p>
          </div>
          <div className="text-sm text-white/60">
            <div className="mb-3 font-semibold text-white">Marketplace</div>
            <Link to="/explorar" className="block py-1">
              Explorar galerias
            </Link>
            <Link to="/fotografos" className="block py-1">
              Fotografos
            </Link>
            <Link to="/encontrar-me" className="block py-1">
              Busca por selfie
            </Link>
          </div>
          <div className="text-sm text-white/60">
            <div className="mb-3 font-semibold text-white">Fotografos</div>
            {!user && (
              <>
                <Link to="/para-fotografos" className="block py-1">
                  Venda suas fotos
                </Link>
                <Link to="/cadastro?role=photographer" className="block py-1">
                  Criar conta
                </Link>
              </>
            )}
            <p className="py-1">Comissao 20% · Voce fica com 80%</p>
          </div>
          <div className="text-sm text-white/60">
            <div className="mb-3 font-semibold text-white">Pagamentos</div>
            <p className="flex items-center gap-2 py-1">
              <ShoppingBag size={14} /> Pix, cartao e Mercado Pago
            </p>
            <p>Marca d'agua automatica · Download apos pagamento</p>
          </div>
        </div>
        <div className="border-t border-white/10 py-4 text-center text-xs text-white/40">
          © {new Date().getFullYear()} FotoArena. Todos os direitos reservados.
        </div>
      </footer>
    </div>
  );
}
