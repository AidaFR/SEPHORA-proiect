import logging
import os

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import recs
from .auth import check_password, current_user, get_db, hash_password, make_token, optional_user
from .db import Base, CartItem, Order, OrderItem, Product, Review, User, engine

log = logging.getLogger("app")
COLD_START_MAX = int(os.getenv("COLD_START_MAX_INTERACTIONS", "3"))

app = FastAPI(title="Sephora Skincare API")
Base.metadata.create_all(engine)


# ------------------
class RegisterIn(BaseModel):
    email: str
    name: str = ""
    password: str


class LoginIn(BaseModel):
    email: str
    password: str


class SkinIn(BaseModel):
    skin_type: str


class CartIn(BaseModel):
    product_id: str
    quantity: int = 1


class QtyIn(BaseModel):
    quantity: int


class ReviewIn(BaseModel):
    product_id: str
    rating: int
    text: str = ""


# ---------- functii ajutatoare ----------
def user_out(u: User) -> dict:
    return {"id": u.id, "email": u.email, "name": u.name, "skin_type": u.skin_type}


def product_out(p: Product) -> dict:
    return {"id": p.id, "name": p.name, "brand": p.brand, "category": p.category,
            "price": p.price, "rating": round(p.rating, 2), "reviews": p.reviews_count,
            "skin_types": [s for s in p.skin_types.split("|") if s], "out_of_stock": p.out_of_stock}


def products_by_ids(db: Session, ids: list[str]) -> list[dict]:
    if not ids:
        return []
    rows = {p.id: p for p in db.scalars(select(Product).where(Product.id.in_(ids)))}
    return [product_out(rows[i]) for i in ids if i in rows]  # păstrăm ordinea de la Recombee


def track(db: Session, user: User, kind: str, pid: str, rating: float | None = None):
    """Numără interacțiunea local și o trimite la Recombee (o eroare Recombee nu oprește aplicația)."""
    user.interactions_count += 1
    db.commit()
    try:
        recs.send_interaction(kind, recs.rid(user.id), pid, rating)
    except Exception as e:
        log.warning("Recombee (%s) a eșuat: %s", kind, e)


def cart_out(db: Session, user: User) -> dict:
    rows = db.execute(select(CartItem, Product).join(Product, Product.id == CartItem.product_id)
                      .where(CartItem.user_id == user.id).order_by(CartItem.id)).all()
    items = [{**product_out(p), "quantity": c.quantity} for c, p in rows]
    return {"items": items, "total": round(sum(i["price"] * i["quantity"] for i in items), 2)}


def has_bought(db: Session, user_id: int, pid: str) -> bool:
    n = db.scalar(select(func.count()).select_from(OrderItem)
                  .join(Order, OrderItem.order_id == Order.id)
                  .where(Order.user_id == user_id, OrderItem.product_id == pid))
    return bool(n)


# ---------- autentificare ----------
@app.post("/api/auth/register")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if "@" not in email or len(body.password) < 6:
        raise HTTPException(400, "Email invalid sau parolă prea scurtă (minim 6 caractere)")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Există deja un cont cu acest email")
    u = User(email=email, name=body.name.strip() or email.split("@")[0],
             password_hash=hash_password(body.password))
    db.add(u)
    db.commit()
    db.refresh(u)
    return {"token": make_token(u.id), "user": user_out(u)}


