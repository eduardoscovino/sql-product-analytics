"""Synthetic subscription-streaming dataset for week 3 (fictional e-learning
platform "Edora": video courses, 7-day free trial, then a monthly plan).

Planted signals:
- plans basic < plus < pro; active subscribers have ended_at = NULL
- plan changes close one subscription row and open another on the same day,
  so "a row ended" is NOT the same as "the customer churned" (Q5 trap)
- learning streaks (daily goal) launched 2026-09-15: people come back more
  often, in shorter sessions (sessions per user up, minutes per session down)
  and they churn less (later cohorts retain better)
- new pricing page with plan comparison launched 2026-10-01: upgrades jump
- trial engagement drives conversion: 0 min ~ almost nobody pays,
  3h+ in the trial ~ most pay
- instagram_ads: lots of signups, weak trial-to-paid; referral / youtube: best
- languages: biggest catalog, low minutes per course; data_ai: small catalog,
  most watched
- snapshot 2026-12-01: late signups are still in trial / immature cohorts

Usage: python generators/week03_subscriptions.py [seed] [out_dir]
"""
import csv, math, os, random, sys
from datetime import datetime, timedelta

random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 42)
OUT = sys.argv[2] if len(sys.argv) > 2 else "docs/week-03"

START = datetime(2026, 6, 1)
END = datetime(2026, 11, 30, 23, 59, 59)
STREAKS = datetime(2026, 9, 15)
PRICING = datetime(2026, 10, 1)
TRIAL_DAYS = 7

PLANS = [("basic", 29.90), ("plus", 49.90), ("pro", 89.90)]
PRICE = dict(PLANS)
RANK = {"basic": 0, "plus": 1, "pro": 2}

# category: (courses, weight per course in viewing)
CATS = {
    "data_ai":     ["SQL for Beginners", "Python for Data Analysis", "Intro to Machine Learning",
                    "Power BI from Zero", "Statistics Without Fear"],
    "programming": ["JavaScript Essentials", "Web Development Bootcamp", "Git & GitHub", "React in Practice",
                    "APIs Explained"],
    "design":      ["UX Fundamentals", "Figma for Everyone", "Design Systems", "Product Design Portfolio"],
    "business":    ["Product Management 101", "Excel for Business", "Finance for Non-Finance People",
                    "Negotiation Skills", "OKRs in Practice", "Leadership for New Managers"],
    "marketing":   ["Digital Marketing Basics", "SEO in 30 Days", "Copywriting That Converts", "Growth Marketing"],
    "languages":   ["English A1", "English A2", "English B1", "English for Meetings", "Spanish A1", "Spanish A2",
                    "Spanish B1", "French A1", "French A2", "German A1", "Italian A1", "Japanese A1"],
}
CAT_W = {"data_ai": 0.30, "programming": 0.20, "business": 0.17, "design": 0.12, "marketing": 0.10, "languages": 0.11}
courses, by_cat = [], {}
cid = 0
for cat, titles in CATS.items():
    for t in titles:
        cid += 1
        rel = datetime(2025, 1, 15) + timedelta(days=random.randint(0, 480))
        if t in ("Power BI from Zero", "React in Practice"):
            rel = datetime(2026, 10, 20)  # new releases
        courses.append((cid, t, cat, rel))
        by_cat.setdefault(cat, []).append((cid, rel, random.uniform(0.5, 1.5)))

channels = {  # signup weight, p(no trial viewing), conversion multiplier
    "organic":       (0.32, 0.22, 1.00),
    "instagram_ads": (0.33, 0.42, 0.55),
    "youtube_ads":   (0.20, 0.18, 1.15),
    "referral":      (0.15, 0.12, 1.30),
}
platforms = [("web", 0.45), ("android", 0.35), ("ios", 0.20)]

def wpick(pairs):
    tot = sum(w for _, w in pairs); r = random.random() * tot
    for k, w in pairs:
        r -= w
        if r <= 0:
            return k
    return pairs[-1][0]

users, subs, sessions = [], [], []

def pick_course(fav, t):
    cat = fav if random.random() < 0.65 else wpick(list(CAT_W.items()))
    opts = [(c, w) for c, rel, w in by_cat[cat] if rel <= t]
    return wpick(opts)

def watch(uid, fav, t0, t1, rate, interest):
    """Poisson sessions between t0 and t1; rate = sessions/day before streaks."""
    t = t0
    while True:
        streak = t >= STREAKS
        r = rate * (1.6 if streak else 1.0)
        t = t + timedelta(days=random.expovariate(r))
        if t >= t1 or t > END:
            return
        h = t.hour
        if h < 7 and t.replace(hour=7) >= t0:
            t = t.replace(hour=random.choice([7, 12, 19, 20, 21, 22]))
        mins = random.lognormvariate(math.log(32 * interest * (0.58 if t >= STREAKS else 1.0)), 0.55)
        sessions.append([uid, pick_course(fav, t), t, max(1, min(180, round(mins)))])

