import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { money } from "../constants.js";

export default function CartPage() {
  const { setCartCount } = useAuth();
  const navigate = useNavigate();
  const [cart, setCart] = useState(null);
  const [error, setError] = useState("");

  const update = (c) => { setCart(c); setCartCount(c.items.reduce((s, i) => s + i.quantity, 0)); };
  useEffect(() => { api.get("/cart").then(update); }, []);

  const setQty = (id, q) => api.put(`/cart/${id}`, { quantity: q }).then(update);
  const remove = (id) => api.del(`/cart/${id}`).then(update);
  const order = async () => {
    try {
      await api.post("/orders");
      setCartCount(0);
      navigate("/orders");
    } catch (e) { setError(e.message); }
  };

  if (!cart) return <p className="center">Se încarcă…</p>;
  if (cart.items.length === 0) return <p className="center">Coșul este gol. <Link to="/">Vezi produsele</Link></p>;

  return (
    <>
      <h2>Coșul tău</h2>
      {cart.items.map((i) => (
        <div className="line" key={i.id}>
          <Link to={`/product/${i.id}`}><b>{i.brand}</b> {i.name}</Link>
          <span>{money(i.price)}</span>
          <span className="qty">
            <button onClick={() => setQty(i.id, i.quantity - 1)} disabled={i.quantity <= 1}>−</button>
            {i.quantity}
            <button onClick={() => setQty(i.id, i.quantity + 1)}>+</button>
          </span>
          <button className="link" onClick={() => remove(i.id)}>Șterge</button>
        </div>
      ))}
      <h3>Total: {money(cart.total)}</h3>
      {error && <p className="error">{error}</p>}
      <button onClick={order}>Plasează comanda</button>
      <p><small>Demo: comanda se înregistrează, fără plată.</small></p>
    </>
  );
}
