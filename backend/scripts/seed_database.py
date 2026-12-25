"""Import the canonical JSON dataset using efficient PostgreSQL upserts."""

import json
from pathlib import Path
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.db.session import Base, engine, SessionLocal
from app.models import Restaurant, Dish

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


def load_json(filename: str):
    with (DATA / filename).open(encoding="utf-8") as f:
        return json.load(f)


def bulk_upsert(session, model, rows, batch_size=500):
    table = model.__table__
    count = 0

    for start in range(0, len(rows), batch_size):
        batch = rows[start:start + batch_size]
        statement = pg_insert(table).values(batch)

        update_values = {
            column.name: getattr(statement.excluded, column.name)
            for column in table.columns
            if column.name != "id"
        }

        statement = statement.on_conflict_do_update(
            index_elements=["id"],
            set_=update_values
        )

        session.execute(statement)
        count += len(batch)

    return count


def seed(session):
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    restaurant_count = bulk_upsert(session, Restaurant, restaurants)
    session.flush()

    dish_count = bulk_upsert(session, Dish, dishes)
    session.commit()

    return restaurant_count, dish_count


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        try:
            r_count, d_count = seed(db)
            print(
                f"Seed complete: {r_count} restaurants, "
                f"{d_count} dishes"
            )
        except Exception:
            db.rollback()
            raise