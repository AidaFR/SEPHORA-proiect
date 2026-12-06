# Aplicatie - Recombee + FastAPI + React + Postgres

## Structura
- `docker-compose.yml` – Postgres local
- `backend/` – FastAPI (login, cos, comenzi, review-uri, legatura cu Recombee)
- `frontend/` – React + Vite

## Pornire pasi
   ``` 
   cd SEPHORA-proiect
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cd Aplicatie 
   ```
1. Baza de date: `docker compose up -d`
2. Backend:
   ```
   cd backend
   cp ../.env.example .env        # trebuie completat.env urmatoarele RECOMBEE_DB_ID, RECOMBEE_PRIVATE_TOKEN, JWT_SECRET
   python -m app.seed ../../curat/products_clean.csv     # incarcarea produselor in postgress (O SINGURA DATA)
   uvicorn app.main:app --reload --port 8000
   ```
3. Frontend:
   ```
   cd frontend
   npm install
   npm run dev
   ```
4. Se deschide http://localhost:5173, se creaza un cont, alege tipul de ten din pop-up

Fara Docker: in `.env` pune `DATABASE_URL=sqlite:///./app.db` (sarim peste PAS1).

## Ce trimite aplicatia la Recombee pentru a imbunatatii recomandarile
| Actiune in aplicatie | Cerere Recombee |
|----------------------|-----------------|
| Alege tipul de ten | SetUserValues (skin_type) |
| Deschide pagina unui produs | AddDetailView |
| Adauga in cos      | AddCartAddition |
| Plaseaza comanda   | AddPurchase (câte unul pe produs) |
| Lasa un review     | AddRating (rating 1–5 convertit la -1…1) |

Utilizatorii din aplicatie apar in Recombee ca `app_<id>`(daca se testeaza de pe alt laptop aplicatia modificam prefixul app_ ca sa nu se incurce cu ce avem pana acum)
Pagina principala: sub `COLD_START_MAX_INTERACTIONS` interactiuno -> scenariul `cold_start_populare`,
apoi invata si da `recomandate_pentru_tine`. Pe pagina produsului: `produse_similare`.
