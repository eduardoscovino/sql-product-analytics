"""Synthetic delivery dataset for week 2 (fictional restaurant "Kumo Kitchen",
a pan-Asian delivery-only kitchen in São Paulo with its own ordering app).

Planted signals:
- ~7% of orders are cancelled (more on Fri/Sat dinner peaks) but still have
  rows in order_items -> revenue must filter status = 'delivered'
- WELCOME30 (30% off the first order, launched 2026-10-01 with an influencer
  campaign) was meant to be once per customer, but the app didn't enforce it:
  some customers used it 2-3 times (orders > unique customers)
- WELCOME30 customers come back much less than full-price first-timers
- influencer channel: lots of new customers, low revenue per customer;
  referral: best revenue per customer
- ramen line (4 dishes) launched 2026-10-15 and quickly becomes a top category
- 3 dishes sold nothing in November (menu cleanup) + 1 dessert added on
  2026-11-30 that hasn't had time to sell yet (trap: don't cut it)
- weekend peaks -> daily revenue is noisy, a 7-day moving average is readable
- second orders typically come ~1-2 weeks after the first

Usage: python generators/week02_repeat_orders.py [seed] [out_dir]
"""
import csv, math, os, random, sys
from datetime import datetime, timedelta, date

random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 42)
OUT = sys.argv[2] if len(sys.argv) > 2 else "docs/week-02"

START = datetime(2026, 9, 1)
END = datetime(2026, 11, 30, 23, 59, 59)
WELCOME_START = datetime(2026, 10, 1)
RAMEN_START = datetime(2026, 10, 15)
RAMEN_PROMO_END = datetime(2026, 11, 1)
COMEBACK_START = datetime(2026, 11, 1)

# item_id, name, category, price, added_at, weight
MENU = [
    (1,  "Salmon combo (16 pcs)",       "sushi",    69.90, "2026-01-10", 10),
    (2,  "Hot roll (10 pcs)",           "sushi",    34.90, "2026-01-10", 9),
    (3,  "Philadelphia uramaki (8 pcs)", "sushi",   32.90, "2026-01-10", 7),
    (4,  "Salmon temaki",               "sushi",    29.90, "2026-01-10", 7),
    (5,  "Sashimi mix (15 pcs)",        "sushi",    74.90, "2026-01-10", 4),
    (6,  "Natto temaki",                "sushi",    27.90, "2026-03-02", 0.08),
    (7,  "Chicken yakisoba",            "wok",      39.90, "2026-01-10", 9),
    (8,  "Pad thai",                    "wok",      44.90, "2026-01-10", 7),
    (9,  "Shrimp fried rice",           "wok",      46.90, "2026-01-10", 5),
    (10, "Kung pao chicken",            "wok",      38.90, "2026-01-10", 5),
    (11, "Pork belly bao (2 pcs)",      "bao",      26.90, "2026-01-10", 6),
    (12, "Mushroom bao (2 pcs)",        "bao",      24.90, "2026-01-10", 3),
    (13, "Salmon poke",                 "poke",     42.90, "2026-01-10", 7),
    (14, "Tofu poke",                   "poke",     36.90, "2026-01-10", 3),
    (15, "Tonkotsu ramen",              "ramen",    49.90, "2026-10-15", 10),
    (16, "Shoyu ramen",                 "ramen",    44.90, "2026-10-15", 6),
    (17, "Spicy miso ramen",            "ramen",    47.90, "2026-10-15", 8),
    (18, "Veggie ramen",                "ramen",    42.90, "2026-10-15", 3),
    (19, "Gyoza (6 pcs)",               "starters", 24.90, "2026-01-10", 10),
    (20, "Spring rolls (4 pcs)",        "starters", 19.90, "2026-01-10", 7),
    (21, "Edamame",                     "starters", 16.90, "2026-01-10", 5),
    (22, "Sunomono salad",              "starters", 15.90, "2026-01-10", 0.1),
    (23, "Mochi (3 pcs)",               "desserts", 18.90, "2026-01-10", 6),
    (24, "Banana spring rolls",         "desserts", 17.90, "2026-01-10", 4),
    (25, "Black sesame ice cream",      "desserts", 16.90, "2026-05-04", 0.12),
    (26, "Matcha tiramisu",             "desserts", 22.90, "2026-11-30", 5),
    (27, "Lychee iced tea",             "drinks",   12.90, "2026-01-10", 8),
    (28, "Soda (can)",                  "drinks",    7.90, "2026-01-10", 9),
    (29, "Ramune",                      "drinks",   14.90, "2026-01-10", 4),
]
DEAD_IN_NOV = {6, 22, 25}
MAINS = {"sushi", "wok", "bao", "poke", "ramen"}
ITEM = {m[0]: m for m in MENU}

