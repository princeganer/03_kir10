"""Builds the interactive dashboard (one self-contained HTML file) from the raw CSV files.

Run from anywhere:  python code/dashboard/build_dashboard.py
Only totals per store, week, rider and channel go into the file, never raw orders or customers.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/01_raw/Kirana10_Round1_Dataset"
OUT = ROOT / "submission/dashboard.html"
IST = "Asia/Kolkata"

orders = pd.read_csv(RAW / "orders.csv", low_memory=False)
customers = pd.read_csv(RAW / "customers.csv")
refunds = pd.read_csv(RAW / "refunds.csv")
marketing = pd.read_csv(RAW / "marketing_spend.csv")
sessions = pd.read_csv(RAW / "app_sessions_daily.csv", dtype={"app_version": str})
stores = pd.read_csv(RAW / "stores.csv").set_index("store_id")

# cleaning: Indian time, paise to rupees, then flag duplicates and test orders
orders["ts"] = pd.to_datetime(orders["order_ts_utc"], utc=True).dt.tz_convert(IST)
orders["m"] = orders["ts"].dt.month
money = ["gmv", "discount", "delivery_fee"]
paise = orders["store_id"].isin(["P01", "P02", "P03"]) & (orders["ts"] >= pd.Timestamp("2026-09-15", tz=IST))
orders[money] = orders[money].astype(float)
orders.loc[paise, money] /= 100
orders["dup"] = orders.duplicated()
orders["test"] = orders["customer_id"].str.startswith("QA") | (orders["store_id"] == "S000")
cancelled = orders["status"] == "cancelled"
orders["layer"] = np.select([orders["dup"], orders["test"], cancelled], ["dup", "test", "cancel"], "clean")

d = orders[orders["layer"] == "clean"].copy()
d["refund"] = d["order_id"].map(refunds.groupby("order_id")["amount_inr"].sum()).fillna(0)
d["net"] = d["gmv"] - d["discount"] + d["delivery_fee"]
keep = 1 - 0.018 * (d["payment_method"] != "COD")
d["cm"] = keep * d["net"] - 0.76 * d["gmv"] - 38 - 1.5 * d["delivered_minutes"] - d["refund"]
d["late"] = d["delivered_minutes"] > d["promised_minutes"] + 5
d["rf"] = d["refund"] > 0
fest = d["coupon_code"] == "FEST50"
refunded = d[d["rf"]].groupby("customer_id").size()
ring = d["customer_id"].isin(refunded[refunded >= 10].index)

# margin bridge parts, same method as code/vis/vis_data.ipynb
other = d["m"].map(d[d["store_id"] != "B03"].groupby("m")["delivered_minutes"].mean())
b03x = (d["delivered_minutes"] - other).where(d["store_id"] == "B03", 0)
PARTS = {"FEST50 discount": -keep * d["discount"].where(fest, 0), "Basket size": (keep - 0.76) * d["gmv"],
         "Delivery time, all stores": -1.5 * (d["delivered_minutes"] - b03x), "Delivery fees": keep * d["delivery_fee"],
         "B03 extra delays": -1.5 * b03x, "Refunds, all other accounts": -d["refund"].where(~ring, 0),
         "Refund-abuse group": -d["refund"].where(ring, 0), "Other coupons": -keep * d["discount"].where(~fest, 0)}
for i, v in enumerate(PARTS.values()):
    d[f"p{i}"] = v
d = d.assign(one=1, fest=fest, ring=ring, ring_rf=d["rf"] & ring, ring_ref=d["refund"].where(ring, 0), kd=keep * d["discount"])
cols = ["one", "gmv", "net", "discount", "cm", "late", "rf", "refund", "fest", "ring", "ring_rf", "ring_ref", *[f"p{i}" for i in range(8)]]
cube = d.groupby(["store_id", "m"])[cols].sum().astype(float).round(2).reset_index()
layers = orders.groupby(["store_id", "m", "layer"])["gmv"].agg(["size", "sum"]).round(2).reset_index()

day = d["ts"].dt.tz_localize(None).dt.normalize()
d["week"] = day - pd.to_timedelta(day.dt.weekday, unit="D")
weekly = d.groupby(["store_id", "week"])["late"].agg(["sum", "size"]).reset_index()
weekly = weekly[weekly["week"].between("2026-04-06", "2026-11-23")]              # full weeks only

riders = d.groupby("rider_id").agg(store=("store_id", lambda s: s.mode()[0]), n=("one", "size"), rf=("rf", "sum"), amt=("refund", "sum")).reset_index()

customers = customers[~customers["customer_id"].str.startswith("QA")].copy()
su = pd.to_datetime(customers["signup_ts_utc"], utc=True).dt.tz_convert(IST)
customers["m"] = su.dt.month
signups = customers[(su >= "2026-04-01")].groupby(["city", "m", "acquisition_channel"]).size().reset_index(name="n")
marketing["m"] = marketing["date_ist"].str[5:7].astype(int)
spend = marketing.groupby(["city", "m", "channel"])["spend_inr"].sum().round(2).reset_index()
app = sessions[sessions["date_ist"] >= "2026-09-01"].groupby(["city", "app_version"])[["orders_placed", "sessions"]].sum().reset_index()

# what-if inputs: November, same method as the board report
nov = d[d["m"] == 11]
nf = nov[nov["fest"] & ~nov["ring"]]
clean = orders[orders["layer"].isin(["clean", "cancel"])].groupby(["store_id", "m"]).size().unstack()
peers = ["B01", "B02", "B04"]
b03_lost = clean.loc["B03", 8] * clean.loc[peers, 11].sum() / clean.loc[peers, 8].sum() - clean.loc["B03", 11]
is_b03 = nov["store_id"] == "B03"
b03_cost = 1.5 * (nov.loc[is_b03, "delivered_minutes"].mean() - nov.loc[~is_b03, "delivered_minutes"].mean()) * is_b03.sum()
sn = sessions[sessions["date_ist"] >= "2026-11-01"].pivot_table(index="city", columns="app_version", values=["orders_placed", "sessions"], aggfunc="sum")
up = (sn["orders_placed"]["5.0"] / sn["sessions"]["5.0"]) / (sn["orders_placed"].sum(axis=1) / sn["sessions"].sum(axis=1)) - 1
v5 = (up * nov.groupby(nov["store_id"].map(stores["city"])).size())[["Bengaluru", "Mumbai", "Delhi", "Hyderabad"]].sum()
whatif = {"n": len(nov), "cm": nov["cm"].sum(), "festN": len(nf), "festCm": nf["cm"].sum(), "festKd": nf["kd"].sum(),
          "ringN": int(nov["ring"].sum()), "ringCm": nov.loc[nov["ring"], "cm"].sum(), "b03Cost": b03_cost, "b03Lost": b03_lost, "v5": v5,
          "normal": d.loc[(d["m"] == 9) & ~d["ring"], "cm"].mean(), "mkt": marketing.loc[marketing["m"] == 11, "spend_inr"].sum(),
          "infl": marketing.loc[(marketing["m"] == 11) & (marketing["channel"] == "influencer"), "spend_inr"].sum()}

# must match the answer sheet and the board report
cm = d.groupby("m")["cm"].mean()
assert len(d) == 473660 and round(d.loc[d["m"] == 10, "net"].sum()) == 24441777
assert (round(cm[9], 2), round(cm[11], 2)) == (18.13, -69.92)
assert abs(cube["cm"].sum() - (cube[[f"p{i}" for i in range(8)]].sum().sum() - 38 * len(d))) < 50
assert round(d["ring_ref"].sum()) == 2064098

rows = lambda t: json.loads(t.to_json(orient="values", date_format="iso"))
weekly["week"] = weekly["week"].dt.strftime("%Y-%m-%d")
data = {"stores": [[i, r.city, str(r.open_date), int(r.current_pickers)] for i, r in stores.iterrows()], "parts": list(PARTS),
        "cubeCols": ["store", "m", "n", *cols[1:]], "cube": rows(cube), "layers": rows(layers), "weekly": rows(weekly), "riders": rows(riders.round(2)),
        "signups": rows(signups), "spend": rows(spend), "app": rows(app), "whatif": {k: round(float(v), 4) for k, v in whatif.items()}}
html = (Path(__file__).parent / "template.html").read_text(encoding="utf-8")
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":"))), encoding="utf-8")
print(f"Totals match the answer sheet. Wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")
