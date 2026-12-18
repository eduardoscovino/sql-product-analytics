# SQL for Product Analytics

A weekly series of hands-on SQL cases for product analytics. Each week has one business case with 8 questions of increasing difficulty (aggregations → JOINs → subqueries → window functions), written for PMs, POs and junior analysts, and you solve it in an interactive SQL playground that runs entirely in the browser ([DuckDB](https://duckdb.org) compiled to WebAssembly, with PostgreSQL-style SQL close to Snowflake, BigQuery and Databricks). Nothing to install, no account needed.

**▶ Play now:** [eduardoscovino.github.io/sql-product-analytics](https://eduardoscovino.github.io/sql-product-analytics/)

| Week | Theme | Play | Source |
|------|-------|------|--------|
| 01 | The Signup Funnel: traffic, channel quality, onboarding impact, goal tracking | [Open ▶](https://eduardoscovino.github.io/sql-product-analytics/week-01/) | [`docs/week-01`](docs/week-01/) |
| 02 | Orders & Repeat Customers: real revenue, coupon cost, channel value, menu cleanup, repeat rate, time to 2nd order | [Open ▶](https://eduardoscovino.github.io/sql-product-analytics/week-02/) | [`docs/week-02`](docs/week-02/) |
| 03 | The Subscription Health Check: MRR, trial conversion, engagement, churn, upgrades/downgrades, cohort retention | [Open ▶](https://eduardoscovino.github.io/sql-product-analytics/week-03/) | [`docs/week-03`](docs/week-03/) |
| 04 | Stores, Stock & Suppliers: channel mix, category margin, sales per m², stock-outs, dead stock, supplier delays, ABC analysis | [Open ▶](https://eduardoscovino.github.io/sql-product-analytics/week-04/) | [`docs/week-04`](docs/week-04/) |

## Repository layout

```
docs/                  # published by GitHub Pages
  index.html           # series landing page (PT/EN)
  week-01/             # self-contained playground: page + engine + data
  pictures/            # web-sized case banners (WebP) used by the landing page and each week
pictures/              # original case artwork (gitignored, local only)
templates/             # page source per week (case text + questions, PT/EN)
solutions/             # answers: SQL + takeaways (gitignored, local only until release)
generators/            # Python scripts that create each week's synthetic data
build.py               # python build.py 01 -> docs/week-01/index.html (solutions locked)
                       # python build.py 01 --solutions  (release week: solutions published)
```

## Adding a new week
1. Write `generators/weekNN_<theme>.py` and run it to produce the CSVs.
2. Copy `templates/week-01.html` to `templates/week-NN.html`, edit the case and the `Q` array, write `solutions/week-NN-<theme>.sql` and `solutions/week-NN-takeaways.json`, put the CSVs in `docs/week-NN/`, and run `python build.py NN`.
3. Put the case banner in `pictures/` and export web versions to `docs/pictures/` (e.g. `magick pictures/X.png -resize 1200x -quality 80 docs/pictures/week-NN-<case>.webp`, plus a 720px one for the card).
4. Add a case card to `docs/index.html` and the week to the table above.

## Run locally
```bash
cd docs && python -m http.server 8000
# open http://localhost:8000
```
(Opening `index.html` directly from disk won't work: browsers block `fetch()` on `file://`.)

---
Data is synthetic and generated for teaching. Companies in the cases are fictional.
