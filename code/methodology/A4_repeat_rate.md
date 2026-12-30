# A4. Do they come back?

**Answer: 7,297 customers · 71.50%**

## Method

1. Start from clean delivered orders ([steps](00_data_cleaning.md)) and sort each customer's orders by time.
2. Take each customer's first delivered order and the time of their next one.
3. Keep customers who signed up on or after 1 April 2026 (IST).
4. Keep those whose first delivered order was in July 2026 (IST). This is the cohort of 7,297.
5. Count a customer as a repeat if the next delivered order came within 720 hours of the first. Customers with no second order count as not repeating.
6. Divide repeat customers by the cohort size.

## Check

Across all months, 6,320 customers have a sign-up time later than their first delivered order, always on the same IST day. They are kept. Leaving them out changes this answer only slightly, to 71.45%.
