"""Builds the Round 1 submission PDF (answer sheet + board report) from the raw CSV files.

Run from anywhere:  python code/report/build_report.py
Needs pandas, numpy, matplotlib, and Edge or Chrome (used to print the PDF).
"""
import io
import subprocess
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# Fill these in before submitting
TEAM_NAME, TEAM_CODE, CODE_LINK = "TeamName", "", ""

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/01_raw/Kirana10_Round1_Dataset"
OUT = ROOT / "submission"
IST = "Asia/Kolkata"

# ---------------------------------------------------------------- load and clean
orders = pd.read_csv(RAW / "orders.csv", low_memory=False)
customers = pd.read_csv(RAW / "customers.csv")
refunds = pd.read_csv(RAW / "refunds.csv")
marketing = pd.read_csv(RAW / "marketing_spend.csv")
sessions = pd.read_csv(RAW / "app_sessions_daily.csv", dtype={"app_version": str})
stores = pd.read_csv(RAW / "stores.csv")

orders["ts"] = pd.to_datetime(orders["order_ts_utc"], utc=True).dt.tz_convert(IST)
orders["month"] = orders["ts"].dt.month
raw_gmv_nov = orders.loc[orders["month"] == 11, "gmv"].sum()
paise = orders["store_id"].isin(["P01", "P02", "P03"]) & (orders["ts"] >= pd.Timestamp("2026-09-15", tz=IST))
money = ["gmv", "discount", "delivery_fee"]
orders[money] = orders[money].astype(float)
orders.loc[paise, money] /= 100
assert (orders["gmv"] / orders["items"]).max() < 1000

orders["dup"] = orders.duplicated()
orders["test"] = orders["customer_id"].str.startswith("QA") | (orders["store_id"] == "S000")
clean = orders[~orders["dup"] & ~orders["test"]]
d = clean[clean["status"] == "delivered"].copy()

customers = customers[~customers["customer_id"].str.startswith("QA")].copy()
customers["signup"] = pd.to_datetime(customers["signup_ts_utc"], utc=True).dt.tz_convert(IST)
customers["smonth"] = customers["signup"].dt.year * 100 + customers["signup"].dt.month

# ---------------------------------------------------------------- margin per order
d["refund"] = d["order_id"].map(refunds.groupby("order_id")["amount_inr"].sum()).fillna(0)
d["net"] = d["gmv"] - d["discount"] + d["delivery_fee"]
d["keep"] = 1 - 0.018 * (d["payment_method"] != "COD")
d["cm"] = d["keep"] * d["net"] - 0.76 * d["gmv"] - 38 - 1.5 * d["delivered_minutes"] - d["refund"]
d["late"] = d["delivered_minutes"] > d["promised_minutes"] + 5
d["fest"] = d["coupon_code"] == "FEST50"
counts = d[d["refund"] > 0].groupby("customer_id").size()
ring_ids = set(counts[counts >= 10].index)
d["ring"] = d["customer_id"].isin(ring_ids)
d = d.merge(customers[["customer_id", "signup", "smonth", "acquisition_channel"]], on="customer_id")
city_of = stores.set_index("store_id")["city"]
d["store_city"] = d["store_id"].map(city_of)
nov, sep = d[d["month"] == 11], d[d["month"] == 9]

# ---------------------------------------------------------------- Part A
a1 = len(d)
a2 = d.loc[d["month"] == 10, "net"].sum()
cm = d.groupby("month")["cm"].mean()
o = d.sort_values(["customer_id", "ts", "order_id"]).copy()
o["next"] = o.groupby("customer_id")["ts"].shift(-1)
first = o.drop_duplicates("customer_id")
first = first[first["signup"] >= pd.Timestamp("2026-04-01", tz=IST)].copy()
first["rep"] = (first["next"] - first["ts"]) <= pd.Timedelta(hours=720)
july = first[first["month"] == 7]
early = first[first["month"].between(4, 8)]
a5 = 100 * early.groupby("late")["rep"].mean()
nov_late = (100 * nov.groupby("store_id")["late"].mean()).sort_values(ascending=False)
day = d["ts"].dt.tz_localize(None).dt.normalize()
d["week"] = day - pd.to_timedelta(day.dt.weekday, unit="D")
wk = 100 * d[d["store_id"] == nov_late.index[0]].groupby("week")["late"].mean()
a6_week = wk[wk > 25].index[0]
rider_rate = (d["refund"] > 0).groupby(d["rider_id"]).mean()
riders = sorted(rider_rate[rider_rate > 0.15].index)
ring_total = d.loc[d["ring"], "refund"].sum()
s = sessions[sessions["date_ist"] >= "2026-09-01"]
tot = s.groupby("app_version")[["orders_placed", "sessions"]].sum()
ov = 100 * tot["orders_placed"] / tot["sessions"]
cs = s.pivot_table(index="city", columns="app_version", values=["orders_placed", "sessions"], aggfunc="sum")
conv = 100 * cs["orders_placed"] / cs["sessions"]
w5 = cs["sessions"]["5.0"]
v5_diff = ((conv["5.0"] - conv["4.9"]) * w5).sum() / w5.sum()
existing = set(d.loc[d["month"] < 10, "customer_id"])
fest = d[d["fest"]]
fe = fest[fest["customer_id"].isin(existing)]
a9 = 100 * len(fe) / len(fest)
fu = d[d["customer_id"].isin(set(fe["customer_id"]))]
a9a, a9b = (fu.loc[fu["month"].isin(m), "gmv"].mean() for m in ([8, 9], [10, 11]))
marketing["month"] = marketing["date_ist"].str[5:7].astype(int)
spend = marketing.pivot_table(index="channel", columns="month", values="spend_inr", aggfunc="sum")
sign = customers.groupby(["acquisition_channel", "smonth"]).size().unstack()
cac = spend[10] / sign[202610].reindex(spend.index)

# must match code/insights.ipynb
assert a1 == 473660 and round(a2) == 24441777
assert (round(cm[9], 2), round(cm[11], 2)) == (18.13, -69.92)
assert len(july) == 7297 and round(100 * july["rep"].mean(), 2) == 71.50
assert (round(a5[True], 2), round(a5[False], 2)) == (58.52, 71.75)
assert nov_late.index[0] == "B03" and str(a6_week.date()) == "2026-09-07"
assert riders == ["RD1598", "RD6214", "RD8567", "RD9255"] and len(ring_ids) == 126 and round(ring_total) == 2064098
assert (round(ov["4.9"], 3), round(ov["5.0"], 3), round(v5_diff, 3)) == (10.227, 7.731, 0.736)
assert (round(a9, 2), round(a9a, 2), round(a9b, 2)) == (67.31, 432.09, 388.13)
assert cac.round(2).to_dict() == {"google_ads": 224.82, "influencer": 3711.42, "meta_ads": 181.06, "referral": 115.74}

