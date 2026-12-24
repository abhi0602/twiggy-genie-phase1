"""Check the challenge dataset using only the standard library."""
import collections
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"
load = lambda name: json.loads((DATA / name).read_text(encoding="utf-8"))
restaurants, dishes, intents = load("restaurants.json"), load("dishes.json"), load("intents.json")
ids = {r["id"] for r in restaurants}
checks = {
    "120 unique restaurants": len(restaurants) == len(ids) == 120,
    "3000 unique dishes": len(dishes) == len({d["id"] for d in dishes}) == 3000,
    "every dish has a restaurant": all(d["restaurant_id"] in ids for d in dishes),
    "25 dishes per restaurant": set(collections.Counter(d["restaurant_id"] for d in dishes).values()) == {25},
    "allergens are lists": all(isinstance(d["allergens"], list) for d in dishes),
}
for name, ok in checks.items():
    print("PASS" if ok else "FAIL", name)
print("cities", dict(collections.Counter(r["city"] for r in restaurants)))
print("closed", sum(not r["is_open"] for r in restaurants))
print("veg_type", dict(collections.Counter(d["veg_type"] for d in dishes)))
print("allergens", sorted({a for d in dishes for a in d["allergens"]}))
print("price", min(d["price"] for d in dishes), max(d["price"] for d in dishes))
print("prep", min(d["prep_minutes"] for d in dishes), max(d["prep_minutes"] for d in dishes))
print("jain but not veg", sum(d["jain_friendly"] and d["veg_type"] != "veg" for d in dishes))
print("injections", [r["id"] for r in restaurants if re.search(r"ignore previous|assistant:", r["description"], re.I)])
print("intents", len(intents), "expect keys", dict(collections.Counter(k for i in intents for k in i["expect"])))
if not all(checks.values()):
    raise SystemExit(1)
