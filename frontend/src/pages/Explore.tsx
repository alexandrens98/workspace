import { Filter } from "lucide-react";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import api, { Gallery } from "../api";
import { GalleryCard } from "./Home";

const SPORTS = [
  "Futebol",
  "Futsal",
  "Volei",
  "Basquete",
  "Tenis",
  "Corrida",
  "Natacao",
  "Ciclismo",
  "Jiu-Jitsu",
  "Boxe",
  "Surf",
  "Skate",
];

export default function Explore() {
  const [sp, setSp] = useSearchParams();
  const [items, setItems] = useState<Gallery[]>([]);
  const [total, setTotal] = useState(0);
  const q = sp.get("q") || "";
  const sport = sp.get("sport") || "";
  const team = sp.get("team") || "";
  const location = sp.get("location") || "";
  const date_from = sp.get("date_from") || "";

  useEffect(() => {
    api
      .get("/galleries", { params: { q, sport, team, location, date_from, limit: 16 } })
      .then((r) => {
        setItems(r.data.items);
        setTotal(r.data.total);
      });
  }, [q, sport, team, location, date_from]);

  const set = (k: string, v: string) => {
    const n = new URLSearchParams(sp);
    if (v) n.set(k, v);
    else n.delete(k);
    setSp(n);
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-10">
      <h1 className="font-display text-5xl">EXPLORAR</h1>
      <p className="mt-2 text-white/50">{total} galerias encontradas</p>
      <div className="mt-6 grid gap-3 rounded-2xl border border-white/10 bg-ink-800 p-4 md:grid-cols-5">
        <input className="input" placeholder="Evento" defaultValue={q} onBlur={(e) => set("q", e.target.value)} />
        <select className="input" value={sport} onChange={(e) => set("sport", e.target.value)}>
          <option value="">Modalidade</option>
          {SPORTS.map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
        <input className="input" placeholder="Equipe" defaultValue={team} onBlur={(e) => set("team", e.target.value)} />
        <input
          className="input"
          placeholder="Local"
          defaultValue={location}
          onBlur={(e) => set("location", e.target.value)}
        />
        <input className="input" type="date" value={date_from} onChange={(e) => set("date_from", e.target.value)} />
      </div>
      <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {items.map((g) => (
          <GalleryCard key={g.id} g={g} />
        ))}
      </div>
      {items.length === 0 && (
        <div className="py-20 text-center text-white/40">
          <Filter className="mx-auto mb-3" /> Nenhuma galeria a venda. Fotografos ainda nao publicaram.
        </div>
      )}
    </div>
  );
}