# ---------------------------------------------------------------- Part B numbers
L = 1e5
def inr(x, dp=0):
    """Indian digit grouping: 1234567 -> 12,34,567"""
    sign_, x = ("−" if round(x, dp) < 0 else ""), abs(x)
    whole, _, frac = f"{x:.{dp}f}".partition(".")
    head, tail = whole[:-3], whole[-3:]
    parts = []
    while head:
        parts.insert(0, head[-2:]); head = head[:-2]
    return f"{sign_}₹{','.join([*parts, tail])}{'.' + frac if frac else ''}"
def lakh(x, dp=1): return f"{'−' if x < 0 else ''}₹{abs(x) / L:.{dp}f} lakh"
def num(x): return inr(x).replace("₹", "")

MN = {4: "Apr", 5: "May", 6: "Jun", 7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov"}
cancelled = orders["status"] == "cancelled"
masks = {"dash": orders["dup"] | True, "dup": orders["dup"], "test": ~orders["dup"] & orders["test"],
         "cancel": ~orders["dup"] & ~orders["test"] & cancelled, "clean": ~orders["dup"] & ~orders["test"] & ~cancelled}
rg = pd.DataFrame({k: orders[m].groupby("month")["gmv"].sum() for k, m in masks.items()})
rn = pd.DataFrame({k: orders[m].groupby("month").size() for k, m in masks.items()})
assert abs(rg["dash"] - rg[["dup", "test", "cancel", "clean"]].sum(axis=1)).max() < 1
assert round(rg.loc[4, "dash"] / 1e7, 2) == 2.04 and round(rg.loc[11, "dash"] / 1e7, 2) == 3.70
net = d.groupby("month")["net"].sum()
growth = lambda t: 100 * (t[11] / t[4] - 1)
n_m = d.groupby("month").size()
nonfest_nov = (~nov["fest"]).sum()

# bridge (same method as code/vis/vis_data.ipynb)
other_min = d["month"].map(d[d["store_id"] != "B03"].groupby("month")["delivered_minutes"].mean())
b03x = (d["delivered_minutes"] - other_min).where(d["store_id"] == "B03", 0)
parts = pd.DataFrame({
    "FEST50 discount": -d["keep"] * d["discount"].where(d["fest"], 0),
    "Smaller baskets": (d["keep"] - 0.76) * d["gmv"],
    "Slower delivery, all stores": -1.5 * (d["delivered_minutes"] - b03x),
    "Fewer delivery fees": d["keep"] * d["delivery_fee"],
    "B03 extra delays": -1.5 * b03x,
    "Refunds, all other accounts": -d["refund"].where(~d["ring"], 0),
    "Refund-abuse group": -d["refund"].where(d["ring"], 0),
    "Fewer other coupons": -d["keep"] * d["discount"].where(~d["fest"], 0)}).groupby(d["month"]).mean()
bridge = (parts.loc[11] - parts.loc[9]).sort_values()
assert abs(cm[9] + bridge.sum() - cm[11]) < 1e-6

# FEST50
fn = nov[nov["fest"]]
fest_disc = fest["discount"].sum()
fest_cm = fest["cm"].sum()
fest_nodisc = (fn["cm"] + fn["keep"] * fn["discount"]).mean()
daily = d.groupby(d["ts"].dt.tz_localize(None).dt.normalize()).size()
def trend(start):
    p = daily[start:"2026-09-30"]
    t0 = pd.Timestamp("2026-04-01")
    k = np.polyfit((p.index - t0).days, np.log(p.values), 1)
    return np.exp(np.polyval(k, (pd.date_range("2026-11-01", "2026-11-30") - t0).days)).sum()
tr = sorted([trend("2026-04-01"), trend("2026-07-01")])
extra = [n_m[11] - tr[1], n_m[11] - tr[0]]
cost_extra = [fn["discount"].sum() / extra[1], fn["discount"].sum() / extra[0]]
loss_share = 100 * (nov["cm"] < 0).mean()

# refunds
ringm = d[d["ring"]].groupby("month").agg(refund=("refund", "sum"), cm=("cm", "sum"))
hyd = d["store_id"].isin(["H02", "H03"])
rate = lambda m: 100 * (d[m]["refund"] > 0).groupby(d[m]["month"]).mean()
r_hyd, r_hyd_x, r_oth = rate(hyd), rate(hyd & ~d["ring"]), rate(~hyd)
ring_dev = customers[customers["customer_id"].isin(ring_ids)]["device_id"].nunique()
ring_ref = (customers[customers["customer_id"].isin(ring_ids)]["acquisition_channel"] == "referral").sum()

# B03
cl_store = clean.groupby(["store_id", "month"]).size().unstack()
peers = ["B01", "B02", "B04"]
b03_exp = cl_store.loc["B03", 8] * cl_store.loc[peers, 11].sum() / cl_store.loc[peers, 8].sum()
b03_lost = b03_exp - cl_store.loc["B03", 11]
b03_min = nov.loc[nov["store_id"] == "B03", "delivered_minutes"].mean() - nov.loc[nov["store_id"] != "B03", "delivered_minutes"].mean()
b03_cost = 1.5 * b03_min * (nov["store_id"] == "B03").sum()
load = (cl_store[11] / 30 / stores.set_index("store_id")["current_pickers"]).drop("S000")

# v5.0: extra orders if every city were fully on v5.0
sn = sessions[sessions["date_ist"] >= "2026-11-01"].pivot_table(index="city", columns="app_version", values=["orders_placed", "sessions"], aggfunc="sum")
cur = sn["orders_placed"].sum(axis=1) / sn["sessions"].sum(axis=1)
up = (sn["orders_placed"]["5.0"] / sn["sessions"]["5.0"]) / cur - 1
METROS = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad"]
v5_extra = (up * nov.groupby("store_city").size())[METROS].sum()
cd = s.pivot_table(index=["date_ist", "city"], columns="app_version", values=["orders_placed", "sessions"], aggfunc="sum").dropna()
cd_win = 100 * (cd["orders_placed"]["5.0"] / cd["sessions"]["5.0"] > cd["orders_placed"]["4.9"] / cd["sessions"]["4.9"]).mean()

# marketing payback: margin to 30 Sep from Apr-May sign-ups, before CAC, refund group excluded
pb = d[~d["ring"] & (d["month"] <= 9) & d["smonth"].isin([202604, 202605])]
pay = pb.groupby(["acquisition_channel", "customer_id"])["cm"].sum().groupby("acquisition_channel").mean()
inf_total = spend.loc["influencer"].sum()
inf_n = (customers["acquisition_channel"] == "influencer").sum()
sgr = customers[~customers["customer_id"].isin(ring_ids)].merge(customers[["customer_id"]])
lift = sgr[sgr["smonth"] == 202610].groupby("city").size() / 31 / (sgr[sgr["smonth"] == 202609].groupby("city").size() / 30)
heavy = marketing[(marketing["channel"] == "influencer") & (marketing["month"] == 10)].groupby("city")["spend_inr"].sum()

# new stores
old_growth = lambda ids: 100 * (cl_store.loc[ids, 9].sum() / cl_store.loc[ids, 6].sum() - 1)
g_new = {"Mumbai": old_growth(["M01", "M02", "M03", "M04"]), "Bengaluru": old_growth(["B01", "B02", "B03", "B04"])}
g_none = {"Delhi": old_growth(["D01", "D02", "D03", "D04"]), "Pune": old_growth(["P01", "P02", "P03"])}
l01 = 100 * (cl_store.loc["L01", 9] / cl_store.loc["L01", 5] - 1)
welcome_loss = nov.loc[nov["coupon_code"] == "WELCOME100", "cm"].sum()
welcome_avg = nov.loc[nov["coupon_code"] == "WELCOME100", "cm"].mean()
mum_july = 100 * d[(d["store_city"] == "Mumbai") & (d["month"] == 7)]["late"].mean()
oth_july = 100 * d[(d["store_city"] != "Mumbai") & (d["month"] == 7)]["late"].mean()

# plan: November volumes; the refund group is taken out of FEST50 so rows do not overlap
nr = fn[~fn["ring"]]
p_fest = (-nr["cm"].sum(), (nr["keep"] * nr["discount"]).sum())
p_ring = -nov.loc[nov["ring"], "cm"].sum()
base_cm = d[(d["month"] == 9) & ~d["ring"]]["cm"].mean()
p_b03 = (b03_cost, b03_cost + b03_lost * base_cm)
p_v5 = (0, v5_extra * base_cm)
p_inf = spend.loc["influencer", 11]
nov_cm = nov["cm"].sum()
after = (nov_cm + p_fest[0] + p_ring + p_b03[0], nov_cm + p_fest[1] + p_ring + p_b03[1] + p_v5[1])
mk_nov = spend[11].sum()

# ---------------------------------------------------------------- charts
BLUE, RED, GREY, INK, MUTED, GRID = "#257de0", "#ec4647", "#a3a29b", "#191919", "#5f5e59", "#e8e8e8"
plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 9.5, "svg.fonttype": "path",
                     "axes.edgecolor": "#c3c2b7", "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": INK})
