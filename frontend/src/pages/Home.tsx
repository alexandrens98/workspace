import { ArrowRight, Camera, ScanFace, Shield, Wallet } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { Gallery } from "../api";
import { useAuth } from "../auth";

export default function Home() {
  const { user } = useAuth();
  const [hero, setHero] = useState<Gallery[]>([]);
  const [latest, setLatest] = useState<Gallery[]>([]);

  useEffect(() => {
    api.get("/galleries", { params: { limit: 8 } }).then((r) => {
      setLatest(r.data.items);
      setHero(r.data.items.slice(0, 3));
    });
  }, []);

  return (
    <div>
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,_rgba(255,90,31,0.25),transparent_50%),radial-gradient(ellipse_at_bottom_left,_rgba(20,201,168,0.12),transparent_45%)]" />
        <div className="relative mx-auto grid max-w-7xl items-center gap-10 px-4 py-20 lg:grid-cols-2 lg:py-28">
          <div>
            <div className="chip mb-4">Marketplace de fotos esportivas</div>
            <h1 className="font-display text-5xl leading-[0.95] tracking-tight md:text-7xl">
              SUA JOGADA.
              <br />
              <span className="text-flame-500">SUA FOTO.</span>
              <br />
              SEU MOMENTO.
            </h1>
            <p className="mt-6 max-w-xl text-lg text-white/70">
              Encontre fotos profissionais de jogos, campeonatos e eventos. Fotografos vendem.
              Atletas, pais e clubes compram com Pix ou cartao.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/explorar" className="btn-primary">
                Explorar galerias <ArrowRight size={16} />
              </Link>
              <Link to="/encontrar-me" className="btn-ghost">
                <ScanFace size={16} /> Encontre-me por selfie
              </Link>
            </div>
            <div className="mt-10 grid grid-cols-3 gap-4 text-sm">
              <Stat n="80%" l="para o fotografo" />
              <Stat n="Pix" l="e Mercado Pago" />
              <Stat n="IA" l="reconhecimento facial" />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            {hero.length === 0 && (
              <div className="col-span-2 flex aspect-[16/10] items-end rounded-3xl border border-white/10 bg-ink-800 p-6">
                <div>
                  <div className="text-xs text-flame-400">Marketplace aberto</div>
                  <div className="font-display text-3xl">AINDA SEM FOTOS A VENDA</div>
                  <p className="mt-2 text-sm text-white/50">
                    Quando fotografos publicarem galerias, elas aparecem aqui.
                  </p>
                </div>
              </div>
            )}
            {hero.map((g, i) => (
              <Link
                key={g.id}
                to={`/galeria/${g.slug}`}
                className={`card group relative ${i === 0 ? "col-span-2 aspect-[16/9]" : "aspect-[4/5]"}`}
              >
                <img
                  src={g.cover_url}
                  alt={g.title}
                  className="h-full w-full object-cover transition duration-500 group-hover:scale-105"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/10 to-transparent" />
                <div className="absolute bottom-3 left-3 right-3">
                  <div className="text-xs text-flame-400">{g.sport}</div>
                  <div className="font-display text-xl">{g.title}</div>
                </div>
              </Link>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-8">
        <div className="grid gap-4 md:grid-cols-4">
          <Feature icon={<Camera />} t="Upload e galerias" d="Crie galerias por evento, defina precos e publique em minutos." />
          <Feature icon={<Shield />} t="Protecao de imagem" d="Marca d'agua automatica e bloqueio de download sem compra." />
          <Feature icon={<Wallet />} t="Receba 80%" d="Comissao de 20% da plataforma. Pix e cartao via Mercado Pago." />
          <Feature icon={<ScanFace />} t="Busca por selfie" d="IA encontra suas fotos no evento a partir de um retrato." />
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-12">
        <div className="mb-6 flex items-end justify-between">
          <h2 className="font-display text-4xl">GALERIAS RECENTES</h2>
          <Link to="/explorar" className="text-sm text-flame-400">
            Ver todas
          </Link>
        </div>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {latest.map((g) => (
            <GalleryCard key={g.id} g={g} />
          ))}
        </div>
        {latest.length === 0 && (
          <p className="mt-6 text-white/40">Nenhuma galeria publicada ainda.</p>
        )}
      </section>

      <section className="mx-auto max-w-7xl px-4 py-12">
        <div className="overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-r from-ink-800 to-ink-900 p-8 md:p-12">
          <div className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-center">
            <div>
              <h3 className="font-display text-4xl">FOTOGRAFO, MONETIZE CADA LANCE.</h3>
              <p className="mt-3 max-w-xl text-white/60">
                Perfil publico, portifolio e relatorio de ganhos. Voce fica com 80% de cada venda.
              </p>
            </div>
            {!user && (
              <Link to="/para-fotografos" className="btn-primary">
                Comecar a vender
              </Link>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}

function Stat({ n, l }: { n: string; l: string }) {
  return (
    <div>
      <div className="font-display text-3xl text-white">{n}</div>
      <div className="text-white/50">{l}</div>
    </div>
  );
}

function Feature({ icon, t, d }: { icon: React.ReactNode; t: string; d: string }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-ink-800 p-5">
      <div className="mb-3 text-flame-400">{icon}</div>
      <div className="font-semibold">{t}</div>
      <p className="mt-1 text-sm text-white/50">{d}</p>
    </div>
  );
}

export function GalleryCard({ g }: { g: Gallery }) {
  return (
    <Link to={`/galeria/${g.slug}`} className="card group">
      <div className="relative aspect-[4/3] overflow-hidden">
        <img
          src={g.cover_url}
          alt={g.title}
          className="h-full w-full object-cover transition duration-500 group-hover:scale-105"
        />
        <span className="absolute bottom-2 right-2 rounded-md bg-black/70 px-2 py-0.5 text-xs">
          {g.photo_count || 0} fotos
        </span>
      </div>
      <div className="p-4">
        <div className="text-xs text-flame-400">{g.sport}</div>
        <div className="mt-1 font-semibold leading-tight">{g.title}</div>
        <div className="mt-1 text-xs text-white/50">
          {g.event_name} · {g.location}
        </div>
        <div className="mt-3 flex items-center justify-between text-sm">
          <span className="text-white/60">{g.photographer?.name}</span>
          <span className="font-semibold text-mint-400">
            R$ {Number(g.price).toFixed(2).replace(".", ",")}
          </span>
        </div>
      </div>
    </Link>
  );
}