uid = 0
d = START
while d <= END:
    n = int(random.gauss(22 + 0.11 * (d - START).days, 4))
    for _ in range(max(0, n)):
        uid += 1
        su = d + timedelta(seconds=random.randint(0, 86399))
        ch = wpick([(k, v[0]) for k, v in channels.items()])
        users.append((uid, su, ch, wpick(platforms)))
        _, p_none, conv_mult = channels[ch]
        fav = wpick(list(CAT_W.items()))
        interest = min(1.4, max(0.35, random.gauss(0.85, 0.25)))
        trial_end = su + timedelta(days=TRIAL_DAYS)
        n_before = len(sessions)
        if random.random() > p_none:
            watch(uid, fav, su, trial_end, 0.55 * interest + 0.1, interest)
        trial_min = sum(s[3] for s in sessions[n_before:])
        if trial_end > END:
            continue  # still in trial at snapshot
        if trial_min == 0:   p = 0.03
        elif trial_min < 60: p = 0.14
        elif trial_min < 180: p = 0.33
        else:                p = 0.55
        if trial_end >= STREAKS:
            p *= 1.25  # streaks build a habit during the trial
        if random.random() > min(0.9, p * conv_mult):
            continue
        # subscriber lifecycle
        plan = wpick([("basic", 0.50), ("plus", 0.38), ("pro", 0.12)])
        start = trial_end + timedelta(minutes=random.randint(1, 600))
        cur_start = start
        t = start
        active = True
        while active:
            month_end = t + timedelta(days=30)
            # viewing this month
            decay = max(0.25, 1 - 0.08 * ((t - start).days / 30))
            watch(uid, fav, t, min(month_end, END), (0.30 * interest + 0.05) * decay, interest)
            # plan change inside the month? (the new pricing page makes upgrades more likely)
            when = t + timedelta(days=random.uniform(3, 29), hours=random.uniform(0, 12))
            up_p = (0.08 if when >= PRICING else 0.03) * (1.3 if interest > 0.9 else 0.8)
            down_p = 0.035
            r = random.random()
            if r < up_p and plan != "pro":
                new = "plus" if plan == "basic" else "pro"
            elif r < up_p + down_p and plan != "basic":
                new = "basic" if plan == "plus" else "plus"
            else:
                new = None
            if new and when <= END:
                subs.append([uid, plan, PRICE[plan], cur_start, when])
                plan, cur_start = new, when
            # churn at renewal?
            h = {"basic": 0.24, "plus": 0.18, "pro": 0.15}[plan]
            h *= 1.55 - interest
            if month_end >= STREAKS:
                h *= 0.62
            if random.random() < h:
                end = month_end - timedelta(days=random.uniform(0, 6), hours=random.uniform(0, 12))
                end = max(end, cur_start + timedelta(hours=2))
                if end <= END:
                    subs.append([uid, plan, PRICE[plan], cur_start, end])
                    while sessions and sessions[-1][0] == uid and sessions[-1][2] > end:
                        sessions.pop()
                    active = False
                    break
            if month_end > END:
                break
            t = month_end
        if active:
            subs.append([uid, plan, PRICE[plan], cur_start, None])
    d += timedelta(days=1)

subs.sort(key=lambda s: s[3])
sessions.sort(key=lambda s: s[2])
fmt = lambda dt: dt.strftime("%Y-%m-%d %H:%M:%S") if dt else ""
os.makedirs(OUT, exist_ok=True)
def write(name, hdr, rows):
    with open(os.path.join(OUT, f"{name}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
write("users", ["user_id", "signup_at", "acquisition_channel", "platform"],
      [(u, fmt(s), c, p) for u, s, c, p in users])
write("subscriptions", ["subscription_id", "user_id", "plan", "monthly_price", "started_at", "ended_at"],
      [(i, u, p, f"{pr:.2f}", fmt(a), fmt(b)) for i, (u, p, pr, a, b) in enumerate(subs, start=1)])
write("watch_sessions", ["session_id", "user_id", "course_id", "started_at", "minutes_watched"],
      [(i, u, c, fmt(t), m) for i, (u, c, t, m) in enumerate(sessions, start=1)])
write("courses", ["course_id", "title", "category", "released_at"],
      [(c, t, cat, r.strftime("%Y-%m-%d")) for c, t, cat, r in courses])
print(len(users), "users", len(subs), "subscriptions", len(sessions), "sessions", len(courses), "courses")
