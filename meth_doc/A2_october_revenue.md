# A2. October revenue

**Answer: ₹24,441,777**

## Method

1. Start from clean delivered orders ([steps](00_data_cleaning.md)).
2. Convert `order_ts_utc` to IST and keep orders placed in October 2026.
3. Calculate `gmv − discount + delivery_fee` for each order.
4. Add them up and round to the nearest rupee.

## Watch out for

The paise fix matters here. All three Pune stores recorded paise throughout October, so without it their amounts would be 100 times too large.
