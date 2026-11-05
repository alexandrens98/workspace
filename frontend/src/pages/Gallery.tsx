import { Heart, MapPin, ShoppingCart, User } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import api, { Gallery as G, Photo } from "../api";
import { useAuth } from "../auth";

export default function GalleryPage() {
  const { slug } = useParams();
  const { user } = useAuth();
  const nav = useNavigate();
  const [g, setG] = useState<G | null>(null);
  const [cart, setCart] = useState<string[]>([]);
  const [active, setActive] = useState<Photo | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [payUrl, setPayUrl] = useState("");

  useEffect(() => {
    api.get(`/galleries/${slug}`).then((r) => setG(r.data));
  }, [slug]);

  if (!g) return <div className="p-20 text-center text-white/40">Carregando...</div>;

  const toggle = (id: string) =>
    setCart((c) => (c.includes(id) ? c.filter((x) => x !== id) : [...c, id]));

  const checkout = async () => {
    if (!user) return nav("/login");
    if (!cart.length) return;
    setBusy(true);
    setErr("");
    try {
      const { data } = await api.post("/orders/checkout", { photo_ids: cart });
      if (data.demo) {
        await api.post(`/orders/confirm/${data.order_id}`);
        nav("/conta?tab=compras");
        return;
      }
      if (!data.init_point) {
        setErr("Mercado Pago nao devolveu o link de pagamento.");
        return;
      }
      setPayUrl(data.init_point);
      const w = window.open(data.init_point, "_blank", "noopener,noreferrer");
      if (!w) {
        setErr("O preview bloqueou o redirecionamento. Abra o Mercado Pago pelo botao ao lado.");
      }
    } catch (ex: any) {
      setErr(ex?.response?.data?.detail || "Falha ao iniciar o pagamento no Mercado Pago");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="text-sm text-flame-400">{g.sport}</div>
          <h1 className="font-display text-5xl">{g.title}</h1>
          <p className="mt-2 text-white/60">
            {g.event_name} · {g.team} · <MapPin size={12} className="inline" /> {g.location}
          </p>
        </div>
        {g.photographer && (
          <Link to={`/fotografo/${g.photographer.slug}`} className="flex items-center gap-3 rounded-2xl border border-white/10 bg-ink-800 px-4 py-3">
            <div className="grid h-10 w-10 place-items-center overflow-hidden rounded-full bg-ink-700">
              {g.photographer.avatar ? (
                <img src={g.photographer.avatar} className="h-full w-full object-cover" />
              ) : (
                <User size={16} />
              )}
            </div>
            <div>
              <div className="text-sm font-semibold">{g.photographer.name}</div>
              <div className="text-xs text-white/50">{g.photographer.city}</div>
            </div>
          </Link>
        )}
      </div>

      <div className="masonry mt-8 photo-protect" onContextMenu={(e) => e.preventDefault()}>
        {(g.photos || []).map((p) => (
          <button
            key={p.id}
            className="masonry-item relative overflow-hidden rounded-xl"
            onClick={() => setActive(p)}
          >
            <img src={p.preview_url} alt="" className="w-full" draggable={false} />
            <span
              className={`absolute right-2 top-2 rounded-full px-2 py-1 text-[10px] font-bold ${
                cart.includes(p.id) ? "bg-mint-500 text-ink-950" : "bg-black/70"
              }`}
            >
              R$ {Number(p.price).toFixed(2).replace(".", ",")}
            </span>
          </button>
        ))}
      </div>

      {active && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-black/80 p-4" onClick={() => setActive(null)}>
          <div className="max-h-[90vh] max-w-5xl overflow-auto rounded-2xl bg-ink-800 p-4" onClick={(e) => e.stopPropagation()}>
            <div className="photo-protect" onContextMenu={(e) => e.preventDefault()}>
              <img src={active.preview_url} className="max-h-[70vh] w-full rounded-xl object-contain" draggable={false} />
            </div>
            <div className="mt-4 flex items-center justify-between">
              <div>
                <div className="text-sm text-white/50">Pre-visualizacao com marca d'agua</div>
                <div className="font-semibold">R$ {Number(active.price).toFixed(2).replace(".", ",")}</div>
              </div>
              <div className="flex gap-2">
                <button
                  className="btn-ghost"
                  onClick={async () => {
                    if (!user) return nav("/login");
                    await api.post(`/photos/${active.id}/favorite`);
                  }}
                >
                  <Heart size={16} />
                </button>
                <button className="btn-primary" onClick={() => toggle(active.id)}>
                  {cart.includes(active.id) ? "Remover" : "Adicionar"}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {cart.length > 0 && (
        <div className="fixed bottom-6 left-1/2 z-40 flex -translate-x-1/2 items-center gap-4 rounded-2xl border border-white/10 bg-ink-800 px-5 py-3 shadow-glow">
          <ShoppingCart size={18} />
          <span>{cart.length} foto(s)</span>
          <button className="btn-primary !py-2" disabled={busy} onClick={checkout}>
            {busy ? "Abrindo Mercado Pago..." : "Comprar com Mercado Pago"}
          </button>
          {payUrl && (
            <a className="btn-ghost !py-2 text-xs" href={payUrl} target="_blank" rel="noreferrer">
              Abrir checkout
            </a>
          )}
          {err && <span className="max-w-xs text-xs text-red-300">{err}</span>}
        </div>
      )}
    </div>
  );
}
