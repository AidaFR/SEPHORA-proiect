import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import ProductCard from "../components/ProductCard.jsx";
import { SKIN_LABELS, money } from "../constants.js";

export default function ProductPage() {
  const { id } = useParams();
  const { setCartCount } = useAuth();
  const [p, setP] = useState(null);
  const [similar, setSimilar] = useState([]);
  const [reviews, setReviews] = useState([]);
  const [form, setForm] = useState({ rating: 5, text: "" });
  const [msg, setMsg] = useState("");

  const load = () => {
    api.get(`/products/${id}`).then(setP).catch((e) => setMsg(e.message)); // și trimite „vizualizare” la Recombee
    api.get(`/products/${id}/reviews`).then(setReviews);
  };
  useEffect(() => {
    load();
    api.get(`/recommendations/similar/${id}`).then(setSimilar).catch(() => setSimilar([]));
    window.scrollTo(0, 0);
  }, [id]);

  if (!p) return <p className="center">{msg || "Se încarcă…"}</p>;

  const add = async () => {
    const cart = await api.post("/cart", { product_id: p.id, quantity: 1 });
    setCartCount(cart.items.reduce((s, i) => s + i.quantity, 0));
    setMsg("Produs adăugat în coș");
  };
  const sendReview = async (e) => {
    e.preventDefault();
    try {
      await api.post("/reviews", { product_id: p.id, rating: Number(form.rating), text: form.text });
      setMsg("Mulțumim pentru review!");
      load();
    } catch (err) { setMsg(err.message); }
  };

  return (
    <>
      <div className="detail">
        <div className="thumb big">{p.brand.charAt(0)}</div>
        <div>
          <small className="brand">{p.brand} · {p.category}</small>
          <h2>{p.name}</h2>
          <div className="meta">★ {p.rating} <span>({p.reviews} review-uri în dataset)</span></div>
          <div className="tags">{p.skin_types.map((s) => <em key={s}>{SKIN_LABELS[s]}</em>)}</div>
          <h3>{money(p.price)}</h3>
          <button onClick={add}>Adaugă în coș</button>
          {msg && <p className="ok">{msg}</p>}
          {p.highlights.length > 0 && <p><b>Repere:</b> {p.highlights.join(" · ")}</p>}
          {p.ingredients && <details><summary>Ingrediente</summary><p>{p.ingredients}</p></details>}
        </div>
      </div>

      <h3>Review-uri</h3>
      {p.can_review && (
        <form className="review-form" onSubmit={sendReview}>
          <label>Rating: <select value={form.rating} onChange={(e) => setForm({ ...form, rating: e.target.value })}>
            {[5, 4, 3, 2, 1].map((n) => <option key={n} value={n}>{n} ★</option>)}</select></label>
          <textarea placeholder="Cum ți s-a părut produsul?" value={form.text} onChange={(e) => setForm({ ...form, text: e.target.value })} />
          <button type="submit">Trimite review</button>
        </form>
      )}
      {p.my_review && <p className="ok">Ai lăsat deja un review ({p.my_review.rating} ★).</p>}
      {reviews.length === 0 ? <p>Încă nu sunt review-uri lăsate din magazin.</p> :
        reviews.map((r, i) => <div key={i} className="review"><b>{r.author}</b> · {r.rating} ★<p>{r.text}</p></div>)}

      {similar.length > 0 && <><h3>Produse similare</h3><div className="grid">{similar.map((s) => <ProductCard key={s.id} p={s} />)}</div></>}
    </>
  );
}
