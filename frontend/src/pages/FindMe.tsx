import { ScanFace } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api, { Photo } from "../api";
import { useAuth } from "../auth";

export default function FindMe() {
  const { user } = useAuth();
  const nav = useNavigate();
  const [items, setItems] = useState<Photo[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [preview, setPreview] = useState("");

  const onFile = async (file: File) => {
    if (!user) return nav("/login");
    setErr("");
    setBusy(true);
    setPreview(URL.createObjectURL(file));
    const fd = new FormData();
    fd.append("file", file);
    try {
      const { data } = await api.post("/face/search", fd);
      setItems(data.items);
      if (!data.items.length) setErr("Nenhuma foto correspondente. Tente outra selfie, de frente e bem iluminada.");
    } catch (e: any) {
      setErr(e?.response?.data?.detail || "Falha no reconhecimento");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-10">
      <h1 className="font-display text-5xl">ENCONTRE-ME</h1>
      <p className="mt-3 max-w-2xl text-white/60">
        Envie uma selfie. A IA compara seu rosto com as fotos dos eventos e mostra onde voce aparece.
        Funcionalidade opcional e privacidade: o vetor facial nao e compartilhado publicamente.
      </p>
      <label className="mt-8 flex cursor-pointer flex-col items-center justify-center rounded-3xl border border-dashed border-white/20 bg-ink-800 p-12">
        <ScanFace className="mb-3 text-flame-400" size={40} />
        <div className="font-semibold">Enviar selfie</div>
        <div className="text-sm text-white/50">JPG ou PNG · rosto de frente</div>
        <input
          type="file"
          accept="image/*"
          hidden
          onChange={(e) => e.target.files?.[0] && onFile(e.target.files[0])}
        />
      </label>
      {preview && <img src={preview} className="mt-4 h-32 w-32 rounded-2xl object-cover" />}
      {busy && <p className="mt-4 text-mint-400">Analisando rostos...</p>}
      {err && <p className="mt-4 text-sm text-red-300">{err}</p>}
      <div className="masonry mt-8">
        {items.map((p) => (
          <Link key={p.id} to={`/galeria/${p.gallery_slug}`} className="masonry-item card">
            <img src={p.preview_url} className="w-full" />
            <div className="p-3 text-xs">
              {p.gallery_title} · match {(p.match_score * 100).toFixed(0)}%
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}

export function ForPhotographers() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-16">
      <h1 className="font-display text-6xl">VENDA SUAS FOTOS ESPORTIVAS</h1>
      <p className="mt-4 text-lg text-white/60">
        Publique galerias por evento, proteja as imagens com marca d'agua e receba 80% de cada venda
        via Mercado Pago.
      </p>
      <div className="mt-10 grid gap-4 md:grid-cols-3">
        {[
          ["1. Cadastre-se", "Crie o perfil de fotografo. A equipe aprova para garantir qualidade."],
          ["2. Publique galerias", "Upload em lote e preco por foto."],
          ["3. Receba 80%", "Pix e cartao. Relatorio de ganhos no dashboard."],
        ].map(([t, d]) => (
          <div key={t} className="rounded-2xl border border-white/10 bg-ink-800 p-6">
            <div className="font-display text-2xl">{t}</div>
            <p className="mt-2 text-sm text-white/50">{d}</p>
          </div>
        ))}
      </div>
      <Link to="/cadastro?role=photographer" className="btn-primary mt-10 inline-flex">
        Criar conta de fotografo
      </Link>
    </div>
  );
}

export function CheckoutReturn() {
  const { user } = useAuth();
  const nav = useNavigate();
  const params = new URLSearchParams(window.location.search);
  const order = params.get("external_reference");
  const status = params.get("status") || params.get("collection_status") || "";
  const paymentId = params.get("payment_id") || params.get("collection_id") || "";
  const failed = ["failure", "rejected", "null"].includes(status);
  const [msg, setMsg] = useState(failed ? "O pagamento nao foi concluido." : "Confirmando pagamento...");
  const [ok, setOk] = useState(!failed);

  useEffect(() => {
    if (failed || !order || !user) {
      if (!failed && !user) setMsg("Entre na sua conta para liberar o download.");
      return;
    }
    api
      .post(`/orders/confirm/${order}`, { payment_id: paymentId || undefined })
      .then(() => {
        setOk(true);
        setMsg("Pagamento confirmado. Suas fotos estao liberadas.");
      })
      .catch((ex: any) => {
        setOk(false);
        setMsg(ex?.response?.data?.detail || "Aguardando confirmacao do Mercado Pago. Atualize em instantes.");
      });
  }, [user, order, paymentId, failed]);

  return (
    <div className="mx-auto max-w-lg px-4 py-24 text-center">
      <h1 className="font-display text-5xl">{ok ? "PAGAMENTO RECEBIDO" : "PAGAMENTO PENDENTE"}</h1>
      <p className="mt-3 text-white/60">{msg}</p>
      <button
        className="btn-primary mt-8"
        onClick={() => nav(user?.role === "photographer" ? "/dashboard" : "/conta?tab=compras")}
      >
        Ir para minhas compras
      </button>
    </div>
  );
}
