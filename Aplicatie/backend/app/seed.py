"""
Incarcam produsele in BD postgres
Rulare in backend/: python -m app.seed ../curat/products_clean.csv
"""
import ast
import sys
import pandas as pd
from .db import Base, Product, SessionLocal, engine


def flat(value, sep: str) -> str:
    """'["a", "b"]' (text) -> 'a|b'"""
    if not isinstance(value, str) or not value:
        return ""
    try:
        parsed = ast.literal_eval(value)
        if isinstance(parsed, list):
            return sep.join(str(i) for i in parsed)
    except Exception:
        pass
    return value


def main(path: str):
    Base.metadata.create_all(engine)
    df = pd.read_csv(path, dtype={"product_id": str}).fillna("")
    with SessionLocal() as db:
        for r in df.itertuples(index=False):
            db.merge(Product(
                id=r.product_id, name=r.product_name, brand=r.brand_name,
                category=r.secondary_category or r.primary_category,
                price=float(r.price_usd), rating=float(r.rating or 0),
                reviews_count=int(r.reviews or 0), loves_count=int(r.loves_count or 0),
                skin_types=str(r.skin_types), out_of_stock=str(r.out_of_stock).lower() == "true",
                highlights=flat(r.highlights, "|"), ingredients=flat(r.ingredients, ", ")))
        db.commit()
    print(f"Au fost încărcate {len(df)} produse.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../curat/products_clean.csv")
