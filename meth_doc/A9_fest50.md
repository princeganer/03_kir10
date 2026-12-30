# A9. Who used FEST50?

**Answer: 67.31% · Aug–Sep ₹432.09 · Oct–Nov ₹388.13**

## Method

1. Start from clean delivered orders ([steps](00_data_cleaning.md)).
2. Mark a customer as existing if they had a clean delivered order before 1 October 2026 (IST).
3. Of all delivered orders with coupon `FEST50`, calculate the share placed by existing customers.
4. Take the existing customers who used FEST50. Average `gmv` over all their delivered orders in August–September, then in October–November, whether or not the order used the coupon.

## Assumption

The question says "those existing customers". We read this as existing customers **who used FEST50**.

| Reading | Aug–Sep | Oct–Nov |
|---|---|---|
| Existing customers who used FEST50 (our answer) | ₹432.09 | ₹388.13 |
| All existing customers | ₹429.57 | ₹386.36 |

The 67.31% is the same either way, and both readings show average order value falling by about 10%.
