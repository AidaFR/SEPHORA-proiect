import { useState } from "react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { SKIN_CARDS } from "../constants.js";

export default function SkinTypeModal() {
  const { setUser } = useAuth();
  const [chosen, setChosen] = useState(null);
  const [error, setError] = useState("");

  const choose = async (id) => {
    if (chosen) return;
    setChosen(id); // cartonașul se întoarce (animație CSS)
    try {
      await new Promise((r) => setTimeout(r, 750)); // lăsăm animația să se vadă
      const user = await api.put("/me/skin-type", { skin_type: id });
      setUser(user); // pop-up-ul dispare, iar pagina principală se reîncarcă pentru tenul ales
    } catch (e) {
      setChosen(null);
      setError(e.message);
    }
  };

  return (
    <div className="overlay">
      <div className="modal">
        <h2>Ce tip de ten ai?</h2>
        <p>Alege un cartonaș și îți arătăm produsele potrivite pentru tine.</p>
        <div className="cards">
          {SKIN_CARDS.map((c) => (
            <button key={c.id} className={`flip ${chosen === c.id ? "flipped" : ""}`} onClick={() => choose(c.id)}>
              <div className="flip-inner">
                <div className="flip-front"><strong>{c.title}</strong><small>{c.text}</small></div>
                <div className="flip-back">✓ {c.title}</div>
              </div>
            </button>
          ))}
        </div>
        {error && <p className="error">{error}</p>}
      </div>
    </div>
  );
}
