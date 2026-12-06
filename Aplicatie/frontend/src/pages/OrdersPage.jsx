import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { money } from "../constants.js";

export default function OrdersPage() {
  const [orders, setOrders] = useState(null);
  useEffect(() => { api.get("/orders").then(setOrders); }, []);

  if (!orders) return <p className="center">Se încarcă…</p>;
  if (orders.length === 0) return <p className="center">Nu ai nicio comandă încă.</p>;

  return (
    <>
      <h2>Comenzile mele</h2>
      {orders.map((o) => (
        <div className="order" key={o.id}>
          <h4>Comanda #{o.id} · {new Date(o.created_at).toLocaleDateString("ro-RO")} · {money(o.total)}</h4>
          {o.items.map((i) => (
            <div className="line" key={i.product_id}>
              <span><b>{i.brand}</b> {i.name} × {i.quantity}</span>
              {i.reviewed ? <small>Review lăsat ✓</small> : <Link to={`/product/${i.product_id}`}>Lasă un review</Link>}
            </div>
          ))}
        </div>
      ))}
    </>
  );
}
