import { Star } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../api";

export default function Photographers() {
  const [items, setItems] = useState<any[]>([]);
  const [q, setQ] = useState("");

  useEffect(() => {
    api.get("/photographers", { params: { q } }).then((r) => setItems(r.data.items));
  }, [q]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-10">
      <h1 className="font-display text-5xl">FOTOGRAFOS</h1>
      <input className="input mt-6 max-w-md" placeholder="Buscar por nome ou cidade" value={q} onChange={(e) => setQ(e.target.value)} />
      <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {items.map((p) => (
          <Link key={p.id} to={`/fotografo/${p.slug}`} className="card p-5">
            <div className="aspect-square overflow-hidden rounded-2xl bg-ink-700">
              {p.avatar ? <img src={p.avatar} className="h-full w-full object-cover" /> : null}
            </div>
            <div className="mt-4 font-semibold">{p.name}</div>
            <div className="text-xs text-white/50">
              {p.city} · {p.sport_focus}
            </div>
            <div className="mt-2 flex items-center gap-1 text-sm text-mint-400">
              <Star size={14} /> {p.rating} ({p.review_count})
            </div>
            <p className="mt-2 line-clamp-2 text-sm text-white/50">{p.bio}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}

export function PhotographerProfile() {
  const { slug } = useParams();
  const [p, setP] = useState<any>(null);
  useEffect(() => {
    api.get(`/photographers/${slug}`).then((r) => setP(r.data));
  }, [slug]);
  if (!p) return <div className="p-20 text-center text-white/40">Carregando...</div>;
  return (
    <div className="mx-auto max-w-7xl px-4 py-10">
      <div className="flex flex-wrap items-center gap-6">
        <div className="h-28 w-28 overflow-hidden rounded-3xl bg-ink-700">
          {p.avatar && <img src={p.avatar} className="h-full w-full object-cover" />}
        </div>
        <div>
          <h1 className="font-display text-5xl">{p.name}</h1>
          <p className="text-white/60">
            {p.city} · {p.sport_focus} · {p.instagram}
          </p>
          <p className="mt-2 max-w-xl text-white/70">{p.bio}</p>
        </div>
      </div>
      <h2 className="mt-10 font-display text-3xl">PORTFOLIO</h2>
      <div className="mt-4 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {p.galleries?.map((g: any) => (
          <Link key={g.id} to={`/galeria/${g.slug}`} className="card">
            <div className="aspect-[16/9] overflow-hidden">
              <img src={g.cover_url} className="h-full w-full object-cover" />
            </div>
            <div className="p-4">
              <div className="font-semibold">{g.title}</div>
              <div className="text-xs text-white/50">{g.photo_count} fotos</div>
            </div>
          </Link>
        ))}
      </div>
      <h2 className="mt-10 font-display text-3xl">AVALIACOES</h2>
      <div className="mt-4 space-y-3">
        {p.reviews?.map((r: any) => (
          <div key={r.id} className="rounded-2xl border border-white/10 bg-ink-800 p-4">
            <div className="text-sm font-semibold">
              {r.buyer_name} · {r.rating}/5
            </div>
            <p className="text-sm text-white/60">{r.comment}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
