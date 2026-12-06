import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import ProductCard from "../components/ProductCard.jsx";
import { SKIN_LABELS } from "../constants.js";

export default function Home() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [recs, setRecs] = useState(null);
  const [q, setQ] = useState("");

  // se reîncarcă la schimbarea tipului de ten (după pop-up) -> „platforma se actualizează”
  useEffect(() => {
    if (!user.skin_type) return;
    api.get("/recommendations/home").then(setRecs).catch(() => setRecs({ mode: "fallback", items: [] }));
  }, [user.skin_type]);

  const title = !recs ? "" :
    recs.mode === "personal" ? "Recomandate pentru tine"
    : recs.mode === "cold_start" ? `Populare și bine evaluate pentru ten ${SKIN_LABELS[user.skin_type]}`
    : "Produse populare";

  return (
    <>
      <form className="search" onSubmit={(e) => { e.preventDefault(); navigate(`/shop?q=${encodeURIComponent(q.trim())}`); }}>
        <input placeholder="Caută produse sau branduri…" value={q} onChange={(e) => setQ(e.target.value)} />
        <button type="submit">Caută</button>
      </form>

      <h2>{title}</h2>
      {!user.skin_type ? <p className="center">Alege tipul de ten pentru a vedea recomandările.</p> :
        !recs ? <p>Se încarcă…</p> : <div className="grid">{recs.items.map((p) => <ProductCard key={p.id} p={p} />)}</div>}
      <p className="center"><Link to="/shop">Vezi toate produsele →</Link></p>
    </>
  );
}
