import { Download, Heart } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import api, { Photo } from "../api";
import { useAuth } from "../auth";

export default function BuyerDash() {
  const { user } = useAuth();
  const [tab, setTab] = useState("compras");
  const [purchases, setPurchases] = useState<Photo[]>([]);
  const [favs, setFavs] = useState<Photo[]>([]);

  useEffect(() => {
    if (!user) return;
    api.get("/orders/purchases").then((r) => setPurchases(r.data.items));
    api.get("/photos/favorites/mine").then((r) => setFavs(r.data.items));
  }, [user]);

  if (!user) return <Navigate to="/login" />;

  const list = tab === "compras" ? purchases : favs;

  return (
    <div className="mx-auto max-w-7xl px-4 py-10">
      <h1 className="font-display text-5xl">MINHA CONTA</h1>
      <p className="text-white/50">{user.email}</p>
      <div className="mt-6 flex gap-2">
        <button className={tab === "compras" ? "btn-primary !py-2" : "btn-ghost !py-2"} onClick={() => setTab("compras")}>
          Compras
        </button>
        <button className={tab === "favs" ? "btn-primary !py-2" : "btn-ghost !py-2"} onClick={() => setTab("favs")}>
          Favoritos
        </button>
      </div>
      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {list.map((p) => (
          <div key={p.id} className="card">
            <img src={p.thumb_url || p.preview_url} className="aspect-[4/3] w-full object-cover" />
            <div className="flex items-center justify-between p-3 text-sm">
              <span className="truncate">{p.filename}</span>
              {tab === "compras" ? (
                <button
                  className="btn-ghost !px-3 !py-1"
                  onClick={async () => {
                    const token = localStorage.getItem("fa_token");
                    const res = await fetch(`/api/photos/${p.id}/download`, {
                      headers: { Authorization: `Bearer ${token}` },
                    });
                    const blob = await res.blob();
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement("a");
                    a.href = url;
                    a.download = p.filename || "fotoarena.jpg";
                    a.click();
                  }}
                >
                  <Download size={14} />
                </button>
              ) : (
                <Heart size={14} className="text-flame-400" />
              )}
            </div>
          </div>
        ))}
      </div>
      {list.length === 0 && (
        <p className="mt-10 text-white/40">
          Nada por aqui. <Link to="/explorar" className="text-flame-400">Explorar galerias</Link>
        </p>
      )}
    </div>
  );
}
