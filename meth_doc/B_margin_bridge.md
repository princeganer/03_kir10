# Margin bridge, September to November (Part B)

**Result: contribution margin fell from ₹18.13 to −₹69.92 per delivered order, a drop of ₹88.05. The FEST50 discount accounts for ₹82.17 of it.**

## Method

1. Calculate contribution margin (CM) for each clean delivered order, as in [A3](A3_margin_collapse.md).
2. Split each order's CM into the parts below. The 1.8% gateway fee is included in whichever part changes it.
3. Average each part per order in September and in November.
4. Each bar is the November average minus the September average. The code checks that the bars add up to the full change.

| Cause | How it is measured | ₹ per order |
|---|---|---|
| FEST50 discount | Discount on `FEST50` orders | −82.17 |
| Smaller baskets | Gross margin on `gmv` after the 76% cost of goods | −7.75 |
| Slower delivery, all stores | ₹1.50 per minute, without B03's extra minutes | −1.48 |
| Fewer delivery fees | `delivery_fee` collected | −0.49 |
| B03 extra delays | ₹1.50 × B03's minutes above the other stores' average that month | +0.04 |
| Refunds, all other accounts | Refunds outside the A7 group | +0.28 |
| Refund abuse group | Refunds to the 126 accounts in [A7](A7_refund_abuse.md) | +1.37 |
| Fewer other coupons | Discount on orders without `FEST50` | +2.14 |
| **Total** | | **−88.05** |

The rounded bars add up to −88.06. The unrounded values add up exactly.

## How to read it

- **B03 and refund abuse look small because they had already started in September.** The bridge only shows what changed between the two months, not the full cost of each problem.
- **Smaller baskets may be partly caused by FEST50.** Existing FEST50 customers spent less per order after it launched ([A9](A9_fest50.md)). The timing fits, but this does not prove the cause.
- **The bridge describes what changed. It is not a forecast.** Ending FEST50 would probably also reduce the number of orders, which the bridge does not include.
