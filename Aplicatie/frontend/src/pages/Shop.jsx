import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import ProductCard from "../components/ProductCard.jsx";
import { SKIN_CARDS, SORTS, catLabel } from "../constants.js";

const PAGE = 24;

export default function Shop() {
  const [params, setParams] = useSearchParams();
  const category = params.get("category") || "";
  const skin = params.get("skin") || "";
  const sort = params.get("sort") || "popular";
  const q = params.get("q") || "";
  const [text, setText] = useState(q);
  const [items, setItems] = useState([]);
  const [more, setMore] = useState(false);
  const [loading, setLoading] = useState(true);

  const url = (offset) => `/products?${new URLSearchParams({ category, skin, sort, q, limit: PAGE, offset })}`;

  useEffect(() => {
    setLoading(true);
    setText(q);
    api.get(url(0)).then((r) => { setItems(r); setMore(r.length === PAGE); }).finally(() => setLoading(false));
  }, [category, skin, sort, q]);

  const loadMore = () => api.get(url(items.length)).then((r) => { setItems([...items, ...r]); setMore(r.length === PAGE); });

  // schimbă un filtru păstrându-le pe celelalte (totul rămâne în adresa paginii)
  const update = (patch) => {
    const next = new URLSearchParams(params);
    Object.entries(patch).forEach(([k, v]) => (v ? next.set(k, v) : next.delete(k)));
    setParams(next);
  };

  return (
    <>
      <h2>{category ? catLabel(category) : "Toate produsele"}</h2>
      <form className="search" onSubmit={(e) => { e.preventDefault(); update({ q: text.trim() }); }}>
        <input placeholder="Caută după nume sau brand…" value={text} onChange={(e) => setText(e.target.value)} />
        <button type="submit">Caută</button>
      </form>

      <div className="filters">
        <div className="chips">
          <span>Tip de ten:</span>
          <button className={`chip ${!skin ? "on" : ""}`} onClick={() => update({ skin: "" })}>Toate</button>
          {SKIN_CARDS.map((c) => (
            <button key={c.id} className={`chip ${skin === c.id ? "on" : ""}`} onClick={() => update({ skin: c.id })}>
              {c.title.replace("Ten ", "")}
            </button>
          ))}
        </div>
        <select value={sort} onChange={(e) => update({ sort: e.target.value === "popular" ? "" : e.target.value })}>
          {SORTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
      </div>

      {loading ? <p className="center">Se încarcă…</p> :
        items.length === 0 ? <p className="center">Niciun produs pentru filtrele alese.</p> :
        <div className="grid">{items.map((p) => <ProductCard key={p.id} p={p} />)}</div>}
      {more && !loading && <p className="center"><button onClick={loadMore}>Arată mai multe</button></p>}
    </>
  );
}
