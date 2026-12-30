# A5. The cost of being late

**Answer: late first order 58.52% · on-time first order 71.75%**

## Method

1. Build first and next delivered orders as in [A4](A4_repeat_rate.md), for customers who signed up on or after 1 April 2026 (IST).
2. Keep customers whose first delivered order was between 1 April and 31 August 2026 (IST).
3. Split them by whether that first order was late: `delivered_minutes > promised_minutes + 5`.
4. Calculate the 30-day (720-hour) repeat rate for each group.

| First order | Customers | 30-day repeat rate |
|---|---|---|
| Late | 1,179 | 58.52% |
| On time | 31,553 | 71.75% |

## How to read it

The gap is 13.2 percentage points. It is a comparison between two groups, not an experiment, so other differences between the groups could explain part of it.