def fig_ax(w=7.1, h=2.7):
    f, ax = plt.subplots(figsize=(w, h))
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0)
    return f, ax
def svg(f):
    b = io.StringIO()
    f.tight_layout()
    f.savefig(b, format="svg", transparent=True)
    plt.close(f)
    t = b.getvalue()
    return t[t.index("<svg"):]
def bare(ax):
    ax.xaxis.set_visible(False); ax.spines["bottom"].set_visible(False)

mx = list(MN)
f, ax = fig_ax(h=2.75)
for t, c, name in ((rg["clean"], BLUE, "GMV"), (net, RED, "Paid by customers\n(net revenue)")):
    y = t.loc[mx].values / 1e7
    ax.plot(range(8), y, color=c, lw=2, marker="o", ms=5)
    ax.text(7.15, y[-1], f"{name}\n₹{y[-1]:.2f} cr", va="center", fontsize=9)
ax.text(0, rg.loc[4, "clean"] / 1e7 + .16, f"₹{rg.loc[4, 'clean'] / 1e7:.2f} cr", ha="center", fontsize=9)
ax.text(0, net[4] / 1e7 - .32, f"₹{net[4] / 1e7:.2f} cr", ha="center", fontsize=9)
ax.axvline(5.5, color=GREY, lw=1, ls=(0, (3, 3))); ax.text(5.45, .15, "FEST50 starts 1 Oct", ha="right", color=MUTED)
ax.set_xticks(range(8), MN.values()); ax.set_ylim(0, 4); ax.set_xlim(-.4, 8.6); ax.set_yticks([0, 1, 2, 3, 4], ["0", "1", "2", "3", "4 cr"])
ax.grid(axis="y", color=GRID, lw=.8); ax.tick_params(axis="y", labelcolor=MUTED)
c_growth = svg(f)

f, ax = fig_ax(h=3.5)
rows, lvl = [("September 2026", 0, cm[9], GREY)], cm[9]
for k, v in bridge.items():
    rows.append((k, lvl, v, BLUE if v > 0 else RED)); lvl += v
rows.append(("November 2026", 0, cm[11], GREY))
for i, (k, st_, v, c) in enumerate(rows):
    ax.barh(i, v, left=st_, height=.62, color=c)
    tt = c == GREY
    ax.text(max(st_, st_ + v) + 1, i, f"{'−' if v < 0 else '' if tt else '+'}₹{abs(v):.2f}", va="center", fontweight="bold" if tt else "normal")
    if i < len(rows) - 1:
        ax.plot([st_ + v] * 2, [i + .31, i + .69], color="#c3c2b7", lw=1)
ax.axvline(0, color="#c3c2b7", lw=1); ax.set_yticks(range(len(rows)), [r[0] for r in rows]); ax.invert_yaxis(); ax.set_xlim(-84, 32); bare(ax)
c_bridge = svg(f)

f, ax = fig_ax(h=2.45)
edges = list(range(100, 851, 50))
hs, hn = (100 * np.histogram(t["gmv"], edges)[0] / len(t) for t in (sep, nov))
xs = np.arange(len(hs))
ax.bar(xs - .2, hs, .38, color=GREY, label="September"); ax.bar(xs + .2, hn, .38, color=BLUE, label="November")
i3 = edges.index(300)
ax.text(i3 + .2, hn[i3] + .8, f"{hn[i3]:.0f}%", ha="center"); ax.text(i3 - .22, hs[i3] + .8, f"{hs[i3]:.0f}%", ha="center")
ax.set_xticks(xs[::2], [f"₹{e}–{e + 50}" for e in edges[:-1]][::2], fontsize=8); ax.set_yticks([0, 10, 20, 30], ["0", "10", "20", "30%"])
ax.set_ylim(0, 40); ax.grid(axis="y", color=GRID, lw=.8); ax.set_axisbelow(True); ax.tick_params(axis="y", labelcolor=MUTED)
ax.set_xlabel("Basket value (GMV)"); ax.legend(frameon=False, loc="upper right")
c_basket = svg(f)

