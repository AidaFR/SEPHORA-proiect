import { Link } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { SKIN_LABELS, money } from "../constants.js";

const hue = (s) => [...s].reduce((a, c) => a + c.charCodeAt(0), 0) % 360;

export default function ProductCard({ p }) {
  const { setCartCount } = useAuth();
  const add = async () => {
    const cart = await api.post("/cart", { product_id: p.id, quantity: 1 });
    setCartCount(cart.items.reduce((s, i) => s + i.quantity, 0));
  };
  return (
    <div className="card">
      <Link to={`/product/${p.id}`}>
        {/* dataset-ul nu are poze, deci folosim un placeholder colorat cu inițiala brandului */}
        <div className="thumb" style={{ background: `hsl(${hue(p.brand)}, 55%, 88%)` }}>{p.brand.charAt(0)}</div>
        <small className="brand">{p.brand}</small>
        <h4>{p.name}</h4>
      </Link>
      <div className="meta">★ {p.rating} <span>({p.reviews})</span></div>
      <div className="tags">{p.skin_types.map((s) => <em key={s}>{SKIN_LABELS[s]}</em>)}</div>
      <div className="row">
        <strong>{money(p.price)}</strong>
        <button onClick={add}>Adaugă în coș</button>
      </div>
    </div>
  );
}
