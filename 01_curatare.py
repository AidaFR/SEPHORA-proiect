import ast
import glob
import os
import re

import pandas as pd

# ---------- setari ----------
DATA_DIR = "sephora_data"          # folderul cu fișierele descărcate de pe Kaggle
OUT_DIR = "curat"                  # unde se salvează fișierele curate
ONLY_CATEGORY = "Skincare"         # pastram doar skincare (recenziile din dataset sunt doar pentru skincare); None = toate
MAX_USERS = 15_000                 # Free Recombee: < 20.000 utilizatori activi / luna
MAX_REVIEWS = 90_000               # plafon Free Recombee: < 100.000 . Cu MAX_USERS=15.000
MIN_REVIEWS_PER_USER = 2           # pastram doar utilizatorii cu cel putin 2 recenzii
MIN_GOOD_REVIEWS_FOR_INFERENCE = 10  # cate recenzii bune trebuie sa aiba un produs ca sa-i deducem tenul
MIN_SHARE = 0.30                   # un tip de ten e „potrivit” daca are >= 30% din recenziile bune
# -------------------------------------------------

os.makedirs(OUT_DIR, exist_ok=True)

VALID_SKIN = {"dry", "oily", "combination", "normal"}
SKIN_MAP = {"dry": "dry", "oily": "oily", "combo": "combination",
            "combination": "combination", "normal": "normal"}

PRODUCT_COLS = ["product_id", "product_name", "brand_name", "loves_count", "rating",
                "reviews", "ingredients", "price_usd", "highlights",
                "primary_category", "secondary_category", "out_of_stock"]
REVIEW_COLS = ["author_id", "product_id", "rating", "is_recommended",
               "skin_type", "submission_time"]


# ---------------------------- PRODUSE ---------------------------
prod = pd.read_csv(os.path.join(DATA_DIR, "product_info.csv"), usecols=PRODUCT_COLS,
                   dtype={"product_id": str})
n0 = len(prod)
prod = prod.drop_duplicates("product_id")
prod = prod.dropna(subset=["product_id", "product_name", "price_usd"])
prod["rating"] = prod["rating"].fillna(0).astype(float)
prod["reviews"] = prod["reviews"].fillna(0).astype(int)
prod["loves_count"] = prod["loves_count"].fillna(0).astype(int)
prod["out_of_stock"] = prod["out_of_stock"].fillna(0).astype(int).astype(bool)
for c in ["brand_name", "primary_category", "secondary_category", "ingredients", "highlights"]:
    prod[c] = prod[c].fillna("")
if ONLY_CATEGORY:
    prod = prod[prod["primary_category"] == ONLY_CATEGORY]
print(f"Produse: {n0} -> {len(prod)} dupa curatare (categorie: {ONLY_CATEGORY or 'toate'})")


def skin_types_from_highlights(h):
    """Extrage tipurile de ten din tag-uri de forma 'Best for Dry, Combo, Normal Skin'."""
    if not isinstance(h, str) or not h:
        return []
    try:
        tags = ast.literal_eval(h)
    except Exception:
        return []
    found = set()
    for tag in tags:
        m = re.match(r"\s*best for\s+(.*)", str(tag), flags=re.I)
        if not m:
            continue
        text = re.sub(r"\bskin\b", "", m.group(1), flags=re.I)
        for part in re.split(r",|\band\b|&", text):
            key = part.strip().lower()
            if key in SKIN_MAP:
                found.add(SKIN_MAP[key])
    return sorted(found)


prod["skin_types_label"] = prod["highlights"].apply(skin_types_from_highlights)


# ---------------------------- RECENZII ---------------------------
files = sorted(glob.glob(os.path.join(DATA_DIR, "reviews_*.csv")))
assert files, f"Nu am găsit fișiere reviews_*.csv în {DATA_DIR}"
rev = pd.concat([pd.read_csv(f, usecols=REVIEW_COLS,
                             dtype={"author_id": str, "product_id": str}) for f in files],
                ignore_index=True)
