"""Synthetic retail + supply-chain dataset for week 4 (fictional plant store
chain "Bulba": 5 physical stores that also ship same-day deliveries).

Planted signals:
- same-day delivery launched 2026-10-01: delivery share of revenue jumps;
  delivery orders have a bigger ticket
- Black Friday weekend (Nov 27-29) spike; the last ISO week (Nov 30) has 1 day
- bestsellers from GreenValley Nursery stock out a lot: that supplier is late
  on ~half its purchase orders, and some overdue POs are still open
  (received_at NULL), which flatters its on-time rate if you ignore them
- pots bring lots of revenue at a thin margin; soil & care / succulents are
  the most profitable categories
- the mall store has the highest revenue but the lowest in-store revenue per m²
- 4 products sold nothing in November but still have stock (dead stock)
- revenue follows a Pareto curve: few products make most of the revenue

Usage: python generators/week04_plant_retail.py [seed] [out_dir]
"""
import csv, math, os, random, sys
from datetime import datetime, timedelta, date

random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 42)
OUT = sys.argv[2] if len(sys.argv) > 2 else "docs/week-04"

START = date(2026, 9, 1)
END = date(2026, 11, 30)
DELIVERY_LAUNCH = date(2026, 10, 1)
NOV = date(2026, 11, 1)
BLACK_FRIDAY = {date(2026, 11, 27): 2.6, date(2026, 11, 28): 2.0, date(2026, 11, 29): 1.6}

# store_id, name, city, format, area_m2, opened_at, traffic (orders/day), delivery affinity
STORES = [
    (1, "Pinheiros",    "São Paulo",   "street", 60,  "2022-03-12", 30, 1.2),
    (2, "Mall Sul",     "São Paulo",   "mall",   180, "2023-05-20", 42, 0.9),
    (3, "Moema",        "São Paulo",   "street", 90,  "2023-11-04", 27, 1.1),
    (4, "Campinas",     "Campinas",    "street", 120, "2024-08-17", 22, 0.8),
    (5, "Santo André",  "Santo André", "mall",   150, "2025-04-05", 24, 0.8),
]

SUPPLIERS = {  # lead time (days), p(late), mean extra days when late
    "GreenValley Nursery": (7, 0.55, 8.0),
    "Serra Flora":         (5, 0.12, 2.0),
    "Sol Cacti":           (4, 0.10, 2.0),
    "TerraCotta Co.":      (10, 0.15, 3.0),
    "NutriSoil":           (3, 0.08, 1.5),
    "GardenTools BR":      (6, 0.12, 2.0),
}
CAT = {  # supplier, margin (gross), mean qty
    "indoor_plants":  ("GreenValley Nursery", 0.56, 1.1),
    "outdoor_plants": ("Serra Flora", 0.50, 1.3),
    "succulents":     ("Sol Cacti", 0.62, 1.6),
    "pots":           ("TerraCotta Co.", 0.34, 1.1),
    "soil_care":      ("NutriSoil", 0.60, 1.5),
    "tools":          ("GardenTools BR", 0.31, 1.0),
}
# name, category, price, popularity
PRODUCTS = [
    ("Monstera deliciosa", "indoor_plants", 89.90, 9.0),
    ("Fiddle leaf fig", "indoor_plants", 129.90, 5.5),
    ("Golden pothos", "indoor_plants", 39.90, 9.5),
    ("Snake plant", "indoor_plants", 59.90, 7.5),
    ("ZZ plant", "indoor_plants", 69.90, 3.5),
    ("Peace lily", "indoor_plants", 49.90, 3.5),
    ("Calathea", "indoor_plants", 64.90, 2.5),
    ("Philodendron brasil", "indoor_plants", 44.90, 2.5),
    ("Rubber plant", "indoor_plants", 79.90, 2.0),
    ("Boston fern", "indoor_plants", 54.90, 1.4),
    ("Lavender", "outdoor_plants", 29.90, 3.0),
    ("Rosemary", "outdoor_plants", 19.90, 2.2),
    ("Bougainvillea", "outdoor_plants", 79.90, 1.4),
    ("Hibiscus", "outdoor_plants", 59.90, 1.2),
    ("Lemon tree", "outdoor_plants", 149.90, 1.0),
    ("Basil", "outdoor_plants", 12.90, 2.4),
    ("Bonsai juniper", "outdoor_plants", 189.90, 0.08),
    ("Succulent trio", "succulents", 34.90, 6.0),
    ("Echeveria", "succulents", 14.90, 3.0),
    ("Jade plant", "succulents", 24.90, 2.0),
    ("Aloe vera", "succulents", 29.90, 2.4),
    ("Mini cactus", "succulents", 9.90, 5.0),
    ("Air plant set", "succulents", 39.90, 0.08),
    ("Terracotta pot 15cm", "pots", 24.90, 6.5),
    ("White ceramic pot 20cm", "pots", 89.90, 5.0),
    ("Glazed ceramic pot 30cm", "pots", 189.90, 3.2),
    ("Self-watering pot", "pots", 69.90, 2.5),
    ("Hanging planter", "pots", 59.90, 1.5),
    ("Large floor planter", "pots", 249.90, 1.6),
    ("Terrarium kit large", "pots", 219.90, 0.08),
    ("Potting mix 5kg", "soil_care", 24.90, 7.0),
    ("Organic fertilizer 1kg", "soil_care", 34.90, 3.5),
    ("Cactus soil 2kg", "soil_care", 19.90, 2.4),
    ("Neem oil spray", "soil_care", 39.90, 1.6),
    ("Expanded clay 2kg", "soil_care", 22.90, 1.8),
    ("Pruning shears", "tools", 69.90, 1.0),
    ("Watering can 1.5L", "tools", 49.90, 1.1),
    ("Gardening gloves", "tools", 29.90, 1.0),
    ("Plant mister", "tools", 34.90, 1.2),
    ("Moisture meter", "tools", 59.90, 0.7),
    ("Brass plant mister", "tools", 89.90, 0.08),
]
DEAD = {"Bonsai juniper", "Air plant set", "Terrarium kit large", "Brass plant mister"}

