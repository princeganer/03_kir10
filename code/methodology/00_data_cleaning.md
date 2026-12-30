# Data cleaning

The steps below turn the raw order table into the clean data used by every answer.

| Step | Rule | Rows affected | Rows left |
|---|---|---|---|
| Raw file | `orders.csv` | – | 498,666 |
| 1. Test store | Remove `store_id` = `S000` | 1,787 | 496,879 |
| 2. Test customers | Remove `customer_id` starting with `QA` | 763 more | 496,116 |
| 3. Duplicates | Keep one row where every column except `order_id` matches | 2,868 | 493,248 |
| 4. Paise to rupees | Divide `gmv`, `discount` and `delivery_fee` by 100 for affected rows | 21,321 converted | 493,248 |

## Why each rule is safe

- **Duplicates:** all 2,868 are exact copies, including `order_id`. The count is the same whether or not `customer_id` and `store_id` are compared. Every `order_id` is unique afterwards.
- **Paise:** Pune stores P01, P02 and P03 recorded money in paise from 15 September 2026 (IST), after the billing system change mentioned in the brief. In those rows the price per item is above 5,000. In every other row it is below 200, so there is no overlap.
- **Refunds:** `amount_inr` is not converted, because the brief says the refunds system always records rupees.

## Shared definitions

- **Time:** all UTC timestamps are converted to IST before assigning a day, week or month. Weeks start on Monday.
- **Delivered orders:** cancelled orders are left out, leaving 473,660 orders.
- **Net revenue:** `gmv − discount + delivery_fee`.
- **Late:** `delivered_minutes > promised_minutes + 5`.
- **Customers:** `QA` accounts are also removed from `customers.csv`.