def available(dt):
    out = []
    for iid, _, cat, _, added, w in MENU:
        if iid == 26:
            continue  # tiramisu went on the menu on Nov 30 and nobody has ordered it yet
        if datetime.fromisoformat(added) > dt:
            continue
        if iid in DEAD_IN_NOV and dt >= datetime(2026, 11, 1):
            continue
        out.append((iid, cat, w))
    return out

def wpick(pairs):
    tot = sum(w for _, w in pairs)
    r = random.random() * tot
    for k, w in pairs:
        r -= w
        if r <= 0:
            return k
    return pairs[-1][0]

def pick_main_category(dt):
    if dt >= RAMEN_START:
        return wpick([("sushi", .31), ("ramen", .26), ("wok", .19), ("poke", .13), ("bao", .11)])
    return wpick([("sushi", .42), ("wok", .26), ("poke", .17), ("bao", .15)])

def basket(dt):
    avail = available(dt)
    lines = {}
    def add_from(cat):
        opts = [(i, w) for i, c, w in avail if c == cat]
        if opts:
            iid = wpick(opts)
            lines[iid] = lines.get(iid, 0) + 1
    add_from(pick_main_category(dt))
    if random.random() < 0.28:
        add_from(pick_main_category(dt))
    if random.random() < 0.42:
        add_from("starters")
    if random.random() < 0.50:
        add_from("drinks")
        if random.random() < 0.3:
            add_from("drinks")
    if random.random() < 0.16:
        add_from("desserts")
    return lines

DOW_W = [0.85, 0.80, 0.95, 1.0, 1.45, 1.55, 1.25]  # Mon..Sun

def order_time(day):
    """Pick a timestamp on `day` (date): lunch or dinner."""
    if random.random() < 0.34:
        h = random.uniform(11, 14.5)
    else:
        h = random.gauss(20.3, 1.3)
        h = min(max(h, 17.5), 23.9)
    return datetime(day.year, day.month, day.day) + timedelta(hours=h, seconds=random.randint(0, 59))

def nudge_to_weekend(d):
    # people skew their orders towards Fri/Sat/Sun
    if random.random() < 0.3:
        for k in range(0, 3):
            dd = d + timedelta(days=k)
            if dd.weekday() >= 4:
                return dd
    return d

channels = {  # weight before Oct, weight from Oct, p_first_order, p_next (loyalty), p_welcome if eligible
    "organic":       (0.40, 0.28, 0.70, 0.60, 0.30),
    "instagram_ads": (0.30, 0.20, 0.60, 0.52, 0.55),
    "influencer":    (0.10, 0.37, 0.88, 0.46, 0.92),
    "referral":      (0.20, 0.15, 0.82, 0.70, 0.25),
}
platforms = [("android", 0.58), ("ios", 0.42)]

customers, orders, items = [], [], []
oid = 0

def daily_signups(d):
    base = 44 + 0.08 * (d - START).days  # slow organic growth
    if d >= WELCOME_START:
        base += 30  # influencer + WELCOME30 campaign
    return max(0, int(random.gauss(base, 6) * DOW_W[d.weekday()] / 1.12))

cid = 0
d = START
while d <= END:
    for _ in range(daily_signups(d)):
        when = d + timedelta(seconds=random.randint(0, 86399))
        wi = 1 if when >= WELCOME_START else 0
        ch = wpick([(k, v[wi]) for k, v in channels.items()])
        cid += 1
        customers.append((cid, when, ch, wpick(platforms)))
    d += timedelta(days=1)

