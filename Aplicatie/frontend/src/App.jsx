import { useEffect, useState } from "react";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { api } from "./api.js";
import { catLabel } from "./constants.js";
import { useAuth } from "./auth.jsx";
import SkinTypeModal from "./components/SkinTypeModal.jsx";
import Login from "./pages/Login.jsx";
import Home from "./pages/Home.jsx";
import Shop from "./pages/Shop.jsx";
import ProductPage from "./pages/ProductPage.jsx";
import CartPage from "./pages/CartPage.jsx";
import OrdersPage from "./pages/OrdersPage.jsx";

function Protected({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <p className="center">Se încarcă…</p>;
  return user ? children : <Navigate to="/login" replace />;
}

function Nav() {
  const { user, logout, cartCount } = useAuth();
  return (
    <header className="nav">
      <Link to="/" className="logo">Skincare<span>Shop</span></Link>
      {user && (
        <nav>
          <Link to="/">Acasă</Link>
          <Link to="/shop">Produse</Link>
          <Link to="/cart">Coș ({cartCount})</Link>
          <Link to="/orders">Comenzile mele</Link>
          <span className="hello">Salut, {user.name}</span>
          <button className="link" onClick={logout}>Ieșire</button>
        </nav>
      )}
    </header>
  );
}

function CategoryBar() {
  const { user } = useAuth();
  const { pathname, search } = useLocation();
  const [cats, setCats] = useState([]);
  useEffect(() => { if (user) api.get("/categories").then(setCats).catch(() => {}); }, [user?.id]);
  if (!user) return null;
  const active = pathname === "/shop" ? new URLSearchParams(search).get("category") || "" : null;
  return (
    <div className="catbar">
      <Link to="/shop" className={active === "" ? "on" : ""}>Toate</Link>
      {cats.map((c) => (
        <Link key={c.name} to={`/shop?category=${encodeURIComponent(c.name)}`} className={active === c.name ? "on" : ""}>
          {catLabel(c.name)}
        </Link>
      ))}
    </div>
  );
}

export default function App() {
  const { user } = useAuth();
  return (
    <>
      <Nav />
      <CategoryBar />
      <main>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<Protected><Home /></Protected>} />
          <Route path="/shop" element={<Protected><Shop /></Protected>} />
          <Route path="/product/:id" element={<Protected><ProductPage /></Protected>} />
          <Route path="/cart" element={<Protected><CartPage /></Protected>} />
          <Route path="/orders" element={<Protected><OrdersPage /></Protected>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      {/* pop-up-ul cu cartonașe apare cât timp utilizatorul nu și-a ales tipul de ten */}
      {user && !user.skin_type && <SkinTypeModal />}
    </>
  );
}