f, ax = fig_ax(h=2.9)
cc = conv.sort_values("4.9")
for i, (c, r) in enumerate(cc.iterrows()):
    ax.plot([r["4.9"], r["5.0"]], [i, i], color="#c3c2b7", lw=2, zorder=1)
    ax.scatter(r["4.9"], i, s=60, color=GREY, zorder=2, label="v4.9" if i == 0 else None)
    ax.scatter(r["5.0"], i, s=60, color=BLUE, zorder=2, label="v5.0" if i == 0 else None)
    ax.text(r["5.0"] + .25, i, f"+{r['5.0'] - r['4.9']:.2f} pts", va="center", fontsize=9)
ax.set_yticks(range(7), [f"{c}  ({100 * cs['sessions']['5.0'][c] / cs['sessions'].loc[c].sum():.0f}% on v5.0)" for c in cc.index])
ax.set_xlim(0, 14); ax.set_xticks([0, 4, 8, 12], ["0", "4", "8", "12%"]); ax.grid(axis="x", color=GRID, lw=.8); ax.set_axisbelow(True)
ax.set_xlabel("Orders per 100 sessions, Sep–Nov"); ax.legend(frameon=False, loc="lower right")
c_v5 = svg(f)

f, ax = fig_ax(h=2.6)
for t, c, lab, dy in ((r_hyd, RED, "H02 and H03", 0), (r_hyd_x, BLUE, "H02 and H03 without\nthe 126 accounts", 1.6), (r_oth, GREY, "All other stores", -1.1)):
    ax.plot(range(8), t.loc[mx], color=c, lw=2, marker="o", ms=5); ax.text(7.15, t[11] + dy, f"{lab}: {t[11]:.1f}%", va="center", fontsize=9)
ax.set_xticks(range(8), MN.values()); ax.set_ylim(0, 18); ax.set_xlim(-.4, 9.9); ax.set_yticks([0, 5, 10, 15], ["0", "5", "10", "15%"])
ax.grid(axis="y", color=GRID, lw=.8); ax.tick_params(axis="y", labelcolor=MUTED)
c_ref = svg(f)

f, ax = fig_ax(h=2.45)
wo = 100 * d[d["store_id"] != "B03"].groupby("week")["late"].mean()
wx = wk.index[1:-1]                                    # full weeks only
ax.plot(wx, wk[wx], color=RED, lw=2); ax.plot(wx, wo[wx], color=GREY, lw=2)
ax.text(wx[-1] + pd.Timedelta(days=4), wk[wx[-1]], "B03", va="center"); ax.text(wx[-1] + pd.Timedelta(days=4), wo[wx[-1]], "Other stores", va="center")
ax.annotate("Week of 7 Sep: 56%", (a6_week, wk[a6_week]), xytext=(-8, 4), textcoords="offset points", ha="right")
ax.set_ylim(0, 80); ax.set_xlim(wx[0], wx[-1] + pd.Timedelta(days=40)); ax.set_yticks([0, 25, 50, 75], ["0", "25", "50", "75%"])
mt = pd.date_range("2026-04-01", "2026-11-01", freq="MS"); ax.set_xticks(mt + pd.Timedelta(days=5), MN.values())
ax.grid(axis="y", color=GRID, lw=.8); ax.tick_params(axis="y", labelcolor=MUTED)
c_b03 = svg(f)

f, ax = fig_ax(h=2.3)
ch = ["referral", "meta_ads", "google_ads"]; nm = {"referral": "Referral", "meta_ads": "Meta ads", "google_ads": "Google ads", "influencer": "Influencer"}
for i, c in enumerate(ch):
    ax.barh(i - .19, cac[c], .35, color=RED, label="Cost to acquire (Oct)" if i == 0 else None); ax.text(cac[c] + 3, i - .19, inr(cac[c]), va="center")
    ax.barh(i + .19, pay[c], .35, color=BLUE, label="Margin earned by end Sep, Apr–May sign-ups" if i == 0 else None); ax.text(pay[c] + 3, i + .19, inr(pay[c]), va="center")
ax.set_yticks(range(3), [nm[c] for c in ch]); ax.invert_yaxis(); ax.set_xlim(0, 260); bare(ax)
ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(.45, 1), ncols=2)
c_mkt = svg(f)

