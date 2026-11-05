import { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import api from "../api";
import { useAuth } from "../auth";

export default function Admin() {
  const { user } = useAuth();
  const [stats, setStats] = useState<any>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [photos, setPhotos] = useState<any[]>([]);
  const [finance, setFinance] = useState<any[]>([]);
  const [payouts, setPayouts] = useState<any[]>([]);
  const [mp, setMp] = useState<any>(null);
  const [tab, setTab] = useState("mercadopago");
  const [form, setForm] = useState({ mp_access_token: "", mp_public_key: "", mp_collector_email: "" });
  const [photoForm, setPhotoForm] = useState({ name: "", email: "", password: "", city: "", sport_focus: "" });
  const [editId, setEditId] = useState("");
  const [editForm, setEditForm] = useState({ status: "pending", total: "", photographer_amount: "", platform_amount: "" });
  const [msg, setMsg] = useState("");

  const load = () => {
    api.get("/admin/stats").then((r) => setStats(r.data));
    api.get("/admin/users").then((r) => setUsers(r.data.items));
    api.get("/admin/photos").then((r) => setPhotos(r.data.items));
    api.get("/admin/finance").then((r) => setFinance(r.data.items));
    api.get("/admin/payouts").then((r) => setPayouts(r.data.items));
    api.get("/admin/mercadopago").then((r) => {
      setMp(r.data);
      setForm({
        mp_access_token: "",
        mp_public_key: r.data.mp_public_key || "",
        mp_collector_email: r.data.mp_collector_email || "",
      });
    });
  };

  useEffect(() => {
    if (user?.role === "admin") load();
  }, [user]);

  if (!user) return <Navigate to="/login" />;
  if (user.role !== "admin") return <Navigate to="/" />;

  const saveMp = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    const { data } = await api.post("/admin/mercadopago", form);
    setMp(data);
    setMsg(data.connected ? "Conta Mercado Pago conectada. As vendas caem nesta conta." : "Token invalido. Cole o Access Token de Producao.");
    load();
  };

  const createPhotographer = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    try {
      await api.post("/admin/photographers", photoForm);
      setPhotoForm({ name: "", email: "", password: "", city: "", sport_focus: "" });
      setMsg("Fotografo criado e aprovado.");
      load();
    } catch (ex: any) {
      setMsg(ex?.response?.data?.detail || "Nao foi possivel criar");
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-10">
      <h1 className="font-display text-5xl">ADMIN</h1>
      <div className="mt-6 grid gap-3 sm:grid-cols-5">
        {[
          ["Usuarios", stats?.users],
          ["Fotografos pendentes", stats?.pending_photographers],
          ["GMV", `R$ ${Number(stats?.gmv || 0).toFixed(2)}`],
          ["Sua comissao 20%", `R$ ${Number(stats?.platform_revenue || 0).toFixed(2)}`],
          ["A pagar fotografos", `R$ ${Number(stats?.photographer_due || 0).toFixed(2)}`],
        ].map(([l, v]) => (
          <div key={String(l)} className="rounded-2xl border border-white/10 bg-ink-800 p-4">
            <div className="text-xs text-white/50">{l}</div>
            <div className="font-display text-2xl">{v ?? "-"}</div>
          </div>
        ))}
      </div>
      <div className="mt-6 flex flex-wrap gap-2">
        {["mercadopago", "repasses", "users", "fotos", "financeiro"].map((t) => (
          <button key={t} className={tab === t ? "btn-primary !py-2" : "btn-ghost !py-2"} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </div>

      {tab === "mercadopago" && (
        <form onSubmit={saveMp} className="mt-6 max-w-2xl space-y-3 rounded-3xl border border-white/10 bg-ink-800 p-6">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-3xl">MERCADO PAGO</h2>
            <span className={`chip ${mp?.connected ? "text-mint-400" : "text-flame-400"}`}>
              {mp?.connected ? `conectado · ${mp.mode}` : "desconectado"}
            </span>
          </div>
          <p className="text-sm text-white/60">
            O comprador paga na sua conta. FotoArena retém 20% de comissão. Os 80% ficam como saldo a
            repassar ao fotógrafo (Pix).
          </p>
          <ol className="list-decimal space-y-1 pl-5 text-sm text-white/50">
            <li>Acesse https://www.mercadopago.com.br/developers/panel/app</li>
            <li>Crie uma aplicacao e copie Access Token e Public Key de Producao</li>
            <li>Cole abaixo e salve. Checkout deixa o modo demo e abre o Mercado Pago real</li>
          </ol>
          {mp?.mp_access_token_masked && (
            <p className="text-xs text-mint-400">Token atual: {mp.mp_access_token_masked}</p>
          )}
          <input
            className="input"
            type="password"
            placeholder="Access Token (APP_USR-... ou TEST-...)"
            value={form.mp_access_token}
            onChange={(e) => setForm({ ...form, mp_access_token: e.target.value })}
          />
          <input
            className="input"
            placeholder="Public Key"
            value={form.mp_public_key}
            onChange={(e) => setForm({ ...form, mp_public_key: e.target.value })}
          />
          <input
            className="input"
            placeholder="Email da conta Mercado Pago"
            value={form.mp_collector_email}
            onChange={(e) => setForm({ ...form, mp_collector_email: e.target.value })}
          />
          <p className="text-xs text-white/40">Webhook: {mp?.webhook_url}</p>
          <button className="btn-primary">Salvar e conectar</button>
          {msg && <p className="text-sm text-mint-400">{msg}</p>}
        </form>
      )}

      {tab === "repasses" && (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-white/40">
              <tr>
                <th className="p-2">Fotografo</th>
                <th>Pix</th>
                <th>Vendas</th>
                <th>80% dele</th>
                <th>20% voce</th>
                <th>A pagar</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {payouts.map((p) => (
                <tr key={p.photographer_id} className="border-t border-white/10">
                  <td className="p-2">
                    {p.name}
                    <div className="text-xs text-white/40">{p.email}</div>
                  </td>
                  <td className="text-xs">{p.pix_key || "-"}</td>
                  <td>{p.sales}</td>
                  <td>R$ {Number(p.earned).toFixed(2)}</td>
                  <td className="text-flame-400">R$ {Number(p.commission).toFixed(2)}</td>
                  <td className="text-mint-400">R$ {Number(p.pending).toFixed(2)}</td>
                  <td>
                    {p.pending > 0 && (
                      <button
                        className="text-mint-400"
                        onClick={async () => {
                          await api.post("/admin/payouts", {
                            photographer_id: p.photographer_id,
                            amount: p.pending,
                            note: "Repasse Pix",
                          });
                          load();
                        }}
                      >
                        Marcar pago
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {payouts.length === 0 && <p className="mt-6 text-white/40">Nenhuma venda ainda.</p>}
        </div>
      )}

      {tab === "users" && (
        <div className="mt-4 space-y-6">
          <form onSubmit={createPhotographer} className="grid gap-2 rounded-2xl border border-white/10 bg-ink-800 p-4 md:grid-cols-5">
            <div className="md:col-span-5 font-semibold">Novo fotografo</div>
            <input className="input" placeholder="Nome" value={photoForm.name} onChange={(e) => setPhotoForm({ ...photoForm, name: e.target.value })} />
            <input className="input" placeholder="Email" value={photoForm.email} onChange={(e) => setPhotoForm({ ...photoForm, email: e.target.value })} />
            <input className="input" type="password" placeholder="Senha" value={photoForm.password} onChange={(e) => setPhotoForm({ ...photoForm, password: e.target.value })} />
            <input className="input" placeholder="Cidade" value={photoForm.city} onChange={(e) => setPhotoForm({ ...photoForm, city: e.target.value })} />
            <input className="input" placeholder="Modalidade" value={photoForm.sport_focus} onChange={(e) => setPhotoForm({ ...photoForm, sport_focus: e.target.value })} />
            <button className="btn-primary md:col-span-5">Criar fotografo</button>
            {msg && <p className="text-sm text-mint-400 md:col-span-5">{msg}</p>}
          </form>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-white/40">
                <tr>
                  <th className="p-2">Nome</th>
                  <th>Email</th>
                  <th>Papel</th>
                  <th>Verificado</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id} className="border-t border-white/10">
                    <td className="p-2">{u.name}</td>
                    <td>{u.email}</td>
                    <td>{u.role}</td>
                    <td>{u.is_verified ? "sim" : "nao"}</td>
                    <td className="space-x-2 p-2">
                      {u.role === "photographer" && !u.is_verified && (
                        <button
                          className="text-mint-400"
                          onClick={async () => {
                            await api.patch(`/admin/users/${u.id}`, { is_verified: true });
                            load();
                          }}
                        >
                          Aprovar
                        </button>
                      )}
                      <button
                        className="text-white/40"
                        onClick={async () => {
                          await api.patch(`/admin/users/${u.id}`, { is_active: !u.is_active });
                          load();
                        }}
                      >
                        {u.is_active ? "Desativar" : "Ativar"}
                      </button>
                      {u.role !== "admin" && (
                        <button
                          className="text-red-400"
                          onClick={async () => {
                            if (!confirm(`Excluir ${u.name}? Galerias e fotos serao removidas.`)) return;
                            await api.delete(`/admin/users/${u.id}`);
                            load();
                          }}
                        >
                          Excluir
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "fotos" && (
        <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-6">
          {photos.map((p) => (
            <div key={p.id} className="card">
              <img src={p.thumb_url} className="aspect-[4/3] w-full object-cover" />
              <div className="flex">
                <button
                  className="flex-1 py-2 text-xs text-white/50"
                  onClick={async () => {
                    await api.patch(`/admin/photos/${p.id}`, {
                      status: p.status === "approved" ? "rejected" : "approved",
                    });
                    load();
                  }}
                >
                  {p.status}
                </button>
                <button
                  className="px-2 text-xs text-red-400"
                  onClick={async () => {
                    if (!confirm("Excluir esta foto?")) return;
                    await api.delete(`/admin/photos/${p.id}`);
                    load();
                  }}
                >
                  excluir
                </button>
              </div>
            </div>
          ))}
          {photos.length === 0 && <p className="col-span-full py-10 text-center text-white/40">Nenhuma foto no marketplace.</p>}
        </div>
      )}

      {tab === "financeiro" && (
        <div className="mt-4 space-y-2 text-sm">
          {finance.map((o) => (
            <div key={o.id} className="rounded-xl border border-white/10 bg-ink-800 p-3">
              {editId === o.id ? (
                <form
                  className="grid gap-2 md:grid-cols-5"
                  onSubmit={async (e) => {
                    e.preventDefault();
                    await api.patch(`/admin/finance/${o.id}`, {
                      status: editForm.status,
                      total: Number(editForm.total),
                      photographer_amount: Number(editForm.photographer_amount),
                      platform_amount: Number(editForm.platform_amount),
                    });
                    setEditId("");
                    load();
                  }}
                >
                  <select
                    className="input"
                    value={editForm.status}
                    onChange={(e) => setEditForm({ ...editForm, status: e.target.value })}
                  >
                    <option value="pending">pending</option>
                    <option value="paid">paid</option>
                    <option value="cancelled">cancelled</option>
                  </select>
                  <input
                    className="input"
                    type="number"
                    step="0.01"
                    placeholder="Total"
                    value={editForm.total}
                    onChange={(e) => setEditForm({ ...editForm, total: e.target.value })}
                  />
                  <input
                    className="input"
                    type="number"
                    step="0.01"
                    placeholder="80% fotografo"
                    value={editForm.photographer_amount}
                    onChange={(e) => setEditForm({ ...editForm, photographer_amount: e.target.value })}
                  />
                  <input
                    className="input"
                    type="number"
                    step="0.01"
                    placeholder="20% plataforma"
                    value={editForm.platform_amount}
                    onChange={(e) => setEditForm({ ...editForm, platform_amount: e.target.value })}
                  />
                  <div className="flex gap-2">
                    <button className="btn-primary !py-2">Salvar</button>
                    <button type="button" className="btn-ghost !py-2" onClick={() => setEditId("")}>
                      Cancelar
                    </button>
                  </div>
                </form>
              ) : (
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span>
                    {o.buyer_name} · {o.type} · {o.status}
                    {o.platform_amount != null && ` · comissao R$ ${Number(o.platform_amount).toFixed(2)}`}
                  </span>
                  <div className="flex items-center gap-3">
                    <span>R$ {Number(o.total).toFixed(2)}</span>
                    <button
                      className="text-xs text-flame-400"
                      onClick={() => {
                        setEditId(o.id);
                        setEditForm({
                          status: o.status || "pending",
                          total: String(o.total ?? 0),
                          photographer_amount: String(o.photographer_amount ?? 0),
                          platform_amount: String(o.platform_amount ?? 0),
                        });
                      }}
                    >
                      editar
                    </button>
                    <button
                      className="text-xs text-red-400"
                      onClick={async () => {
                        if (!confirm("Excluir este pedido?")) return;
                        await api.delete(`/admin/finance/${o.id}`);
                        load();
                      }}
                    >
                      excluir
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))}
          {finance.length === 0 && <p className="py-10 text-center text-white/40">Nenhum pedido.</p>}
        </div>
      )}
    </div>
  );
}
