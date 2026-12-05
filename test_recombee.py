import os
import time
import pandas as pd
from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient, Region
from recombee_api_client.api_requests import (AddDetailView, AddRating, RecommendItemsToItem,
                                              RecommendItemsToUser, SetUserValues)
load_dotenv()
DB_ID = 'sephora-proiect-dev'
PRIVATE_TOKEN = os.getenv('RECOMBEE_PRIVATE_TOKEN')
client = RecombeeClient(DB_ID, PRIVATE_TOKEN, region=Region.EU_WEST)

USE_API_LOGIC = False

SC_COLD = "cold_start_populare"        # logica: recombee:popular
SC_PERSONAL = "recomandate_pentru_tine"  # logica: recombee:personal
SC_SIMILAR = "produse_similare"        # logica: recombee:similar
LOGIC = {SC_COLD: "recombee:popular", SC_PERSONAL: "recombee:personal", SC_SIMILAR: "recombee:similar"}


def opts(scenario):
    """Parametrii comuni: scenariul (și opțional logica trimisă direct din cod)."""
    o = {"scenario": scenario}
    if USE_API_LOGIC:
        o["logic"] = LOGIC[scenario]
    return o


PROPS = ["product_name", "brand_name", "rating", "reviews", "skin_types"]


def show(title, resp):
    print(f"\n=== {title} ===")
    for rec in resp["recomms"]:
        v = rec["values"]
        print(f"- {v.get('product_name')} ({v.get('brand_name')}) | rating {v.get('rating')} | "
              f"{v.get('reviews')} review-uri | ten: {v.get('skin_types')}")


# TEST COLD START
# A apasat cartonasul ten uscat
user_nou = f"demo_{int(time.time())}"      # id nou la fiecare rulare, ca sa nu se amestece istoricul
tip_ten_ales = "dry"                       # dry / oily / combination / normal

client.send(SetUserValues(user_nou, {"skin_type": tip_ten_ales}, cascade_create=True))
resp_cold = client.send(RecommendItemsToUser(
    user_nou, 5,
    filter=f"'out_of_stock' == false and 'reviews' >= 50 and \"{tip_ten_ales}\" in 'skin_types'",
    booster="if 'rating' >= 4.5 then 1.5 else 1",
    return_properties=True, included_properties=PROPS,
    **opts(SC_COLD)))
show("1. COLD START – populare și bine evaluate, pe tipul de ten ales", resp_cold)

# TRANZITIE HIBRID 
# Utilizatorul da click pe primul produs si ii da rating maxim 
if resp_cold["recomms"]:
    produs_ales = resp_cold["recomms"][0]["id"]
    client.send(AddDetailView(user_nou, produs_ales, cascade_create=True))
    client.send(AddRating(user_nou, produs_ales, 1.0, cascade_create=True))

    # Pagina principala trece pe scenariul personalizat (hibrid), pastrand filtrul pe tipul de ten
    resp_hibrid = client.send(RecommendItemsToUser(
        user_nou, 5,
        filter="'out_of_stock' == false and context_user[\"skin_type\"] in 'skin_types'",
        return_properties=True, included_properties=PROPS,
        **opts(SC_PERSONAL)))
    show("2. HIBRID / COLABORATIV – după primele interacțiuni", resp_hibrid)

# PRODUSE SIMILARE
# Alegem un produs cu multe review-uri, aflat in stoc
prod = pd.read_csv("curat/products_clean.csv", dtype={"product_id": str})
prod = prod[prod["out_of_stock"].astype(str).str.lower() != "true"].sort_values("reviews", ascending=False)
item_exemplu = prod["product_id"].iloc[0]

resp_similare = client.send(RecommendItemsToItem(
    item_exemplu, user_nou, 5,
    filter="'out_of_stock' == false",
    return_properties=True, included_properties=PROPS,
    **opts(SC_SIMILAR)))
show(f"3. PRODUSE SIMILARE pentru produsul {item_exemplu}", resp_similare)
