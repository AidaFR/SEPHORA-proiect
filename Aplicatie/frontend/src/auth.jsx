import { createContext, useContext, useEffect, useState } from "react";
import { api, getToken, setToken } from "./api.js";

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(!!getToken());
  const [cartCount, setCartCount] = useState(0);

  // la deschiderea site-ului: dacă există token, aflăm cine e utilizatorul
  useEffect(() => {
    if (!getToken()) return;
    api.get("/me").then(setUser).catch(() => setToken(null)).finally(() => setLoading(false));
  }, []);

  // sesiune expirată
  useEffect(() => {
    const onExpired = () => setUser(null);
    window.addEventListener("auth-expired", onExpired);
    return () => window.removeEventListener("auth-expired", onExpired);
  }, []);

  // coșul se salvează pe server, deci îl reîncărcăm la fiecare autentificare
  useEffect(() => {
    if (!user) return setCartCount(0);
    api.get("/cart").then((c) => setCartCount(c.items.reduce((s, i) => s + i.quantity, 0))).catch(() => {});
  }, [user?.id]);

  const authenticate = async (mode, body) => {
    const r = await api.post(`/auth/${mode}`, body);
    setToken(r.token);
    setUser(r.user);
  };
  const logout = () => { setToken(null); setUser(null); };

  return (
    <AuthContext.Provider value={{ user, setUser, loading, authenticate, logout, cartCount, setCartCount }}>
      {children}
    </AuthContext.Provider>
  );
}