@app.post("/api/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not u or not check_password(body.password, u.password_hash):
        raise HTTPException(401, "Email sau parolă greșite")
    return {"token": make_token(u.id), "user": user_out(u)}


@app.get("/api/me")
def me(user: User = Depends(current_user)):
    return user_out(user)


@app.put("/api/me/skin-type")
def set_skin_type(body: SkinIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if body.skin_type not in recs.SKIN_TYPES:
        raise HTTPException(400, "Tip de ten invalid")
    user.skin_type = body.skin_type
    db.commit()
    try:
        recs.set_skin_type(recs.rid(user.id), body.skin_type)
    except Exception as e:
        log.warning("Recombee (skin_type) a eșuat: %s", e)
    return user_out(user)


# ---------- produse ----------
SORTS = {"popular": Product.reviews_count.desc(), "rating": Product.rating.desc(),
         "price_asc": Product.price.asc(), "price_desc": Product.price.desc()}


@app.get("/api/categories")
def categories(db: Session = Depends(get_db)):
    rows = db.execute(select(Product.category, func.count()).where(Product.out_of_stock.is_(False))
                      .group_by(Product.category).having(func.count() >= 5)
                      .order_by(func.count().desc())).all()
    return [{"name": c, "count": n} for c, n in rows]


@app.get("/api/products")
def list_products(q: str = "", category: str = "", skin: str = "", sort: str = "popular",
                  limit: int = 24, offset: int = 0, db: Session = Depends(get_db)):
    stmt = select(Product).where(Product.out_of_stock.is_(False))
    if q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(Product.name.ilike(like) | Product.brand.ilike(like))
    if category:
        stmt = stmt.where(Product.category == category)
    if skin in recs.SKIN_TYPES:
        stmt = stmt.where(Product.skin_types.contains(skin))
    if sort == "rating":  # ca un produs cu 1-2 review-uri de 5 stele să nu urce primul
        stmt = stmt.where(Product.reviews_count >= 20)
    stmt = stmt.order_by(SORTS.get(sort, SORTS["popular"]), Product.id).limit(min(limit, 60)).offset(offset)
    return [product_out(p) for p in db.scalars(stmt)]


@app.get("/api/products/{pid}")
def product_detail(pid: str, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    p = db.get(Product, pid)
    if not p:
        raise HTTPException(404, "Produs inexistent")
    out = product_out(p)
    out["highlights"] = [h for h in p.highlights.split("|") if h]
    out["ingredients"] = p.ingredients
    out["can_review"] = False
    out["my_review"] = None
    if user:
        track(db, user, "view", pid)  # vizualizare de produs -> Recombee
        mine = db.scalar(select(Review).where(Review.user_id == user.id, Review.product_id == pid))
        out["can_review"] = has_bought(db, user.id, pid) and mine is None
        out["my_review"] = {"rating": mine.rating, "text": mine.text} if mine else None
    return out


@app.get("/api/products/{pid}/reviews")
def product_reviews(pid: str, db: Session = Depends(get_db)):
    rows = db.execute(select(Review, User.name).join(User, User.id == Review.user_id)
                      .where(Review.product_id == pid).order_by(Review.created_at.desc()).limit(50)).all()
    return [{"rating": r.rating, "text": r.text, "author": name, "created_at": r.created_at.isoformat()}
            for r, name in rows]


# ---------- recomandari ----------
@app.get("/api/recommendations/home")
def home_recs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    mode = "cold_start" if user.interactions_count < COLD_START_MAX else "personal"
    ids: list[str] = []
    try:
        fn = recs.cold_start if mode == "cold_start" else recs.personal
        ids = fn(recs.rid(user.id), user.skin_type)
    except Exception as e:
        log.warning("Recombee (recomandări) a eșuat: %s", e)
    items = products_by_ids(db, ids)
    if not items:  # rezerva: cele mai bine evaluate produse, direct din baza locala
        mode = "fallback"
        stmt = select(Product).where(Product.out_of_stock.is_(False), Product.reviews_count >= 50)
        if user.skin_type:
            stmt = stmt.where(Product.skin_types.contains(user.skin_type))
        stmt = stmt.order_by(Product.rating.desc(), Product.reviews_count.desc()).limit(12)
        items = [product_out(p) for p in db.scalars(stmt)]
    return {"mode": mode, "skin_type": user.skin_type, "items": items}


@app.get("/api/recommendations/similar/{pid}")
def similar_recs(pid: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        ids = recs.similar(pid, recs.rid(user.id))
    except Exception as e:
        log.warning("Recombee (similare) a eșuat: %s", e)
        ids = []
    return products_by_ids(db, ids)


# ---------- cos ----------
@app.get("/api/cart")
def get_cart(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return cart_out(db, user)


@app.post("/api/cart")
def add_to_cart(body: CartIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.get(Product, body.product_id)
    if not p or p.out_of_stock:
        raise HTTPException(404, "Produs indisponibil")
    qty = max(1, min(body.quantity, 20))
    item = db.scalar(select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == p.id))
    if item:
        item.quantity = min(item.quantity + qty, 20)
    else:
        db.add(CartItem(user_id=user.id, product_id=p.id, quantity=qty))
    db.commit()
    track(db, user, "cart", p.id)  # adăugare în coș -> Recombee
    return cart_out(db, user)


@app.put("/api/cart/{pid}")
def set_cart_qty(pid: str, body: QtyIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.scalar(select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == pid))
    if not item:
        raise HTTPException(404, "Produsul nu e în coș")
    item.quantity = max(1, min(body.quantity, 20))
    db.commit()
    return cart_out(db, user)


@app.delete("/api/cart/{pid}")
def remove_from_cart(pid: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.scalar(select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == pid))
    if item:
        db.delete(item)
        db.commit()
    return cart_out(db, user)


# ---------- comenzile fara plata ----------
def orders_out(db: Session, user: User) -> list[dict]:
    orders = db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc())).all()
    reviewed = set(db.scalars(select(Review.product_id).where(Review.user_id == user.id)))
    out = []
    for o in orders:
        rows = db.execute(select(OrderItem, Product).join(Product, Product.id == OrderItem.product_id)
                          .where(OrderItem.order_id == o.id)).all()
        out.append({"id": o.id, "created_at": o.created_at.isoformat(), "total": o.total,
                    "items": [{"product_id": p.id, "name": p.name, "brand": p.brand, "quantity": i.quantity,
                               "unit_price": i.unit_price, "reviewed": p.id in reviewed} for i, p in rows]})
    return out


@app.post("/api/orders")
def place_order(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(CartItem, Product).join(Product, Product.id == CartItem.product_id)
                      .where(CartItem.user_id == user.id)).all()
    if not rows:
        raise HTTPException(400, "Coșul este gol")
    order = Order(user_id=user.id, total=0)
    db.add(order)
    db.flush()
    total, pids = 0.0, []
    for c, p in rows:
        db.add(OrderItem(order_id=order.id, product_id=p.id, quantity=c.quantity, unit_price=p.price))
        total += p.price * c.quantity
        pids.append(p.id)
        db.delete(c)  # golim coșul
    order.total = round(total, 2)
    db.commit()
    for pid in pids:
        track(db, user, "purchase", pid)  # achiziție -> Recombee
    return orders_out(db, user)[0]


@app.get("/api/orders")
def list_orders(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return orders_out(db, user)


# ---------- review-uri (doar pentru produse comandate) ----------
@app.post("/api/reviews")
def add_review(body: ReviewIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not 1 <= body.rating <= 5:
        raise HTTPException(400, "Rating între 1 și 5")
    if not has_bought(db, user.id, body.product_id):
        raise HTTPException(403, "Poți lăsa review doar pentru produse pe care le-ai comandat")
    if db.scalar(select(Review).where(Review.user_id == user.id, Review.product_id == body.product_id)):
        raise HTTPException(409, "Ai lăsat deja un review pentru acest produs")
    db.add(Review(user_id=user.id, product_id=body.product_id, rating=body.rating, text=body.text.strip()))
    db.commit()
    track(db, user, "rating", body.product_id, rating=(body.rating - 3) / 2)  # 1..5 -> -1..1, ca în dataset
    return {"ok": True}