def place_order(cust_id, when, coupon, pct):
    global oid
    lines = basket(when)
    sub = round(sum(ITEM[i][3] * q for i, q in lines.items()), 2)
    disc = round(sub * pct, 2)
    peak = when.weekday() in (4, 5) and 19 <= when.hour <= 21
    status = "cancelled" if random.random() < (0.13 if peak else 0.05) else "delivered"
    oid += 1
    orders.append([oid, cust_id, when, status, coupon, sub, disc])
    for i, q in lines.items():
        items.append((oid, i, q, ITEM[i][3]))
    return status

for cid_, signup, ch, plat in customers:
    _, _, p_first, p_next, p_welc = channels[ch]
    if random.random() > p_first:
        continue
    t = signup + timedelta(hours=random.expovariate(1 / 30))
    t = order_time(nudge_to_weekend(t.date()))
    if t < signup:
        t = signup + timedelta(minutes=random.randint(5, 60))
    if t > END:
        continue
    used_welcome = t >= WELCOME_START and random.random() < p_welc
    abuser = used_welcome and random.random() < 0.09
    n = 0
    last_delivered = None
    while t <= END:
        n += 1
        coupon, pct = None, 0.0
        if n == 1 and used_welcome:
            coupon, pct = "WELCOME30", 0.30
        elif abuser and n <= 3:
            coupon, pct = "WELCOME30", 0.30
        elif RAMEN_START <= t < RAMEN_PROMO_END and random.random() < 0.22:
            coupon, pct = "RAMEN15", 0.15
        elif t >= COMEBACK_START and last_delivered and (t - last_delivered).days >= 21 and random.random() < 0.6:
            coupon, pct = "COMEBACK20", 0.20
        st = place_order(cid_, t, coupon, pct)
        if st == "delivered":
            last_delivered = t
        # will they order again?
        p = p_next if n > 1 else p_next * (0.42 if used_welcome and not abuser else 1.0)
        if abuser and n < 3:
            p = 0.9
        p = min(0.85, p + 0.04 * (n - 1))
        if st == "cancelled":
            p *= 0.8
        if random.random() > p:
            # win-back email in November brings some lapsed customers back
            if last_delivered and random.random() < 0.10:
                back = max(last_delivered + timedelta(days=21), COMEBACK_START) + timedelta(days=random.uniform(0, 12))
                if back <= END:
                    t = order_time(back.date())
                    continue
            break
        gap = random.lognormvariate(math.log(9 if n == 1 else 11), 0.65)
        nd = nudge_to_weekend((t + timedelta(days=max(1, gap))).date())
        t = order_time(nd)

orders.sort(key=lambda o: o[2])
remap = {}
for new_id, o in enumerate(orders, start=1):
    remap[o[0]] = new_id
    o[0] = new_id
items = sorted(((remap[o], i, q, p) for o, i, q, p in items), key=lambda r: (r[0], r[1]))

fmt = lambda dt: dt.strftime("%Y-%m-%d %H:%M:%S")
os.makedirs(OUT, exist_ok=True)
def write(name, hdr, rows):
    with open(os.path.join(OUT, f"{name}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows)

write("customers", ["customer_id", "signup_at", "acquisition_channel", "platform"],
      [(c, fmt(s), ch, p) for c, s, ch, p in customers])
write("orders", ["order_id", "customer_id", "ordered_at", "status", "coupon_code", "subtotal", "discount"],
      [(o, c, fmt(t), st, cp or "", f"{sb:.2f}", f"{ds:.2f}") for o, c, t, st, cp, sb, ds in orders])
write("order_items", ["order_id", "item_id", "quantity", "unit_price"],
      [(o, i, q, f"{p:.2f}") for o, i, q, p in items])
write("menu", ["item_id", "item_name", "category", "price", "added_at"],
      [(i, n, c, f"{p:.2f}", a) for i, n, c, p, a, _ in MENU])
print(len(customers), "customers", len(orders), "orders", len(items), "order_items")