# ---------------------------------------------------------------- report
def table(head, body, cls=""):
    return (f"<table class='{cls}'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" +
            "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in body) + "</table>")
pages = []
def page(html): pages.append(html)
def chart(title, body, note=""): return f"<figure><figcaption>{title}</figcaption>{body}<p class=note>{note}</p></figure>"
def verdict(t): return f"<div class=verdict>{t}</div>"
def sure(level, t): return f"<p class=sure><b>How sure we are: {level}.</b> {t}</p>"

page(f"""<h1>Answer sheet</h1>
<p>Team name: <b>{TEAM_NAME}</b> &emsp; Team code: {TEAM_CODE or '____________'} &emsp; Code link: {CODE_LINK or '______________________________'}</p>""" +
table(["Q", "What to give", "Your answer"], [
 ["A1", "Clean delivered orders", f"{a1}"],
 ["A2", "October 2026 net revenue (₹)", f"₹{round(a2)}"],
 ["A3", "CM per order: Sep 2026 · Nov 2026 (₹)", f"₹{cm[9]:.2f} · −₹{-cm[11]:.2f}"],
 ["A4", "July cohort size · 30-day repeat %", f"{len(july)} · {100 * july['rep'].mean():.2f}%"],
 ["A5", "Repeat % late first order · on-time first order", f"{a5[True]:.2f}% · {a5[False]:.2f}%"],
 ["A6", "store_id · first week above 25% (Monday)", f"{nov_late.index[0]} · {a6_week.date()}"],
 ["A7", "rider_ids · accounts · ₹ refunded", f"{', '.join(riders)} · {len(ring_ids)} · ₹{round(ring_total)}"],
 ["A8", "Conv % v4.9 · v5.0 · within-city diff (pp) · better/worse", f"{ov['4.9']:.3f}% · {ov['5.0']:.3f}% · +{v5_diff:.3f} pp · better"],
 ["A9", "% by existing customers · avg gmv Aug–Sep · Oct–Nov", f"{a9:.2f}% · ₹{a9a:.2f} · ₹{a9b:.2f}"],
 ["A10", "CAC google · meta · referral · influencer · cheapest · most expensive",
  f"₹{cac['google_ads']:.2f} · ₹{cac['meta_ads']:.2f} · ₹{cac['referral']:.2f} · ₹{cac['influencer']:.2f} · referral · influencer"]], "sheet") +
"<p class=note>A9 averages cover all delivered orders of existing customers who used FEST50 at least once.</p>")

page(f"""<div class=kicker>Kirana10 · Board report · December 2026</div>
<h1>FEST50 is losing us money on almost every order it touches. End it now.</h1>
<p class=lead>In November we lost {lakh(-nov_cm)} on {num(n_m[11])} delivered orders, before marketing. FEST50 orders alone lost {lakh(-fn['cm'].sum())}.
The sales growth is real, but we are paying for it.</p>""" +
table(["Your question", "Our answer"], [
 ["1. Is the growth real?", f"The +81% is right, but the level is overstated by {lakh(rg.loc[11, 'dash'] - rg.loc[11, 'clean'])} in November. What customers actually paid grew only {growth(net):.0f}%, because discounts jumped."],
 ["2. Why did margin collapse?", f"Margin per order fell from ₹{cm[9]:.2f} to −₹{-cm[11]:.2f}. The FEST50 discount explains ₹{-bridge['FEST50 discount']:.2f} of the ₹{cm[9] - cm[11]:.2f} fall. Smaller baskets explain ₹{-bridge['Smaller baskets']:.2f}."],
 ["3. Did v5.0 hurt conversion?", f"No. It converts better in all seven cities, by {v5_diff:.2f} points on average. Do not roll it back."],
 ["4. Are Hyderabad refunds noise?", f"No. {len(ring_ids)} linked accounts and four riders took {lakh(ring_total)} in refunds since August."],
 ["5. Where should marketing go?", f"Referral first: ₹{cac['referral']:.0f} per sign-up. Pause influencer: ₹{cac['influencer']:,.0f} per sign-up in October."],
 ["6. What do we do in 90 days?", f"Five actions. Together they move monthly margin from {lakh(nov_cm)} to between {lakh(after[0])} and {lakh(after[1])}."]], "qa") +
f"""<h2>Decisions we need from the board</h2><ol>
<li><b>End FEST50 this week.</b> Worth {lakh(p_fest[0], 0)} to {lakh(p_fest[1], 0)} a month.</li>
<li><b>Freeze refunds for the {len(ring_ids)} accounts</b> and investigate the four riders. Worth {lakh(p_ring)} a month.</li>
<li><b>Pause influencer spend.</b> Saves {lakh(p_inf)} a month at November's level.</li></ol>
<p class=note>"Margin" in this report means contribution margin: what customers paid, less goods, rider, packaging, payment and refund costs. It does not include marketing, which was a further {lakh(mk_nov)} in November. ₹1 lakh = ₹1,00,000. ₹1 crore = 100 lakh.</p>""")

page("<div class=kicker>Question 1 · Can we trust the dashboard?</div><h1>The dashboard's growth rate is right, but it hides who paid for the growth</h1>" +
f"""<p>We reproduced the dashboard's ₹2.04 crore and ₹3.70 crore exactly. It counts repeated rows, test orders and cancelled orders as sales.
These inflate every month by a similar share, so the growth rate survives: +{growth(rg['dash']):.0f}% on the dashboard and +{growth(rg['clean']):.0f}% on clean delivered orders.</p>""" +
table(["GMV, ₹ lakh", *MN.values()],
 [[lab, *[f"{rg.loc[m, k] / L:.1f}" for m in mx]] for lab, k in (("Dashboard", "dash"), ("− Duplicate rows", "dup"), ("− Test orders", "test"), ("− Cancelled orders", "cancel"), ("<b>Clean delivered</b>", "clean"))] +
 [["Dashboard orders", *[num(rn.loc[m, "dash"]) for m in mx]], ["<b>Clean orders</b>", *[num(rn.loc[m, "clean"]) for m in mx]]], "nums") +
chart(f"GMV grew {growth(rg['clean']):.0f}% from April to November, but what customers paid grew {growth(net):.0f}%", c_growth, "Clean delivered orders, ₹ crore, by month in Indian time. Net revenue = GMV − discount + delivery fee.") +
f"""<h2>What to take from this</h2><ul>
<li><b>Before FEST50, growth was healthy:</b> clean GMV rose {100 * (rg.loc[9, 'clean'] / rg.loc[4, 'clean'] - 1):.0f}% from April to September with little discounting.</li>
<li><b>Since then, growth has been bought.</b> Orders without FEST50 fell from {num(n_m[9])} in September to {num(nonfest_nov)} in November.</li>
<li><b>A units problem is waiting.</b> Pune's three stores have recorded paise instead of rupees since 15 September. The dashboard's figures only add up if it already corrects this. Anyone using the raw file would see November GMV of ₹{raw_gmv_nov / 1e7:.1f} crore.</li></ul>""" +
sure("very", "The four pieces add up to the dashboard total in every month."))

page("<div class=kicker>Question 2 · Why did margin collapse?</div><h1>FEST50's discount explains almost all of the fall in margin per order</h1>" +
chart(f"Margin per delivered order fell by ₹{cm[9] - cm[11]:.2f} between September and November", c_bridge, "Red lowers margin, blue raises it. Payment gateway fees are included in the cause that changes them. Bars add up exactly before rounding.") +
table(["Cause", "₹ per order", "November total", "What happened"], [[k, f"{'−' if v < 0 else '+'}{abs(v):.2f}", lakh(v * n_m[11]), t] for (k, v), t in zip(bridge.items(), [
  f"₹150 off on {100 * nov['fest'].mean():.0f}% of orders", f"Average basket fell from ₹{sep['gmv'].mean():.0f} to ₹{nov['gmv'].mean():.0f}",
  "Busier stores took about a minute longer", "Fewer orders paid a fee", "Already late in September, so little change", "Slightly lower per order", "Same abuse spread over more orders", "FEST50 replaced SAVE30 and others"])], "nums left4") +
f"""<h2>Two problems the bridge makes look small</h2>
<p>The bridge shows only what <i>changed</i> after September. Store B03's delays and the refund abuse had already started by then, so their bars are close to zero.
Both still cost money every month: refund abuse cost {lakh(p_ring)} in November.</p>""" +
sure("very", "This follows finance's own cost model, line by line. The one judgement is that smaller baskets are listed separately, although FEST50 probably caused much of that fall too (next page).") )
assert list(bridge.index) == ["FEST50 discount", "Smaller baskets", "Slower delivery, all stores", "Fewer delivery fees", "B03 extra delays", "Refunds, all other accounts", "Refund-abuse group", "Fewer other coupons"]

page("<div class=kicker>Verdict · FEST50</div><h1>FEST50 loses ₹119 an order, so more volume only makes it worse</h1>" + verdict("End it now.") +
table(["Average FEST50 order, November", "₹"], [
 ["Margin before the discount", f"+{fest_nodisc:.2f}"], ["Discount, after the saving on gateway fees", f"−{(fn['keep'] * fn['discount']).mean():.2f}"], ["<b>Margin per order</b>", f"<b>−{-fn['cm'].mean():.2f}</b>"]], "nums small") +
f"""<ul><li><b>It cannot pay for itself through volume.</b> {100 * (fest['cm'] < 0).mean():.0f}% of FEST50 orders lost money. Even if every one was a brand-new sale, each still lost ₹{-fn['cm'].mean():.0f} on average.</li>
<li><b>Most of it went to people who already bought from us.</b> {a9:.0f}% of FEST50 orders came from customers who had ordered before October.</li>
<li><b>It taught customers to buy less.</b> The coupon takes ₹150 off any basket of ₹299 or more, so baskets now cluster just above that line.</li></ul>""" +
chart("Baskets of ₹300–350 more than doubled their share of orders", c_basket, "Share of all clean delivered orders in each ₹50 band. Baskets under ₹100 or above ₹850 are not shown.") +
f"""<h2>What did we get for the money?</h2>
<p>The discount cost {lakh(fest_disc, 0)} in two months, and FEST50 orders lost {lakh(-fest_cm, 0)} in total. If growth had stayed on its pre-October path, November would have had about {num(round(tr[0], -3))} to {num(round(tr[1], -3))} orders. We had {num(n_m[11])}.
So each extra order cost about ₹{cost_extra[0]:.0f} to ₹{cost_extra[1]:.0f} in discounts, on an average basket of ₹{fn['gmv'].mean():.0f}.</p>""" +
sure("very on the loss, less on the extra orders", "The loss is a direct calculation. The extra orders depend on a trend line, and paid marketing also rose in October, so FEST50 may deserve less credit than this."))

page("<div class=kicker>Question 3 · App v5.0</div><h1>v5.0 converts better in every city. Keep it.</h1>" + verdict("Do not roll back. Extend it to the four large cities once FEST50 has ended.") +
f"""<p>The product team compared the overall figures: {ov['4.9']:.1f}% on v4.9 against {ov['5.0']:.1f}% on v5.0. That comparison is misleading.
Pune, Jaipur and Lucknow got v5.0 first, and those cities convert less on <i>any</i> version. Within each city, v5.0 wins.</p>""" +
chart("v5.0 beats v4.9 in all seven cities", c_v5, "1 September to 30 November 2026. The % on v5.0 is the share of that city's sessions in the period.") +
f"""<h2>What it is worth</h2>
<p>Only a minority of sessions in Bengaluru, Mumbai, Delhi and Hyderabad use v5.0. Moving them all across would add about {num(round(v5_extra, -2))} orders a month at November's volume, or 5–7% in each city.
At September's margin of ₹{base_cm:.0f} per normal order that is worth up to {lakh(p_v5[1])} a month. At today's margin those extra orders would <b>lose</b> money, so fix FEST50 first.</p>""" +
sure("fairly", f"v5.0 won on {cd_win:.0f}% of city-days, and conversion in Pune, Jaipur and Lucknow rose as soon as it launched on 1 September. This was a rollout, not a controlled test, so people who updated early may differ. Hold back 10% of users on v4.9 in the next rollout to confirm."))

page("<div class=kicker>Question 4 · Hyderabad refunds</div><h1>Hyderabad's refunds are not noise. They trace to 126 accounts and four riders.</h1>" + verdict("Freeze the accounts' refunds today, then investigate.") +
chart("Without the 126 accounts, H02 and H03 look like every other store", c_ref, "Share of clean delivered orders with a refund, by order month.") +
"<h2>Why we believe this is organised</h2><ul>" +
f"""<li><b>Accounts:</b> each of the {len(ring_ids)} has at least 10 refunded orders. No other customer in the company has more than {counts[counts < 10].max()}.</li>
<li><b>Phones:</b> all {len(ring_ids)} accounts were created on just {ring_dev} phones.</li>
<li><b>Riders:</b> {', '.join(riders)} have refunds on 27–30% of their orders. The next highest rider is at {100 * rider_rate.drop(riders).max():.0f}%. These four delivered {100 * d[d['ring'] & (d['refund'] > 0)]['rider_id'].isin(riders).mean():.0f}% of the group's refunded orders.</li>
<li><b>Pattern:</b> every refund in the group gives the same reason, "item missing", and returns {100 * (d[d['ring'] & (d['refund'] > 0)]['refund'] / d[d['ring'] & (d['refund'] > 0)]['gmv']).mean():.0f}% of the basket on average.</li></ul>""" +
table(["The 126 accounts", "Aug", "Sep", "Oct", "Nov", "Total"], [
 ["Refunded, ₹ lakh", *[f"{ringm.loc[m, 'refund'] / L:.2f}" for m in (8, 9, 10, 11)], f"{ringm['refund'].sum() / L:.2f}"],
 ["Margin on their orders, ₹ lakh", *[f"−{-ringm.loc[m, 'cm'] / L:.2f}" for m in (8, 9, 10, 11)], f"−{-ringm['cm'].sum() / L:.2f}"]], "nums") +
f"""<p>In November this group took {100 * nov[nov['ring']]['refund'].sum() / nov['refund'].sum():.0f}% of all refunds in the company. {ring_ref} of the accounts were also credited to the referral programme, so check whether referral rewards were paid on them.</p>""" +
sure("very on the accounts, fairly on the riders", "Any refund cut-off between 6 and 10 gives the same 126 accounts. The data shows the riders are linked but cannot prove intent. HR and legal should hear them before any action."))
assert (refunds[refunds["order_id"].isin(d.loc[d["ring"], "order_id"])]["reason"] == "item_missing").all()

page("<div class=kicker>Verdict · Store operations</div><h1>Store B03 broke in the week of 7 September and nobody fixed it</h1>" + verdict("Send an operations lead to B03 this week.") +
chart("Two in three B03 orders are now late", c_b03, "Share of delivered orders arriving more than 5 minutes after the promised time, full weeks only.") +
f"""<ul><li><b>B03 is one of 25 stores but causes {100 * (nov[nov['late']]['store_id'] == 'B03').mean():.0f}% of all late orders.</b> In November {nov_late['B03']:.0f}% of its orders were late. The next worst store was at {nov_late.iloc[1]:.0f}%.</li>
<li><b>It has stopped growing.</b> If B03 had grown like the other established Bengaluru stores since August, it would have had about {num(round(b03_exp, -2))} orders in November. It had {num(cl_store.loc['B03', 11])}.</li>
<li><b>Late first orders cost us customers.</b> {a5[True]:.2f}% of new customers came back within 30 days after a late first order, against {a5[False]:.2f}% after an on-time one.</li></ul>
<h2>What we think went wrong</h2>
<p>The jump was sudden, affects every hour of the day, and came with no rise in orders and no change in the number of riders (14). That points to something inside the store.
B03 has only {stores.set_index('store_id').loc['B03', 'current_pickers']} pickers today, the fewest of any store. But B04 handles even more orders per picker ({load['B04']:.0f} a day against {load['B03']:.0f}) and is on time, so headcount alone may not be the answer.
We only have today's headcount, so ask the store what changed that week.</p>
<h2>What it is worth</h2>
<p>Extra rider time costs about {inr(round(b03_cost, -3))} a month. Winning back the missing orders at a normal margin would add about {inr(round(b03_lost * base_cm, -3))}. The money is modest, but the damage to customer trust in Bengaluru builds up.</p>""" +
sure("very on the problem, less on the cause", "The late share is measured directly. The cause needs a store visit."))

page("<div class=kicker>Question 5 · Marketing</div><h1>The next rupee should go to referral. Influencer spend should stop.</h1>" + verdict("Pause influencer. Grow referral in steps, with fraud checks. Hold Google and Meta.") +
table(["Channel", "October spend", "Sign-ups", "Cost per sign-up"], [[nm[c], inr(spend.loc[c, 10]), num(sign.loc[c, 202610]), inr(cac[c])] for c in cac.sort_values().index], "nums") +
chart("Only referral clearly earns back what a customer costs", c_mkt, "Margin per customer who signed up in April–May and ordered in that same period, to 30 September, before FEST50. Excludes the 126 refund accounts.") .replace(" and ordered in that same period", "") +
f"""<ul><li><b>Referral pays back.</b> A customer costs ₹{cac['referral']:.0f} and earned about ₹{pay['referral']:.0f} in four to six months. Meta roughly breaks even. Google does not yet.</li>
<li><b>Influencer does not work.</b> We have spent {lakh(inf_total)} since September for {inf_n} sign-ups, or {inr(inf_total / inf_n)} each.</li>
<li><b>Influencer is not quietly lifting other channels either.</b> October influencer spend was heaviest in Mumbai, Delhi and Bengaluru, yet total sign-ups per day rose {100 * (lift['Mumbai'] - 1):.0f}%, {100 * (lift['Delhi'] - 1):.0f}% and {100 * (lift['Bengaluru'] - 1):.0f}% there, against {100 * (lift['Lucknow'] - 1):.0f}% in Lucknow and {100 * (lift['Pune'] - 1):.0f}% in Pune, where we spent little.</li>
<li><b>FEST50 breaks the maths for every channel.</b> New customers now lose us money on each order, so do not raise spend until it has ended.</li></ul>""" +
sure("very on influencer, fairly on the rest", "Even if influencers had driven five times the sign-ups credited to them, they would still be the most expensive channel. Referral may get costlier as it grows, so raise its budget in steps of about 25% and watch the cost per sign-up."))

page("<div class=kicker>What nobody asked about</div><h1>Three quieter problems to watch</h1>" +
f"""<h2>1. New stores are partly taking orders from our own stores</h2>
<p>From June to September, before FEST50, established stores grew much more slowly in cities where we opened a new one.</p>""" +
table(["City", "New store", "Growth of established stores, Jun–Sep"], [
 ["Delhi", "None", f"+{g_none['Delhi']:.0f}%"], ["Pune", "None", f"+{g_none['Pune']:.0f}%"], ["Mumbai", "M05, July", f"+{g_new['Mumbai']:.0f}%"], ["Bengaluru", "B05, August", f"+{g_new['Bengaluru']:.0f}%"]], "nums") +
f"""<p>Lucknow is the clearest case. After L02 opened in June, orders at L01 fell {-l01:.0f}% between May and September. The city as a whole still grew. <b>Judge new stores on the orders they add to the city, not on their own total.</b>
{sure('fairly', 'The pattern fits in Mumbai, Bengaluru and Lucknow, but B03 also held Bengaluru back in September, and we have only a few stores to compare. The new Hyderabad store opened in September, too late to judge.')}
<h2>2. The welcome offer loses money on the first order</h2>
<p>WELCOME100 orders lost ₹{-welcome_avg:.0f} each on average in November, {lakh(-welcome_loss)} in total. That can be a fair price for a loyal customer, but it is a real cost on top of marketing. As sign-ups grew, it also helped pull margin down slowly from April to August, well before FEST50.
Test a higher minimum basket before changing it for everyone.</p>
<h2>3. Mumbai ran late throughout July</h2>
<p>{mum_july:.0f}% of Mumbai orders were late in July, against {oth_july:.0f}% elsewhere. It returned to normal in August. The timing suggests the monsoon, although our data cannot confirm it. Plan extra riders and a 15-minute promise for July 2027.</p>""")

page("<div class=kicker>Question 6 · The next 90 days</div><h1>Five actions, ranked by what they are worth</h1>" +
table(["", "Action", "Monthly value", "How we will measure it"], [
 ["1", "<b>End FEST50 this week.</b> Replace it with a small offer for lapsed customers only, with a minimum basket of ₹599, and only if each order still makes money.", f"{lakh(p_fest[0])} to {lakh(p_fest[1])}", "Margin per order, weekly. Target: around ₹0 within 30 days and at least ₹10 by day 60."],
 ["2", f"<b>Freeze refunds for the {len(ring_ids)} accounts today.</b> Investigate the four riders. Require a photo for refunds above 50% of the basket, and limit accounts per phone.", lakh(p_ring), "Refund rate at H02 and H03. Target: from 15% to under 4% in 30 days."],
 ["3", "<b>Pause influencer spend.</b> Move at most a quarter of it to referral, in steps, once FEST50 has ended.", f"{lakh(p_inf)} less spend", "Total sign-ups per day, by city, against the four weeks before."],
 ["4", "<b>Extend v5.0</b> in Bengaluru, Mumbai, Delhi and Hyderabad from day 30, after action 1. Keep 10% on v4.9 to compare.", f"Up to {lakh(p_v5[1])}", "Conversion of v5.0 against v4.9 within each city."],
 ["5", "<b>Fix B03.</b> Visit this week, find what changed on 7 September, and trial extra pickers for 4 weeks.", f"{lakh(p_b03[0])} to {lakh(p_b03[1])}", "B03's weekly late share. Target: from 68% to under 10% by day 45."]], "plan") +
f"""<h2>What this adds up to</h2>
<p>Together, actions 1, 2, 4 and 5 move monthly margin from <b>{lakh(nov_cm)}</b> to between <b>{lakh(after[0])}</b> and <b>{lakh(after[1])}</b>, based on November. For comparison, September made {lakh(sep['cm'].sum())}. Action 3 cuts marketing cost, which sits outside margin.</p>
<ul><li><b>The low end</b> assumes every FEST50 order disappears when the coupon ends.</li><li><b>The high end</b> assumes every one stays, with the same basket at full price. The truth will be in between.</li></ul>
<p><b>Expect order numbers to fall.</b> The dashboard will look worse in January while the business gets healthier. Tell the board now, and report margin per order beside GMV from now on.</p>
<h2>Timeline</h2>""" +
table(["Days 1–7", "Days 8–30", "Days 31–60", "Days 61–90"], [[
 "End FEST50. Freeze the 126 accounts. Pause influencer. Visit B03.", "Clean up the dashboard: remove duplicates, tests and cancelled orders. Trial B03 staffing. Launch refund checks.",
 "Extend v5.0 with a 10% comparison group. Raise the referral budget by 25%.", "Review results with the board. Decide on WELCOME100 and new store plans."]], "time"))

page(f"""<div class=kicker>Appendix · not part of the 12 pages</div><h1>How we worked and what we assumed</h1>
<h2>Cleaning</h2>""" + table(["Step", "Rows"], [
 ["Raw order rows", num(len(orders))], ["Removed: exact duplicate rows (including 18 test rows)", num(rn["dup"].sum())], ["Removed: test accounts (QA…) and test store S000", num(rn["test"].sum())],
 ["Removed: cancelled orders", num(rn["cancel"].sum())], ["<b>Clean delivered orders</b>", f"<b>{num(a1)}</b>"], ["Pune rows converted from paise to rupees (clean, delivered and cancelled)", num((paise & ~orders["dup"] & ~orders["test"]).sum())]], "nums") +
f"""<h2>Definitions</h2><ul>
<li>All dates are in Indian time. Weeks start on Monday.</li>
<li>Margin per order = net revenue − 76% of GMV − (₹32 + ₹1.50 per delivery minute) − ₹6 packaging − 1.8% gateway fee on UPI and card − refunds, counted in the month of the order.</li>
<li>Late means more than 5 minutes after the promised time.</li></ul>
<h2>Assumptions</h2><ul>
<li><b>FEST50 status:</b> our data ends on 30 November. We assume the campaign is still running.</li>
<li><b>FEST50 value:</b> based on November orders, without the {len(ring_ids)} refund accounts so that actions 1 and 2 do not overlap. Orders without FEST50 are assumed not to change.</li>
<li><b>Refund value:</b> assumes the {len(ring_ids)} accounts stop ordering completely.</li>
<li><b>Normal margin:</b> v5.0 and B03 orders are valued at ₹{base_cm:.2f}, September's margin without the refund accounts. Their volumes come from November, which FEST50 inflated, so they are upper estimates.</li>
<li><b>v5.0 value:</b> applies the percentage gain in conversion to real orders, because app analytics counts orders differently from the order database.</li>
<li><b>Pre-October trend:</b> steady percentage growth in daily orders, fitted on April–September and on July–September. The two give the low and high figures.</li>
<li><b>B03 expected orders:</b> its August orders, grown at the combined rate of B01, B02 and B04.</li></ul>
<h2>Limits</h2><ul><li>We have no history of pickers, no weather data and no record of referral rewards.</li><li>Fixed costs such as rent and salaries are not in the data, so margin is not profit.</li></ul>
<p class=note>Every number in this document is calculated from the six raw files by code/report/build_report.py. Kirana10 and its data are fictional.</p>""")

CSS = """@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;font:11pt/1.45 'Segoe UI',Arial,sans-serif;color:#191919}
.page{width:210mm;height:296.8mm;padding:14mm 16mm 13mm;position:relative;page-break-after:always;overflow:hidden}.page:last-child{page-break-after:auto}
h1{font-size:19pt;line-height:1.18;margin:0 0 9px}h2{font-size:12pt;margin:12px 0 4px}p{margin:0 0 7px}.lead{font-size:12pt}
.kicker{color:#1c62b3;font-weight:600;font-size:9.5pt;margin-bottom:4px}ul,ol{margin:4px 0 7px;padding-left:18px}li{margin-bottom:3.5px}
.verdict{background:#eaf2fc;font-weight:600;font-size:11.5pt;padding:7px 11px;margin:0 0 9px;border-radius:4px}
.sure{margin-top:8px;border-top:1px solid #d9d8d0;padding-top:6px;font-size:9.8pt}.note{color:#5f5e59;font-size:8.6pt;margin:2px 0 4px}
figure{margin:8px 0}figcaption{font-weight:600;font-size:10.8pt}figure svg{width:100%;height:auto;display:block}
table{border-collapse:collapse;width:100%;margin:5px 0 9px;font-size:10.1pt}th{text-align:left;background:#f2f1ec;font-weight:600}th,td{padding:4.5px 7px;border-bottom:1px solid #e3e2db;vertical-align:top}
.nums td:not(:first-child),.nums th:not(:first-child){text-align:right;font-variant-numeric:tabular-nums}.left4 td:last-child,.left4 th:last-child{text-align:left!important}
.nums{font-size:9.1pt}.small{width:62%}.qa td:first-child{font-weight:600;width:31%}.qa td{padding:6.5px 7px}.sheet td{padding:10px 8px}.sheet td:nth-child(1),.sheet td:nth-child(3){font-weight:600}.sheet td:nth-child(2){width:38%}
.plan td:nth-child(1){font-weight:700}.plan td:nth-child(2){width:46%}.plan td:nth-child(3){font-weight:600;width:19%}.time td{width:25%}
.foot{position:absolute;bottom:6mm;left:16mm;right:16mm;color:#77766f;font-size:8pt;display:flex;justify-content:space-between}"""
assert (orders['dup'] & orders['test']).sum() == 18
assert inf_total / (5 * inf_n) > cac['google_ads']
last = len(pages) - 1
foot = lambda i: "Answer sheet" if i == 0 else "Appendix" if i == last else f"{i}"
html = "<!doctype html><html lang=en><meta charset=utf-8><title>Kirana10 Round 1</title><style>" + CSS + "</style>" + "".join(
    f"<section class=page>{p}<div class=foot><span>Kirana10 · Analytics Challenge 2026 · Round 1 · {TEAM_NAME}</span><span>{foot(i)}</span></div></section>" for i, p in enumerate(pages))
OUT.mkdir(exist_ok=True)
pdf = OUT / f"{TEAM_NAME}_Round1.pdf"
browser = next(p for p in map(Path, [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                                     "/usr/bin/google-chrome", "/usr/bin/chromium"]) if p.exists())
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    src = Path(t) / "report.html"
    src.write_text(html, encoding="utf-8")
    subprocess.run([str(browser), "--headless=new", "--disable-gpu", f"--user-data-dir={t}/profile", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", src.as_uri()], check=True, timeout=90, capture_output=True)
print("All Part A answers match the notebook. Wrote", pdf, f"({len(pages)} pages)")
