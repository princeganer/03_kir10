# A1. Real orders

**Answer: 473,660**

## Method

1. Clean the order table ([steps](00_data_cleaning.md)), which leaves 493,248 orders.
2. Keep rows where `status` is `delivered`. This removes 19,588 cancelled orders.
3. Count the rows. Each row is one unique `order_id`.

## Check

In IST, the first order is on 1 April 2026 and the last is on 30 November 2026, so no date filter is needed.