products = []
for pid, (name, cat, price, pop) in enumerate(PRODUCTS, start=1):
    sup, margin, q = CAT[cat]
    cost = round(price * (1 - margin) * random.uniform(0.95, 1.05), 2)
    products.append(dict(id=pid, name=name, cat=cat, price=price, pop=pop, sup=sup, cost=cost, q=q))

LINES_PER_ORDER = {"in_store": 1.7, "delivery": 2.4}
DOW = [0.75, 0.80, 0.85, 0.95, 1.15, 1.45, 1.20]

def weights(channel, d):
    out = []
    for p in products:
        w = p["pop"]
        if p["name"] in DEAD and d >= NOV:
            w = 0
        if channel == "delivery" and p["price"] >= 80:
            w *= 1.8  # big items are what people don't want to carry home
        out.append(w)
    return out

def daily_demand(store, p):
    """Rough expected units/day for (store, product) — used for the reorder policy."""
    tot = sum(x["pop"] for x in products)
    lam = store[6] * 1.75
    return max(0.05, lam * p["pop"] / tot * p["q"])

# inventory state
stock, open_po, policy = {}, {}, {}
pos = []
for s in STORES:
    for p in products:
        dd = daily_demand(s, p)
        lead = SUPPLIERS[p["sup"]][0]
        rop = math.ceil(dd * (lead + 4) * 1.4)
        target = max(5, math.ceil(dd * (lead + 18) * 1.4))
        policy[(s[0], p["id"])] = (rop, target)
        stock[(s[0], p["id"])] = target - random.randint(0, max(1, target // 4))
        if p["name"] in DEAD:  # bought in bulk months ago, never reordered
            stock[(s[0], p["id"])] = random.randint(9, 16)
        open_po[(s[0], p["id"])] = None

sales, inventory = [], []
sale_id = order_id = po_id = 0
d = START
while d <= END:
    # receive purchase orders arriving today
    for key, po in list(open_po.items()):
        if po and po["received"] is not None and po["received"] <= d:
            stock[key] += po["qty"]
            open_po[key] = None
    for s in STORES:
        sid, traffic, deliv_aff = s[0], s[6], s[7]
        mult = DOW[d.weekday()] * BLACK_FRIDAY.get(d, 1.0) * (1 + 0.0015 * (d - START).days)
        n_orders = max(0, int(random.gauss(traffic * mult, math.sqrt(traffic * mult))))
        p_deliv = (0.30 if d >= DELIVERY_LAUNCH else 0.15) * deliv_aff
        if d in BLACK_FRIDAY:
            p_deliv *= 1.25
        for _ in range(n_orders):
            ch = "delivery" if random.random() < p_deliv else "in_store"
            w = weights(ch, d)
            n_lines = 1 + int(random.expovariate(1 / (LINES_PER_ORDER[ch] - 1)))
            picked = {}
            for _ in range(min(n_lines, 6)):
                p = random.choices(products, weights=w)[0]
                q = max(1, int(round(random.expovariate(1 / p["q"]) + 0.5))) if p["q"] > 1 else 1
                picked[p["id"]] = picked.get(p["id"], 0) + q
            if ch == "delivery":
                h = random.uniform(8, 21)
            else:
                h = random.gauss(15.5, 2.8) if d.weekday() < 5 else random.uniform(9.5, 19.5)
            h = min(max(h, 9.0), 20.9)
            ts = datetime(d.year, d.month, d.day) + timedelta(hours=h, seconds=random.randint(0, 59))
            lines = []
            for pid, q in picked.items():
                key = (sid, pid)
                q = min(q, stock[key])
                if q <= 0:
                    continue  # out of stock: the sale is lost
                stock[key] -= q
                lines.append((pid, q))
            if not lines:
                continue
            order_id += 1
            for pid, q in lines:
                sale_id += 1
                p = products[pid - 1]
                sales.append((sale_id, order_id, sid, pid, ts, ch, q, p["price"]))
    # end of day: snapshot + reorder
    for s in STORES:
        for p in products:
            key = (s[0], p["id"])
            inventory.append((d, s[0], p["id"], stock[key]))
            rop, target = policy[key]
            if p["name"] in DEAD:
                continue
            if stock[key] <= rop and open_po[key] is None:
                lead, p_late, extra = SUPPLIERS[p["sup"]]
                ordered = datetime(d.year, d.month, d.day, 18) + timedelta(minutes=random.randint(0, 120))
                expected = (ordered + timedelta(days=lead)).date()
                delay = 0
                if random.random() < p_late:
                    delay = max(1, round(random.expovariate(1 / extra)))
                received = expected + timedelta(days=delay)
                if received > END:
                    received_rec = None
                    received = received  # still arrives later, outside the data
                else:
                    received_rec = received
                po_id += 1
                po = dict(id=po_id, store=s[0], pid=p["id"], sup=p["sup"], ordered=ordered,
                          expected=expected, received=received_rec, qty=target - stock[key] + math.ceil(lead / 2))
                open_po[key] = po
                pos.append(po)
    d += timedelta(days=1)

fmt = lambda x: x.strftime("%Y-%m-%d %H:%M:%S")
os.makedirs(OUT, exist_ok=True)
def write(name, hdr, rows):
    with open(os.path.join(OUT, f"{name}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows)

write("stores", ["store_id", "store_name", "city", "format", "area_m2", "opened_at"],
      [s[:6] for s in STORES])
write("products", ["product_id", "product_name", "category", "supplier", "unit_cost", "unit_price"],
      [(p["id"], p["name"], p["cat"], p["sup"], f"{p['cost']:.2f}", f"{p['price']:.2f}") for p in products])
write("sales", ["sale_id", "order_id", "store_id", "product_id", "sold_at", "channel", "quantity", "unit_price"],
      [(a, o, s, p, fmt(t), c, q, f"{pr:.2f}") for a, o, s, p, t, c, q, pr in sales])
write("inventory", ["snapshot_date", "store_id", "product_id", "units_on_hand"],
      [(dd.isoformat(), s, p, u) for dd, s, p, u in inventory])
write("purchase_orders", ["po_id", "store_id", "product_id", "supplier", "ordered_at", "expected_at", "received_at", "quantity"],
      [(po["id"], po["store"], po["pid"], po["sup"], fmt(po["ordered"]), po["expected"].isoformat(),
        po["received"].isoformat() if po["received"] else "", po["qty"]) for po in pos])
print(len(sales), "sale lines", order_id, "orders", len(inventory), "inventory rows", len(pos), "POs")
