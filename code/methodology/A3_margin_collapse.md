# A3. The collapse in margin

**Answer: September ₹18.13 · November −₹69.92 per delivered order**

## Method

1. Start from clean delivered orders ([steps](00_data_cleaning.md)).
2. Add up refunds per order from `refunds.csv`. Orders with no refund get ₹0. Refunds count in the month of the order, not the month of the refund.
3. Calculate contribution margin (CM) for each order using the brief's cost model:

| Line | Rule |
|---|---|
| Net revenue | `gmv − discount + delivery_fee` |
| − Cost of goods | 76% of `gmv` |
| − Rider payout | ₹32 + ₹1.50 × `delivered_minutes` |
| − Packaging | ₹6 |
| − Payment gateway | 1.8% of net revenue for UPI and card, ₹0 for COD |
| − Refunds | All refunds on the order |

4. Average CM over the orders in each IST month.

## Result by month

| Apr | May | Jun | Jul | Aug | Sep | Oct | Nov |
|---|---|---|---|---|---|---|---|
| ₹29.78 | ₹28.29 | ₹26.62 | ₹25.71 | ₹23.19 | ₹18.13 | −₹74.19 | −₹69.92 |

The [margin bridge](B_margin_bridge.md) breaks the September to November fall into causes.
