import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";

export default function Login() {
  const { user, authenticate } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  if (user) return <Navigate to="/" replace />;

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const submit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await authenticate(mode, form);
      navigate("/");
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <form className="auth" onSubmit={submit}>
      <h2>{mode === "login" ? "Autentificare" : "Cont nou"}</h2>
      {mode === "register" && <input placeholder="Nume" value={form.name} onChange={set("name")} />}
      <input type="email" placeholder="Email" value={form.email} onChange={set("email")} required />
      <input type="password" placeholder="Parolă (minim 6 caractere)" value={form.password} onChange={set("password")} required />
      {error && <p className="error">{error}</p>}
      <button type="submit">{mode === "login" ? "Intră în cont" : "Creează cont"}</button>
      <button type="button" className="link" onClick={() => setMode(mode === "login" ? "register" : "login")}>
        {mode === "login" ? "Nu ai cont? Înregistrează-te" : "Ai deja cont? Autentifică-te"}
      </button>
    </form>
  );
}
