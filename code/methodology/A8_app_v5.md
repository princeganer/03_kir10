# A8. v5.0: roll back or not?

**Answer: v4.9 10.227% · v5.0 7.731% · within-city difference +0.736 pp · better**

## Method

1. From `app_sessions_daily.csv`, keep 1 September to 30 November 2026. Dates are already in IST.
2. For each version, divide total `orders_placed` by total `sessions`. Use totals, not an average of daily rates.
3. Repeat for each city and version, then subtract: v5.0 − v4.9.
4. Average the city differences, weighted by each city's v5.0 sessions.

## Result by city

| City | v4.9 | v5.0 | Difference (pp) | Sessions on v5.0 |
|---|---|---|---|---|
| Bengaluru | 11.165% | 11.874% | +0.709 | 11.9% |
| Delhi | 10.083% | 10.800% | +0.717 | 12.0% |
| Hyderabad | 9.611% | 10.357% | +0.746 | 11.9% |
| Jaipur | 4.808% | 5.560% | +0.752 | 85.0% |
| Lucknow | 4.337% | 5.010% | +0.673 | 85.0% |
| Mumbai | 10.598% | 11.336% | +0.738 | 12.0% |
| Pune | 6.078% | 6.852% | +0.774 | 85.0% |

## Why the overall figure misleads

v5.0 converts better in all seven cities. It looks worse overall because most of its sessions come from Pune, Jaipur and Lucknow, where conversion is low on either version. This is known as Simpson's paradox.
