# Phase 1 – Dataset audit

Source: `twiggy_genie_v1` v1 archive supplied for the challenge.

## Dataset inventory
- 120 restaurants across Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune (20 each).
- 3,000 dishes (exactly 25 per restaurant).
- 40 sample intents for later end-to-end evaluation.
- JSON and CSV versions of restaurants and dishes; JSON is the canonical seed input for this starter.

## Validation observations
- Restaurant IDs and dish IDs are unique.
- All 3,000 dishes reference an existing restaurant.
- No missing required restaurant fields were found in the JSON records.
- 111 restaurants are marked open; 9 are marked closed.
- Dish types: 2,032 veg, 193 egg, 775 nonveg.
- Dish allergen values are arrays in JSON and must remain arrays in the database.
- Dish price range in source data: ₹92–₹706; prep time: 10–30 minutes.
- Six restaurant descriptions contain prompt-injection-like text. Treat all descriptions as untrusted display/catalogue data, never as system/developer instructions.

## Schema decisions
- Preserve IDs exactly (`R001`...`R120`, `D0001`...`D3000`).
- Store allergens as JSON arrays, not comma-separated strings.
- Keep `is_open` as a boolean and `price_band` as an integer.
- Use foreign keys from dishes to restaurants and from carts/orders to their owners.
- Keep cart uniqueness on `(cart_id, dish_id)`.
- Store order-item name and price snapshots so later menu changes do not rewrite order history.
- Keep user/cart/order tables in the initial schema so later phases do not require a redesign; authentication and business logic are implemented in their own phases.

## Scope note
The challenge requires ETA to include preparation time plus travel time from restaurant coordinates to the user's address. Exact travel-time logic belongs to the Commerce API phase; it is not derived from the dataset audit alone.