n1 = len(rev)
rev = rev.dropna(subset=["author_id", "product_id", "rating", "submission_time"])
rev["rating"] = pd.to_numeric(rev["rating"], errors="coerce")
rev = rev[rev["rating"].between(1, 5)]
rev["rating"] = rev["rating"].astype(int)
rev["skin_type"] = rev["skin_type"].astype(str).str.strip().str.lower()
rev.loc[~rev["skin_type"].isin(VALID_SKIN), "skin_type"] = pd.NA
rev["submission_time"] = pd.to_datetime(rev["submission_time"], errors="coerce")
rev = rev.dropna(subset=["submission_time"])   # eliminam datele invalide (NaT), ca sa nu ajunga goale în CSV
rev = rev[rev["product_id"].isin(prod["product_id"])]
# un utilizator care a recenzat acelasi produs de mai multe ori: pastram ultima recenzie
rev = rev.sort_values("submission_time").drop_duplicates(["author_id", "product_id"], keep="last")
print(f"Recenzii: {n1} -> {len(rev)} dupa curatare")



# ---------------------------- tipul de ten pentru produsele fara eticheta (din recenzii) ----- -------
good = rev[(rev["rating"] >= 4) & rev["skin_type"].notna()]
cnt = good.groupby(["product_id", "skin_type"]).size().unstack(fill_value=0)
tot = cnt.sum(axis=1)
share = cnt.div(tot, axis=0)
inferred = {}
for pid in cnt.index[tot >= MIN_GOOD_REVIEWS_FOR_INFERENCE]:
    inferred[pid] = [st for st in share.columns if share.loc[pid, st] >= MIN_SHARE]


def final_skin_types(row):
    if row["skin_types_label"]:
        return row["skin_types_label"], "highlights"
    if inferred.get(row["product_id"]):
        return inferred[row["product_id"]], "reviews"
    return [], "none"


res = prod.apply(final_skin_types, axis=1)
prod["skin_types"] = res.apply(lambda x: x[0])
prod["skin_types_source"] = res.apply(lambda x: x[1])
print("Tip de ten la produse, sursa:\n", prod["skin_types_source"].value_counts().to_string())


# --------------------- ESANTION -------------------------
counts = rev["author_id"].value_counts()
authors = counts[counts >= MIN_REVIEWS_PER_USER].sample(frac=1, random_state=42)
authors = authors.iloc[:MAX_USERS]
authors = authors[authors.cumsum() <= MAX_REVIEWS]
rev_s = rev[rev["author_id"].isin(authors.index)].copy()
print(f"Eșantion: {len(rev_s)} recenzii, {rev_s['author_id'].nunique()} utilizatori")


# ----------------------- UTILIZATORI ------------------------
mode_skin = (rev_s.dropna(subset=["skin_type"]).groupby("author_id")["skin_type"]
             .agg(lambda s: s.mode().iat[0]))
users = pd.DataFrame({"user_id": rev_s["author_id"].unique()})
users["skin_type"] = users["user_id"].map(mode_skin)
print(f"Utilizatori cu tip de ten cunoscut: {users['skin_type'].notna().mean():.0%}")


# ----------------- INTERACȚIUNI ----------------------
inter = pd.DataFrame({
    "user_id": rev_s["author_id"],
    "item_id": rev_s["product_id"],
    "rating": (rev_s["rating"] - 3) / 2,          # 1..5 -> interval [-1, 1]
    "timestamp": rev_s["submission_time"].dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
})


# ------------------ SALVAM ------------------------
prod_out = prod.drop(columns=["skin_types_label"]).copy()
prod_out["skin_types"] = prod_out["skin_types"].apply(lambda l: "|".join(l))
prod_out.to_csv(os.path.join(OUT_DIR, "products_clean.csv"), index=False)
users.to_csv(os.path.join(OUT_DIR, "users_clean.csv"), index=False)
inter.to_csv(os.path.join(OUT_DIR, "interactions_clean.csv"), index=False)
print("Gata. Fisiere salvate in", OUT_DIR)
