"""
Legatura cu Recombee: trimiterea interactiunile si cererile de recomandare
"""
import os

from recombee_api_client.api_client import RecombeeClient, Region
from recombee_api_client.api_requests import (AddCartAddition, AddDetailView, AddPurchase, AddRating,
                                              RecommendItemsToItem, RecommendItemsToUser, SetUserValues)

SKIN_TYPES = {"dry", "oily", "combination", "normal"}

# nume scenarii
SC_COLD = "cold_start_populare"
SC_PERSONAL = "recomandate_pentru_tine"
SC_SIMILAR = "produse_similare"

client = RecombeeClient(
    os.getenv("RECOMBEE_DB_ID", ""),
    os.getenv("RECOMBEE_PRIVATE_TOKEN", ""),
    region=getattr(Region, os.getenv("RECOMBEE_REGION", "EU_WEST")),
)


def rid(user_id: int) -> str:
    """Id-ul utilizatorului in Recombee (prefix, ca sa nu se amestece cu utilizatorii din dataset)."""
    return f"app_test1_{user_id}"


def _skin_filter(skin: str | None) -> str:
    # tipul de ten e validat pe o lista fixa, deci nu poate introduce cod in filtru
    return " and \"%s\" in 'skin_types'" % skin if skin in SKIN_TYPES else ""


def _ids(resp) -> list[str]:
    return [r["id"] for r in resp["recomms"]]


def set_skin_type(user_rid: str, skin: str):
    client.send(SetUserValues(user_rid, {"skin_type": skin}, cascade_create=True))


def cold_start(user_rid: str, skin: str | None, n: int = 12) -> list[str]:
    """Populare + bine evaluate, filtrate pe tipul de ten ales."""
    return _ids(client.send(RecommendItemsToUser(
        user_rid, n, scenario=SC_COLD, cascade_create=True,
        filter="'out_of_stock' == false and 'reviews' >= 50" + _skin_filter(skin),
        booster="if 'rating' >= 4.5 then 1.5 else 1")))


def personal(user_rid: str, skin: str | None, n: int = 12) -> list[str]:
    """Hibrid (colaborativ + conținut), dupa ce utilizatorul a interactionat."""
    return _ids(client.send(RecommendItemsToUser(
        user_rid, n, scenario=SC_PERSONAL, cascade_create=True,
        filter="'out_of_stock' == false" + _skin_filter(skin))))


def similar(item_id: str, user_rid: str, n: int = 8) -> list[str]:
    return _ids(client.send(RecommendItemsToItem(
        item_id, user_rid, n, scenario=SC_SIMILAR, cascade_create=True,
        filter="'out_of_stock' == false")))


def send_interaction(kind: str, user_rid: str, item_id: str, rating: float | None = None):
    if kind == "view":
        req = AddDetailView(user_rid, item_id, cascade_create=True)
    elif kind == "cart":
        req = AddCartAddition(user_rid, item_id, cascade_create=True)
    elif kind == "purchase":
        req = AddPurchase(user_rid, item_id, cascade_create=True)
    elif kind == "rating":
        req = AddRating(user_rid, item_id, rating, cascade_create=True)  # rating între -1 și 1
    else:
        raise ValueError(kind)
    client.send(req)
