"""Import the challenge's canonical JSON dataset into the configured database."""
import json
import os
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import Base, engine, SessionLocal
from app.models import Restaurant, Dish

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

def load_json(filename: str):
    with (DATA / filename).open(encoding="utf-8") as f:
        return json.load(f)

def seed(session: Session):
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")
    # Idempotent seed: update existing rows and insert missing rows; do not duplicate.
    for row in restaurants:
        obj = session.get(Restaurant, row["id"])
        if obj is None:
            obj = Restaurant(id=row["id"], **{k:v for k,v in row.items() if k != "id"})
            session.add(obj)
        else:
            for k, v in row.items():
                if k != "id": setattr(obj, k, v)
    session.flush()
    for row in dishes:
        obj = session.get(Dish, row["id"])
        if obj is None:
            obj = Dish(id=row["id"], **{k:v for k,v in row.items() if k != "id"})
            session.add(obj)
        else:
            for k, v in row.items():
                if k != "id": setattr(obj, k, v)
    session.commit()
    return len(restaurants), len(dishes)

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        r_count, d_count = seed(db)
        print(f"Seed complete: {r_count} restaurants, {d_count} dishes")
