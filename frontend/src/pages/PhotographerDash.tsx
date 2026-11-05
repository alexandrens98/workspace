import { ImagePlus, Upload } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import api from "../api";
import { useAuth } from "../auth";

const SPORTS = ["Futebol", "Futsal", "Volei", "Basquete", "Tenis", "Corrida", "Natacao", "Ciclismo", "Jiu-Jitsu", "Surf", "Outro"];

export default function PhotographerDash() {
  const { user } = useAuth();
  const [tab, setTab] = useState("galerias");
  const [galleries, setGalleries] = useState<any[]>([]);
  const [photos, setPhotos] = useState<any[]>([]);
  const [earnings, setEarnings] = useState<any>(null);
  const [msg, setMsg] = useState("");

  const load = () => {
    api.get("/galleries/mine/list").then(async (r) => {
      setGalleries(r.data.items);
      const lists = await Promise.all(
        r.data.items.map((g: any) => api.get(`/galleries/${g.slug}`).then((x) => x.data.photos || []))
      );
      setPhotos(lists.flat());
    });
    api.get("/orders/earnings").then((r) => setEarnings(r.data));
  };

  useEffect(() => {
    if (user?.role === "photographer" || user?.role === "admin") load();
  }, [user]);

  if (!user) return <Navigate to="/login" />;
  if (user.role !== "photographer" && user.role !== "admin") return <Navigate to="/conta" />;

  return (
    <div className="mx-auto max-w-7xl px-4 py-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-5xl">DASHBOARD</h1>
          <p className="text-white/50">
            Ola, {user.name}
            {!user.is_verified && " · aguardando aprovacao da equipe"}
          </p>
        </div>
        <div className="flex gap-3">
          <div className="rounded-2xl border border-white/10 bg-ink-800 px-5 py-3">
            <div className="text-xs text-white/50">Ganhos (80%)</div>
            <div className="font-display text-2xl text-mint-400">
              R$ {Number(earnings?.total || 0).toFixed(2).replace(".", ",")}
            </div>
          </div>
          <div className="rounded-2xl border border-white/10 bg-ink-800 px-5 py-3">
            <div className="text-xs text-white/50">Vendas</div>
            <div className="font-display text-2xl">{earnings?.sales || 0}</div>
          </div>
        </div>
      </div>

      <div className="mt-6 flex gap-2">
        {["galerias", "fotos", "upload", "ganhos"].map((t) => (
          <button key={t} className={tab === t ? "btn-primary !py-2" : "btn-ghost !py-2"} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </div>

      {tab === "galerias" && (
        <div className="mt-6 grid gap-4 md:grid-cols-2">
          {galleries.map((g) => (
            <div key={g.id} className="card p-4">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <Link to={`/galeria/${g.slug}`} className="font-semibold hover:text-flame-400">
                    {g.title}
                  </Link>
                  <div className="text-xs text-white/50">
                    {g.sport} · {g.photo_count} fotos · R$ {g.price}
                  </div>
                </div>
                <button
                  className="text-xs text-red-400"
                  onClick={async () => {
                    if (!confirm("Excluir esta galeria e todas as fotos?")) return;
                    await api.delete(`/galleries/${g.id}`);
                    load();
                  }}
                >
                  excluir
                </button>
              </div>
            </div>
          ))}
          {galleries.length === 0 && <p className="text-white/40">Nenhuma galeria ainda. Crie no upload.</p>}
        </div>
      )}

      {tab === "fotos" && (
        <div className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-5">
          {photos.map((p) => (
            <div key={p.id} className="card">
              <img src={p.thumb_url} className="aspect-[4/3] w-full object-cover" />
              <button
                className="w-full py-2 text-xs text-red-400"
                onClick={async () => {
                  if (!confirm("Excluir esta foto?")) return;
                  await api.delete(`/photos/${p.id}`);
                  load();
                }}
              >
                excluir
              </button>
            </div>
          ))}
          {photos.length === 0 && <p className="col-span-full text-white/40">Nenhuma foto enviada.</p>}
        </div>
      )}

      {tab === "upload" && <UploadPanel onDone={() => { load(); setTab("galerias"); }} />}

      {tab === "ganhos" && (
        <div className="mt-6 space-y-3">
          <PixBox />
          <p className="text-sm text-white/50">
            Voce recebe 80% de cada venda. A plataforma retém 20% como comissao. O valor cai na conta
            Mercado Pago da FotoArena e e repassado via Pix.
          </p>
          {(earnings?.recent || []).map((r: any) => (
            <div key={r.id} className="flex items-center gap-3 rounded-xl border border-white/10 bg-ink-800 p-3">
              {r.thumb_url && <img src={r.thumb_url} className="h-12 w-16 rounded object-cover" />}
              <div className="flex-1 text-sm">{r.filename}</div>
              <div className="text-xs text-white/40">{r.payout_status === "paid" ? "repassado" : "a receber"}</div>
              <div className="text-mint-400">R$ {Number(r.photographer_amount).toFixed(2)}</div>
            </div>
          ))}
        </div>
      )}

      {msg && <p className="mt-4 text-mint-400">{msg}</p>}
    </div>
  );
}

function PixBox() {
  const { user, refresh } = useAuth();
  const [pix, setPix] = useState(user?.pix_key || "");
  const [ok, setOk] = useState("");
  return (
    <form
      className="flex flex-wrap gap-2 rounded-2xl border border-white/10 bg-ink-800 p-4"
      onSubmit={async (e) => {
        e.preventDefault();
        await api.patch("/auth/me", { pix_key: pix });
        await refresh();
        setOk("Chave Pix salva para recebimento.");
      }}
    >
      <input className="input max-w-md" placeholder="Sua chave Pix para recebimento" value={pix} onChange={(e) => setPix(e.target.value)} />
      <button className="btn-primary !py-2">Salvar Pix</button>
      {ok && <span className="text-sm text-mint-400">{ok}</span>}
    </form>
  );
}

function UploadPanel({ onDone }: { onDone: () => void }) {
  const [form, setForm] = useState({
    title: "",
    description: "",
    sport: "Futebol",
    event_name: "",
    team: "",
    location: "",
    event_date: new Date().toISOString().slice(0, 10),
    price: "19.90",
  });
  const [files, setFiles] = useState<FileList | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErr("");
    try {
      const { data } = await api.post("/galleries", { ...form, price: Number(form.price) });
      if (files && files.length) {
        const fd = new FormData();
        fd.append("gallery_id", data.id);
        Array.from(files).forEach((f) => fd.append("files", f));
        await api.post("/photos/upload", fd);
      }
      onDone();
    } catch (ex: any) {
      setErr(ex?.response?.data?.detail || "Falha ao publicar");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} className="mt-6 grid gap-3 rounded-2xl border border-white/10 bg-ink-800 p-6 md:grid-cols-2">
      {err && <div className="md:col-span-2 text-sm text-red-300">{err}</div>}
      <input className="input" placeholder="Titulo da galeria" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
      <input className="input" placeholder="Nome do evento" value={form.event_name} onChange={(e) => setForm({ ...form, event_name: e.target.value })} />
      <select className="input" value={form.sport} onChange={(e) => setForm({ ...form, sport: e.target.value })}>
        {SPORTS.map((s) => (
          <option key={s}>{s}</option>
        ))}
      </select>
      <input className="input" placeholder="Equipe" value={form.team} onChange={(e) => setForm({ ...form, team: e.target.value })} />
      <input className="input" placeholder="Local" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
      <input className="input" type="date" value={form.event_date} onChange={(e) => setForm({ ...form, event_date: e.target.value })} />
      <input className="input" placeholder="Preco por foto" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} />
      <textarea className="input md:col-span-2" placeholder="Descricao" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
      <label className="md:col-span-2 flex cursor-pointer items-center gap-3 rounded-xl border border-dashed border-white/20 p-4">
        <Upload /> Selecionar fotos (marca d'agua automatica na previa)
        <input type="file" accept="image/*" multiple hidden onChange={(e) => setFiles(e.target.files)} />
      </label>
      <button className="btn-primary md:col-span-2" disabled={busy}>
        <ImagePlus size={16} /> {busy ? "Publicando..." : "Criar galeria e enviar"}
      </button>
    </form>
  );
}
