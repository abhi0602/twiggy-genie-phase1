import json
from pathlib import Path
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from app.db.session import Base
from app.models import Restaurant, Dish
from scripts.seed_database import seed

ROOT = Path(__file__).resolve().parents[2]

def test_seed_loads_expected_dataset(tmp_path, monkeypatch):
    import scripts.seed_database as seeder
    monkeypatch.setattr(seeder, "DATA", ROOT / "data")
    engine = create_engine(f"sqlite:///{tmp_path}/test.db")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        assert seed(session) == (120, 3000)
        assert session.scalar(select(func.count()).select_from(Restaurant)) == 120
        assert session.scalar(select(func.count()).select_from(Dish)) == 3000
        assert session.get(Restaurant, "R001") is not None
        assert session.get(Dish, "D0001").restaurant_id == "R001"
        assert session.scalar(select(func.count()).select_from(Dish).where(Dish.restaurant_id == "R001")) == 25
        assert seed(session) == (120, 3000)  # idempotent
        assert session.scalar(select(func.count()).select_from(Dish)) == 3000
