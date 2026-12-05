"""
Incarcarea datelor curate în Recombee.
Instalare: pip install recombee-api-client pandas
"""
import os
import pandas as pd
from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient, Region
from recombee_api_client.api_requests import (AddItemProperty, AddRating, AddUserProperty,
                                              Batch, SetItemValues, SetUserValues)
from recombee_api_client.exceptions import ResponseException

load_dotenv()
# DATE RECOMBEE
DB_ID = 'sephora-proiect-dev'
PRIVATE_TOKEN = os.getenv('RECOMBEE_PRIVATE_TOKEN')
REGION = Region.EU_WEST
# ---------------------------------------------------------------

client = RecombeeClient(DB_ID, PRIVATE_TOKEN, region=REGION)


def send_batches(requests, size=1000):
    for i in range(0, len(requests), size):
        results = client.send(Batch(requests[i:i + size]))
        bad = [r for r in results if r["code"] not in (200, 201)]
        if bad:
            print(f"Eroare: {len(bad)} cereri cu eroare, ex.: {bad[0]}")
        print(f"Trimise {min(i + size, len(requests))}/{len(requests)}")


def add_property(request):
    try:
        client.send(request)
    except ResponseException as e:
        print("  proprietate exista sau eroare:", e)


# prorprietati pentru produse si utilizatori
print("PROPRIETATI")
for name, ptype in [("product_name", "string"), ("brand_name", "string"),
                    ("primary_category", "string"), ("secondary_category", "string"),
                    ("ingredients", "string"), ("highlights", "string"),
                    ("price_usd", "double"), ("rating", "double"),
                    ("reviews", "int"), ("loves_count", "int"),
                    ("out_of_stock", "boolean"), ("skin_types", "set")]:
    add_property(AddItemProperty(name, ptype))
add_property(AddUserProperty("skin_type", "string"))

# Produse
print("INCARCARE PRODUSE")
prod = pd.read_csv("curat/products_clean.csv", dtype={"product_id": str}).fillna("")
reqs = []
for r in prod.itertuples(index=False):
    values = {
        "product_name": r.product_name, "brand_name": r.brand_name,
        "primary_category": r.primary_category, "secondary_category": r.secondary_category,
        "ingredients": r.ingredients, "highlights": r.highlights,
        "price_usd": float(r.price_usd), "rating": float(r.rating),
        "reviews": int(r.reviews), "loves_count": int(r.loves_count),
        "out_of_stock": bool(r.out_of_stock),
        "skin_types": [s for s in str(r.skin_types).split("|") if s],
    }
    reqs.append(SetItemValues(r.product_id, values, cascade_create=True))
send_batches(reqs)

# Utilizatori
print("UTILIZATORI")
users = pd.read_csv("curat/users_clean.csv", dtype={"user_id": str})
reqs = []
for r in users.itertuples(index=False):
    values = {"skin_type": r.skin_type} if isinstance(r.skin_type, str) else {}
    reqs.append(SetUserValues(r.user_id, values, cascade_create=True))
send_batches(reqs)

# RATING-URI
print("RATING-URI")
inter = pd.read_csv("curat/interactions_clean.csv", dtype={"user_id": str, "item_id": str})
inter = inter.dropna(subset=["user_id", "item_id", "rating"])
reqs = []
for r in inter.itertuples(index=False):
    ts = r.timestamp if isinstance(r.timestamp, str) and r.timestamp else None   # niciodată NaN
    reqs.append(AddRating(r.user_id, r.item_id, float(r.rating), timestamp=ts, cascade_create=False))
send_batches(reqs)

print("Succes! Datele au fost incarcate in Recombee.")
