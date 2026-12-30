# Kirana10 Round 1: methodology

How each answer was calculated. Every Part A answer uses the cleaned data described in [Data cleaning](00_data_cleaning.md), so start there.

| Solution | Question | Answer |
|---|---|---|
| [A1](A1_real_orders.md) | Clean delivered orders | 473,660 |
| [A2](A2_october_revenue.md) | October 2026 net revenue | ₹24,441,777 |
| [A3](A3_margin_collapse.md) | Contribution margin per order | Sep ₹18.13 · Nov −₹69.92 |
| [A4](A4_repeat_rate.md) | July cohort and 30-day repeat rate | 7,297 · 71.50% |
| [A5](A5_cost_of_late.md) | Repeat rate by first delivery | Late 58.52% · on time 71.75% |
| [A6](A6_broken_store.md) | Worst store for late deliveries | B03 · 2026-09-07 |
| [A7](A7_refund_abuse.md) | Refund abuse group | RD1598, RD6214, RD8567, RD9255 · 126 accounts · ₹2,064,098 |
| [A8](A8_app_v5.md) | App v4.9 vs v5.0 conversion | 10.227% · 7.731% · +0.736 pp · better |
| [A9](A9_fest50.md) | FEST50 use by existing customers | 67.31% · ₹432.09 · ₹388.13 |
| [A10](A10_channel_cac.md) | October acquisition cost by channel | Google ₹224.82 · Meta ₹181.06 · Referral ₹115.74 · Influencer ₹3,711.42 |
| [Margin bridge](B_margin_bridge.md) | Why margin fell, Sep to Nov (Part B) | −₹88.05 per order, of which FEST50 discount −₹82.17 |

## Where the code is

- **Start here:** [Kirana10_Round1_Solution.ipynb](../Kirana10_Round1_Solution.ipynb) has the method, code and result for every question in one notebook.
- Cleaning and A1 to A10: [insights.ipynb](../insights.ipynb). Each cell starts with a comment naming its question.
- Margin bridge and charts: [vis_data.ipynb](../vis/vis_data.ipynb).
- Submission PDF (answer sheet and board report): [build_report.py](../report/build_report.py) recalculates everything from the raw files.
- Interactive dashboard: [build_dashboard.py](../dashboard/build_dashboard.py) writes one HTML file that opens in any browser.

## How the answers were checked

A1 to A10 were recalculated from the raw CSV files in separate DuckDB SQL. Every value matched the notebook. The check confirms the calculations, not the reading of the question: A9 has a wording choice, explained in its file.
